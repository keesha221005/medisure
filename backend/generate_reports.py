"""Generate synthetic lab reports (PDF) with matching answer files (JSON).

All names, values and reference ranges are made up for software testing.
"""
import json
import random
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "data" / "reports"
TRUTH = ROOT / "data" / "ground_truth"

# key: (names used by layouts 1-3, unit, low, high, decimals, reference text)
TESTS = {
    "hemoglobin": (("Hemoglobin", "Haemoglobin", "Hb"), "g/dL", 9.0, 18.0, 1, "12.0 - 17.0"),
    "total_cholesterol": (("Total Cholesterol", "Cholesterol, Total", "S. Cholesterol"), "mg/dL", 130, 290, 0, "< 200"),
    "hdl": (("HDL Cholesterol", "HDL", "HDL-C"), "mg/dL", 28, 75, 0, "> 40"),
    "ldl": (("LDL Cholesterol", "LDL", "LDL-C"), "mg/dL", 60, 200, 0, "< 100"),
    "fasting_glucose": (("Fasting Glucose", "Glucose (Fasting)", "FBS"), "mg/dL", 70, 180, 0, "70 - 99"),
    "hba1c": (("HbA1c", "Glycated Hemoglobin", "Glycosylated Hb (HbA1c)"), "%", 4.5, 9.5, 1, "4.0 - 5.6"),
    "creatinine": (("Creatinine", "Serum Creatinine", "S. Creatinine"), "mg/dL", 0.5, 2.0, 2, "0.60 - 1.30"),
    "alt": (("ALT", "ALT (SGPT)", "SGPT"), "U/L", 10, 110, 0, "7 - 56"),
}


def make_values(rng):
    """Pick random values; drop up to two tests so some are missing."""
    keys = list(TESTS)
    for key in rng.sample(keys, rng.randint(0, 2)):
        keys.remove(key)
    values = {}
    for key in keys:
        _, _, low, high, decimals, _ = TESTS[key]
        value = round(rng.uniform(low, high), decimals)
        values[key] = f"{value:.{decimals}f}"
    return values


def draw(path, layout, patient, date, values):
    pdf = canvas.Canvas(str(path), pagesize=A4, invariant=1)
    titles = ["Sample Diagnostics", "Demo Path Labs", "Test Health Centre"]
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(50, 800, titles[layout])
    pdf.setFont("Helvetica", 9)
    pdf.drawString(50, 784, "SYNTHETIC REPORT - NOT A REAL PATIENT")
    pdf.setFont("Helvetica", 11)
    pdf.drawString(50, 755, f"Patient: {patient}")
    pdf.drawString(380, 755, f"Date: {date}")

    y = 715
    if layout == 0:
        headers, xs = ["Test", "Result", "Unit", "Reference"], [50, 250, 340, 430]
    elif layout == 2:
        headers, xs = ["Investigation", "Reference", "Unit", "Observed"], [50, 260, 380, 470]
    if layout != 1:
        pdf.setFont("Helvetica-Bold", 11)
        for x, header in zip(xs, headers):
            pdf.drawString(x, y, header)
        y -= 22
    pdf.setFont("Helvetica", 11)

    for key, value in values.items():
        names, unit, *_, ref = TESTS[key]
        name = names[layout]
        if layout == 0:
            row = [name, value, unit, ref]
            for x, cell in zip(xs, row):
                pdf.drawString(x, y, cell)
        elif layout == 1:
            pdf.drawString(50, y, f"{name}: {value} {unit}   (Ref: {ref})")
        else:
            row = [name, ref, unit, value]
            for x, cell in zip(xs, row):
                pdf.drawString(x, y, cell)
        y -= 22
    pdf.save()


def main(count=20, seed=42):
    rng = random.Random(seed)
    REPORTS.mkdir(parents=True, exist_ok=True)
    TRUTH.mkdir(parents=True, exist_ok=True)
    for i in range(1, count + 1):
        layout = (i - 1) % 3
        name = f"report_{i:02d}"
        patient = f"Test Patient {i:02d}"
        date = f"2026-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"
        values = make_values(rng)
        draw(REPORTS / f"{name}.pdf", layout, patient, date, values)
        truth = {
            "layout": layout + 1,
            "test_date": date,
            "results": {
                key: {"value": float(v), "unit": TESTS[key][1], "reference": TESTS[key][5]}
                for key, v in values.items()
            },
        }
        (TRUTH / f"{name}.json").write_text(json.dumps(truth, indent=2), encoding="utf-8")
    print(f"Created {count} reports in {REPORTS}")


if __name__ == "__main__":
    main()