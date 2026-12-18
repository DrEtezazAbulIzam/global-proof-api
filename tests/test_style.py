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


GPARA = "Last year our clinic introduced a new form. After six months, the number of incomplete referrals falls by half."


def fake_clarity(messages, schema, max_tokens=700):
    if "MEDIUM edit" in messages[0]["content"]:
        return {"flags": [
            {"n": 1, "original": "our clinic introduced a new form", "suggestion": "our clinic introduced a new intake form",
             "explanation": "unclear which form"},
            {"n": 1, "original": "not in the text", "suggestion": "x", "explanation": "invented"},   # not in the paragraph: dropped
            {"n": 9, "original": "falls", "suggestion": "fell", "explanation": "no such paragraph"},  # wrong number: dropped
        ]}
    return fake_chat(messages, schema, max_tokens)


def test_medium_edit_flags_unclear_sentences(c, monkeypatch):
    """Level 2 on the server is the medium edit: only ambiguous or awkward sentences, as suggestions."""
    monkeypatch.setattr(llm, "chat", fake_clarity)
    tok = signup(c, "medium@example.com")
    body = {"paragraphs": [{"id": 0, "text": GPARA}], "levels": [2], "lang": "ar", "dialect": "us", "consent": True}
    j = c.post("/style/jobs", json=body, headers=auth(tok)).json()
    assert j["levels"] == [2] and j["total"] == 1
    from app.db import SessionLocal
    with SessionLocal() as db:
        while (x := style._claim(db)) and x.id != j["id"]:
            style.process(x.id)
    style.process(j["id"])
    r = c.get(f"/style/jobs/{j['id']}", headers=auth(tok)).json()
    g = [x for x in r["results"] if x["level"] == 2]
    assert len(g) == 1 and g[0]["kind"] == "clarity" and GPARA[g[0]["start"]:g[0]["end"]] == "our clinic introduced a new form"


def test_is_grammatical():
    assert llm.is_grammatical("falls", "fell")
    assert llm.is_grammatical("feedback of", "feedback from")
    assert not llm.is_grammatical("Last year", "last year")
    assert not llm.is_grammatical("a b", "one two three four five six seven")


def test_verify_only_job(c, monkeypatch):
    """Offline-style findings get a second opinion even when levels 3-4 are not asked for; unsure answers keep them."""
    def fake(messages, schema, max_tokens=700):
        assert "copy editor" in messages[0]["content"]
        n = messages[1]["content"].count("Flagged:")
        return {"verdicts": [{"n": k + 1, "error": k % 2 == 0} for k in range(n - 1)]}  # last one left out
    monkeypatch.setattr(llm, "chat", fake)
    tok = signup(c, "verify@example.com")
    items = [{"id": f"f{k}", "sentence": "The models allow for better work.", "problem": "allow", "suggestion": "allows"}
             for k in range(10)]
    j = c.post("/style/jobs", json={"levels": [1, 2], "verify": items, "consent": True, "dialect": "uk"}, headers=auth(tok)).json()
    assert j["total"] == 2  # batches of 8
    from app.db import SessionLocal
    with SessionLocal() as db:
        style._claim(db)
    style.process(j["id"])
    r = c.get(f"/style/jobs/{j['id']}", headers=auth(tok)).json()
    v = {x["id"]: x["real"] for x in r["results"] if x.get("type") == "verdict"}
    assert len(v) == 10
    assert v["f0"] is True and v["f1"] is False and v["f7"] is True and v["f9"] is True  # f7/f9: no answer, kept


def test_verdicts_before_the_job_ends(c, monkeypatch):
    """The device's findings are judged first; their verdicts are readable while levels 3-4 still run."""
    from app import style, llm
    from app.db import SessionLocal, StyleJob
    tok = signup(c, "verdicts@example.com")
    monkeypatch.setattr(llm, "verify_findings", lambda items, d: [{"type": "verdict", "id": it["id"], "real": False} for it in items])
    seen = {}

    def slow_style(pid, text, lang, dialect):
        with SessionLocal() as db:
            seen.update(style.job_out(db.get(StyleJob, jid)))
        return []
    monkeypatch.setattr(llm, "check_style", slow_style)
    r = c.post("/style/jobs", json={"paragraphs": [{"id": 0, "text": "This is a paragraph with enough words to be styled here."}],
                                    "levels": [3], "lang": "en", "dialect": "us", "consent": True,
                                    "verify": [{"id": "f1", "sentence": "Aleppo, Aleppo.", "problem": "Aleppo, Aleppo", "suggestion": "Aleppo"}]},
               headers=auth(tok))
    jid = r.json()["id"]
    with SessionLocal() as db:
        style._claim(db)
    style.process(jid)
    assert seen["status"] == "running" and seen["verified"] is True
    assert seen["results"] == [{"type": "verdict", "id": "f1", "real": False}]


def test_clarity_span_runs_past_fig_and_skips_captions():
    from app import llm
    t = "The surgeon will see the 5 triangles as seen in Fig. 1 and Fig. 8). Rule 8: a mesh."
    assert llm._whole_sentence(t, 0, "The surgeon will see the 5 triangles as seen in Fig.", "... (Fig. 1 and Fig. 8).").endswith("Fig. 8).")
    assert llm.CAPTION.search("known as the Five Triangles (Color figure online)")


def test_medium_suggestions_never_change_meaning_or_run_on():
    from app import llm
    o = "More dissection of the pocket is required."
    assert llm._safe_suggestion(o, "More dissection of the pocket may be required.") is None
    assert llm._safe_suggestion("It has dramatically increased.", "It has significantly increased.") is None
    assert llm._safe_suggestion("Mesh reaches the ASIS muscle.", "Mesh reaches the ASIS muscle. On direct repairs, 1 cm is required.") is None
    assert llm._safe_suggestion("Following we described detailed the rules.", "Following, we described the rules.")
    assert llm._NOT_PROSE.search("Disclosure Drs Claus C, Furtado M have no conflict of interest.")


def test_medium_keeps_content_terms_and_whole_sentences():
    from app import llm
    o = "Mortality is comparable to that of ventral hernia repair, appendectomy, and antireflux surgery."
    assert llm._safe_suggestion(o, "Mortality is comparable to that of ventral hernia repair and antireflux surgery.") is None
    assert llm._safe_suggestion("Cholecystectomy for cholelithiasis.", "Cholecystectomy for gallstones.") is None
    assert llm._safe_suggestion("We examined only elective operations, except for appendectomy.",
                                "We examined only elective operations, excluding appendectomy.")
