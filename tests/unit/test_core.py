"""Money, contact details and signatures."""

from decimal import Decimal

import pytest

from commerceflow.core.contacts import normalize_email, normalize_phone
from commerceflow.core.money import line_total, sum_money
from commerceflow.core.security import (
    hash_password,
    sign_payload,
    signature_matches,
    verify_password,
)


def test_line_total_rounds_half_up() -> None:
    assert line_total(1, Decimal("10.005"), Decimal(0)) == Decimal("10.01")


def test_sum_of_nothing_is_zero() -> None:
    assert sum_money([]) == Decimal("0.00")


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("01712-345678", "+8801712345678"),
        ("+880 1712 345678", "+8801712345678"),
        ("12345", None),
        ("call me", None),
        (None, None),
    ],
)
def test_normalize_phone(raw: str | None, expected: str | None) -> None:
    assert normalize_phone(raw) == expected


def test_normalize_email() -> None:
    assert normalize_email("  Buyer@Example.COM ") == "buyer@example.com"
    assert normalize_email("  ") is None


def test_password_round_trip() -> None:
    stored = hash_password("correct horse")
    assert verify_password("correct horse", stored)
    assert not verify_password("wrong", stored)


def test_signature_needs_matching_body_and_a_secret() -> None:
    signature = sign_payload("secret", b"body")
    assert signature_matches("secret", b"body", signature)
    assert not signature_matches("secret", b"changed", signature)
    assert not signature_matches("", b"body", sign_payload("", b"body"))
