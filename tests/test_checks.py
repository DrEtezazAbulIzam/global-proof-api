"""Levels 1-2 on the server: the job's life (create, worker, read, stop), with the checker replaced by a fake
(the real one, checker/, runs in its own container; scripts in global-proof-app test it end to end)."""
import gzip
import io
import json

from tests.test_api import auth, c, signup  # noqa: F401  (sets the test environment first; c is a fixture)

from app import checks  # noqa: E402

DOC = {"doc": {"text": "The patients was followed.", "boxes": [0] * 26, "lines": [1, 1] * 26, "pages": 1,
               "pageSizes": [{"width": 595, "height": 842}], "words": 4}, "opt": {"dialect": "us", "levels": [1, 2]}}


class FakeResp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def fake_checker(lines):
    def urlopen(req, timeout=0):
        assert json.loads(req.data)["doc"]["text"] == DOC["doc"]["text"]
        return FakeResp("".join(json.dumps(x) + "\n" for x in lines).encode())
    return urlopen


import pytest


@pytest.fixture(autouse=True)
def checker_up(monkeypatch):
    monkeypatch.setattr(checks, "health", lambda: {"available": True})


def test_checker_not_running_refuses(c, monkeypatch):
    monkeypatch.setattr(checks, "health", lambda: {"available": False})
    tok = signup(c, "check6@example.com")
    assert c.post("/check-jobs", json=DOC, headers=auth(tok)).status_code == 503


def test_check_job_end_to_end(c, monkeypatch):
    found = [{"id": "f1", "start": 4, "end": 16, "problem": "patients was", "suggestions": ["patients were"], "code": "gector.verb"}]
    monkeypatch.setattr(checks.urllib.request, "urlopen", fake_checker(
        [{"progress": {"stage": "harper", "done": 0, "total": 1}}, {"findings": found, "model": True}]))
    tok = signup(c, "check@example.com")
    # gzip, as the app sends it
    r = c.post("/check-jobs", content=gzip.compress(json.dumps(DOC).encode()),
               headers={**auth(tok), "Content-Encoding": "gzip", "Content-Type": "application/json"})
    assert r.status_code == 201, r.text
    j = r.json()
    assert j["status"] == "queued"
    other = signup(c, "check2@example.com")
    assert c.get(f"/check-jobs/{j['id']}", headers=auth(other)).status_code == 404
    from app.db import CheckJob, SessionLocal
    with SessionLocal() as db:
        assert checks._claim(db).id == j["id"]
    checks.process(j["id"])
    r = c.get(f"/check-jobs/{j['id']}", headers=auth(tok)).json()
    assert r["status"] == "done" and r["findings"] == found and r["progress"]["stage"] == "done"
    with SessionLocal() as db:  # the text itself is gone
        assert db.get(CheckJob, j["id"]).payload is None
    assert c.delete(f"/check-jobs/{j['id']}", headers=auth(tok)).status_code == 200
    assert c.get(f"/check-jobs/{j['id']}", headers=auth(tok)).status_code == 404


def test_checker_down_marks_job_failed(c, monkeypatch):
    def down(*a, **k):
        raise ConnectionError("Connection refused")
    monkeypatch.setattr(checks.urllib.request, "urlopen", down)
    tok = signup(c, "check3@example.com")
    j = c.post("/check-jobs", json=DOC, headers=auth(tok)).json()
    checks.process(j["id"])
    r = c.get(f"/check-jobs/{j['id']}", headers=auth(tok)).json()
    assert r["status"] == "error" and r["error"] == "checker_unavailable"


def test_bad_document_refused(c):
    tok = signup(c, "check4@example.com")
    assert c.post("/check-jobs", json={"doc": {"text": 5}}, headers=auth(tok)).status_code == 400
    assert c.post("/check-jobs", json=DOC).status_code == 401


def test_restarted_worker_requeues(c):
    tok = signup(c, "check5@example.com")
    j = c.post("/check-jobs", json=DOC, headers=auth(tok)).json()
    from datetime import timedelta
    from app.db import CheckJob, SessionLocal, now
    with SessionLocal() as db:
        x = db.get(CheckJob, j["id"])
        x.status, x.updated_at = "running", now() - timedelta(minutes=20)
        db.commit()
        checks.cleanup(db)
        assert db.get(CheckJob, j["id"]).status == "queued"
