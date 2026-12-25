"""Extract lab values from PDF reports. Pages without text are read with OCR."""
import json
import re
import sys

import pymupdf

from app.ocr import ocr_words, to_page_position

ALIASES = {
    "hemoglobin": ["Hemoglobin", "Haemoglobin", "Hb"],
    "total_cholesterol": ["Total Cholesterol", "Cholesterol, Total", "S. Cholesterol"],
    "hdl": ["HDL Cholesterol", "HDL", "HDL-C"],
    "ldl": ["LDL Cholesterol", "LDL", "LDL-C"],
    "fasting_glucose": ["Fasting Glucose", "Glucose (Fasting)", "FBS"],
    "hba1c": ["HbA1c", "Glycated Hemoglobin", "Glycosylated Hb (HbA1c)"],
    "creatinine": ["Creatinine", "Serum Creatinine", "S. Creatinine"],
    "alt": ["ALT", "ALT (SGPT)", "SGPT"],
}
UNITS = {"g/dl": "g/dL", "mg/dl": "mg/dL", "%": "%", "u/l": "U/L"}
NUMBER = re.compile(r"^\d+(\.\d+)?$")
JOINED_RANGE = re.compile(r"^(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)\)?$")
# Spellings that OCR produces when it misreads a name or a unit.
HBA1C_MISREAD = re.compile(r"^(\(?)hba[il1]{1,2}c(\)?)$")
UNIT_MISREADS = {"g/d": "g/dL"}
VALUE_WITH_PERCENT = re.compile(r"^(\d+(?:\.\d+)?)%$")


def group_rows(words, tolerance):
    """Group words that sit on the same horizontal line, ordered left to right."""
    rows = []
    for word in sorted(words, key=lambda w: (w[1], w[0])):
        if rows and abs(word[1] - rows[-1][0][1]) <= tolerance:
            rows[-1].append(word)
        else:
            rows.append([word])
    return [sorted(row, key=lambda w: w[0]) for row in rows]


def match_name(texts):
    """Return (test key, number of words used) if the row starts with a test name."""
    cleaned = [t.rstrip(":").lower() for t in texts]
    cleaned = [HBA1C_MISREAD.sub(r"\1hba1c\2", t) for t in cleaned]
    best = None
    for key, names in ALIASES.items():
        for name in names:
            parts = name.lower().split()
            size = len(parts)
            if cleaned[:size] != parts or len(texts) <= size:
                continue
            following = texts[size]
            # The name must be followed by data, not by more name words.
            if not (NUMBER.match(following) or JOINED_RANGE.match(following) or following in ("<", ">")):
                continue
            if best is None or size > best[1]:
                best = (key, size)
    return best


def split_reference(texts):
    """Find the reference range. Return (text, indexes of the words it uses)."""
    for i, token in enumerate(texts):
        joined = JOINED_RANGE.match(token)
        if joined:
            return f"{joined[1]} - {joined[2]}", {i}
        chunk = [t.rstrip(")") for t in texts[i:i + 3]]
        # "4.0 -5.6": the dash stuck to the second number.
        if len(chunk) > 1 and NUMBER.match(chunk[0]) and chunk[1].startswith("-") and NUMBER.match(chunk[1][1:]):
            return f"{chunk[0]} - {chunk[1][1:]}", {i, i + 1}
        if len(chunk) == 3 and chunk[1] == "-" and NUMBER.match(chunk[0]) and NUMBER.match(chunk[2]):
            return f"{chunk[0]} - {chunk[2]}", {i, i + 1, i + 2}
        if token in ("<", ">") and len(chunk) > 1 and NUMBER.match(chunk[1]):
            return f"{token} {chunk[1]}", {i, i + 1}
    return range_without_dash(texts)


def range_without_dash(texts):
    """OCR sometimes drops the dash. Accept only if the row is unambiguous."""
    numbers = [i for i, t in enumerate(texts) if NUMBER.match(t)]
    pairs = [(a, b) for a, b in zip(numbers, numbers[1:]) if b == a + 1]
    if len(numbers) == 3 and len(pairs) == 1:
        low, high = (texts[i] for i in pairs[0])
        if float(low) < float(high):
            return f"{low} - {high}", set(pairs[0])
    return None, set()


def split_percent(row):
    """Turn a joined "7.8%" into two words."""
    words = []
    for word in row:
        joined = VALUE_WITH_PERCENT.match(word[4])
        if joined:
            words += [(*word[:4], joined[1], *word[5:]), (*word[:4], "%", *word[5:])]
        else:
            words.append(word)
    return words


def parse_row(row):
    row = split_percent(row)
    texts = [w[4] for w in row]
    found = match_name(texts)
    if not found:
        return None
    key, size = found
    rest = row[size:]
    rest_texts = [w[4] for w in rest]
    reference, used = split_reference(rest_texts)
    numbers = [w for i, w in enumerate(rest) if i not in used and NUMBER.match(w[4])]
    if len(numbers) != 1:  # ambiguous or missing: do not guess
        return None
    value = numbers[0]
    units = [UNIT_MISREADS.get(t.lower(), t) for t in rest_texts]
    unit = next((UNITS[u.lower()] for u in units if u.lower() in UNITS), None)
    return key, {
        "value": float(value[4]),
        "unit": unit,
        "reference": reference,
        "bbox": [round(c) for c in value[:4]],
        # OCR words have 6 fields, the last being Tesseract's confidence (0-100).
        "confidence": value[5] if len(value) == 6 else None,
    }


def open_pdf(source):
    """Open a PDF from a file path or from bytes already in memory."""
    if isinstance(source, bytes):
        return pymupdf.open(stream=source, filetype="pdf")
    return pymupdf.open(source)


def extract(source):
    results = {}
    with open_pdf(source) as doc:
        for page_number, page in enumerate(doc, start=1):
            words = page.get_text("words")
            scanned = not words
            if scanned:
                words, angle = ocr_words(page)
            # OCR boxes are less regular than real text, so allow more wobble.
            for row in group_rows(words, tolerance=6 if scanned else 3):
                parsed = parse_row(row)
                if not parsed:
                    continue
                key, data = parsed
                data["page"] = page_number
                data["method"] = "ocr" if scanned else "text"
                if scanned:
                    data["bbox"] = to_page_position(data["bbox"], angle, page)
                results.setdefault(key, data)
    return results


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python extractor.py <report.pdf>")
    print(json.dumps(extract(sys.argv[1]), indent=2))