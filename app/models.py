from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

class LineItem(BaseModel):
    description: str = Field(default="")
    quantity: Optional[float] = None
    unit_price: Optional[float] = None
    line_total: Optional[float] = None

class ParsedInvoice(BaseModel):
    vendor: Optional[str] = None
    invoice_number: Optional[str] = None
    invoice_date_iso: Optional[str] = None  # ISO date string (YYYY-MM-DD)
    total: Optional[float] = None
    currency: Optional[str] = None
    line_items: List[LineItem] = Field(default_factory=list)

class InvoiceData(ParsedInvoice):
    id: str
    source_filename: str
    ocr_used: bool = False
    meta: Dict[str, Any] = Field(default_factory=dict)
    raw_text_preview: str = ""
