"""Fills an empty database with demo data.

Run with: ``python -m commerceflow.seed``
"""

from random import Random

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from commerceflow.core.config import get_settings
from commerceflow.core.security import hash_password
from commerceflow.db.base import utc_now
from commerceflow.db.session import new_session
from commerceflow.models import Role, User
from commerceflow.seed.generator import SeedSize, seed_business

RANDOM_SEED = 42


def seed_users(session: Session, password: str) -> None:
    """Create one demo user per role."""
    password_hash = hash_password(password)
    for role in Role:
        session.add(
            User(
                email=f"{role}@example.com",
                display_name=f"Demo {role}",
                role=role,
                password_hash=password_hash,
            )
        )


def main() -> None:
    """Seed once; a database that already has users is left alone."""
    password = get_settings().seed_password
    if not password:
        raise SystemExit("Set SEED_PASSWORD first.")
    with new_session() as session, session.begin():
        if session.scalar(select(func.count()).select_from(User)):
            print("The database already has data. Nothing was changed.")
            return
        seed_users(session, password)
        seed_business(session, Random(RANDOM_SEED), SeedSize(), utc_now())
    print("Demo data created. Sign in as admin@example.com with your SEED_PASSWORD.")


if __name__ == "__main__":
    main()
