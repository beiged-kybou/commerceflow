"""Signing in, and the limit on wrong tries."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from commerceflow.core.config import get_settings
from commerceflow.core.security import hash_password
from commerceflow.domains.identity.sign_in import LIMIT_TOGETHER
from commerceflow.models import Role, User

EMAIL = "manager@test.example"
PASSWORD = "a-test-password"


@pytest.fixture(autouse=True)
def account(session: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    """Add one account and let each test choose the caller's address."""
    user = User(email=EMAIL, display_name="M", role=Role.MANAGER)
    user.password_hash = hash_password(PASSWORD)
    session.add(user)
    session.commit()
    monkeypatch.setattr(get_settings(), "client_address_header", "x-real-ip")


def try_password(client: TestClient, password: str, address: str = "192.0.2.1") -> int:
    """Try to sign in and return the response status."""
    body = {"email": EMAIL, "password": password}
    headers = {"x-real-ip": address}
    return client.post("/api/v1/auth/login", json=body, headers=headers).status_code


def test_right_and_wrong_password(client: TestClient) -> None:
    assert try_password(client, "wrong") == 401
    assert try_password(client, PASSWORD) == 200


def test_guessing_is_stopped_for_that_address_only(client: TestClient) -> None:
    assert {try_password(client, "wrong") for _ in range(LIMIT_TOGETHER)} == {401}
    assert try_password(client, PASSWORD) == 429
    assert try_password(client, PASSWORD, address="192.0.2.2") == 200


def test_scheduler_address_needs_its_secret(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    url = "/api/v1/events/retry-due"
    assert client.get(url).status_code == 401
    monkeypatch.setattr(get_settings(), "cron_secret", "test-cron")
    assert client.get(url, headers={"Authorization": "Bearer test-cron"}).json()["data"] == {
        "processed": 0
    }
