import os
import shutil
from uuid import uuid4
from typing import Dict, Any
from fastapi import FastAPI, UploadFile, File, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware

from .ocr import extract_text_from_path
from .parser import parse_invoice
from .models import InvoiceData

BASE_DIR = os.path.dirname(__file__)
UPLOAD_DIR = os.path.join(BASE_DIR, "..", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = FastAPI(title="InvoiceIntel – Invoice Data Extractor")

# CORS for the simple front-end
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static and templates
static_dir = os.path.join(BASE_DIR, "static")
templates_dir = os.path.join(BASE_DIR, "templates")
app.mount("/static", StaticFiles(directory=static_dir), name="static")
templates = Jinja2Templates(directory=templates_dir)

# Simple in-memory store
DB: Dict[str, Dict[str, Any]] = {}

@app.get("/")
def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/invoices")
async def upload_invoice(file: UploadFile = File(...)):
    name = file.filename or "uploaded"
    ext = name.lower().split(".")[-1]
    if ext not in {"pdf", "png", "jpg", "jpeg", "tiff", "bmp", "webp"}:
        raise HTTPException(status_code=400, detail="Only PDFs and images are supported.")

    inv_id = str(uuid4())
    saved_path = os.path.join(UPLOAD_DIR, f"{inv_id}.{ext}")
    with open(saved_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    text, ocr_used, meta = extract_text_from_path(saved_path)
    parsed = parse_invoice(text)

    data = InvoiceData(
        id=inv_id,
        source_filename=name,
        ocr_used=ocr_used,
        meta=meta,
        raw_text_preview=(text[:2000] if text else ""),
        **parsed.model_dump()
    ).model_dump()

    DB[inv_id] = data
    return JSONResponse(data)

@app.get("/invoices/{inv_id}")
def get_invoice(inv_id: str):
    data = DB.get(inv_id)
    if not data:
        raise HTTPException(status_code=404, detail="Invoice not found.")
    return data

@app.post("/accounting/entries")
def push_to_accounting(payload: Dict[str, Any]):
    # Mock integration: pretend we posted to an external accounting system
    # Echo back an "entry_id" for demo purposes.
    entry_id = str(uuid4())[:8]
    return {"status": "posted", "entry_id": entry_id, "received": payload}
