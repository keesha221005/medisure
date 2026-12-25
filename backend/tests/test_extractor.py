import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.extractor import parse_row  # noqa: E402
from evaluate import evaluate  # noqa: E402


def make_row(text):
    """Build fake PyMuPDF words for one line of text."""
    return [(i * 50, 100, i * 50 + 40, 112, word) for i, word in enumerate(text.split())]


def test_all_sample_reports_are_extracted():
    scores, errors = evaluate()
    assert scores, "No test data found"
    assert errors == []


def test_glycated_hemoglobin_is_not_hemoglobin():
    key, data = parse_row(make_row("Glycated Hemoglobin: 5.6 % (Ref: 4.0 - 5.6)"))
    assert key == "hba1c"
    assert data["value"] == 5.6


def test_reference_before_result():
    key, data = parse_row(make_row("FBS 70 - 99 mg/dL 107"))
    assert key == "fasting_glucose"
    assert data["value"] == 107


def test_missing_result_is_not_guessed():
    assert parse_row(make_row("LDL < 100 mg/dL")) is None


def test_two_possible_values_are_not_guessed():
    assert parse_row(make_row("ALT 40 45 U/L 7 - 56")) is None


def test_ocr_misreading_of_hba1c_and_joined_range():
    key, data = parse_row(make_row("HbAic 7.2 % 4.0-5.6"))
    assert key == "hba1c"
    assert data["value"] == 7.2
    assert data["reference"] == "4.0 - 5.6"


def test_ocr_damaged_rows():
    rows = [
        "Glycosylated Hb (HbA1c) 4.0-5.6 % 5.0",
        "Glycosylated Hb (HbA1c) 4.0 -5.6 % 9.0",
        "HbAi1c 8.6 % 4.0-5.6",
        "Glycated Hemoglobin: 7.8% (Ref: 4.0 - 5.6)",
    ]
    for text, value in zip(rows, [5.0, 9.0, 8.6, 7.8]):
        key, data = parse_row(make_row(text))
        assert (key, data["value"], data["reference"]) == ("hba1c", value, "4.0 - 5.6")


def test_lost_dash_and_unit_letter():
    _, data = parse_row(make_row("Hemoglobin 15.6 g/dL 12.0 17.0"))
    assert (data["value"], data["reference"]) == (15.6, "12.0 - 17.0")
    _, data = parse_row(make_row("Hb 12.0 - 17.0 g/d 15.6"))
    assert data["unit"] == "g/dL"


def test_lost_dash_and_unit_together_is_not_guessed():
    assert parse_row(make_row("Hemoglobin 11.4 12.0 17.0")) is None