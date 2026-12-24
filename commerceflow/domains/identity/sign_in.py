"""Checks a password and slows down anyone who keeps guessing."""

from datetime import timedelta

from sqlalchemy import ColumnElement, delete, func, select
from sqlalchemy.orm import Session

from commerceflow.core.contacts import normalize_email
from commerceflow.core.errors import AuthenticationError, TooManyAttemptsError
from commerceflow.core.security import create_access_token, hash_password, verify_password
from commerceflow.db.base import utc_now
from commerceflow.db.session import new_session
from commerceflow.models import SignInFailure, User

WINDOW = timedelta(minutes=15)
# Low for one person at one address. Higher alone, so nobody is locked out by a stranger.
LIMIT_TOGETHER = 5
LIMIT_ALONE = 30

# Checked when the email is unknown, so that both failures take equally long.
DUMMY_HASH = hash_password("no-such-user")


def _failures(session: Session, *conditions: ColumnElement[bool]) -> int:
    """Count recent wrong tries that meet every condition."""
    recent = SignInFailure.created_at > utc_now() - WINDOW
    statement = select(func.count()).select_from(SignInFailure).where(recent, *conditions)
    return session.scalar(statement) or 0


def _refuse_guessing(session: Session, email: str, address: str) -> None:
    """Stop when this person, this address or both together failed too often."""
    same_email = SignInFailure.email == email
    same_address = SignInFailure.address == address
    if (
        _failures(session, same_email, same_address) >= LIMIT_TOGETHER
        or _failures(session, same_email) >= LIMIT_ALONE
        or _failures(session, same_address) >= LIMIT_ALONE
    ):
        raise TooManyAttemptsError(
            "too_many_attempts", "Too many wrong tries. Wait 15 minutes, then try again."
        )


def _remember_failure(email: str, address: str) -> None:
    """Count a wrong try in its own transaction, since the request itself is undone."""
    with new_session() as session, session.begin():
        session.execute(delete(SignInFailure).where(SignInFailure.created_at < utc_now() - WINDOW))
        session.add(SignInFailure(email=email, address=address))


def sign_in(session: Session, email: str, password: str, address: str) -> str:
    """Return a token for the right password, or refuse."""
    email = normalize_email(email) or ""
    _refuse_guessing(session, email, address)
    user = session.scalar(select(User).where(User.email == email))
    password_ok = verify_password(password, user.password_hash if user else DUMMY_HASH)
    if user is None or not password_ok or not user.is_active:
        _remember_failure(email, address)
        raise AuthenticationError("wrong_credentials", "The email or password is not correct.")
    return create_access_token(user.id)
