
from pathlib import Path
import csv

from sqlalchemy import select, func

from app.database import SessionLocal
from app.models import (
    Equipment,
    Document,
    Page,
    LogEntry,
    Measurement,
)


BASE_DIR = Path(__file__).resolve().parent.parent

GROUND_TRUTH_FILE = (
    BASE_DIR / "data/synthetic/logintel_ocr_ground_truth.csv"
)

REVIEW_FILE = (
    BASE_DIR
    / "data/processed/ocr/document_2/evaluation/"
    / "ocr_review_queue.csv"
)


with SessionLocal() as db:
    equipment = db.scalar(
        select(Equipment).where(
            Equipment.serial_number == "20JA0950"
        )
    )

    document = db.get(Document, 2)

    if equipment is None or document is None:
        raise ValueError("Real equipment or document not found.")

    page = db.scalar(
        select(Page).where(
            Page.document_id == document.id,
            Page.page_number == 1,
        )
    )

    entries = db.scalars(
        select(LogEntry).where(
            LogEntry.page_id == page.id,
            LogEntry.equipment_id == equipment.id,
        )
    ).all()

    measurement_count = db.scalar(
        select(func.count())
        .select_from(Measurement)
        .join(LogEntry)
        .where(LogEntry.page_id == page.id)
    )

    print("\nDATABASE VERIFICATION")
    print("=" * 45)
    print("Equipment:", equipment.serial_number)
    print("Document:", document.original_filename)
    print("Page ID:", page.id)
    print("Dated log entries:", len(entries))
    print("Measurements:", measurement_count)

    print("\nREADINGS BY DATE")

    for entry in sorted(entries, key=lambda x: x.entry_date):
        print(
            entry.entry_date,
            "->",
            len(entry.measurements),
            "measurements",
        )

    # Compare stored OCR predictions with the source CSV.
    with GROUND_TRUTH_FILE.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        reference_rows = list(csv.DictReader(file))

    with (
        BASE_DIR
        / "data/processed/ocr/document_2/evaluation/"
        / "easyocr_confidence_evaluation.csv"
    ).open("r", encoding="utf-8-sig", newline="") as file:
        ocr_rows = list(csv.DictReader(file))

    ocr_lookup = {
        (row["parameter"], row["reading_date"]): row
        for row in ocr_rows
    }

    errors = []

    for entry in entries:
        for measurement in entry.measurements:
            key = (
                measurement.parameter_code,
                entry.entry_date.isoformat(),
            )

            source = ocr_lookup.get(key)

            if source is None:
                errors.append(f"Missing OCR source: {key}")
                continue

            if measurement.raw_transcription != source["prediction"]:
                errors.append(f"Raw OCR mismatch: {key}")

            if measurement.confidence is None:
                errors.append(f"Missing confidence: {key}")

    # Verify the two-item review queue.
    with REVIEW_FILE.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        review_rows = list(csv.DictReader(file))

    print("\nReview queue entries:", len(review_rows))

    for row in review_rows:
        print(
            row["parameter_code"],
            row["reading_date"],
            row["ocr_prediction"],
            "->",
            row["verified_value"],
        )

    assert len(entries) == 6, "Expected six dated log entries."
    assert measurement_count == 30, "Expected 30 measurements."
    assert len(review_rows) == 2, "Expected two review items."
    assert not errors, "\n".join(errors)

    print("\nALL DATABASE VERIFICATION CHECKS PASSED.")
