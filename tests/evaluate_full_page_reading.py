"""
Measure how accurately the full-page pipeline reads the real
handwritten compressor sheet.

Compares the table rebuilt by LogIntel (read_document + structure)
with the 30 human-verified values in
data/synthetic/logintel_ocr_ground_truth.csv.

Rows are matched by parameter name (the printed names are read well;
the codes are not) and columns by date order (first date column =
2024-11-20).

Usage:
    python -m tests.evaluate_full_page_reading
"""

from __future__ import annotations

import csv
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path

from app.config import BASE_DIR
from app.document_reader import read_document
from app.structuring import structure_document

SHEET = BASE_DIR / "data/raw/originals/98db61805ee5f53a8096b98e77e195eca981713d6e99c9e3883b571f45decc94.jpeg"
GROUND_TRUTH = BASE_DIR / "data/synthetic/logintel_ocr_ground_truth.csv"
FIRST_DATE = date(2024, 11, 20)


def evaluate() -> dict:
    reading = read_document(SHEET, ".jpeg")
    table = structure_document(reading.lines)["tables"][0]
    columns = table["columns"]
    rows = table["rows"]

    # Date columns follow the "Unit" column.
    unit_index = next(i for i, c in enumerate(columns) if c.lower().startswith("unit"))
    first_value_column = unit_index + 1

    with GROUND_TRUTH.open(encoding="utf-8-sig") as file:
        truth = list(csv.DictReader(file))

    results = []
    for item in truth:
        name = item["parameter_name"].lower()
        # Name similarity, with the first word ("first", "second",
        # "oil" ...) required to agree, because rows differ mainly by it.
        def score(r, name=name):
            words = r[1].lower().split()
            same_start = bool(words) and words[0] == name.split()[0]
            return SequenceMatcher(None, name, r[1].lower()).ratio() + (1 if same_start else 0)
        row = max(rows, key=score)
        offset = (date.fromisoformat(item["reading_date"]) - FIRST_DATE).days
        read = row[first_value_column + offset] if first_value_column + offset < len(row) else ""
        results.append({
            "parameter": item["parameter_code"],
            "date": item["reading_date"],
            "expected": item["expected_value"],
            "read": read,
            "correct": read.strip() == item["expected_value"].strip(),
        })

    correct = sum(r["correct"] for r in results)
    return {"results": results, "correct": correct, "total": len(results)}


if __name__ == "__main__":
    outcome = evaluate()
    for r in outcome["results"]:
        mark = "OK " if r["correct"] else "XX "
        print(f"{mark}{r['parameter']} {r['date']}  expected {r['expected']:>4}  read {r['read']!r}")
    print(f"\nExact matches: {outcome['correct']} / {outcome['total']} "
          f"({outcome['correct'] / outcome['total']:.0%})")
