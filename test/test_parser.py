import re
from app.parser import parse_invoice

SAMPLE_TEXT = """
ACME Corporation
123 Industrial Ave, Springfield
INVOICE
Invoice Number: INV-00987
Invoice Date: March 5, 2024

Bill To:
Contoso Ltd
1 Main Road

Description    Qty    Unit Price   Amount
Widget A       2      49.50        99.00
Widget B       1      199.00       199.00

Subtotal                     298.00
Tax                          29.80
Grand Total: $327.80
"""

def test_parse_invoice_core_fields():
    parsed = parse_invoice(SAMPLE_TEXT)
    assert parsed.vendor and "ACME" in parsed.vendor
    assert parsed.invoice_number == "INV-00987"
    assert parsed.invoice_date_iso == "2024-03-05"
    assert parsed.total and abs(parsed.total - 327.80) < 1e-3
    assert parsed.currency in ("USD", None)  # currency detection is heuristic

    # line items found
    assert len(parsed.line_items) >= 2
    assert any("Widget A" in li.description for li in parsed.line_items)
