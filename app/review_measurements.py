
from pathlib import Path
import csv
from datetime import date
from decimal import Decimal, InvalidOperation

from sqlalchemy import select

from app.database import SessionLocal
from app.models import (
    Document,
    Page,
    Equipment,
    LogEntry,
    Measurement,
    Review,
    AuditEvent,
)


BASE_DIR = Path(__file__).resolve().parent.parent

REVIEW_QUEUE_FILE = (
    BASE_DIR
    / "data/processed/ocr/document_2/evaluation/"
    / "ocr_review_queue.csv"
)

DOCUMENT_ID = 2
SERIAL_NUMBER = "20JA0950"


def load_review_queue() -> list[dict]:
    if not REVIEW_QUEUE_FILE.exists():
        raise FileNotFoundError(
            f"Review queue not found: {REVIEW_QUEUE_FILE}"
        )

    with REVIEW_QUEUE_FILE.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        return list(csv.DictReader(file))


def review_measurements() -> None:
    queue = load_review_queue()

    if not queue:
        print("No measurements require review.")
        return

    reviewer = input("Enter reviewer name or identifier: ").strip()

    if not reviewer:
        raise ValueError("Reviewer identification is required.")

    approved = 0
    skipped = 0

    with SessionLocal() as db:
        try:
            document = db.get(Document, DOCUMENT_ID)

            if document is None:
                raise ValueError("Document not found.")

            equipment = db.scalar(
                select(Equipment).where(
                    Equipment.serial_number == SERIAL_NUMBER
                )
            )

            if equipment is None:
                raise ValueError("Equipment not found.")

            page = db.scalar(
                select(Page).where(
                    Page.document_id == DOCUMENT_ID,
                    Page.page_number == 1,
                )
            )

            if page is None:
                raise ValueError("Document page not found.")

            for item in queue:
                parameter_code = item["parameter_code"]
                reading_date = date.fromisoformat(
                    item["reading_date"]
                )

                ocr_value = item["ocr_prediction"].strip()
                corrected_value = item["verified_value"].strip()

                try:
                    corrected_decimal = Decimal(corrected_value)
                    ocr_decimal = Decimal(ocr_value)
                except InvalidOperation as error:
                    raise ValueError(
                        f"Invalid numeric review value: {item}"
                    ) from error

                measurement = db.scalar(
                    select(Measurement)
                    .join(LogEntry)
                    .where(
                        LogEntry.page_id == page.id,
                        LogEntry.equipment_id == equipment.id,
                        LogEntry.entry_date == reading_date,
                        Measurement.parameter_code == parameter_code,
                    )
                )

                if measurement is None:
                    raise ValueError(
                        f"Measurement not found: "
                        f"{parameter_code}, {reading_date}"
                    )

                if measurement.raw_transcription != ocr_value:
                    raise ValueError(
                        f"Original OCR transcription changed for "
                        f"{parameter_code}, {reading_date}."
                    )

                existing_review = db.scalar(
                    select(Review).where(
                        Review.table_name == "measurements",
                        Review.record_id == measurement.id,
                        Review.field_name == "numeric_value",
                        Review.corrected_value == corrected_value,
                    )
                )

                # Safe handling when this script is run again.
                if existing_review is not None:
                    if (
                        measurement.numeric_value == corrected_decimal
                        and measurement.cleaned_text == corrected_value
                    ):
                        print(
                            f"\nAlready reviewed: "
                            f"{parameter_code} on {reading_date}"
                        )
                        skipped += 1
                        continue

                    raise ValueError(
                        "An existing review conflicts with "
                        "the current measurement."
                    )

                # Ensure the database still contains the OCR value.
                if measurement.numeric_value != ocr_decimal:
                    raise ValueError(
                        f"Unexpected existing numeric value for "
                        f"{parameter_code}, {reading_date}."
                    )

                print("\n" + "=" * 50)
                print("MEASUREMENT REVIEW")
                print("=" * 50)
                print("Parameter:", parameter_code)
                print("Date:", reading_date)
                print("Original OCR:", ocr_value)
                print("Verified value:", corrected_value)
                print("Confidence:", measurement.confidence)

                decision = input(
                    "Approve this correction? (yes/no): "
                ).strip().lower()

                if decision not in ("yes", "y"):
                    print("Correction not applied.")
                    skipped += 1
                    continue

                reason = (
                    "Corrected against the human-verified "
                    "reference reading."
                )

                before_data = {
                    "raw_transcription": measurement.raw_transcription,
                    "cleaned_text": measurement.cleaned_text,
                    "numeric_value": str(measurement.numeric_value),
                }

                # Preserve original OCR transcription.
                # Update only the accepted structured value.
                measurement.cleaned_text = corrected_value
                measurement.numeric_value = corrected_decimal

                after_data = {
                    "raw_transcription": measurement.raw_transcription,
                    "cleaned_text": measurement.cleaned_text,
                    "numeric_value": str(measurement.numeric_value),
                }

                db.add(
                    Review(
                        table_name="measurements",
                        record_id=measurement.id,
                        field_name="numeric_value",
                        original_value=ocr_value,
                        corrected_value=corrected_value,
                        reviewer=reviewer,
                        reason=reason,
                    )
                )

                db.add(
                    AuditEvent(
                        entity_type="Measurement",
                        entity_id=measurement.id,
                        action="human_correction",
                        actor=reviewer,
                        before_data=before_data,
                        after_data=after_data,
                    )
                )

                approved += 1

            db.commit()

            print("\nREVIEW SUMMARY")
            print("=" * 40)
            print("Approved corrections:", approved)
            print("Skipped:", skipped)
            print("Reviewer:", reviewer)
            print("Changes committed successfully.")

        except Exception:
            db.rollback()
            raise


if __name__ == "__main__":
    review_measurements()
