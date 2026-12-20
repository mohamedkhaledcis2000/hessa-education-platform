import re

DEFAULT_COUNTRY_CODE = "20"  # Egypt


def normalize_phone(raw):
    """Return the number in E.164 form (+201001234567), or "" if it is not a phone number.

    Accepts local Egyptian numbers ("0100 123 4567"), international ones
    ("+20 100 123 4567", "00201001234567") and strips spaces and dashes.
    """
    if not raw:
        return ""
    s = re.sub(r"[\s\-().]", "", str(raw))
    if s.startswith("00"):
        s = "+" + s[2:]
    if s.startswith("+"):
        digits = s[1:]
    elif s.startswith("0"):
        digits = DEFAULT_COUNTRY_CODE + s[1:]
    else:
        digits = s
    if not digits.isdigit() or not 8 <= len(digits) <= 15:
        return ""
    return "+" + digits


def mask_phone(e164):
    """+201001234567 -> +20 100 *** 4567 (safe to show back to the user)."""
    if len(e164) < 8:
        return e164
    return f"{e164[:3]} {e164[3:6]} *** {e164[-4:]}"
