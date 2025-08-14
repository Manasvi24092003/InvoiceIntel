import os
import pytest
from PIL import Image, ImageDraw, ImageFont
import pytesseract

# Skip if Tesseract not available
TESS = getattr(pytesseract.pytesseract, "tesseract_cmd", None)
if not TESS or (TESS and not os.path.exists(TESS)):
    # Some installs use PATH; try a quick run
    try:
        pytesseract.get_tesseract_version()
        HAVE_TESS = True
    except Exception:
        HAVE_TESS = False
else:
    HAVE_TESS = True

pytestmark = pytest.mark.skipif(not HAVE_TESS, reason="Tesseract not available")

def test_ocr_basic():
    img = Image.new("RGB", (600, 200), "white")
    d = ImageDraw.Draw(img)
    text = "Invoice # ABC123"
    d.text((10, 80), text, fill="black")
    ocr = pytesseract.image_to_string(img)
    assert "ABC123" in ocr
