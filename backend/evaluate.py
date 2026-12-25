"""Compare extractor output with the answer files and print accuracy per field."""
import json
import sys
from collections import defaultdict
from pathlib import Path

from app.extractor import extract

DATA = Path(__file__).resolve().parents[1] / "data"


def evaluate(data_dir=DATA, folder="reports"):
    """Return (scores, errors). scores maps test key to [correct, total]."""
    scores = defaultdict(lambda: [0, 0])
    errors = []
    for truth_file in sorted((data_dir / "ground_truth").glob("*.json")):
        expected = json.loads(truth_file.read_text(encoding="utf-8"))["results"]
        actual = extract(data_dir / folder / f"{truth_file.stem}.pdf")
        for key, want in expected.items():
            got = actual.get(key, {})
            correct = all(got.get(f) == want[f] for f in ("value", "unit", "reference"))
            scores[key][0] += correct
            scores[key][1] += 1
            if not correct:
                errors.append(f"{truth_file.stem} {key}: expected {want}, got {got or 'nothing'}")
        for key in set(actual) - set(expected):
            errors.append(f"{truth_file.stem} {key}: extracted but not in the report")
    return dict(scores), errors


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else "reports"
    scores, errors = evaluate(folder=folder)
    if not scores:
        raise SystemExit("No answer files found. Run generate_reports.py first.")
    for key, (correct, total) in sorted(scores.items()):
        print(f"{key:20} {correct:3}/{total:<3} {correct / total:.1%}")
    correct = sum(c for c, _ in scores.values())
    total = sum(t for _, t in scores.values())
    print(f"{'OVERALL':20} {correct:3}/{total:<3} {correct / total:.1%}")
    print(f"Problems: {len(errors)}")
    for error in errors:
        print("  " + error)


if __name__ == "__main__":
    main()