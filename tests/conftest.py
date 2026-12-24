"""Shared fixtures. Tests run against a real PostgreSQL database of their own."""

import os
from collections.abc import Callable, Iterator

# Set before the application is imported, because it reads its settings at import.
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://app:app@127.0.0.1:5440/commerceflow_test"
)
os.environ["JWT_SECRET"] = "test-only-secret-that-is-long-enough"
os.environ["SIMULATED_WEBHOOK_SECRET"] = "test-simulated-secret"
os.environ["WOOCOMMERCE_WEBHOOK_SECRET"] = "test-woocommerce-secret"
os.environ["META_APP_SECRET"] = "test-meta-secret"
os.environ["META_VERIFY_TOKEN"] = "test-token"
os.environ["PROCESS_EVENTS_INLINE"] = "false"

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from commerceflow.core.security import create_access_token
from commerceflow.db.base import Base
from commerceflow.db.session import new_session
from commerceflow.domains.products.service import create_product
from commerceflow.main import app
from commerceflow.models import Role, User
from commerceflow.seed.catalogue import PRODUCTS

Headers = dict[str, str]


@pytest.fixture(scope="session")
def migrated_database() -> None:
    """Bring the test database to the latest schema once."""
    command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture
def session(migrated_database: None) -> Iterator[Session]:
    """Give a test an empty database and an open session."""
    tables = ", ".join(table.name for table in Base.metadata.sorted_tables)
    with new_session() as open_session:
        open_session.execute(text(f"TRUNCATE {tables} CASCADE"))
        open_session.commit()
        yield open_session


@pytest.fixture
def catalogue(session: Session) -> None:
    """Add two products: SKU-001 and SKU-002."""
    for product in PRODUCTS[:2]:
        create_product(session, product)
    session.commit()


@pytest.fixture
def client(session: Session) -> TestClient:
    """Return an HTTP client for the application."""
    return TestClient(app)


@pytest.fixture
def sign_in(session: Session) -> Callable[[Role], Headers]:
    """Return a function that creates a user and gives their request headers."""

    def create_user_headers(role: Role) -> Headers:
        user = User(
            email=f"{role}@test.example", display_name=role, role=role, password_hash="unused"
        )
        session.add(user)
        session.commit()
        return {"Authorization": f"Bearer {create_access_token(user.id)}"}

    return create_user_headers
