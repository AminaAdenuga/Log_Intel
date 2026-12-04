
from pathlib import Path
import csv
from datetime import date
from decimal import Decimal

from sqlalchemy import select

from app.database import SessionLocal
from app.models import (
    Document,
    Page,
    Equipment,
    Logbook,
    LogEntry,
    Measurement,
)
from app.extraction import extract_measurement
from app.parameter_registry import get_parameter


BASE_DIR = Path(__file__).resolve().parent.parent

OCR_FILE = (
    BASE_DIR
    / "data/processed/ocr/document_2/evaluation/"
    / "easyocr_confidence_evaluation.csv"
)

GROUND_TRUTH_FILE = (
    BASE_DIR
    / "data/synthetic/logintel_ocr_ground_truth.csv"
)

REVIEW_QUEUE_FILE = (
    BASE_DIR
    / "data/processed/ocr/document_2/evaluation/"
    / "ocr_review_queue.csv"
)

DOCUMENT_ID = 2
PAGE_NUMBER = 1
SERIAL_NUMBER = "20JA0950"


def read_csv(path: Path) -> list[dict]:
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        return list(csv.DictReader(file))


def write_review_queue(rows: list[dict]) -> None:
    REVIEW_QUEUE_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    fieldnames = [
        "document_id",
        "page_number",
        "equipment_serial_number",
        "parameter_code",
        "parameter_name",
        "reading_date",
        "ocr_prediction",
        "verified_value",
        "ocr_confidence",
        "review_status",
    ]

    with REVIEW_QUEUE_FILE.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
        )

        writer.writeheader()
        writer.writerows(rows)


def import_all_measurements() -> None:
    ocr_rows = read_csv(OCR_FILE)
    reference_rows = read_csv(GROUND_TRUTH_FILE)

    if len(ocr_rows) != 30 or len(reference_rows) != 30:
        raise ValueError(
            "Expected exactly 30 OCR predictions "
            "and 30 verified reference readings."
        )

    ocr_lookup = {}

    for row in ocr_rows:
        key = (row["parameter"], row["reading_date"])

        if key in ocr_lookup:
            raise ValueError(f"Duplicate OCR row: {key}")

        ocr_lookup[key] = row

    review_queue = []
    inserted = 0
    skipped = 0
    correct = 0
    incorrect = 0

    with SessionLocal() as db:
        try:
            document = db.get(Document, DOCUMENT_ID)

            if document is None:
                raise ValueError("Real document not found.")

            logbook = db.get(Logbook, document.logbook_id)

            if (
                logbook is None
                or logbook.year != 2024
                or logbook.site != "VIJU INDUSTRIES LTD"
            ):
                raise ValueError("Incorrect logbook association.")

            page = db.scalar(
                select(Page).where(
                    Page.document_id == DOCUMENT_ID,
                    Page.page_number == PAGE_NUMBER,
                )
            )

            if page is None:
                raise ValueError("Document page not found.")

            equipment = db.scalar(
                select(Equipment).where(
                    Equipment.serial_number == SERIAL_NUMBER
                )
            )

            if equipment is None:
                raise ValueError("Real compressor not found.")

            seen_keys = set()

            for reference in reference_rows:
                parameter_code = reference["parameter_code"]
                reading_date = reference["reading_date"]

                key = (parameter_code, reading_date)

                if key in seen_keys:
                    raise ValueError(
                        f"Duplicate reference row: {key}"
                    )

                seen_keys.add(key)

                if (
                    reference["document_id"] != str(DOCUMENT_ID)
                    or reference["page_number"] != str(PAGE_NUMBER)
                    or reference["equipment_serial_number"]
                    != SERIAL_NUMBER
                    or reference["verification_status"]
                    != "human_verified"
                ):
                    raise ValueError(
                        f"Reference metadata mismatch: {key}"
                    )

                ocr_row = ocr_lookup.get(key)

                if ocr_row is None:
                    raise ValueError(
                        f"Missing OCR prediction: {key}"
                    )

                if (
                    ocr_row["expected"]
                    != reference["expected_value"]
                ):
                    raise ValueError(
                        f"Ground-truth disagreement: {key}"
                    )

                prediction = ocr_row["prediction"].strip()
                expected = reference["expected_value"].strip()

                parameter = get_parameter(parameter_code)

                if parameter is None:
                    raise ValueError(
                        f"Unknown parameter: {parameter_code}"
                    )

                if (
                    parameter["name"] != reference["parameter_name"]
                    or parameter["unit"] != reference["unit"]
                ):
                    raise ValueError(
                        f"Parameter registry mismatch: {key}"
                    )

                confidence = Decimal(
                    ocr_row["average_confidence"]
                )

                if not Decimal("0") <= confidence <= Decimal("1"):
                    raise ValueError(
                        f"Invalid OCR confidence: {key}"
                    )

                if prediction == expected:
                    correct += 1
                else:
                    incorrect += 1

                    review_queue.append({
                        "document_id": DOCUMENT_ID,
                        "page_number": PAGE_NUMBER,
                        "equipment_serial_number": SERIAL_NUMBER,
                        "parameter_code": parameter_code,
                        "parameter_name": parameter["name"],
                        "reading_date": reading_date,
                        "ocr_prediction": prediction,
                        "verified_value": expected,
                        "ocr_confidence": str(confidence),
                        "review_status": "requires_review",
                    })

                entry_date = date.fromisoformat(reading_date)

                log_entry = db.scalar(
                    select(LogEntry).where(
                        LogEntry.page_id == page.id,
                        LogEntry.equipment_id == equipment.id,
                        LogEntry.entry_date == entry_date,
                    )
                )

                if log_entry is None:
                    log_entry = LogEntry(
                        page_id=page.id,
                        equipment_id=equipment.id,
                        entry_date=entry_date,
                    )

                    db.add(log_entry)
                    db.flush()

                existing = db.scalar(
                    select(Measurement).where(
                        Measurement.log_entry_id == log_entry.id,
                        Measurement.parameter_code == parameter_code,
                    )
                )

                if existing is not None:
                    if (
                        existing.raw_transcription == prediction
                        and existing.numeric_value
                        == extract_measurement(
                            parameter_code,
                            prediction,
                        )["numeric_value"]
                    ):
                        skipped += 1
                        continue

                    raise ValueError(
                        f"Conflicting existing measurement: {key}"
                    )

                measurement_data = extract_measurement(
                    parameter_code=parameter_code,
                    raw_value=prediction,
                    confidence=confidence,
                    source_location={
                        "document_id": DOCUMENT_ID,
                        "page_number": PAGE_NUMBER,
                        "parameter_row": parameter_code,
                        "reading_date": reading_date,
                        "source_file": OCR_FILE.name,
                        "ocr_engine": "EasyOCR",
                        "detection_count": int(
                            ocr_row["detection_count"]
                        ),
                    },
                )

                db.add(
                    Measurement(
                        log_entry_id=log_entry.id,
                        **measurement_data,
                    )
                )

                inserted += 1

            db.commit()

        except Exception:
            db.rollback()
            raise

    write_review_queue(review_queue)

    print("\nLOGINTEL BULK IMPORT REPORT")
    print("=" * 45)
    print("OCR rows:", len(ocr_rows))
    print("Verified reference rows:", len(reference_rows))
    print("New measurements inserted:", inserted)
    print("Existing measurements skipped:", skipped)
    print("OCR predictions matching reference:", correct)
    print("OCR predictions requiring review:", incorrect)
    print("Review queue:", REVIEW_QUEUE_FILE)

    print("\nImport completed successfully.")


if __name__ == "__main__":
    import_all_measurements()
