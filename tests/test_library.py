from app.config import settings
from tests.test_api import auth, c, signup  # noqa: F401 (c: the client fixture)

PDF = b"%PDF-1.4\n%test\n"


def body(saved_at, errors=3):
    return {"file_name": "paper.pdf", "pages": 2, "errors": errors, "saved_at": saved_at,
            "summary": {"words": 900}, "check": {"reference": "GP-ABCD", "findings": [{"id": "a"}]}}


def test_library_sync_between_devices(c, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "library_dir", str(tmp_path))
    a = signup(c, "lib@example.com")
    assert c.get("/library").status_code == 401
    assert c.put("/library/GP-ABCD/pdf", content=PDF, headers=auth(a)).status_code == 404   # the check comes first
    r = c.put("/library/GP-ABCD", json=body("2026-12-17T10:00:00Z"), headers=auth(a))
    assert r.status_code == 200 and r.json()["has_pdf"] is False
    assert c.put("/library/GP-ABCD/pdf", content=b"not a pdf", headers=auth(a)).status_code == 400
    assert c.put("/library/GP-ABCD/pdf", content=PDF, headers=auth(a)).status_code == 200
    items = c.get("/library", headers=auth(a)).json()
    assert items == [{"reference": "GP-ABCD", "file_name": "paper.pdf", "pages": 2, "errors": 3,
                      "summary": {"words": 900}, "saved_at": "2026-12-17T10:00:00Z", "has_pdf": True}]
    assert c.get("/library/GP-ABCD", headers=auth(a)).json()["findings"] == [{"id": "a"}]
    assert c.get("/library/GP-ABCD/pdf", headers=auth(a)).content == PDF
    # an older copy (from a device that was offline) does not overwrite a newer one
    c.put("/library/GP-ABCD", json=body("2026-12-17T09:00:00Z", errors=9), headers=auth(a))
    assert c.get("/library", headers=auth(a)).json()[0]["errors"] == 3
    c.put("/library/GP-ABCD", json=body("2026-12-17T11:00:00Z", errors=1), headers=auth(a))
    assert c.get("/library", headers=auth(a)).json()[0]["errors"] == 1
    # another account sees nothing
    b = signup(c, "lib2@example.com")
    assert c.get("/library", headers=auth(b)).json() == []
    assert c.get("/library/GP-ABCD/pdf", headers=auth(b)).status_code == 404
    assert c.get("/library/../x", headers=auth(a)).status_code in (400, 404)
    assert c.delete("/library/GP-ABCD", headers=auth(a)).status_code == 200
    assert c.get("/library", headers=auth(a)).json() == []
