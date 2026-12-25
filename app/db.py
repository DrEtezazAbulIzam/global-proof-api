"""Database models (SQLAlchemy 2). PostgreSQL in production, SQLite in tests."""
from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker

from .config import settings


def now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120), default="")
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(16), default="user")  # user | admin
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    # False while the account waits for the administration (only when approval of new accounts is on)
    approved: Mapped[bool] = mapped_column(Boolean, default=True, server_default="1")
    language: Mapped[str] = mapped_column(String(4), default="ar")
    disabled: Mapped[bool] = mapped_column(Boolean, default=False)
    # reviewer's e-signature as a small PNG/JPEG data URL, set once in the account
    signature: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    # reviewer's own quality-score settings (weights, per, pass score); None = platform default
    scoring: Mapped[dict | None] = mapped_column(JSON, nullable=True, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    # report settings: letterhead (logo, institution names), name shown on reports, default template
    report_prefs: Mapped[dict | None] = mapped_column(JSON, nullable=True, default=None)
    # set when the user deletes the account: sign-in stops, but nothing is erased
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, default=None)
    # the reviewer's code in report numbers (GP-EA-01-26); set by the administration, or made from the name
    reviewer_code: Mapped[str | None] = mapped_column(String(8), nullable=True, default=None)
    devices: Mapped[list["Device"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class Device(Base):
    """One signed-in device; holds the hash of its refresh token."""
    __tablename__ = "devices"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(200), default="")
    platform: Mapped[str] = mapped_column(String(40), default="web")
    refresh_hash: Mapped[str] = mapped_column(String(128), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    last_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)
    user: Mapped[User] = relationship(back_populates="devices")


class EmailToken(Base):
    """Single-use token sent by email: verify address or reset password."""
    __tablename__ = "email_tokens"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(16))  # verify | reset
    token_hash: Mapped[str] = mapped_column(String(128), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used: Mapped[bool] = mapped_column(Boolean, default=False)


class Report(Base):
    """A registered report. Only metadata is stored, never the document."""
    __tablename__ = "reports"
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    file_name: Mapped[str] = mapped_column(String(255))
    file_sha256: Mapped[str] = mapped_column(String(64))
    pages: Mapped[int] = mapped_column(Integer)
    words: Mapped[int] = mapped_column(Integer)
    dialect: Mapped[str] = mapped_column(String(4))
    reviewer_name: Mapped[str] = mapped_column(String(160))
    report_date: Mapped[str] = mapped_column(String(10))  # YYYY-MM-DD as printed
    score: Mapped[float] = mapped_column(Float)
    passed: Mapped[bool] = mapped_column(Boolean)
    counts: Mapped[dict] = mapped_column(JSON)  # {level: {severity: n}}
    shown: Mapped[dict] = mapped_column(JSON)   # {level: [shown, total]}
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)
    # the report number: GP-<reviewer code>-<serial>-<yy>, one sequence per reviewer and year (test reports apart);
    # check_ref is the check's own id, so issuing the same check again keeps its number
    check_ref: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True, default=None)
    serial: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    # the sequence the number belongs to: the reviewer's code (GP-EA-01-26), or None for the platform's one (GP-01-26)
    code: Mapped[str | None] = mapped_column(String(8), nullable=True, default=None)
    year: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    trial: Mapped[bool] = mapped_column(Boolean, default=False)
    # the score settings the report was computed with (printed on the report and the verification page)
    scoring: Mapped[dict | None] = mapped_column(JSON, nullable=True, default=None)
    # how long the check took: levels 1-2 on the device, levels 3-4 on the server (seconds), and on what
    check_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    server_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    check_platform: Mapped[str | None] = mapped_column(String(20), nullable=True, default=None)
    # per error type: [found, marked "not an error" by the reviewer] — measures how often each type is wrong
    feedback: Mapped[dict | None] = mapped_column(JSON, nullable=True, default=None)


class Check(Base):
    """One finished check of a file (counts and times only, never the document or its name)."""
    __tablename__ = "checks"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    uid: Mapped[str] = mapped_column(String(40), index=True)  # chosen by the app, so the server part can update it
    pages: Mapped[int] = mapped_column(Integer)
    words: Mapped[int] = mapped_column(Integer)
    counts: Mapped[dict] = mapped_column(JSON)  # {level: {severity: n}}
    check_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    server_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    platform: Mapped[str | None] = mapped_column(String(20), nullable=True, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class LibraryItem(Base):
    """A checked file kept for its owner (the library): the PDF and the saved check, so every device of the account sees it."""
    __tablename__ = "library_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    reference: Mapped[str] = mapped_column(String(40), index=True)
    file_name: Mapped[str] = mapped_column(String(300))
    pages: Mapped[int] = mapped_column(Integer, default=0)
    errors: Mapped[int] = mapped_column(Integer, default=0)
    summary: Mapped[dict] = mapped_column(JSON, default=dict)   # words, by level/severity, times
    saved_at: Mapped[str] = mapped_column(String(40))            # the app's save time (ISO): newest wins
    pdf_size: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Ticket(Base):
    __tablename__ = "tickets"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(254))
    subject: Mapped[str] = mapped_column(String(200))
    message: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(16), default="open")  # open | answered | closed
    admin_note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    connect_args={"check_same_thread": False} if settings.database_url.startswith("sqlite") else {},
)
class Setting(Base):
    """Platform-wide settings edited from the admin dashboard (e.g. quality-score defaults)."""
    __tablename__ = "settings"
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[dict] = mapped_column(JSON, default=dict)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class ScoringChange(Base):
    """History of quality-score settings: the platform default (user_id None) and each user's own."""
    __tablename__ = "scoring_changes"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    action: Mapped[str] = mapped_column(String(16))   # set | reset
    value: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class StyleJob(Base):
    """A level 3/4 (stylistic / structural) check running on the server's own model.
    The text is kept only until the job finishes, then deleted; results are deleted once read."""
    __tablename__ = "style_jobs"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(16), default="queued", index=True)  # queued|running|done|error
    levels: Mapped[list] = mapped_column(JSON, default=list)
    lang: Mapped[str] = mapped_column(String(4), default="en")
    dialect: Mapped[str] = mapped_column(String(4), default="us")
    payload: Mapped[list | dict | None] = mapped_column(JSON, nullable=True)   # paragraphs (+ findings to verify); None once processed
    progress: Mapped[int] = mapped_column(Integer, default=0)
    total: Mapped[int] = mapped_column(Integer, default=0)
    results: Mapped[list] = mapped_column(JSON, default=list)
    error: Mapped[str] = mapped_column(String(200), default="")
    verified: Mapped[bool] = mapped_column(Boolean, default=False)   # the device's findings were judged (results hold the verdicts)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class CheckJob(Base):
    """The check itself (levels 1-2) on the server, whenever the device is online: the document's text and positions
    come in, the findings go out. It goes on when the phone loses its connection; the app reads it when back."""
    __tablename__ = "check_jobs"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(16), default="queued", index=True)  # queued|running|done|error
    payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)   # {doc, opt}; None once processed
    size: Mapped[int] = mapped_column(Integer, default=0)                # characters of text (the shortest first)
    progress: Mapped[dict] = mapped_column(JSON, default=dict)           # {stage, done, total}
    results: Mapped[list] = mapped_column(JSON, default=list)
    model: Mapped[bool] = mapped_column(Boolean, default=True)
    error: Mapped[str] = mapped_column(String(200), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


# columns added after the first release: (table, column, SQL type)
ADDED_COLUMNS = [("users", "signature", "TEXT"), ("users", "scoring", "JSON"), ("reports", "scoring", "JSON"),
                 ("users", "deleted_at", "TIMESTAMP WITH TIME ZONE"),
                 ("users", "report_prefs", "JSON"), ("users", "approved", "BOOLEAN DEFAULT TRUE"),
                 ("reports", "check_seconds", "INTEGER"), ("reports", "server_seconds", "INTEGER"),
                 ("reports", "check_platform", "VARCHAR(20)"), ("reports", "feedback", "JSON"),
                 ("style_jobs", "verified", "BOOLEAN DEFAULT FALSE"),
                 # numbered reports: every report issued before numbering began is a test report (DEFAULT TRUE
                 # fills the rows already there; new rows set it themselves)
                 ("reports", "check_ref", "VARCHAR(40)"), ("reports", "serial", "INTEGER"), ("reports", "year", "INTEGER"),
                 ("reports", "trial", "BOOLEAN DEFAULT TRUE"), ("users", "reviewer_code", "VARCHAR(8)"),
                 ("reports", "code", "VARCHAR(8)")]


def init_db() -> None:
    from sqlalchemy import inspect, text
    Base.metadata.create_all(engine)
    insp = inspect(engine)
    with engine.begin() as conn:
        for table, column, sqltype in ADDED_COLUMNS:
            if column not in {c["name"] for c in insp.get_columns(table)}:
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {sqltype}"))
                if (table, column) == ("reports", "code"):
                    # numbers given before the reviewer code became optional all carried a code made from the
                    # name or e-mail: their reports keep it, and those made-up codes are cleared from the accounts
                    # (the platform's own sequence, GP-01-26, is the default now)
                    import re as _re
                    for rid, ref in conn.execute(text("SELECT id, reference FROM reports WHERE serial IS NOT NULL")).all():
                        m = _re.match(r"^GP-(?:T-)?([A-Z0-9]{1,6})-\d{2,}-\d{2}$", ref or "")
                        if m:
                            conn.execute(text("UPDATE reports SET code = :c WHERE id = :i"), {"c": m.group(1), "i": rid})
                    conn.execute(text("UPDATE users SET reviewer_code = NULL"))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
