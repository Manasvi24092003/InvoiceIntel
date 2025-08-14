import re

def clean_money(s: str) -> float | None:
    if not s:
        return None
    # Remove currency symbols and spaces, keep digits, commas, dots
    s = s.strip()
    s = re.sub(r"[^\d,.\-]", "", s)
    # If there are both comma and dot, guess the thousands vs decimal
    # Common: "1,234.56" -> remove commas
    if "," in s and "." in s:
        s = s.replace(",", "")
    else:
        # European style "1.234,56" -> replace '.' then ',' to '.'
        if s.count(",") == 1 and s.count(".") == 0:
            s = s.replace(",", ".")
        else:
            s = s.replace(",", "")
    try:
        return float(s)
    except ValueError:
        return None

def detect_currency(text: str) -> str | None:
    # Very simple symbol/code detection
    if "₹" in text or "INR" in text.upper() or "Rs" in text or "RS." in text.upper():
        return "INR"
    if "$" in text and "USD" in text.upper():
        return "USD"
    if "$" in text and "USD" not in text.upper():
        # Assume USD if $ appears and no other currency
        return "USD"
    if "EUR" in text.upper() or "€" in text:
        return "EUR"
    if "GBP" in text.upper() or "£" in text:
        return "GBP"
    return None
