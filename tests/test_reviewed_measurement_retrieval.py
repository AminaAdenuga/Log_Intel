
from datetime import date
from decimal import Decimal

from sqlalchemy import select

from app.database import SessionLocal
from app.models import (
    Equipment,
    Document,
    Page,
    LogEntry,
    Measurement,
    Review,
)


TARGET_DATE = date(2024, 11, 21)
SERIAL_NUMBER = "20JA0950"


with SessionLocal() as db:
    equipment = db.scalar(
        select(Equipment).where(
            Equipment.serial_number == SERIAL_NUMBER
        )
    )

    if equipment is None:
        raise ValueError("Compressor not found.")

    document = db.scalar(
        select(Document).where(
            Document.id == 2,
            Document.logbook_id.is_not(None),
        )
    )

    if document is None:
        raise ValueError("Compressor document not found.")

    page = db.scalar(
        select(Page).where(
            Page.document_id == document.id,
            Page.page_number == 1,
        )
    )

    if page is None:
        raise ValueError("Document page not found.")

    entry = db.scalar(
        select(LogEntry).where(
            LogEntry.page_id == page.id,
            LogEntry.equipment_id == equipment.id,
            LogEntry.entry_date == TARGET_DATE,
        )
    )

    if entry is None:
        raise ValueError("Log entry not found.")

    measurements = db.scalars(
        select(Measurement)
        .where(Measurement.log_entry_id == entry.id)
        .order_by(Measurement.parameter_code)
    ).all()

    print("\nCOMPRESSOR DAILY READINGS")
    print("=" * 65)
    print("Equipment:", equipment.serial_number)
    print("Model:", equipment.model)
    print("Customer/site:", equipment.location)
    print("Date:", entry.entry_date)
    print("Source document:", document.original_filename)
    print("-" * 65)

    for measurement in measurements:
        review = db.scalar(
            select(Review)
            .where(
                Review.table_name == "measurements",
                Review.record_id == measurement.id,
                Review.field_name == "numeric_value",
            )
            .order_by(Review.reviewed_at.desc())
        )

        print(f"\nParameter: {measurement.parameter_code}")
        print("Name:", measurement.parameter_name)
        print("Current value:", measurement.numeric_value, measurement.unit)
        print("Original OCR:", measurement.raw_transcription)
        print("Confidence:", measurement.confidence)

        if review:
            print("Human correction:", review.corrected_value)
            print("Reviewed by:", review.reviewer)
        else:
            print("Human correction: None")

    print("\nTOTAL MEASUREMENTS:", len(measurements))

    assert len(measurements) == 5, (
        f"Expected 5 readings, found {len(measurements)}."
    )

    expected_values = {
        "D10": Decimal("215"),
        "D11": Decimal("125"),
        "D16": Decimal("57"),
        "D21": Decimal("44"),
        "D28": Decimal("40"),
    }

    actual_values = {
        item.parameter_code: item.numeric_value
        for item in measurements
    }

    assert actual_values == expected_values, (
        f"Unexpected readings: {actual_values}"
    )

    original_ocr = {
        item.parameter_code: item.raw_transcription
        for item in measurements
    }

    assert original_ocr["D10"] == "315"
    assert original_ocr["D16"] == "53"

    print("\nALL RETRIEVAL CHECKS PASSED.")
