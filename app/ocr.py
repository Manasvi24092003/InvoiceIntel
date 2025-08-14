import os
from typing import Tuple, Dict, Any
from PIL import Image
import pytesseract

# Optional: allow Windows users to set paths via env vars
TESSERACT_CMD = os.environ.get("TESSERACT_CMD")
if TESSERACT_CMD and os.path.exists(TESSERACT_CMD):
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD

POPPLER_PATH = os.environ.get("POPPLER_PATH")  # for pdf2image on Windows

def _ocr_image(img: Image.Image) -> str:
    # Basic OCR config; you can tweak psm/oem if needed
    return pytesseract.image_to_string(img)

def extract_text_from_path(path: str) -> Tuple[str, bool, Dict[str, Any]]:
    """
    Returns: (text, ocr_used, meta)
    - text: extracted text
    - ocr_used: True if used Tesseract, False if pure text layer
    - meta: info about method/pages, etc.
    """
    ext = os.path.splitext(path)[1].lower()
    meta: Dict[str, Any] = {}
    if ext == ".pdf":
        # Try pdfplumber first (text layer)
        try:
            import pdfplumber
            text_chunks = []
            with pdfplumber.open(path) as pdf:
                page_count = len(pdf.pages)
                for p in pdf.pages:
                    txt = p.extract_text() or ""
                    if txt.strip():
                        text_chunks.append(txt)
            full_text = "\n".join(text_chunks).strip()
            if len(full_text) > 20:
                meta.update({"method": "pdfplumber", "pages": page_count})
                return full_text, False, meta
        except Exception as e:
            meta["pdfplumber_error"] = str(e)

        # Fallback: convert pages to images then OCR
        try:
            from pdf2image import convert_from_path
            images = convert_from_path(path, dpi=300, poppler_path=POPPLER_PATH)
            ocr_text = []
            for img in images:
                ocr_text.append(_ocr_image(img))
            meta.update({"method": "pdf2image+tesseract", "pages": len(images)})
            return "\n".join(ocr_text), True, meta
        except Exception as e:
            meta["pdf2image_error"] = str(e)
            # As a last resort, return empty
            return "", True, meta

    else:
        # Assume image
        try:
            img = Image.open(path)
            txt = _ocr_image(img)
            meta.update({"method": "image+tesseract", "mode": img.mode, "size": img.size})
            return txt, True, meta
        except Exception as e:
            meta["image_open_error"] = str(e)
            return "", True, meta
