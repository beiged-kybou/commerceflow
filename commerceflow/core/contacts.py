"""Turns contact details into one comparable form, so matching is exact."""

import re

BANGLADESH_LOCAL_MOBILE = re.compile(r"^01\d{9}$")
E164_NUMBER = re.compile(r"^\+[1-9]\d{7,14}$")


def normalize_email(email: str | None) -> str | None:
    """Lowercase and trim an email; blank becomes ``None``."""
    return (email or "").strip().lower() or None


def normalize_phone(phone: str | None) -> str | None:
    """Convert a phone number to E.164, or return ``None`` when that is not certain."""
    digits = re.sub(r"[\s().-]", "", phone or "")
    if BANGLADESH_LOCAL_MOBILE.match(digits):
        digits = "+88" + digits
    return digits if E164_NUMBER.match(digits) else None
