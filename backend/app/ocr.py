"""Read words from scanned pages with Tesseract."""
import math
import os
from pathlib import Path

import numpy as np
import pytesseract
from PIL import Image

WINDOWS_PATH = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
if os.environ.get("TESSERACT_CMD"):
    pytesseract.pytesseract.tesseract_cmd = os.environ["TESSERACT_CMD"]
elif WINDOWS_PATH.exists():
    pytesseract.pytesseract.tesseract_cmd = str(WINDOWS_PATH)

DPI = 300
MAX_SIDE = 4000  # pixels; stops a huge page from using all the memory


def skew_angle(image):
    """Find the rotation that makes text lines most horizontal."""
    small = image.copy()
    small.thumbnail((1000, 1000))
    ink = small.point(lambda p: 255 if p < 160 else 0)

    def sharpness(angle):
        rows = np.asarray(ink.rotate(angle, resample=Image.BILINEAR), dtype=float).sum(axis=1)
        return float((np.diff(rows) ** 2).sum())

    return max((a / 4 for a in range(-12, 13)), key=sharpness)  # -3 to +3 degrees


def ocr_words(page):
    """Return PyMuPDF-style words plus a confidence: (x0, y0, x1, y1, text, confidence)."""
    scale = min(DPI / 72, MAX_SIDE / max(page.rect.width, page.rect.height))
    pix = page.get_pixmap(matrix=(scale, 0, 0, scale, 0, 0), colorspace="gray", alpha=False)
    image = Image.frombytes("L", (pix.width, pix.height), pix.samples)
    angle = skew_angle(image)
    straight = image.rotate(angle, resample=Image.BICUBIC, fillcolor=255)
    data = pytesseract.image_to_data(
        straight, config="--psm 6", output_type=pytesseract.Output.DICT, timeout=60
    )
    words = []
    for i, text in enumerate(data["text"]):
        if not text.strip():
            continue
        x0, y0 = data["left"][i] / scale, data["top"][i] / scale
        x1 = x0 + data["width"][i] / scale
        y1 = y0 + data["height"][i] / scale
        words.append((x0, y0, x1, y1, text.strip(), float(data["conf"][i])))
    return words, angle


def to_page_position(box, angle, page):
    """Move a box from the straightened image back onto the original page."""
    cx, cy = page.rect.width / 2, page.rect.height / 2
    radians = math.radians(angle)
    x, y = (box[0] + box[2]) / 2 - cx, (box[1] + box[3]) / 2 - cy
    new_x = cx + x * math.cos(radians) - y * math.sin(radians)
    new_y = cy + x * math.sin(radians) + y * math.cos(radians)
    half_w, half_h = (box[2] - box[0]) / 2, (box[3] - box[1]) / 2
    return [round(new_x - half_w), round(new_y - half_h), round(new_x + half_w), round(new_y + half_h)]