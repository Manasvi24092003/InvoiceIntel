# InvoiceIntel – Invoice Data Extractor

A small FastAPI app that ingests invoice PDFs/images, extracts key fields with OCR + regex parsing, and shows results in a web UI. Includes a mock accounting endpoint and basic tests.

## Features
- **Upload endpoint**: `POST /invoices` (multipart file)
- **OCR & parsing**: pdfplumber text layer → fallback to pdf2image + Tesseract OCR → regex/heuristics to extract fields
- **Display API**: `GET /invoices/{id}`
- **Mock accounting**: `POST /accounting/entries`
- **Web UI**: `GET /` to upload, view fields, and push to accounting
- **Tests**: parser test + OCR smoke test

## Prerequisites
- Tesseract OCR
- Poppler (if you need to OCR scanned PDFs)

### Install
- **Windows**: Tesseract (UB Mannheim build), set `TESSERACT_CMD` if not on PATH. Optional: set `POPPLER_PATH` for pdf2image.
- **macOS**: `brew install tesseract poppler`
- **Ubuntu/Debian**: `sudo apt-get install -y tesseract-ocr poppler-utils`

## Run
```bash
python -m venv .venv
# activate venv...
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
