"""Create the administrator account, or set its password, on the server.

    docker compose exec api python -m app.admin

Asks for the e-mail (default: ADMIN_EMAIL from .env), the name and the password (typed twice, not shown).
The account is ready at once: e-mail confirmed, approved, administrator. Run it again to change the password.
There is no sign-up for the administrator in the app or the dashboard.
"""
import getpass
import sys

from sqlalchemy import select

from .config import settings
from .db import SessionLocal, User, init_db
from .security import hash_password


def set_admin(email: str, password: str, name: str = "Administrator") -> str:
    email = email.strip().lower()
    if "@" not in email:
        raise ValueError("invalid e-mail")
    if len(password) < 10:
        raise ValueError("the password must have at least 10 characters")
    init_db()
    with SessionLocal() as db:
        u = db.scalar(select(User).where(User.email == email))
        created = u is None
        if created:
            u = User(email=email, name=name or "Administrator", language="ar")
            db.add(u)
        u.password_hash = hash_password(password)
        u.role, u.email_verified, u.approved, u.disabled, u.deleted_at = "admin", True, True, False, None
        db.commit()
    return "created" if created else "updated"


def main() -> None:
    default = settings.admin_email
    email = input(f"Administrator e-mail [{default}]: ").strip() or default
    name = input("Name shown in the dashboard [Administrator]: ").strip() or "Administrator"
    pw = getpass.getpass("Password (at least 10 characters): ")
    if pw != getpass.getpass("Password again: "):
        sys.exit("The two passwords are different. Nothing was changed.")
    try:
        result = set_admin(email, pw, name)
    except ValueError as e:
        sys.exit(f"Error: {e}. Nothing was changed.")
    print(f"Administrator account {result}: {email}. Sign in at the dashboard with this e-mail and password.")


if __name__ == "__main__":
    main()
