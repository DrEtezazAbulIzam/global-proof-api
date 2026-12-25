"""Global-Proof API.

Served behind the server's Nginx at https://global-proof.elcdt.com/api/ (prefix stripped)
and https://global-proof.elcdt.com/verify/<reference> (public report verification page).
"""
import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import mailer
from .config import settings
from .db import Check, Device, EmailToken, Report, ScoringChange, Setting, Ticket, User, get_db, init_db, now
from .security import (RateLimit, access_token, admin_user, check_password, current_user, hash_password, new_token,
                       optional_user, sha256)
from .style import router as style_router
from .checks import router as checks_router
from .rules import router as rules_router
from .library import router as library_router
from .zones import router as zones_router
from .verify_page import verify_html

logging.basicConfig(level=logging.INFO)
app = FastAPI(title="Global-Proof API", version="1.0.0", docs_url="/docs", redoc_url=None)
app.include_router(style_router)
app.include_router(checks_router)
app.include_router(rules_router)
app.include_router(library_router)
app.include_router(zones_router)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=False,
                   allow_methods=["*"], allow_headers=["*"])

DB = Annotated[Session, Depends(get_db)]
ME = Annotated[User, Depends(current_user)]
ADMIN = Annotated[User, Depends(admin_user)]
LANGS = ("ar", "en", "tr")
# a check's own id (also the number of reports issued before numbering, and of reports issued offline)
CHECK_REF_RE = re.compile(r"^(TQ|GP)-\d{8}-[0-9A-F]{8}$")
# a numbered report: GP-EA-01-26, a test report GP-T-EA-01-26
NUM_REF_RE = re.compile(r"^GP-(?:T-)?[A-Z0-9]{1,6}-\d{2,}-\d{2}$")
REF_RE = re.compile(CHECK_REF_RE.pattern[:-1] + "|" + NUM_REF_RE.pattern[1:])
CODE_RE = re.compile(r"^[A-Z0-9]{1,6}$")

login_limit = RateLimit(10, 300)
mail_limit = RateLimit(5, 900)
support_limit = RateLimit(5, 3600)


from .releases import router as releases_router  # noqa: E402
app.include_router(releases_router)


@app.on_event("startup")
def _startup() -> None:
    init_db()
    ensure_admin()


def ensure_admin() -> None:
    """The ADMIN_EMAIL account, if it exists, is always an administrator. It is created on the server with
    `python -m app.admin` (there is no sign-up for the administrator)."""
    if not settings.admin_email:
        return
    if settings.admin_password:
        # first start: the administrator account comes from .env (ADMIN_EMAIL + ADMIN_PASSWORD).
        # An existing account keeps its password, so a password changed later is not overwritten.
        from .admin import set_admin
        from .db import SessionLocal as _S
        with _S() as db:
            exists = db.scalar(select(User).where(User.email == settings.admin_email)) is not None
        if not exists:
            set_admin(settings.admin_email, settings.admin_password)
    from .db import SessionLocal
    with SessionLocal() as db:
        u = db.scalar(select(User).where(User.email == settings.admin_email))
        if u and (u.role != "admin" or not u.approved):
            u.role, u.approved = "admin", True
            db.commit()


def aware(d: datetime) -> datetime:
    """SQLite returns naive datetimes; treat them as UTC."""
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


# ------------------------------------------------------------------ schemas
class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    name: str = Field(default="", max_length=120)
    language: str = "ar"


class LoginIn(BaseModel):
    email: EmailStr
    password: str
    device_name: str = Field(default="", max_length=200)
    platform: str = Field(default="web", max_length=40)


class TokenIn(BaseModel):
    token: str


class RefreshIn(BaseModel):
    refresh_token: str


class EmailIn(BaseModel):
    email: EmailStr


class ResetIn(BaseModel):
    token: str
    password: str = Field(min_length=8, max_length=128)


SIGNATURE_RE = re.compile(r"^data:image/(png|jpeg);base64,[A-Za-z0-9+/=]+$")


class Weights(BaseModel):
    critical: float = Field(ge=0, le=1000)
    major: float = Field(ge=0, le=1000)
    minor: float = Field(ge=0, le=1000)
    neutral: float = Field(ge=0, le=1000)


class ScoringIn(BaseModel):
    """Quality-score settings: MQM weights, penalty per 100 or 1000 words, lowest passing score."""
    weights: Weights
    per: int
    passScore: float = Field(ge=0, le=100)

    @field_validator("per")
    @classmethod
    def _per(cls, v: int) -> int:
        if v not in (100, 1000):
            raise ValueError("per must be 100 or 1000")
        return v


class ScoringAdminIn(ScoringIn):
    allow_user: bool = True


# Default from the Global-Proof specification: 10 / 5 / 1 / 0, per 100 words
SPEC_SCORING = {"weights": {"critical": 10, "major": 5, "minor": 1, "neutral": 0}, "per": 100, "passScore": 99}


def platform_scoring(db: Session) -> dict:
    row = db.get(Setting, "scoring")
    v = dict(row.value) if row and row.value else {}
    return {"weights": v.get("weights", SPEC_SCORING["weights"]), "per": v.get("per", SPEC_SCORING["per"]),
            "passScore": v.get("passScore", SPEC_SCORING["passScore"]), "allow_user": v.get("allow_user", True)}


class AccountSettingsIn(BaseModel):
    """Who may use the platform: anyone who confirms the e-mail, or only accounts the administration approves."""
    approval: bool = False


def platform_accounts(db: Session) -> dict:
    row = db.get(Setting, "accounts")
    v = dict(row.value) if row and row.value else {}
    return {"approval": v.get("approval", False)}


class ReportSettingsIn(BaseModel):
    """Platform report options set by the administration."""
    qr: bool = False             # verification QR code on reports by default (off unless switched on)
    allow_user: bool = True      # reviewers may switch it on or off for themselves


def platform_report(db: Session) -> dict:
    row = db.get(Setting, "report")
    v = dict(row.value) if row and row.value else {}
    return {"qr": v.get("qr", False), "allow_user": v.get("allow_user", True)}


class Letterhead(BaseModel):
    logo: str | None = Field(default=None, max_length=400_000)   # data URL; None = the default logo
    name: str = Field(default="", max_length=160)                 # institution, first line
    name2: str = Field(default="", max_length=160)                # second line (e.g. Arabic name)
    unit: str = Field(default="", max_length=200)                 # faculty / department line


class ReportPrefsIn(BaseModel):
    template: str = Field(default="academic", pattern="^(academic|standard)$")
    letterhead: Letterhead | None = None                          # None = the default letterhead
    display_name: str = Field(default="", max_length=300)         # name shown on reports (may be several lines)
    language: str = Field(default="en", pattern="^(en|ar|tr)$")   # language of the academic report
    qr: bool | None = None                                        # None = the platform default


class ProfileIn(BaseModel):
    name: str | None = Field(default=None, max_length=120)
    language: str | None = None
    # "" removes the signature; otherwise a PNG/JPEG data URL up to ~300 KB
    signature: str | None = Field(default=None, max_length=400_000)
    # own score settings; send "reset": true to go back to the platform default
    scoring: ScoringIn | None = None
    scoring_reset: bool = False
    report_prefs: ReportPrefsIn | None = None


class PasswordIn(BaseModel):
    old_password: str
    new_password: str = Field(min_length=8, max_length=128)


class ReportIn(BaseModel):
    reference: str
    file_name: str = Field(max_length=255)
    file_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    pages: int = Field(ge=1, le=100000)
    words: int = Field(ge=0)
    dialect: str = Field(max_length=4)
    reviewer_name: str = Field(max_length=160)
    report_date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    score: float
    passed: bool
    counts: dict
    shown: dict
    scoring: ScoringIn | None = None
    check_seconds: int | None = Field(None, ge=0, le=86400)
    server_seconds: int | None = Field(None, ge=0, le=86400)
    check_platform: str | None = Field(None, max_length=20, pattern=r"^[a-z]+$")
    feedback: dict[str, list[int]] | None = None
    trial: bool = False   # a test report: numbered apart (GP-T-…), shown as a test on the verification page


class CheckIn(BaseModel):
    uid: str = Field(min_length=8, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")
    pages: int = Field(ge=0, le=100000)
    words: int = Field(ge=0, le=100000000)
    counts: dict[str, dict[str, int]]
    check_seconds: int | None = Field(None, ge=0, le=86400)
    server_seconds: int | None = Field(None, ge=0, le=86400)
    platform: str | None = Field(None, max_length=20, pattern=r"^[a-z]+$")


class SupportIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    subject: str = Field(min_length=1, max_length=200)
    message: str = Field(min_length=1, max_length=5000)


class UserAdminIn(BaseModel):
    approved: bool | None = None   # let a new account in (when approval of new accounts is on)
    reject: bool = False           # refuse a new account: it cannot sign in, its owner gets an email
    disabled: bool | None = None
    role: str | None = None
    restore: bool = False   # bring back an account the user deleted
    reviewer_code: str | None = Field(None, max_length=6)   # the code in report numbers (A-Z, 0-9)


class DeleteAccountIn(BaseModel):
    password: str


class TicketAdminIn(BaseModel):
    status: str | None = None
    admin_note: str | None = None


def user_out(u: User) -> dict:
    return {"id": u.id, "email": u.email, "name": u.name, "role": u.role, "language": u.language,
            "email_verified": u.email_verified, "created_at": u.created_at.isoformat(),
            "signature": u.signature, "scoring": u.scoring, "report_prefs": u.report_prefs}


def device_out(d: Device, current: int | None = None) -> dict:
    return {"id": d.id, "name": d.name, "platform": d.platform, "created_at": d.created_at.isoformat(),
            "last_seen": d.last_seen.isoformat(), "current": d.id == current}


def report_out(r: Report) -> dict:
    return {"reference": r.reference, "file_name": r.file_name, "file_sha256": r.file_sha256, "pages": r.pages,
            "words": r.words, "dialect": r.dialect, "reviewer_name": r.reviewer_name, "report_date": r.report_date,
            "score": r.score, "passed": r.passed, "counts": r.counts, "shown": r.shown,
            "created_at": r.created_at.isoformat(), "revoked": r.revoked, "scoring": r.scoring,
            "check_seconds": r.check_seconds, "server_seconds": r.server_seconds, "check_platform": r.check_platform,
            "trial": bool(r.trial), "check_ref": r.check_ref,
            "verify_url": f"{settings.public_url}/verify/{r.reference}"}


def reviewer_code(db: Session, u: User) -> str:
    """The reviewer's code in report numbers: set by the administration, else made once from the name's initials
    (Latin letters; the e-mail when the name has none), kept unique by a digit."""
    if u.reviewer_code:
        return u.reviewer_code
    words = [w for w in re.split(r"[^A-Za-z]+", u.name or "") if w]
    base = "".join(w[0] for w in words[:2]).upper() or re.sub(r"[^A-Za-z]", "", u.email.split("@")[0])[:2].upper() or "R"
    code, n = base, 1
    taken = set(db.scalars(select(User.reviewer_code).where(User.reviewer_code.is_not(None), User.id != u.id)).all())
    while code in taken:
        n += 1
        code = f"{base}{n}"
    u.reviewer_code = code
    return code


def number_ref(code: str, serial: int, year: int, trial: bool) -> str:
    return f"GP-{'T-' if trial else ''}{code}-{serial:02d}-{year % 100:02d}"


def next_serial(db: Session, u: User, year: int, trial: bool) -> int:
    top = db.scalar(select(func.max(Report.serial)).where(Report.user_id == u.id, Report.year == year, Report.trial.is_(trial)))
    return (top or 0) + 1


# ------------------------------------------------------------------ helpers
def email_token(db: Session, user: User, kind: str, hours: int) -> str:
    tok = new_token()
    db.add(EmailToken(user_id=user.id, kind=kind, token_hash=sha256(tok),
                      expires_at=now() + timedelta(hours=hours)))
    db.commit()
    return tok


def use_email_token(db: Session, tok: str, kind: str) -> User:
    t = db.scalar(select(EmailToken).where(EmailToken.token_hash == sha256(tok), EmailToken.kind == kind))
    if not t or t.used or aware(t.expires_at) < now():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "invalid_or_expired_link")
    t.used = True
    user = db.get(User, t.user_id)
    if not user:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "invalid_or_expired_link")
    return user


def send_verify(db: Session, user: User) -> None:
    tok = email_token(db, user, "verify", 48)
    mailer.send_template("verify", user.email, user.language, user.name, f"{settings.public_url}/app/#/verify-email?token={tok}")


def session_pair(db: Session, user: User, device: Device) -> dict:
    refresh = new_token()
    device.refresh_hash = sha256(refresh)
    device.last_seen = now()
    device.expires_at = now() + timedelta(days=settings.refresh_days)
    db.commit()
    return {"access_token": access_token(user, device), "refresh_token": refresh,
            "expires_in": settings.access_minutes * 60, "user": user_out(user), "device_id": device.id}


def device_id_from(authorization: str | None) -> int | None:
    import jwt
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    try:
        return int(jwt.decode(authorization[7:], settings.secret_key, algorithms=["HS256"]).get("dev"))
    except Exception:
        return None


# ------------------------------------------------------------------ routes
# changes with every update that matters, so anyone can see which version the server runs
API_VERSION = "2026-12-19.1"


@app.get("/health")
def health() -> dict:
    return {"ok": True, "version": API_VERSION}


@app.post("/auth/register", status_code=201, dependencies=[Depends(mail_limit)])
def register(body: RegisterIn, db: DB) -> dict:
    email = body.email.lower()
    existing = db.scalar(select(User).where(User.email == email))
    if existing and existing.deleted_at:
        # the account was deleted by its owner: registering again re-opens it (reports kept), after e-mail confirmation
        existing.deleted_at = None
        existing.email_verified = False
        existing.password_hash = hash_password(body.password)
        existing.name = body.name.strip()
        existing.language = body.language if body.language in LANGS else existing.language
        db.commit()
        send_verify(db, existing)
        return {"ok": True, "approval": not existing.approved}
    if existing:
        raise HTTPException(status.HTTP_409_CONFLICT, "email_taken")
    if settings.admin_email and email == settings.admin_email and not existing:
        # the administrator account is created on the server only (python -m app.admin)
        raise HTTPException(status.HTTP_409_CONFLICT, "email_taken")
    role = "user"
    approval = platform_accounts(db)["approval"]
    user = User(email=email, name=body.name.strip(), password_hash=hash_password(body.password), role=role,
                language=body.language if body.language in LANGS else "ar", approved=not approval)
    db.add(user)
    db.commit()
    send_verify(db, user)
    return {"ok": True, "approval": approval}


@app.post("/auth/verify-email")
def verify_email(body: TokenIn, db: DB) -> dict:
    user = use_email_token(db, body.token, "verify")
    user.email_verified = True
    db.commit()
    return {"ok": True, "approved": user.approved}


@app.post("/auth/resend-verification", dependencies=[Depends(mail_limit)])
def resend_verification(body: EmailIn, db: DB) -> dict:
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if user and not user.email_verified:
        send_verify(db, user)
    return {"ok": True}  # same answer whether or not the account exists


@app.post("/auth/login", dependencies=[Depends(login_limit)])
def login(body: LoginIn, db: DB) -> dict:
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if not user or user.deleted_at or not check_password(user.password_hash, body.password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "wrong_email_or_password")
    if user.disabled and not user.approved:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "account_rejected")
    if user.disabled:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "account_disabled")
    if not user.email_verified:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "email_not_verified")
    if not user.approved:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "account_rejected" if user.disabled else "pending_approval")
    active = db.scalars(select(Device).where(Device.user_id == user.id, Device.revoked.is_(False))
                        .order_by(Device.last_seen)).all()
    revoked = None
    if len(active) >= settings.max_devices:  # sign out the least recently used device
        active[0].revoked = True
        revoked = active[0].name
    dev = Device(user_id=user.id, name=body.device_name or "Device", platform=body.platform,
                 refresh_hash="", expires_at=now())
    db.add(dev)
    db.commit()
    out = session_pair(db, user, dev)
    out["signed_out_device"] = revoked
    return out


@app.post("/auth/refresh")
def refresh(body: RefreshIn, db: DB) -> dict:
    dev = db.scalar(select(Device).where(Device.refresh_hash == sha256(body.refresh_token)))
    if not dev or dev.revoked or aware(dev.expires_at) < now():
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "session_ended")
    user = db.get(User, dev.user_id)
    if not user or user.disabled or user.deleted_at or not user.approved:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "session_ended")
    return session_pair(db, user, dev)  # rotates the refresh token


@app.post("/auth/logout")
def logout(user: ME, db: DB, authorization: str | None = Header(default=None)) -> dict:
    dev = db.get(Device, device_id_from(authorization) or 0)
    if dev and dev.user_id == user.id:
        dev.revoked = True
        db.commit()
    return {"ok": True}


@app.post("/auth/forgot", dependencies=[Depends(mail_limit)])
def forgot(body: EmailIn, db: DB) -> dict:
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if user and not user.disabled and not user.deleted_at:
        tok = email_token(db, user, "reset", 1)
        mailer.send_template("reset", user.email, user.language, user.name, f"{settings.public_url}/app/#/reset-password?token={tok}")
    return {"ok": True}  # same answer whether or not the account exists


@app.post("/auth/reset")
def reset(body: ResetIn, db: DB) -> dict:
    user = use_email_token(db, body.token, "reset")
    user.password_hash = hash_password(body.password)
    user.email_verified = True  # the link proves the address
    for d in user.devices:  # sign out everywhere
        d.revoked = True
    db.commit()
    return {"ok": True}


@app.get("/me")
def me(user: ME) -> dict:
    return user_out(user)


@app.patch("/me")
def update_me(body: ProfileIn, user: ME, db: DB) -> dict:
    if body.name is not None:
        user.name = body.name.strip()
    if body.language in LANGS:
        user.language = body.language
    if body.signature is not None:
        if body.signature and not SIGNATURE_RE.match(body.signature):
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "bad_signature")
        user.signature = body.signature or None
    if body.report_prefs is not None:
        lh = body.report_prefs.letterhead
        if lh and lh.logo and not SIGNATURE_RE.match(lh.logo):
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "bad_signature")
        prefs = body.report_prefs.model_dump()
        old_qr = (user.report_prefs or {}).get("qr")
        if prefs["qr"] != old_qr and not platform_report(db)["allow_user"]:
            prefs["qr"] = old_qr  # the administration decides
        user.report_prefs = prefs
    if body.scoring_reset:
        if user.scoring is not None:
            db.add(ScoringChange(user_id=user.id, actor_id=user.id, action="reset", value=None))
        user.scoring = None
    elif body.scoring is not None:
        if not platform_scoring(db)["allow_user"]:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "scoring_locked")
        user.scoring = body.scoring.model_dump()
        db.add(ScoringChange(user_id=user.id, actor_id=user.id, action="set", value=user.scoring))
    db.commit()
    return user_out(user)


@app.post("/me/password")
def change_password(body: PasswordIn, user: ME, db: DB, authorization: str | None = Header(default=None)) -> dict:
    if not check_password(user.password_hash, body.old_password):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "wrong_password")
    user.password_hash = hash_password(body.new_password)
    keep = device_id_from(authorization)
    for d in user.devices:  # other devices must sign in again
        if d.id != keep:
            d.revoked = True
    db.commit()
    return {"ok": True}


@app.get("/devices")
def devices(user: ME, db: DB, authorization: str | None = Header(default=None)) -> list[dict]:
    cur = device_id_from(authorization)
    ds = db.scalars(select(Device).where(Device.user_id == user.id, Device.revoked.is_(False))
                    .order_by(Device.last_seen.desc())).all()
    return [device_out(d, cur) for d in ds]


@app.delete("/devices")
def remove_other_devices(user: ME, db: DB, authorization: str | None = Header(default=None)) -> dict:
    """Sign out of every device except the one making the request."""
    keep = device_id_from(authorization)
    n = 0
    for d in user.devices:
        if d.id != keep and not d.revoked:
            d.revoked = True
            n += 1
    db.commit()
    return {"ok": True, "signed_out": n}


@app.delete("/devices/{device_id}")
def remove_device(device_id: int, user: ME, db: DB) -> dict:
    d = db.get(Device, device_id)
    if not d or d.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not_found")
    d.revoked = True
    db.commit()
    return {"ok": True}


@app.get("/reports/next")
def next_report(user: ME, db: DB, check: str = "", date: str = "", trial: bool = False) -> dict:
    """The number this check's report has, or will have when issued (shown in the preview; nothing is reserved)."""
    if check:
        r = db.scalar(select(Report).where(Report.user_id == user.id, Report.check_ref == check))
        if r and r.trial == trial:
            return {"reference": r.reference, "issued": True}
    year = int(date[:4]) if re.match(r"^\d{4}-", date) else now().year
    code = reviewer_code(db, user)
    db.commit()
    return {"reference": number_ref(code, next_serial(db, user, year, trial), year, trial), "issued": False}


@app.post("/reports", status_code=201)
def create_report(body: ReportIn, user: ME, db: DB) -> dict:
    """Registers a report. body.reference is the check's own id: the server gives the report its number
    (GP-<code>-<serial>-<yy>). Issuing the same check again keeps the number and updates the report."""
    if not REF_RE.match(body.reference):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "bad_reference")
    data = body.model_dump()
    trial = data.pop("trial", False)
    ref = data.pop("reference")
    # issued before (by this check, or a report of before numbering under this very reference)
    existing = db.scalar(select(Report).where(Report.user_id == user.id, Report.check_ref == ref, Report.trial.is_(trial))) \
        or db.scalar(select(Report).where(Report.reference == ref))
    if existing:
        if existing.user_id != user.id:
            raise HTTPException(status.HTTP_409_CONFLICT, "reference_taken")
        for k, v in data.items():
            setattr(existing, k, v)
        existing.revoked = False
        db.commit()
        return report_out(existing)
    if NUM_REF_RE.match(ref):  # a number is given by the server, never taken from the client
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "bad_reference")
    year = int(body.report_date[:4])
    code = reviewer_code(db, user)
    for _ in range(5):  # two devices issuing at the same moment: the next free number
        serial = next_serial(db, user, year, trial)
        number = number_ref(code, serial, year, trial)
        if db.scalar(select(Report.id).where(Report.reference == number)):
            serial += 1
            number = number_ref(code, serial, year, trial)
        r = Report(user_id=user.id, reference=number, check_ref=ref, serial=serial, year=year, trial=trial, **data)
        db.add(r)
        try:
            db.commit()
            return report_out(r)
        except IntegrityError:
            db.rollback()
    raise HTTPException(status.HTTP_409_CONFLICT, "busy")


@app.get("/reports")
def my_reports(user: ME, db: DB, limit: int = Query(50, le=200), offset: int = 0, q: str = "") -> dict:
    stmt = select(Report).where(Report.user_id == user.id)
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(func.lower(Report.file_name).like(like) | func.lower(Report.reference).like(like)
                          | func.lower(Report.reviewer_name).like(like))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(Report.created_at.desc()).limit(limit).offset(offset)).all()
    return {"total": total, "items": [report_out(r) for r in rows]}


def summarize_checks(checks: list[Check]) -> dict:
    """Every file checked, whether or not a report was issued for it."""
    by_level: dict[str, int] = {}
    by_severity: dict[str, int] = {}
    for k in checks:
        for lv, sev in (k.counts or {}).items():
            for name, n in (sev or {}).items():
                by_level[str(lv)] = by_level.get(str(lv), 0) + int(n)
                by_severity[name] = by_severity.get(name, 0) + int(n)
    return {"count": len(checks), "pages": sum(k.pages for k in checks), "words": sum(k.words for k in checks),
            "errors": sum(by_level.values()), "by_level": by_level, "by_severity": by_severity}


def check_times(items: list[tuple[int, int | None, int | None, str | None]]) -> dict:
    """(pages, device seconds, server seconds, platform) per check -> averages, fastest, slowest, by device."""
    timed = [t for t in items if t[1] is not None]
    served = [t[2] for t in items if t[2] is not None]
    t_pages = sum(t[0] for t in timed)
    out = {
        "count": len(timed),
        "avg_seconds": round(sum(t[1] for t in timed) / len(timed)) if timed else None,
        "per_page_seconds": round(sum(t[1] for t in timed) / t_pages, 1) if t_pages else None,
        "fastest": min((t[1] for t in timed), default=None),
        "slowest": max((t[1] for t in timed), default=None),
        "server_avg_seconds": round(sum(served) / len(served)) if served else None,
        "by_platform": {},
    }
    for t in timed:
        bp = out["by_platform"].setdefault(t[3] or "web", {"count": 0, "seconds": 0})
        bp["count"] += 1
        bp["seconds"] += t[1]
    for bp in out["by_platform"].values():
        bp["avg_seconds"] = round(bp.pop("seconds") / bp["count"])
    return out


def summarize_reports(rows: list[Report], checks: list[Check] | None = None) -> dict:
    """Totals over a set of reports (withdrawn ones excluded) and over every file checked."""
    rows = [r for r in rows if not r.revoked]
    by_level: dict[str, int] = {}
    by_severity: dict[str, int] = {}
    months: dict[str, dict] = {}
    for r in rows:
        errs = 0
        for lv, sev in (r.counts or {}).items():
            for name, n in (sev or {}).items():
                by_level[str(lv)] = by_level.get(str(lv), 0) + int(n)
                by_severity[name] = by_severity.get(name, 0) + int(n)
                errs += int(n)
        m = (r.report_date or r.created_at.date().isoformat())[:7]
        cur = months.setdefault(m, {"month": m, "reports": 0, "pages": 0, "errors": 0})
        cur["reports"] += 1
        cur["pages"] += r.pages
        cur["errors"] += errs
    words = sum(r.words for r in rows)
    errors = sum(by_level.values())
    # how long checks take: from every recorded check; older data from the reports that recorded it
    if checks:
        check = check_times([(k.pages, k.check_seconds, k.server_seconds, k.platform) for k in checks])
    else:
        check = check_times([(r.pages, r.check_seconds, r.server_seconds, r.check_platform) for r in rows])
    # how often reviewers mark each error type "not an error" (the app's own precision, from real use)
    feedback: dict[str, dict] = {}
    for r in rows:
        for kind, pair in (r.feedback or {}).items():
            if not isinstance(pair, list) or len(pair) != 2:
                continue
            f = feedback.setdefault(str(kind)[:40], {"found": 0, "dismissed": 0})
            f["found"] += max(0, int(pair[0]))
            f["dismissed"] += max(0, min(int(pair[1]), int(pair[0])))
    return {
        "checks": summarize_checks(checks or []),
        "feedback": feedback,
        "check": check,
        "reports": len(rows), "pages": sum(r.pages for r in rows), "words": words, "errors": errors,
        "per_1000": round(errors * 1000 / words, 1) if words else 0,
        "avg_score": round(sum(r.score for r in rows) / len(rows), 1) if rows else 0,
        "passed": sum(1 for r in rows if r.passed),
        "by_level": by_level, "by_severity": by_severity,
        "months": [months[k] for k in sorted(months)][-12:],
    }


@app.get("/me/stats")
def my_stats(user: ME, db: DB) -> dict:
    return summarize_reports(list(db.scalars(select(Report).where(Report.user_id == user.id))),
                             list(db.scalars(select(Check).where(Check.user_id == user.id))))


@app.post("/checks")
def record_check(body: CheckIn, user: ME, db: DB) -> dict:
    """A finished check (counts and times only). Sent again with the same uid when the server levels finish."""
    k = db.scalar(select(Check).where(Check.user_id == user.id, Check.uid == body.uid))
    if not k:
        k = Check(user_id=user.id, uid=body.uid)
        db.add(k)
    for f in ("pages", "words", "counts", "platform"):
        setattr(k, f, getattr(body, f))
    if body.check_seconds is not None:
        k.check_seconds = body.check_seconds
    if body.server_seconds is not None:
        k.server_seconds = body.server_seconds
    db.commit()
    return {"ok": True}


@app.delete("/reports/{reference}")
def revoke_report(reference: str, user: ME, db: DB) -> dict:
    """Cancels a report. The reviewer's latest numbered report gives its number back (the next report takes it,
    so the sequence has no gap); an older one stays registered as cancelled (its number is never reused)."""
    r = db.scalar(select(Report).where(Report.reference == reference, Report.user_id == user.id))
    if not r:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not_found")
    if r.serial is not None and r.serial == next_serial(db, user, r.year, bool(r.trial)) - 1:
        db.delete(r)
        db.commit()
        return {"ok": True, "freed": True}
    r.revoked = True
    db.commit()
    return {"ok": True, "freed": False}


def public_report(db: Session, reference: str) -> dict | None:
    # a report found by its number, or by its check's id (the code printed by an older app version, or by a report
    # exported offline before its number came back)
    r = db.scalar(select(Report).where(Report.reference == reference)) \
        or (db.scalar(select(Report).where(Report.check_ref == reference).order_by(Report.id.desc()).limit(1))
            if CHECK_REF_RE.match(reference) else None)
    if not r:
        return None
    out = report_out(r)
    # the quality score is a suggested indicator for the reviewer only: never public
    for k in ("verify_url", "score", "passed", "scoring", "counts", "shown"):
        out.pop(k, None)
    return out


@app.get("/reports/verify/{reference}")
def verify_json(reference: str, db: DB) -> dict:
    r = public_report(db, reference)
    if not r:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not_found")
    return r


@app.get("/verify/{reference}", response_class=HTMLResponse)
def verify_page(reference: str, request: Request, db: DB, lang: str | None = None) -> HTMLResponse:
    if lang not in LANGS:
        al = request.headers.get("accept-language", "")[:2].lower()
        lang = al if al in LANGS else "ar"
    r = public_report(db, reference) if REF_RE.match(reference) else None
    return HTMLResponse(verify_html(reference, r, lang, settings.public_url), status_code=200 if r else 404)


@app.post("/support", status_code=201, dependencies=[Depends(support_limit)])
def support(body: SupportIn, db: DB, user: User | None = Depends(optional_user)) -> dict:
    t = Ticket(user_id=user.id if user else None, name=body.name, email=body.email.lower(),
               subject=body.subject, message=body.message)
    db.add(t)
    db.commit()
    for inbox in settings.support_inbox:
        mailer.send(inbox, f"[Global-Proof #{t.id}] {body.subject}",
                    f"From: {body.name} <{body.email}>\nUser id: {user.id if user else '-'}\n\n{body.message}")
    return {"id": t.id}


@app.get("/support/mine")
def my_tickets(user: ME, db: DB) -> list[dict]:
    ts = db.scalars(select(Ticket).where(Ticket.user_id == user.id).order_by(Ticket.created_at.desc())).all()
    return [{"id": t.id, "subject": t.subject, "status": t.status, "created_at": t.created_at.isoformat()} for t in ts]


# ------------------------------------------------------------------ admin
@app.get("/admin/stats")
def admin_stats(_: ADMIN, db: DB) -> dict:
    since = now() - timedelta(days=30)
    return {
        "users": db.scalar(select(func.count(User.id)).where(User.deleted_at.is_(None))),
        "deleted_users": db.scalar(select(func.count(User.id)).where(User.deleted_at.is_not(None))),
        "pending_users": db.scalar(select(func.count(User.id)).where(User.approved.is_(False), User.deleted_at.is_(None))),
        "verified_users": db.scalar(select(func.count(User.id)).where(User.email_verified.is_(True))),
        "reports": db.scalar(select(func.count(Report.id))),
        "reports_30d": db.scalar(select(func.count(Report.id)).where(Report.created_at >= since)),
        "active_devices": db.scalar(select(func.count(Device.id)).where(Device.revoked.is_(False))),
        "open_tickets": db.scalar(select(func.count(Ticket.id)).where(Ticket.status == "open")),
    }


class NewUserIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: str = Field(max_length=200)
    # "invite": the person gets an e-mail and sets their own password; "password": the administration sets it
    mode: str = Field(default="invite", pattern="^(invite|password)$")
    password: str | None = Field(default=None, max_length=200)
    role: str = Field(default="user", pattern="^(user|admin)$")
    language: str = Field(default="ar", pattern="^(ar|en|tr)$")
    notify: bool = True   # with "password": e-mail the person that the account exists (never the password)


@app.post("/admin/users", status_code=201)
def admin_create_user(body: NewUserIn, _: ADMIN, db: DB) -> dict:
    """An account made by the administration: ready at once (e-mail confirmed, approved)."""
    email = body.email.strip().lower()
    if "@" not in email or " " in email:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "bad_email")
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "email_taken")
    if body.mode == "password" and len(body.password or "") < 10:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "weak_password")
    pw = body.password if body.mode == "password" else new_token()   # invite: nobody knows this one
    u = User(email=email, name=body.name.strip(), password_hash=hash_password(pw), role=body.role,
             language=body.language, email_verified=True, approved=True)
    db.add(u)
    db.commit()
    if body.mode == "invite":
        tok = email_token(db, u, "reset", 72)
        mailer.send_template("invite", u.email, u.language, u.name, f"{settings.public_url}/app/#/reset-password?token={tok}")
    elif body.notify:
        mailer.send_template("created", u.email, u.language, u.name, f"{settings.public_url}/app/#/signin")
    d = user_out(u)
    d.update(disabled=False, approved=True, email_verified=True, deleted_at=None, reports=0, devices=0,
             created_at=u.created_at.isoformat() if u.created_at else None)
    return d


@app.post("/admin/users/{user_id}/impersonate")
def admin_impersonate(user_id: int, admin: ADMIN, db: DB) -> dict:
    """Open the app as this person (owner support). A separate session, 8 hours, listed in the person's
    devices as "Administration", so it is visible and can be signed out like any device."""
    u = db.get(User, user_id)
    if not u or u.deleted_at:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not_found")
    if u.id == admin.id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "own_account")
    dev = Device(user_id=u.id, name=f"Administration · {admin.email}", platform="admin", refresh_hash="", expires_at=now())
    db.add(dev)
    db.flush()
    pair = session_pair(db, u, dev)
    dev.expires_at = now() + timedelta(hours=8)
    db.commit()
    return pair


@app.post("/admin/app-session")
def admin_app_session(admin: ADMIN, db: DB) -> dict:
    """The administrator's own app session for checking files inside the dashboard (listed in their devices)."""
    dev = db.scalar(select(Device).where(Device.user_id == admin.id, Device.platform == "dashboard", Device.revoked.is_(False)))
    if not dev:
        dev = Device(user_id=admin.id, name="Dashboard · file checking", platform="dashboard", refresh_hash="", expires_at=now())
        db.add(dev)
        db.flush()
    pair = session_pair(db, admin, dev)
    db.commit()
    return pair


@app.get("/admin/users")
def admin_users(_: ADMIN, db: DB, q: str = "", limit: int = Query(100, le=500)) -> list[dict]:
    stmt = select(User)
    if q:
        stmt = stmt.where(func.lower(User.email).like(f"%{q.lower()}%") | func.lower(User.name).like(f"%{q.lower()}%"))
    out = []
    for u in db.scalars(stmt.order_by(User.created_at.desc()).limit(limit)).all():
        d = user_out(u)
        d["disabled"] = u.disabled
        d["approved"] = u.approved
        d["reviewer_code"] = reviewer_code(db, u)
        d["email_verified"] = u.email_verified
        d["deleted_at"] = u.deleted_at.isoformat() if u.deleted_at else None
        d["reports"] = db.scalar(select(func.count(Report.id)).where(Report.user_id == u.id))
        avg = db.scalar(select(func.avg(Report.check_seconds)).where(Report.user_id == u.id, Report.check_seconds.is_not(None)))
        d["avg_check_seconds"] = round(float(avg)) if avg is not None else None
        d["devices"] = db.scalar(select(func.count(Device.id)).where(Device.user_id == u.id, Device.revoked.is_(False)))
        out.append(d)
    db.commit()  # reviewer codes made for accounts that had none
    return out


@app.patch("/admin/users/{user_id}")
def admin_update_user(user_id: int, body: UserAdminIn, admin: ADMIN, db: DB) -> dict:
    u = db.get(User, user_id)
    if not u:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not_found")
    if u.id == admin.id and (body.disabled or body.role == "user"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "cannot_change_self")
    if body.disabled is not None:
        u.disabled = body.disabled
        if body.disabled:
            for d in u.devices:
                d.revoked = True
    if body.role in ("user", "admin"):
        u.role = body.role
    if body.restore:
        u.deleted_at = None
    if body.reviewer_code is not None:
        code = body.reviewer_code.strip().upper()
        if not CODE_RE.match(code):
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "bad_reviewer_code")
        if db.scalar(select(User.id).where(User.reviewer_code == code, User.id != u.id)):
            raise HTTPException(status.HTTP_409_CONFLICT, "reviewer_code_taken")
        u.reviewer_code = code
    if body.reject:
        u.approved = False
        u.disabled = True
        for d in u.devices:
            d.revoked = True
        mailer.send_template("rejected", u.email, u.language, u.name, f"{settings.public_url}/app/#/support")
    elif body.approved is not None:
        was = u.approved
        u.approved = body.approved
        if body.approved:
            u.disabled = False
        if not body.approved:
            for d in u.devices:
                d.revoked = True
        elif not was:
            mailer.send_template("approved", u.email, u.language, u.name, f"{settings.public_url}/app/")
    db.commit()
    return user_out(u)


@app.get("/admin/tickets")
def admin_tickets(_: ADMIN, db: DB, status_: str = Query("", alias="status")) -> list[dict]:
    stmt = select(Ticket)
    if status_:
        stmt = stmt.where(Ticket.status == status_)
    return [{"id": t.id, "name": t.name, "email": t.email, "subject": t.subject, "message": t.message,
             "status": t.status, "admin_note": t.admin_note, "created_at": t.created_at.isoformat(),
             "user_id": t.user_id} for t in db.scalars(stmt.order_by(Ticket.created_at.desc()).limit(500)).all()]


@app.patch("/admin/tickets/{ticket_id}")
def admin_update_ticket(ticket_id: int, body: TicketAdminIn, _: ADMIN, db: DB) -> dict:
    t = db.get(Ticket, ticket_id)
    if not t:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not_found")
    if body.status in ("open", "answered", "closed"):
        t.status = body.status
    if body.admin_note is not None:
        t.admin_note = body.admin_note
    db.commit()
    return {"ok": True}


class ReportAdminIn(BaseModel):
    revoked: bool


@app.get("/admin/reports")
def admin_reports(_: ADMIN, db: DB, q: str = "", limit: int = Query(200, le=500)) -> list[dict]:
    """All registered reports (metadata only), newest first, searchable by reference, file, reviewer or e-mail."""
    stmt = select(Report, User.email).join(User, User.id == Report.user_id)
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(func.lower(Report.reference).like(like) | func.lower(Report.file_name).like(like)
                          | func.lower(Report.reviewer_name).like(like) | func.lower(User.email).like(like))
    out = []
    for r, email in db.execute(stmt.order_by(Report.created_at.desc()).limit(limit)).all():
        d = report_out(r)
        d["user_email"] = email
        out.append(d)
    return out


@app.patch("/admin/reports/{reference}")
def admin_update_report(reference: str, body: ReportAdminIn, _: ADMIN, db: DB) -> dict:
    r = db.scalar(select(Report).where(Report.reference == reference))
    if not r:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not_found")
    r.revoked = body.revoked
    db.commit()
    return report_out(r)


@app.get("/admin/usage")
def admin_usage(_: ADMIN, db: DB) -> dict:
    """Totals over every report on the platform, by level, severity and month."""
    return summarize_reports(list(db.scalars(select(Report))), list(db.scalars(select(Check))))


# ------------------------------------------------------------------ quality-score settings
@app.get("/settings/scoring")
def get_scoring(db: DB) -> dict:
    """Platform default for the quality score, and whether reviewers may change it for themselves."""
    return platform_scoring(db)


@app.put("/admin/settings/scoring")
def set_scoring(body: ScoringAdminIn, _: ADMIN, db: DB) -> dict:
    row = db.get(Setting, "scoring") or Setting(key="scoring")
    row.value = body.model_dump()
    row.updated_at = now()
    db.add(row)
    db.add(ScoringChange(user_id=None, actor_id=_.id, action="set", value=row.value))
    db.commit()
    return platform_scoring(db)


@app.delete("/admin/settings/scoring")
def reset_scoring(_: ADMIN, db: DB) -> dict:
    """Back to the specification default."""
    row = db.get(Setting, "scoring")
    if row:
        db.delete(row)
    db.add(ScoringChange(user_id=None, actor_id=_.id, action="reset", value=None))
    db.commit()
    return platform_scoring(db)

@app.get("/settings/accounts")
def get_account_settings(db: DB) -> dict:
    """Whether new accounts wait for the administration's approval."""
    return platform_accounts(db)


@app.put("/admin/settings/accounts")
def set_account_settings(body: AccountSettingsIn, _: ADMIN, db: DB) -> dict:
    row = db.get(Setting, "accounts") or Setting(key="accounts")
    row.value = body.model_dump()
    row.updated_at = now()
    db.add(row)
    db.commit()
    return platform_accounts(db)


class ContactIn(BaseModel):
    """Contact details shown in the app's support screen, set by the administration."""
    email: str = Field(default="", max_length=200)
    whatsapp: str = Field(default="", max_length=20, pattern=r"^[0-9]*$")   # digits with country code, no +


@app.get("/settings/contact")
def get_contact(db: DB) -> dict:
    row = db.get(Setting, "contact")
    v = dict(row.value) if row and row.value else {}
    return {"email": v.get("email", ""), "whatsapp": v.get("whatsapp", "")}


@app.put("/admin/settings/contact")
def set_contact(body: ContactIn, _: ADMIN, db: DB) -> dict:
    if body.email and ("@" not in body.email or " " in body.email):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "bad_email")
    row = db.get(Setting, "contact") or Setting(key="contact")
    row.value = body.model_dump()
    row.updated_at = now()
    db.add(row)
    db.commit()
    return get_contact(db)


@app.get("/settings/letterhead")
def get_letterhead(db: DB) -> dict:
    """Default letterhead for reports, set by the administration (null: the built-in one)."""
    row = db.get(Setting, "letterhead")
    return {"letterhead": row.value if row and row.value else None}


@app.put("/admin/settings/letterhead")
def set_letterhead(body: Letterhead, _: ADMIN, db: DB) -> dict:
    # logo: a data URL, "" for no logo, or null for the built-in logo
    if body.logo and not SIGNATURE_RE.match(body.logo):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "bad_signature")
    row = db.get(Setting, "letterhead") or Setting(key="letterhead")
    row.value = body.model_dump()
    row.updated_at = now()
    db.add(row)
    db.commit()
    return {"letterhead": row.value}


@app.delete("/admin/settings/letterhead")
def reset_letterhead(_: ADMIN, db: DB) -> dict:
    row = db.get(Setting, "letterhead")
    if row:
        db.delete(row)
        db.commit()
    return {"letterhead": None}


@app.get("/settings/report")
def get_report_settings(db: DB) -> dict:
    """Platform report options: QR code by default, and whether reviewers may change it."""
    return platform_report(db)


@app.put("/admin/settings/report")
def set_report_settings(body: ReportSettingsIn, _: ADMIN, db: DB) -> dict:
    row = db.get(Setting, "report") or Setting(key="report")
    row.value = body.model_dump()
    row.updated_at = now()
    db.add(row)
    db.commit()
    return platform_report(db)


def _history(rows: list[ScoringChange], db: Session) -> list[dict]:
    names = {}
    out = []
    for c in rows:
        if c.actor_id and c.actor_id not in names:
            a = db.get(User, c.actor_id)
            names[c.actor_id] = (a.name or a.email) if a else ""
        out.append({"id": c.id, "action": c.action, "value": c.value, "created_at": c.created_at.isoformat(),
                    "by": names.get(c.actor_id, "")})
    return out


@app.get("/me/scoring/history")
def my_scoring_history(user: ME, db: DB) -> list[dict]:
    """The reviewer's own changes to the score settings, newest first."""
    rows = db.scalars(select(ScoringChange).where(ScoringChange.user_id == user.id)
                      .order_by(ScoringChange.created_at.desc(), ScoringChange.id.desc()).limit(100)).all()
    return _history(list(rows), db)


@app.get("/admin/settings/scoring/history")
def platform_scoring_history(_: ADMIN, db: DB) -> list[dict]:
    """Changes to the platform default, newest first."""
    rows = db.scalars(select(ScoringChange).where(ScoringChange.user_id.is_(None))
                      .order_by(ScoringChange.created_at.desc(), ScoringChange.id.desc()).limit(100)).all()
    return _history(list(rows), db)


# ------------------------------------------------------------------ account deletion
@app.delete("/me")
def delete_account(body: DeleteAccountIn, user: ME, db: DB) -> dict:
    """The owner closes the account: sign-in stops on every device. Nothing is erased on the server
    (registered reports stay verifiable); the administration can restore the account, and registering
    again with the same e-mail re-opens it."""
    if not check_password(user.password_hash, body.password):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "wrong_password")
    user.deleted_at = now()
    for d in user.devices:
        d.revoked = True
    db.commit()
    return {"ok": True}
