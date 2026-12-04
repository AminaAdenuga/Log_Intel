
from sqlalchemy import select

from app.database import SessionLocal
from app.models import (
    Equipment,
    Logbook,
    Document,
    Page,
    LogEntry,
    Measurement,
)


with SessionLocal() as db:
    measurement = db.get(Measurement, 3)

    if measurement is None:
        raise ValueError("Measurement ID 3 was not found.")

    log_entry = db.get(LogEntry, measurement.log_entry_id)
    page = db.get(Page, log_entry.page_id)
    document = db.get(Document, page.document_id)
    equipment = db.get(Equipment, log_entry.equipment_id)
    logbook = db.get(Logbook, document.logbook_id)

    print("\nDATABASE RELATIONSHIP VERIFICATION")
    print("=" * 45)

    print("Measurement ID:", measurement.id)
    print("Raw transcription:", measurement.raw_transcription)
    print("Numeric value:", measurement.numeric_value)
    print("Confidence:", measurement.confidence)

    print("\nLog entry ID:", log_entry.id)
    print("Entry date:", log_entry.entry_date)

    print("\nPage ID:", page.id)
    print("Page number:", page.page_number)

    print("\nDocument:", document.original_filename)
    print("Document ID:", document.id)

    print("\nEquipment:", equipment.serial_number)
    print("Equipment model:", equipment.model)

    print("\nLogbook:", logbook.name)
    print("Logbook year:", logbook.year)
    print("Site:", logbook.site)

    assert measurement.raw_transcription == "55"
    assert float(measurement.numeric_value) == 55
    assert log_entry.entry_date.isoformat() == "2024-11-20"
    assert equipment.serial_number == "20JA0950"
    assert document.id == 2
    assert logbook.year == 2024
    assert logbook.site == "VIJU INDUSTRIES LTD"

    print("\nALL VERIFICATION CHECKS PASSED.")
