import re
from typing import List, Optional
from dateutil import parser as dateparser
from .models import LineItem, ParsedInvoice
from .utils import clean_money, detect_currency

# --- Simple field extractors ---

def extract_invoice_number(text: str) -> Optional[str]:
    # Look for "Invoice No/Number/#: ABC123"
    patterns = [
        r"Invoice\s*(?:No\.?|Number|#)\s*[:\-]?\s*([A-Z0-9\-\/]+)",
        r"Inv(?:\.|oice)?\s*#\s*[:\-]?\s*([A-Z0-9\-\/]+)",
    ]
    for pat in patterns:
        m = re.search(pat, text, flags=re.IGNORECASE)
        if m:
            return m.group(1).strip()
    return None

def extract_invoice_date_iso(text: str) -> Optional[str]:
    # Prefer "Invoice Date", fall back to "Date"
    patterns = [
        r"(Invoice\s*Date|Issue\s*Date|Date)\s*[:\-]?\s*([A-Za-z]{3,9}\s+\d{1,2},?\s+\d{4}|\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4})"
    ]
    for pat in patterns:
        for m in re.finditer(pat, text, flags=re.IGNORECASE):
            try:
                dt = dateparser.parse(m.group(2), dayfirst=False, fuzzy=True)
                return dt.date().isoformat()
            except Exception:
                continue

    # If still nothing, try any date-looking token
    generic = r"(\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4})"
    mg = re.search(generic, text)
    if mg:
        try:
            dt = dateparser.parse(mg.group(1), dayfirst=False)
            return dt.date().isoformat()
        except Exception:
            return None
    return None

def extract_vendor(text: str) -> Optional[str]:
    # Heuristic: top section before "Bill To" / "Invoice"
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if not lines:
        return None

    # Prefer explicit labels
    for i, ln in enumerate(lines[:15]):
        m_from = re.search(r"^(From|Vendor|Seller)\s*[:\-]\s*(.+)$", ln, flags=re.IGNORECASE)
        if m_from:
            return m_from.group(2).strip()

    # Otherwise: take the first non-"invoice"/non-address line
    forbidden = ("invoice", "bill to", "ship to")
    for ln in lines[:10]:
        low = ln.lower()
        if any(k in low for k in forbidden):
            continue
        # Avoid pure address lines (too many digits / commas), very rough
        if len(re.findall(r"\d", ln)) > 6 and ln.count(",") >= 2:
            continue
        if len(ln) >= 2:
            return ln
    return lines[0] if lines else None

def extract_total_and_currency(text: str):
    # Search for a line like "Total: $1,234.56" or "Amount Due  ₹ 12,345.00"
    candidates = []
    pat = re.compile(r"(Grand\s*Total|Total\s*Due|Amount\s*Due|Total)\s*[:\-]?\s*([^\r\n]+)", re.IGNORECASE)
    for m in pat.finditer(text):
        candidates.append(m.group(2).strip())

    # Try last occurrence first (often the true grand total)
    for c in reversed(candidates):
        curr = detect_currency(c)
        amt = clean_money(c)
        if amt is not None:
            return amt, curr

    # Fallback: any money-looking number near the word "Total"
    for m in re.finditer(r"Total[^\r\n]{0,50}", text, flags=re.IGNORECASE):
        snippet = text[m.start():m.end()+50]
        amt = clean_money(snippet)
        if amt is not None:
            return amt, detect_currency(snippet)

    return None, detect_currency(text)

# --- Line item extraction (very simple heuristics) ---

LINE_ITEM_PATTERNS = [
    # qty  desc   unit   total
    re.compile(r"^\s*(\d+(?:\.\d+)?)\s+(.+?)\s+(\d+(?:[.,]\d{2})?)\s+(\d+(?:[.,]\d{2})?)\s*$"),
    # desc  qty   unit   total  (some invoices place description first)
    re.compile(r"^\s*(.+?)\s+(\d+(?:\.\d+)?)\s+(\d+(?:[.,]\d{2})?)\s+(\d+(?:[.,]\d{2})?)\s*$"),
]

def extract_line_items(text: str) -> List[LineItem]:
    items: List[LineItem] = []
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    # Try to find a header line to anchor around (Description, Qty, Unit Price, Amount)
    header_idx = None
    for i, ln in enumerate(lines):
        if all(k in ln.lower() for k in ["description", "qty"]) or \
           (("description" in ln.lower()) and ("amount" in ln.lower())):
            header_idx = i
            break

    search_lines = lines[header_idx+1:] if header_idx is not None else lines

    for ln in search_lines:
        # Skip obvious non-items
        if re.search(r"(subtotal|tax|total|amount due|grand total)", ln, flags=re.IGNORECASE):
            break
        matched = False
        for pat in LINE_ITEM_PATTERNS:
            m = pat.match(ln)
            if m:
                if pat.pattern.startswith(r"^\s*(\d"):
                    qty, desc, unit, total = m.groups()
                else:
                    desc, qty, unit, total = m.groups()
                items.append(LineItem(
                    description=desc.strip(),
                    quantity=float(qty),
                    unit_price=clean_money(unit),
                    line_total=clean_money(total)
                ))
                matched = True
                break
        if not matched:
            # As a fallback: description + a trailing money field
            maybe_amount = re.search(r"(.+?)\s+(\d+(?:[.,]\d{2}))\s*$", ln)
            if maybe_amount:
                desc = maybe_amount.group(1).strip()
                amt = clean_money(maybe_amount.group(2))
                if amt is not None and desc:
                    items.append(LineItem(description=desc, line_total=amt))
    return items

# --- Main parse function ---

def parse_invoice(text: str) -> ParsedInvoice:
    vendor = extract_vendor(text)
    inv_no = extract_invoice_number(text)
    inv_date = extract_invoice_date_iso(text)
    total, currency = extract_total_and_currency(text)
    items = extract_line_items(text)

    return ParsedInvoice(
        vendor=vendor,
        invoice_number=inv_no,
        invoice_date_iso=inv_date,
        total=total,
        currency=currency,
        line_items=items
    )
