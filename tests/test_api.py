import os
import re
import tempfile

os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(tempfile.mkdtemp(), "t.db")
os.environ["SECRET_KEY"] = "test-secret-key-long-enough-for-hs256-signing"
os.environ["RATE_LIMIT"] = "0"
os.environ["ADMIN_EMAIL"] = "admin@example.com"
os.environ["MAX_DEVICES"] = "2"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import mailer  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def c():
    with TestClient(app) as client:
        yield client


def token_from(kind: str, to: str) -> str:
    mail = [m for m in mailer.outbox if m["kind"] == kind and m["to"] == to][-1]
    return re.search(r"token=([\w-]+)", mail["link"]).group(1)


def signup(c, email, pw="correct horse 1", name="Reviewer"):
    assert c.post("/auth/register", json={"email": email, "password": pw, "name": name, "language": "ar"}).status_code == 201
    assert c.post("/auth/verify-email", json={"token": token_from("verify", email)}).status_code == 200
    r = c.post("/auth/login", json={"email": email, "password": pw, "device_name": "Chrome", "platform": "web"})
    assert r.status_code == 200, r.text
    return r.json()


def auth(tok):
    return {"Authorization": f"Bearer {tok['access_token']}"}


def test_register_verify_login_and_errors(c):
    assert c.post("/auth/register", json={"email": "a@example.com", "password": "short"}).status_code == 422
    assert c.post("/auth/register", json={"email": "a@example.com", "password": "long enough 1"}).status_code == 201
    assert c.post("/auth/register", json={"email": "A@example.com", "password": "long enough 1"}).status_code == 409
    r = c.post("/auth/login", json={"email": "a@example.com", "password": "long enough 1"})
    assert r.status_code == 403 and r.json()["detail"] == "email_not_verified"
    assert c.post("/auth/verify-email", json={"token": "nope"}).status_code == 400
    c.post("/auth/verify-email", json={"token": token_from("verify", "a@example.com")})
    assert c.post("/auth/login", json={"email": "a@example.com", "password": "wrong"}).status_code == 401
    tok = c.post("/auth/login", json={"email": "a@example.com", "password": "long enough 1"}).json()
    me = c.get("/me", headers=auth(tok)).json()
    assert me["email"] == "a@example.com" and me["email_verified"] and me["role"] == "user"


def test_refresh_rotates_and_logout(c):
    tok = signup(c, "b@example.com")
    new = c.post("/auth/refresh", json={"refresh_token": tok["refresh_token"]}).json()
    assert new["refresh_token"] != tok["refresh_token"]
    # the old refresh token no longer works after rotation
    assert c.post("/auth/refresh", json={"refresh_token": tok["refresh_token"]}).status_code == 401
    assert c.post("/auth/logout", headers=auth(new)).status_code == 200
    assert c.get("/me", headers=auth(new)).status_code == 401


def test_password_reset_signs_out_everywhere(c):
    tok = signup(c, "c@example.com")
    assert c.post("/auth/forgot", json={"email": "c@example.com"}).status_code == 200
    assert c.post("/auth/forgot", json={"email": "nobody@example.com"}).status_code == 200  # no account leak
    t = token_from("reset", "c@example.com")
    assert c.post("/auth/reset", json={"token": t, "password": "a new password"}).status_code == 200
    assert c.post("/auth/reset", json={"token": t, "password": "again again"}).status_code == 400  # single use
    assert c.get("/me", headers=auth(tok)).status_code == 401
    assert c.post("/auth/login", json={"email": "c@example.com", "password": "a new password"}).status_code == 200


def test_device_limit_and_removal(c):
    signup(c, "d@example.com")
    second = c.post("/auth/login", json={"email": "d@example.com", "password": "correct horse 1", "device_name": "Phone"}).json()
    third = c.post("/auth/login", json={"email": "d@example.com", "password": "correct horse 1", "device_name": "Tablet"}).json()
    assert third["signed_out_device"] == "Chrome"  # MAX_DEVICES=2: least recently used is signed out
    ds = c.get("/devices", headers=auth(third)).json()
    assert [d["name"] for d in ds] == ["Tablet", "Phone"] and ds[0]["current"]
    phone = next(d for d in ds if d["name"] == "Phone")
    assert c.delete(f"/devices/{phone['id']}", headers=auth(third)).status_code == 200
    assert c.get("/me", headers=auth(second)).status_code == 401



def test_sign_out_other_devices(c):
    first = signup(c, "others@example.com")
    other = c.post("/auth/login", json={"email": "others@example.com", "password": "correct horse 1", "device_name": "Phone"}).json()
    r = c.delete("/devices", headers=auth(other))
    assert r.status_code == 200 and r.json()["signed_out"] == 1
    assert c.get("/me", headers=auth(first)).status_code == 401
    assert c.get("/me", headers=auth(other)).status_code == 200
    assert [d["name"] for d in c.get("/devices", headers=auth(other)).json()] == ["Phone"]


def test_signature_saved_in_account(c):
    tok = signup(c, "sig@example.com", name="Dr. S")
    png = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
    assert c.patch("/me", json={"signature": "javascript:alert(1)"}, headers=auth(tok)).status_code == 400
    assert c.patch("/me", json={"signature": png}, headers=auth(tok)).json()["signature"] == png
    assert c.get("/me", headers=auth(tok)).json()["signature"] == png
    assert c.patch("/me", json={"signature": ""}, headers=auth(tok)).json()["signature"] is None

REPORT = {"reference": "TQ-20261213-ABCDEF12", "file_name": "book.pdf", "file_sha256": "a" * 64, "pages": 25,
          "words": 8800, "dialect": "us", "reviewer_name": "Dr. R", "report_date": "2026-12-13", "score": 91.5,
          "passed": True, "counts": {"1": {"minor": 12}}, "shown": {"1": [5, 12]}}


def test_reports_history_and_public_verification(c):
    tok = signup(c, "e@example.com")
    r = c.post("/reports", json=REPORT, headers=auth(tok))
    num = r.json()["reference"]
    assert r.status_code == 201 and re.match(r"^GP-\d{2,}-26$", num) and r.json()["verify_url"].endswith(f"/verify/{num}")
    assert c.post("/reports", json={**REPORT, "reference": "BAD"}, headers=auth(tok)).status_code == 400
    # a number is never taken from the client
    assert c.post("/reports", json={**REPORT, "reference": "GP-XX-07-26"}, headers=auth(tok)).status_code == 400
    other = signup(c, "f@example.com")
    o = c.post("/reports", json=REPORT, headers=auth(other)).json()["reference"]  # the same check id: their own report
    assert o != num and re.match(r"^GP-\d{2,}-26$", o)
    hist = c.get("/reports", headers=auth(tok)).json()
    assert hist["total"] == 1 and hist["items"][0]["file_name"] == "book.pdf"
    assert c.get("/reports?q=book", headers=auth(tok)).json()["total"] == 1
    assert c.get("/reports?q=zzz", headers=auth(tok)).json()["total"] == 0
    pub = c.get(f"/reports/verify/{num}").json()
    assert "score" not in pub and "passed" not in pub and "user_id" not in pub   # score: reviewer only
    page = c.get(f"/verify/{num}?lang=en")
    assert page.status_code == 200 and "Valid, registered report" in page.text and "book.pdf" in page.text and "Quality score" not in page.text
    assert "Test report" not in page.text
    assert "تقرير صالح" in c.get(f"/verify/{num}?lang=ar").text
    assert c.get("/verify/TQ-20990101-00000000").status_code == 404
    second = c.post("/reports", json={**REPORT, "reference": "TQ-20261214-ABCDEF13"}, headers=auth(tok)).json()["reference"]
    assert re.match(r"^GP-\d{2,}-26$", second) and second != o
    # an older report stays registered as cancelled; the latest gives its number back
    assert c.delete(f"/reports/{num}", headers=auth(tok)).json()["freed"] is False
    assert "cancelled" in c.get(f"/verify/{num}?lang=en").text


def test_support_and_admin(c):
    user = signup(c, "g@example.com")
    assert c.post("/support", json={"name": "G", "email": "g@example.com", "subject": "Help", "message": "Hi"},
                  headers=auth(user)).status_code == 201
    assert c.post("/support", json={"name": "Anon", "email": "x@example.com", "subject": "Q", "message": "?"}).status_code == 201
    assert c.get("/support/mine", headers=auth(user)).json()[0]["subject"] == "Help"
    assert c.get("/admin/stats", headers=auth(user)).status_code == 403
    from app.admin import set_admin
    set_admin("admin@example.com", "correct horse 1")   # the administrator is created on the server
    admin = c.post("/auth/login", json={"email": "admin@example.com", "password": "correct horse 1",
                                         "device_name": "Chrome", "platform": "web"}).json()
    stats = c.get("/admin/stats", headers=auth(admin)).json()
    assert stats["open_tickets"] == 2 and stats["users"] >= 7
    tickets = c.get("/admin/tickets?status=open", headers=auth(admin)).json()
    assert c.patch(f"/admin/tickets/{tickets[0]['id']}", json={"status": "answered", "admin_note": "done"},
                   headers=auth(admin)).status_code == 200
    users = c.get("/admin/users?q=g@example", headers=auth(admin)).json()
    gid = users[0]["id"]
    assert c.patch(f"/admin/users/{gid}", json={"disabled": True}, headers=auth(admin)).status_code == 200
    assert c.get("/me", headers=auth(user)).status_code == 401
    me = c.get("/me", headers=auth(admin)).json()
    assert c.patch(f"/admin/users/{me['id']}", json={"disabled": True}, headers=auth(admin)).status_code == 400


def test_email_templates_in_three_languages():
    for lang in ("ar", "en", "tr"):
        subject, text, html = mailer.render("reset", lang, "Sara", "https://x/app/#/reset-password?token=abc")
        assert "token=abc" in html and subject and ("rtl" in html) == (lang == "ar")


def test_rate_limit_blocks_repeated_login(monkeypatch):
    from app.config import settings
    from app.security import RateLimit
    monkeypatch.setattr(settings, "rate_limit", True)
    lim = RateLimit(2, 60)

    class Req:
        headers = {}
        client = type("C", (), {"host": "1.2.3.4"})()
        url = type("U", (), {"path": "/auth/login"})()
    lim(Req()); lim(Req())
    with pytest.raises(Exception) as e:
        lim(Req())
    assert "too_many_requests" in str(e.value.detail)


def test_my_statistics(c):
    tok = signup(c, "stats@example.com")
    assert c.get("/me/stats", headers=auth(tok)).json()["reports"] == 0
    base = {**REPORT, "file_sha256": "b" * 64}
    c.post("/reports", json={**base, "reference": "TQ-20261201-0000AAAA", "report_date": "2026-12-01",
                             "counts": {"1": {"minor": 10, "major": 2}, "2": {"minor": 3}}, "score": 80, "passed": True,
                             "check_seconds": 40, "server_seconds": 120, "check_platform": "android",
                             "feedback": {"spelling": [10, 2], "consistency": [5, 4]}}, headers=auth(tok))
    nov = c.post("/reports", json={**base, "reference": "TQ-20261110-0000BBBB", "report_date": "2026-11-10",
                                   "counts": {"1": {"minor": 4}}, "score": 60, "passed": False}, headers=auth(tok)).json()["reference"]
    st = c.get("/me/stats", headers=auth(tok)).json()
    assert st["reports"] == 2 and st["errors"] == 19 and st["by_level"] == {"1": 16, "2": 3}
    assert st["by_severity"] == {"minor": 17, "major": 2} and st["avg_score"] == 70 and st["passed"] == 1
    assert [m["month"] for m in st["months"]] == ["2026-11", "2026-12"]
    ck = st["check"]  # how long checks took (only reports that recorded it)
    assert ck["count"] == 1 and ck["avg_seconds"] == 40 and ck["server_avg_seconds"] == 120
    assert ck["by_platform"] == {"android": {"count": 1, "avg_seconds": 40}}
    assert st["feedback"] == {"spelling": {"found": 10, "dismissed": 2}, "consistency": {"found": 5, "dismissed": 4}}
    c.delete(f"/reports/{nov}", headers=auth(tok))  # withdrawn reports do not count
    assert c.get("/me/stats", headers=auth(tok)).json()["reports"] == 1


def test_admin_reports_and_usage(c):
    tok = signup(c, "rep-owner@example.com")
    r = c.post("/reports", json={**REPORT, "reference": "TQ-20261213-0000CCCC"}, headers=auth(tok))
    assert r.status_code == 201
    ref = r.json()["reference"]
    assert c.get("/admin/reports", headers=auth(tok)).status_code == 403
    admin = c.post("/auth/login", json={"email": "admin@example.com", "password": "correct horse 1",
                                         "device_name": "Chrome", "platform": "web"}).json()
    rows = c.get("/admin/reports?q=rep-owner", headers=auth(admin)).json()
    assert [r["reference"] for r in rows] == [ref] and rows[0]["user_email"] == "rep-owner@example.com"
    assert c.patch(f"/admin/reports/{ref}", json={"revoked": True}, headers=auth(admin)).json()["revoked"] is True
    assert c.get(f"/reports/verify/{ref}").json()["revoked"] is True
    assert c.patch(f"/admin/reports/{ref}", json={"revoked": False}, headers=auth(admin)).json()["revoked"] is False
    usage = c.get("/admin/usage", headers=auth(admin)).json()
    assert usage["reports"] >= 1 and "months" in usage


def test_scoring_settings(c):
    d = c.get("/settings/scoring").json()
    assert d["weights"] == {"critical": 10, "major": 5, "minor": 1, "neutral": 0} and d["per"] == 100 and d["allow_user"]
    user = signup(c, "scorer@example.com")
    mine = {"weights": {"critical": 25, "major": 5, "minor": 1, "neutral": 0}, "per": 1000, "passScore": 75}
    assert c.patch("/me", json={"scoring": mine}, headers=auth(user)).json()["scoring"]["per"] == 1000
    assert c.patch("/me", json={"scoring": {**mine, "per": 7}}, headers=auth(user)).status_code == 422
    ref = "TQ-20261213-0000DDDD"
    r = c.post("/reports", json={**REPORT, "reference": ref, "scoring": mine}, headers=auth(user)).json()
    assert r["scoring"]["weights"]["critical"] == 25
    assert "scoring" not in c.get(f"/reports/verify/{ref}").json() and "score" not in c.get(f"/reports/verify/{ref}").json()
    admin = c.post("/auth/login", json={"email": "admin@example.com", "password": "correct horse 1",
                                         "device_name": "Chrome", "platform": "web"}).json()
    assert c.put("/admin/settings/scoring", json={**mine, "allow_user": False}, headers=auth(user)).status_code == 403
    assert c.put("/admin/settings/scoring", json={**mine, "passScore": 80, "allow_user": False}, headers=auth(admin)).json()["passScore"] == 80
    assert c.get("/settings/scoring").json()["allow_user"] is False
    assert c.patch("/me", json={"scoring": mine}, headers=auth(user)).status_code == 403
    assert c.patch("/me", json={"scoring_reset": True}, headers=auth(user)).json()["scoring"] is None
    assert c.delete("/admin/settings/scoring", headers=auth(admin)).json()["per"] == 100


def test_scoring_history(c):
    user = signup(c, "hist@example.com")
    mine = {"weights": {"critical": 12, "major": 5, "minor": 1, "neutral": 0}, "per": 100, "passScore": 90}
    c.patch("/me", json={"scoring": mine}, headers=auth(user))
    c.patch("/me", json={"scoring": {**mine, "passScore": 85}}, headers=auth(user))
    c.patch("/me", json={"scoring_reset": True}, headers=auth(user))
    h = c.get("/me/scoring/history", headers=auth(user)).json()
    assert [x["action"] for x in h] == ["reset", "set", "set"] and h[1]["value"]["passScore"] == 85
    admin = c.post("/auth/login", json={"email": "admin@example.com", "password": "correct horse 1",
                                         "device_name": "Chrome", "platform": "web"}).json()
    c.put("/admin/settings/scoring", json={**mine, "allow_user": True}, headers=auth(admin))
    c.delete("/admin/settings/scoring", headers=auth(admin))
    ph = c.get("/admin/settings/scoring/history", headers=auth(admin)).json()
    assert ph[0]["action"] == "reset" and ph[1]["value"]["weights"]["critical"] == 12 and ph[0]["by"]
    assert c.get("/admin/settings/scoring/history", headers=auth(user)).status_code == 403


def test_delete_account_keeps_data(c):
    user = signup(c, "leaver@example.com")
    r = c.post("/reports", json={**REPORT, "reference": "TQ-20261213-0000EEEE"}, headers=auth(user))
    assert r.status_code == 201
    ref = r.json()["reference"]
    assert c.request("DELETE", "/me", json={"password": "wrong one"}, headers=auth(user)).status_code == 400
    assert c.request("DELETE", "/me", json={"password": "correct horse 1"}, headers=auth(user)).json()["ok"]
    assert c.get("/me", headers=auth(user)).status_code == 401
    r = c.post("/auth/login", json={"email": "leaver@example.com", "password": "correct horse 1", "device_name": "x", "platform": "web"})
    assert r.status_code == 401
    assert c.get(f"/reports/verify/{ref}").json()["reference"] == ref          # report still verifiable
    admin = c.post("/auth/login", json={"email": "admin@example.com", "password": "correct horse 1",
                                         "device_name": "Chrome", "platform": "web"}).json()
    row = c.get("/admin/users?q=leaver", headers=auth(admin)).json()[0]
    assert row["deleted_at"] and row["reports"] == 1                         # nothing lost on our side
    assert c.get("/admin/stats", headers=auth(admin)).json()["deleted_users"] >= 1
    # registering again re-opens the same account, with its reports
    assert c.post("/auth/register", json={"email": "leaver@example.com", "password": "new password 2", "name": "Back",
                                          "language": "en"}).status_code == 201
    assert c.post("/auth/verify-email", json={"token": token_from("verify", "leaver@example.com")}).status_code == 200
    back = c.post("/auth/login", json={"email": "leaver@example.com", "password": "new password 2", "device_name": "x", "platform": "web"}).json()
    assert c.get("/reports", headers=auth(back)).json()["total"] == 1
    # admin restore
    c.request("DELETE", "/me", json={"password": "new password 2"}, headers=auth(back))
    uid = c.get("/admin/users?q=leaver", headers=auth(admin)).json()[0]["id"]
    c.patch(f"/admin/users/{uid}", json={"restore": True}, headers=auth(admin))
    assert c.get("/admin/users?q=leaver", headers=auth(admin)).json()[0]["deleted_at"] is None


def test_report_prefs_and_gp_reference(c):
    tok = signup(c, "prefs@example.com")
    assert c.get("/me", headers=auth(tok)).json()["report_prefs"] is None
    prefs = {"template": "academic", "display_name": "Dr. Ahmad Ghazal\nM.D, PhD, FACS",
             "letterhead": {"logo": "data:image/png;base64,iVBORw0KGgo=", "name": "University of Aleppo", "name2": "جامعة حلب",
                            "unit": "Faculty of Medicine"}}
    me = c.patch("/me", json={"report_prefs": prefs}, headers=auth(tok)).json()
    assert me["report_prefs"]["letterhead"]["name2"] == "جامعة حلب" and me["report_prefs"]["display_name"].startswith("Dr.")
    bad = {**prefs, "letterhead": {**prefs["letterhead"], "logo": "javascript:alert(1)"}}
    assert c.patch("/me", json={"report_prefs": bad}, headers=auth(tok)).status_code == 400
    assert c.patch("/me", json={"report_prefs": {**prefs, "template": "other"}}, headers=auth(tok)).status_code == 422
    assert c.post("/reports", json={**REPORT, "reference": "GP-20261213-0000FFFF"}, headers=auth(tok)).status_code == 201


def test_report_settings_qr_and_language(c):
    assert c.get("/settings/report").json() == {"qr": False, "allow_user": True}
    tok = signup(c, "qr@example.com")
    prefs = {"template": "academic", "display_name": "", "letterhead": None, "language": "ar", "qr": False}
    me = c.patch("/me", json={"report_prefs": prefs}, headers=auth(tok)).json()
    assert me["report_prefs"]["language"] == "ar" and me["report_prefs"]["qr"] is False
    assert c.patch("/me", json={"report_prefs": {**prefs, "language": "fr"}}, headers=auth(tok)).status_code == 422
    admin = c.post("/auth/login", json={"email": "admin@example.com", "password": "correct horse 1",
                                         "device_name": "Chrome", "platform": "web"}).json()
    assert c.put("/admin/settings/report", json={"qr": True, "allow_user": False}, headers=auth(tok)).status_code == 403
    assert c.put("/admin/settings/report", json={"qr": True, "allow_user": False}, headers=auth(admin)).json()["allow_user"] is False
    # locked: the reviewer's QR choice no longer changes
    me = c.patch("/me", json={"report_prefs": {**prefs, "qr": True}}, headers=auth(tok)).json()
    assert me["report_prefs"]["qr"] is False
    c.put("/admin/settings/report", json={"qr": True, "allow_user": True}, headers=auth(admin))


def test_account_approval(c):
    from app import mailer
    admin = c.post("/auth/login", json={"email": "admin@example.com", "password": "correct horse 1",
                                         "device_name": "Chrome", "platform": "web"}).json()
    assert c.get("/settings/accounts").json() == {"approval": False}
    assert c.put("/admin/settings/accounts", json={"approval": True}, headers=auth(admin)).json()["approval"] is True
    r = c.post("/auth/register", json={"email": "wait@example.com", "password": "correct horse 1", "name": "Wait", "language": "ar"})
    assert r.json()["approval"] is True
    c.post("/auth/verify-email", json={"token": token_from("verify", "wait@example.com")})
    login = lambda: c.post("/auth/login", json={"email": "wait@example.com", "password": "correct horse 1", "device_name": "x", "platform": "web"})
    assert login().status_code == 403 and login().json()["detail"] == "pending_approval"
    row = c.get("/admin/users?q=wait", headers=auth(admin)).json()[0]
    assert row["approved"] is False and c.get("/admin/stats", headers=auth(admin)).json()["pending_users"] >= 1
    c.patch(f"/admin/users/{row['id']}", json={"approved": True}, headers=auth(admin))
    assert mailer.outbox[-1]["kind"] == "approved" and mailer.outbox[-1]["to"] == "wait@example.com"
    assert login().status_code == 200
    c.put("/admin/settings/accounts", json={"approval": False}, headers=auth(admin))


def test_account_reject(c):
    from app import mailer
    admin = c.post("/auth/login", json={"email": "admin@example.com", "password": "correct horse 1",
                                         "device_name": "Chrome", "platform": "web"}).json()
    c.put("/admin/settings/accounts", json={"approval": True}, headers=auth(admin))
    c.post("/auth/register", json={"email": "no@example.com", "password": "correct horse 1", "name": "No", "language": "en"})
    c.post("/auth/verify-email", json={"token": token_from("verify", "no@example.com")})
    uid = c.get("/admin/users?q=no@", headers=auth(admin)).json()[0]["id"]
    c.patch(f"/admin/users/{uid}", json={"reject": True}, headers=auth(admin))
    assert mailer.outbox[-1]["kind"] == "rejected"
    login = lambda: c.post("/auth/login", json={"email": "no@example.com", "password": "correct horse 1", "device_name": "x", "platform": "web"})
    assert login().json()["detail"] == "account_rejected"
    c.patch(f"/admin/users/{uid}", json={"approved": True}, headers=auth(admin))   # change of mind
    assert login().status_code == 200
    c.put("/admin/settings/accounts", json={"approval": False}, headers=auth(admin))


def test_default_letterhead(c):
    admin = c.post("/auth/login", json={"email": "admin@example.com", "password": "correct horse 1",
                                         "device_name": "Chrome", "platform": "web"}).json()
    assert c.get("/settings/letterhead").json() == {"letterhead": None}
    lh = {"logo": "", "name": "Damascus University", "name2": "جامعة دمشق", "unit": ""}
    assert c.put("/admin/settings/letterhead", json=lh, headers=auth(admin)).json()["letterhead"]["name2"] == "جامعة دمشق"
    assert c.get("/settings/letterhead").json()["letterhead"]["logo"] == ""
    assert c.put("/admin/settings/letterhead", json={**lh, "logo": "javascript:x"}, headers=auth(admin)).status_code == 400
    user = signup(c, "lh@example.com")
    assert c.put("/admin/settings/letterhead", json=lh, headers=auth(user)).status_code == 403
    assert c.delete("/admin/settings/letterhead", headers=auth(admin)).json() == {"letterhead": None}


def test_contact_settings(c):
    admin = c.post("/auth/login", json={"email": "admin@example.com", "password": "correct horse 1",
                                         "device_name": "Chrome", "platform": "web"}).json()
    assert c.get("/settings/contact").json() == {"email": "", "whatsapp": ""}
    assert c.put("/admin/settings/contact", json={"email": "help@example.org", "whatsapp": "963900000000"}, headers=auth(admin)).json()["whatsapp"] == "963900000000"
    assert c.put("/admin/settings/contact", json={"email": "nope", "whatsapp": ""}, headers=auth(admin)).status_code == 400
    assert c.put("/admin/settings/contact", json={"email": "", "whatsapp": "+96"}, headers=auth(admin)).status_code == 422
    assert c.get("/settings/contact").json()["email"] == "help@example.org"


def test_admin_created_on_server_only(c):
    from app.admin import set_admin
    from app import main
    old = main.settings.admin_email
    try:
        object.__setattr__(main.settings, "admin_email", "boss@example.com")
        r = c.post("/auth/register", json={"email": "boss@example.com", "password": "correct horse 1", "name": "x", "language": "ar"})
        assert r.status_code == 409                      # no sign-up for the administrator
        assert set_admin("boss@example.com", "very strong pw 1", "Boss") == "created"
        t = c.post("/auth/login", json={"email": "boss@example.com", "password": "very strong pw 1", "device_name": "x", "platform": "web"})
        assert t.status_code == 200 and c.get("/me", headers=auth(t.json())).json()["role"] == "admin"
        assert set_admin("boss@example.com", "another pw 123") == "updated"
        assert c.post("/auth/login", json={"email": "boss@example.com", "password": "very strong pw 1", "device_name": "x", "platform": "web"}).status_code == 401
    finally:
        object.__setattr__(main.settings, "admin_email", old)


def test_admin_from_env(c):
    from app import main
    old = (main.settings.admin_email, main.settings.admin_password)
    try:
        object.__setattr__(main.settings, "admin_email", "envadmin@example.com")
        object.__setattr__(main.settings, "admin_password", "from env pass 1")
        main.ensure_admin()
        login = lambda pw: c.post("/auth/login", json={"email": "envadmin@example.com", "password": pw, "device_name": "x", "platform": "web"})
        assert login("from env pass 1").status_code == 200
        object.__setattr__(main.settings, "admin_password", "changed in env 2")
        main.ensure_admin()                                   # an existing account keeps its password
        assert login("from env pass 1").status_code == 200
    finally:
        object.__setattr__(main.settings, "admin_email", old[0]); object.__setattr__(main.settings, "admin_password", old[1])


def test_admin_creates_user(c):
    from app import mailer
    from app.admin import set_admin
    set_admin("admin@example.com", "correct horse 1")
    admin = c.post("/auth/login", json={"email": "admin@example.com", "password": "correct horse 1", "device_name": "x", "platform": "web"}).json()
    body = {"name": "Dr. Lina", "email": "Lina@Example.com", "mode": "password", "password": "given by admin 1", "role": "user", "language": "en"}
    user = signup(c, "not-admin-session@example.com")
    assert c.post("/admin/users", json=body, headers=auth(user)).status_code == 403
    r = c.post("/admin/users", json=body, headers=auth(admin))
    assert r.status_code == 201 and r.json()["email"] == "lina@example.com"
    assert mailer.outbox[-1]["kind"] == "created" and "given by admin" not in str(mailer.outbox[-1])
    assert c.post("/admin/users", json=body, headers=auth(admin)).status_code == 409
    assert c.post("/auth/login", json={"email": "lina@example.com", "password": "given by admin 1", "device_name": "x", "platform": "web"}).status_code == 200


def test_admin_invites_and_impersonates(c):
    from app import mailer
    from app.admin import set_admin
    set_admin("admin@example.com", "correct horse 1")
    admin = c.post("/auth/login", json={"email": "admin@example.com", "password": "correct horse 1", "device_name": "x", "platform": "web"}).json()
    r = c.post("/admin/users", json={"name": "Sam", "email": "sam@example.com", "mode": "invite", "language": "en"}, headers=auth(admin))
    assert r.status_code == 201 and mailer.outbox[-1]["kind"] == "invite"
    assert c.post("/admin/users", json={"name": "W", "email": "w@example.com", "mode": "password", "password": "short"}, headers=auth(admin)).status_code == 400
    assert c.post("/auth/reset", json={"token": token_from("invite", "sam@example.com"), "password": "sam chose this 1"}).status_code == 200
    assert c.post("/auth/login", json={"email": "sam@example.com", "password": "sam chose this 1", "device_name": "x", "platform": "web"}).status_code == 200
    uid = r.json()["id"]
    user = signup(c, "notadmin@example.com")
    assert c.post(f"/admin/users/{uid}/impersonate", headers=auth(user)).status_code == 403
    imp = c.post(f"/admin/users/{uid}/impersonate", headers=auth(admin))
    assert imp.status_code == 200
    me = c.get("/me", headers=auth(imp.json())).json()
    assert me["email"] == "sam@example.com"
    devs = c.get("/devices", headers=auth(imp.json())).json()
    assert any(d["name"].startswith("Administration") for d in devs)


def test_app_releases(c, tmp_path):
    from app import main
    old = (main.settings.app_upload_token, main.settings.releases_dir)
    try:
        object.__setattr__(main.settings, "app_upload_token", "secret-upload-token-123")
        object.__setattr__(main.settings, "releases_dir", str(tmp_path))
        assert c.get("/app/latest").status_code == 404
        apk = b"PK\x03\x04" + b"x" * 1000
        h = {"X-Upload-Token": "secret-upload-token-123"}
        assert c.put("/app-release?version_code=21&version_name=1.0.21", content=apk, headers={"X-Upload-Token": "wrong"}).status_code == 403
        assert c.put("/app-release?version_code=21&version_name=1.0.21", content=b"not a zip", headers=h).status_code == 400
        assert c.put("/app-release?version_code=21&version_name=1.0.21", content=apk, headers=h).status_code == 201
        assert c.put("/app-release?version_code=22&version_name=1.0.22", content=apk, headers=h).status_code == 201
        lt = c.get("/app/latest").json()
        assert lt["version_code"] == 22 and lt["url"].endswith("/api/app/download")
        d = c.get("/app/download")
        assert d.status_code == 200 and d.content == apk and "Global-Proof-1.0.22.apk" in d.headers["content-disposition"]
        assert c.put("/app-release?version_code=20&version_name=1.0.20", content=apk, headers=h).json()["version_code"] == 22  # older: ignored
    finally:
        object.__setattr__(main.settings, "app_upload_token", old[0]); object.__setattr__(main.settings, "releases_dir", old[1])


def test_admin_app_session(c):
    from app.admin import set_admin
    set_admin("sessadmin@example.com", "correct horse 1")
    tok = c.post("/auth/login", json={"email": "sessadmin@example.com", "password": "correct horse 1", "device_name": "x", "platform": "web"}).json()
    r = c.post("/admin/app-session", headers=auth(tok))
    assert r.status_code == 200 and r.json()["user"]["role"] == "admin"
    assert c.get("/me", headers=auth(r.json())).status_code == 200
    # one device for it, reused
    c.post("/admin/app-session", headers=auth(tok))
    devs = c.get("/devices", headers=auth(tok)).json()
    assert sum(1 for d in devs if d["platform"] == "dashboard") == 1
    assert c.post("/admin/app-session").status_code == 401


def test_checks_count_without_reports(c):
    """A file checked with no report issued still shows in the statistics, with its time."""
    tok = signup(c, "checks@example.com")
    body = {"uid": "chk-00000001", "pages": 20, "words": 9000, "counts": {"1": {"minor": 100}, "2": {"major": 44}},
            "check_seconds": 60, "platform": "android"}
    assert c.post("/checks", json=body, headers=auth(tok)).status_code == 200
    # the server levels finish later: same uid, adds the server time and the new counts
    c.post("/checks", json={**body, "check_seconds": None, "server_seconds": 200,
                            "counts": {**body["counts"], "3": {"minor": 5}}}, headers=auth(tok))
    st = c.get("/me/stats", headers=auth(tok)).json()
    assert st["reports"] == 0
    assert st["checks"] == {"count": 1, "pages": 20, "words": 9000, "errors": 149,
                            "by_level": {"1": 100, "2": 44, "3": 5}, "by_severity": {"minor": 105, "major": 44}}
    assert st["check"]["avg_seconds"] == 60 and st["check"]["server_avg_seconds"] == 200
    assert c.post("/checks", json=body).status_code == 401


def test_report_numbers(c):
    # each test starts from a fresh database? no: numbers continue the platform's sequence, so they are read relative
    tok = signup(c, "numbers@example.com", name="Etezaz Abul Izam")
    nxt = c.get("/reports/next?date=2026-12-25", headers=auth(tok)).json()
    first = int(nxt["reference"].split("-")[1])
    assert re.match(r"^GP-\d{2,}-26$", nxt["reference"]) and nxt["issued"] is False   # no reviewer code by default
    ref = lambda n, t="": f"GP-{t}{n:02d}-26"
    a = c.post("/reports", json={**REPORT, "reference": "GP-20261225-00000001", "report_date": "2026-12-25"}, headers=auth(tok)).json()
    assert a["reference"] == ref(first) and a["trial"] is False
    # the same check issued again (after fixing errors): the same number, the report updated
    again = c.post("/reports", json={**REPORT, "reference": "GP-20261225-00000001", "report_date": "2026-12-25", "pages": 30}, headers=auth(tok)).json()
    assert again["reference"] == ref(first) and again["pages"] == 30
    assert c.get("/reports/next?check=GP-20261225-00000001&date=2026-12-25", headers=auth(tok)).json() == {"reference": ref(first), "issued": True}
    # another reviewer without a code: the same platform sequence (numbers stay unique)
    other = signup(c, "numbers2@example.com", name="Other")
    o = c.post("/reports", json={**REPORT, "reference": "GP-20261225-00000002", "report_date": "2026-12-25"}, headers=auth(other)).json()
    assert o["reference"] == ref(first + 1)
    b = c.post("/reports", json={**REPORT, "reference": "GP-20261225-00000003", "report_date": "2026-12-25"}, headers=auth(tok)).json()
    assert b["reference"] == ref(first + 2)
    # a test report: its own sequence, said plainly on the verification page
    t = c.post("/reports", json={**REPORT, "reference": "GP-20261225-00000004", "report_date": "2026-12-25", "trial": True}, headers=auth(tok)).json()
    assert re.match(r"^GP-T-\d{2,}-26$", t["reference"]) and t["trial"] is True
    assert "Test report" in c.get(f"/verify/{t['reference']}?lang=en").text
    # the code printed by an older app version (the check's id) still opens the report
    assert c.get("/reports/verify/GP-20261225-00000001").json()["reference"] == ref(first)
    # the latest cancelled: its number is free again, the next report takes it
    assert c.delete(f"/reports/{ref(first + 2)}", headers=auth(tok)).json()["freed"] is True
    assert c.get(f"/verify/{ref(first + 2)}").status_code == 404
    d = c.post("/reports", json={**REPORT, "reference": "GP-20261225-00000005", "report_date": "2026-12-25"}, headers=auth(tok)).json()
    assert d["reference"] == ref(first + 2)
    # a new year starts at 01 (no report of 2027 yet)
    y = c.post("/reports", json={**REPORT, "reference": "GP-20270102-00000006", "report_date": "2027-01-02"}, headers=auth(tok)).json()
    assert y["reference"] == "GP-01-27"
    # an option: the administration gives a reviewer a code, and the reviewer gets a sequence of their own
    admin = c.post("/auth/login", json={"email": "admin@example.com", "password": "correct horse 1",
                                         "device_name": "Chrome", "platform": "web"}).json()
    uid = c.get("/admin/users?q=numbers@", headers=auth(admin)).json()[0]["id"]
    assert c.get("/admin/users?q=numbers@", headers=auth(admin)).json()[0]["reviewer_code"] is None
    for bad in ("ab!", "1A"):
        assert c.patch(f"/admin/users/{uid}", json={"reviewer_code": bad}, headers=auth(admin)).status_code == 400
    assert c.patch(f"/admin/users/{uid}", json={"reviewer_code": "ea"}, headers=auth(admin)).status_code == 200
    e = c.post("/reports", json={**REPORT, "reference": "GP-20261225-00000007", "report_date": "2026-12-25"}, headers=auth(tok)).json()
    assert e["reference"] == "GP-EA-01-26"
    oid = c.get("/admin/users?q=numbers2", headers=auth(admin)).json()[0]["id"]
    assert c.patch(f"/admin/users/{oid}", json={"reviewer_code": "EA"}, headers=auth(admin)).status_code == 409
    # and back to the platform's sequence
    assert c.patch(f"/admin/users/{uid}", json={"reviewer_code": ""}, headers=auth(admin)).status_code == 200
    f = c.post("/reports", json={**REPORT, "reference": "GP-20261225-00000008", "report_date": "2026-12-25"}, headers=auth(tok)).json()
    assert f["reference"] == ref(first + 3)
