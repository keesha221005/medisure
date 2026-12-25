"""Show how OCR reads the lines that are failing."""
import re
from pathlib import Path

import pymupdf

from app.extractor import group_rows
from app.ocr import ocr_words

SCANS = Path(__file__).resolve().parents[1] / "data" / "scanned"
WANTED = re.compile(r"hb|h[ae]mo|glyc|creat", re.IGNORECASE)

for number in (3, 4, 7, 8, 9, 12, 15, 16, 18):
    with pymupdf.open(SCANS / f"report_{number:02d}.pdf") as doc:
        words, _ = ocr_words(doc[0])
    print(f"--- report_{number:02d}")
    for row in group_rows(words, tolerance=6):
        texts = [w[4] for w in row]
        if WANTED.search(" ".join(texts)):
            print("  ", texts)