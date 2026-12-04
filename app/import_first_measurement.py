
from pathlib import Path
import csv
from datetime import date
from decimal import Decimal

from sqlalchemy import select

from app.database import SessionLocal
from app.models import (
    Document,
    Page,
    Logbook,
    Equipment,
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

DOCUMENT_ID = 2
PAGE_NUMBER = 1

TARGET_PARAMETER = "D16"
TARGET_DATE = "2024-11-20"


def read_csv(path: Path) -> list[dict]:
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        return list(csv.DictReader(file))


def find_unique_row(
    rows: list[dict],
    parameter: str,
    reading_date: str,
) -> dict:
    matches = [
        row for row in rows
        if row["parameter"] == parameter
        and row["reading_date"] == reading_date
    ]

    if len(matches) != 1:
        raise ValueError(
            f"Expected one OCR row for {parameter} "
            f"on {reading_date}, found {len(matches)}."
        )

    return matches[0]


def import_first_measurement() -> None:
    ocr_rows = read_csv(OCR_FILE)
    reference_rows = read_csv(GROUND_TRUTH_FILE)

    # Get the actual OCR prediction.
    ocr_row = find_unique_row(
        ocr_rows,
        TARGET_PARAMETER,
        TARGET_DATE,
    )

    raw_prediction = ocr_row["prediction"].strip()

    if not raw_prediction:
        raise ValueError("OCR prediction is empty.")

    confidence = Decimal(ocr_row["average_confidence"])

    if not Decimal("0") <= confidence <= Decimal("1"):
        raise ValueError("OCR confidence must be between 0 and 1.")

    # Get source metadata from the human-verified reference.
    reference_matches = [
        row for row in reference_rows
        if row["parameter_code"] == TARGET_PARAMETER
        and row["reading_date"] == TARGET_DATE
        and row["document_id"] == str(DOCUMENT_ID)
        and row["page_number"] == str(PAGE_NUMBER)
    ]

    if len(reference_matches) != 1:
        raise ValueError(
            "Could not identify one matching verified source row."
        )

    reference = reference_matches[0]

    if reference["verification_status"] != "human_verified":
        raise ValueError("Reference reading is not human verified.")

    if reference["equipment_serial_number"] != "20JA0950":
        raise ValueError("Equipment serial number does not match.")

    parameter = get_parameter(TARGET_PARAMETER)

    if parameter is None:
        raise ValueError(
            f"Unknown parameter code: {TARGET_PARAMETER}"
        )

    if reference["parameter_name"] != parameter["name"]:
        raise ValueError("Parameter name does not match registry.")

    if reference["unit"] != parameter["unit"]:
        raise ValueError("Parameter unit does not match registry.")

    # Convert the OCR result into a structured measurement.
    measurement_data = extract_measurement(
        parameter_code=TARGET_PARAMETER,
        raw_value=raw_prediction,
        confidence=confidence,
        source_location={
            "document_id": DOCUMENT_ID,
            "page_number": PAGE_NUMBER,
            "parameter_row": TARGET_PARAMETER,
            "reading_date": TARGET_DATE,
            "source_file": OCR_FILE.name,
            "ocr_engine": "EasyOCR",
            "detection_count": int(ocr_row["detection_count"]),
        },
    )

    with SessionLocal() as db:
        try:
            # Confirm the real document and logbook.
            document = db.get(Document, DOCUMENT_ID)

            if document is None:
                raise ValueError("Document not found.")

            logbook = db.get(Logbook, document.logbook_id)

            if (
                logbook is None
                or logbook.year != 2024
                or logbook.site != "VIJU INDUSTRIES LTD"
            ):
                raise ValueError("Document is linked to the wrong logbook.")

            # Confirm the real equipment.
            equipment = db.scalar(
                select(Equipment).where(
                    Equipment.serial_number == "20JA0950"
                )
            )

            if equipment is None:
                raise ValueError("Real compressor equipment not found.")

            # Find the correct page.
            page = db.scalar(
                select(Page).where(
                    Page.document_id == DOCUMENT_ID,
                    Page.page_number == PAGE_NUMBER,
                )
            )

            if page is None:
                raise ValueError("Document page not found.")

            # Find or create the dated log entry.
            entry_date = date.fromisoformat(TARGET_DATE)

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

            # Prevent duplicate measurements.
            existing = db.scalar(
                select(Measurement).where(
                    Measurement.log_entry_id == log_entry.id,
                    Measurement.parameter_code == TARGET_PARAMETER,
                )
            )

            if existing is not None:
                if (
                    existing.raw_transcription == raw_prediction
                    and existing.numeric_value
                    == measurement_data["numeric_value"]
                ):
                    print("This measurement already exists.")
                    db.rollback()
                    return

                raise ValueError(
                    "A different measurement already exists "
                    "for this parameter and date."
                )

            measurement = Measurement(
                log_entry_id=log_entry.id,
                **measurement_data,
            )

            db.add(measurement)
            db.commit()

            print("\nFIRST MEASUREMENT IMPORTED SUCCESSFULLY")
            print("----------------------------------------")
            print("Equipment:", equipment.serial_number)
            print("Document ID:", document.id)
            print("Page ID:", page.id)
            print("Log entry ID:", log_entry.id)
            print("Measurement ID:", measurement.id)
            print("Date:", log_entry.entry_date)
            print("Parameter:", measurement.parameter_code)
            print("Raw OCR:", measurement.raw_transcription)
            print("Cleaned text:", measurement.cleaned_text)
            print("Numeric value:", measurement.numeric_value)
            print("Unit:", measurement.unit)
            print("Confidence:", measurement.confidence)

        except Exception:
            db.rollback()
            raise


if __name__ == "__main__":
    import_first_measurement()
