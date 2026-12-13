"""Levels 3-4 jobs, with the model replaced by a fake (the real one runs in its own container)."""
from tests.test_api import auth, c, signup  # noqa: F401  (sets the test environment first; c is a fixture)

from app import llm, style  # noqa: E402

PARA = ("In order to be able to understand the results, it is necessary that the reader first reads the methods "
        "section, which was written by us in a way that is very long.")
HEAD = "Results"


def fake_chat(messages, schema, max_tokens=700):
    if "structural" in messages[0]["content"]:
        return {"issues": [{"paragraph": 2, "kind": "transition", "note": "أضف جملة انتقالية."},
                           {"paragraph": 99, "kind": "order", "note": "out of range"}]}
    return {"issues": [
        {"original": "In order to be able to understand", "rewrite": "To understand", "kind": "wordy", "explanation": "أقصر."},
        {"original": "text that is not there", "rewrite": "x", "kind": "flow", "explanation": "dropped"},
        {"original": "was written by us", "rewrite": "we wrote", "kind": "passive", "explanation": "مبني للمعلوم."},
    ]}


def test_style_job_end_to_end(c, monkeypatch):
    monkeypatch.setattr(llm, "chat", fake_chat)
    tok = signup(c, "style@example.com")
    body = {"paragraphs": [{"id": 0, "text": HEAD}, {"id": 1, "text": PARA}, {"id": 2, "text": PARA + " Second."},
                           {"id": 3, "text": PARA}],
            "levels": [3, 4], "lang": "ar", "dialect": "us"}
    assert c.post("/style/jobs", json=body, headers=auth(tok)).status_code == 400  # no consent
    j = c.post("/style/jobs", json={**body, "consent": True}, headers=auth(tok)).json()
    assert j["status"] == "queued" and j["total"] == 4  # 3 long paragraphs + structure
    # someone else cannot read it
    other = signup(c, "style2@example.com")
    assert c.get(f"/style/jobs/{j['id']}", headers=auth(other)).status_code == 404

    from app.db import SessionLocal
    with SessionLocal() as db:
        claimed = style._claim(db)
        assert claimed.id == j["id"]
    style.process(j["id"])

    r = c.get(f"/style/jobs/{j['id']}", headers=auth(tok)).json()
    assert r["status"] == "done" and r["progress"] == 4
    lvl3 = [x for x in r["results"] if x["level"] == 3]
    assert len(lvl3) == 6  # 2 valid quotes x 3 paragraphs; the invented quote is dropped
    first = lvl3[0]
    assert PARA[first["start"]:first["end"]] == "In order to be able to understand" and first["suggestion"] == "To understand"
    lvl4 = [x for x in r["results"] if x["level"] == 4]
    assert len(lvl4) == 1 and lvl4[0]["paragraph"] == 1 and lvl4[0]["note"] == "أضف جملة انتقالية."
    with SessionLocal() as db:  # the text itself is gone
        from app.db import StyleJob
        assert db.get(StyleJob, j["id"]).payload is None
    assert c.delete(f"/style/jobs/{j['id']}", headers=auth(tok)).status_code == 200
    assert c.get(f"/style/jobs/{j['id']}", headers=auth(tok)).status_code == 404


def test_model_down_marks_job_failed(c, monkeypatch):
    def down(*a, **k):
        raise ConnectionError("Connection refused")
    monkeypatch.setattr(llm, "chat", down)
    tok = signup(c, "style3@example.com")
    j = c.post("/style/jobs", json={"paragraphs": [{"id": 1, "text": PARA}], "levels": [3], "consent": True}, headers=auth(tok)).json()
    from app.db import SessionLocal
    with SessionLocal() as db:
        style._claim(db)
    style.process(j["id"])
    r = c.get(f"/style/jobs/{j['id']}", headers=auth(tok)).json()
    assert r["status"] == "error" and r["error"] == "model_unavailable"
    assert c.get("/style/health").json() == {"available": False}


def test_filter_keeps_only_real_rewording():
    assert llm.is_stylistic("In order to be able to understand", "To understand")
    assert llm.is_stylistic("was written by us", "we wrote")
    assert not llm.is_stylistic("Box traainers were the first widely adopted solution.", "Box trainers were the first widely adopted solution.")
    assert not llm.is_stylistic("Each type of simulator have its strengths.", "Each type of simulator has its strengths.")
    assert not llm.is_stylistic("Assessment are an essential part.",
                                "Assessment are an essential part. A trainee should not advance merely because hours have elapsed.")
    assert not llm.is_stylistic("Same text.", "same text")
