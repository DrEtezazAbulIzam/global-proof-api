"""Settings, read from environment variables (see .env.example)."""
import os
from pathlib import Path
import secrets


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default)


class Settings:
    database_url = _env("DATABASE_URL", "sqlite:///./globalproof.db")
    # signing key for access tokens; MUST be set in production
    secret_key = _env("SECRET_KEY") or secrets.token_urlsafe(48)
    access_minutes = int(_env("ACCESS_MINUTES", "15"))
    refresh_days = int(_env("REFRESH_DAYS", "60"))
    max_devices = int(_env("MAX_DEVICES", "5"))
    # public base URL of the site (links in emails, QR verification)
    public_url = _env("PUBLIC_URL", "https://global-proof.elcdt.com").rstrip("/")
    # email (SMTP). Without SMTP_HOST, emails are written to the log (development).
    smtp_host = _env("SMTP_HOST")
    smtp_port = int(_env("SMTP_PORT", "587"))
    smtp_user = _env("SMTP_USER")
    smtp_password = _env("SMTP_PASSWORD")
    smtp_from = _env("SMTP_FROM", "Global-Proof <no-reply@elcdt.com>")
    smtp_tls = _env("SMTP_TLS", "starttls")  # starttls | ssl | none
    # where support messages are forwarded (comma separated)
    support_inbox = [e.strip() for e in _env("SUPPORT_INBOX").split(",") if e.strip()]
    # the first account registered with this email becomes admin
    admin_email = _env("ADMIN_EMAIL").lower()
    admin_password = _env("ADMIN_PASSWORD")
    # Android updates: the build on GitHub sends each new signed APK here with this token
    app_upload_token = _env("APP_UPLOAD_TOKEN")
    library_dir = _env("LIBRARY_DIR", str(Path(__file__).resolve().parents[1] / "library"))   # the users' checked files
    library_max_mb = int(_env("LIBRARY_MAX_MB", "60"))
    releases_dir = _env("RELEASES_DIR", str(Path(__file__).resolve().parents[1] / "releases"))   # Android updates: the project's releases/ folder   # creates the administrator account on start if it does not exist
    # set RATE_LIMIT=0 only in tests
    rate_limit = _env("RATE_LIMIT", "1") != "0"
    cors_origins = [o.strip() for o in _env("CORS_ORIGINS", "https://global-proof.elcdt.com,https://localhost,capacitor://localhost,http://localhost").split(",") if o.strip()]

    # levels 3-4: the server's own model behind an OpenAI-compatible API (llama.cpp server)
    llm_url = _env("LLM_URL", "http://llm:8080/v1").rstrip("/")
    languagetool_url = _env("LANGUAGETOOL_URL", "http://127.0.0.1:8010").rstrip("/")
    grobid_url = _env("GROBID_URL", "http://127.0.0.1:8070").rstrip("/")
    llm_model = _env("LLM_MODEL", "local")
    llm_timeout = int(_env("LLM_TIMEOUT", "300"))
    style_max_chars = int(_env("STYLE_MAX_CHARS", "400000"))   # about 120 pages
    style_jobs_per_user = int(_env("STYLE_JOBS_PER_USER", "2"))  # running/queued at once
    # levels 1-2 on the server (the same engines as the app): the checker container
    checker_url = _env("CHECKER_URL", "http://127.0.0.1:8090").rstrip("/")
    check_jobs_per_user = int(_env("CHECK_JOBS_PER_USER", "5"))   # running/queued at once (a queue of files)
    check_max_mb = int(_env("CHECK_MAX_MB", "40"))                 # the document as sent (text and positions)


settings = Settings()
