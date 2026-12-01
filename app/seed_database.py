from datetime import date
from decimal import Decimal

from app.database import SessionLocal
from app.models import (
    Equipment,
    Logbook,
    Document,
    Page,
    LogEntry,
    Measurement,
)


def seed_database() -> None:

    db = SessionLocal()

    try:

        # -------------------------------------------------
        # EQUIPMENT
        # -------------------------------------------------

        equipment = Equipment(
            equipment_tag="CE5",
            equipment_type="Compressor",
            manufacturer="Synthetic Example",
            model="CE5",
            serial_number="SYN-0001",
            location="Synthetic Plant",
        )

        db.add(equipment)
        db.flush()

        # -------------------------------------------------
        # LOGBOOK
        # -------------------------------------------------

        logbook = Logbook(
            name="Compressor Daily Performance Record",
            year=2026,
            site="Synthetic Plant",
            logbook_type="Daily Performance",
        )

        db.add(logbook)
        db.flush()

        # -------------------------------------------------
        # DOCUMENT
        # -------------------------------------------------

        document = Document(
            logbook_id=logbook.id,
            original_filename="synthetic_compressor_log_001.jpg",
            file_type="image/jpeg",
            storage_path="data/synthetic/synthetic_compressor_log_001.jpg",
            file_hash="synthetic-hash-0001",
            page_count=1,
        )

        db.add(document)
        db.flush()

        # -------------------------------------------------
        # PAGE
        # -------------------------------------------------

        page = Page(
            document_id=document.id,
            page_number=1,
            image_path="data/synthetic/synthetic_compressor_log_001.jpg",
            image_hash="synthetic-page-hash-0001",
        )

        db.add(page)
        db.flush()

        # -------------------------------------------------
        # LOG ENTRY
        # -------------------------------------------------

        log_entry = LogEntry(
            page_id=page.id,
            equipment_id=equipment.id,
            entry_date=date(2026, 11, 24),
            shift="Day",
            technician="Synthetic Technician",
            observation="Synthetic test entry",
            action_taken="No action required",
            status="Normal",
        )

        db.add(log_entry)
        db.flush()

        # -------------------------------------------------
        # MEASUREMENTS
        # -------------------------------------------------

        oil_temperature = Measurement(
            log_entry_id=log_entry.id,
            parameter_code="D16",
            parameter_name="Oil temperature",
            raw_transcription="55",
            cleaned_text="55",
            numeric_value=Decimal("55"),
            unit="°C",
            confidence=Decimal("1.0"),
            source_location={
                "page": 1,
                "row": "D16",
                "column": "2026-11-24",
            },
        )

        oil_pressure = Measurement(
            log_entry_id=log_entry.id,
            parameter_code="D09",
            parameter_name="Oil pressure",
            raw_transcription="3.4",
            cleaned_text="3.4",
            numeric_value=Decimal("3.4"),
            unit="Bar",
            confidence=Decimal("1.0"),
            source_location={
                "page": 1,
                "row": "D09",
                "column": "2026-11-24",
            },
        )

        db.add_all([
            oil_temperature,
            oil_pressure,
        ])

        db.commit()

        print("Synthetic database record created successfully.")
        print(f"Equipment ID: {equipment.id}")
        print(f"Logbook ID: {logbook.id}")
        print(f"Document ID: {document.id}")
        print(f"Page ID: {page.id}")
        print(f"Log Entry ID: {log_entry.id}")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_database()