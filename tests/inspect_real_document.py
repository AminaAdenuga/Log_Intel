from sqlalchemy import select, func

from app.database import SessionLocal
from app.models import (
    Document,
    Page,
    LogEntry,
    Measurement,
)

with SessionLocal() as db:
    document = db.get(Document, 2)

    if document is None:
        raise ValueError("Document 2 does not exist.")

    print("Document:", document.original_filename)
    print("Current logbook:", document.logbook_id)

    pages = db.scalars(
        select(Page).where(Page.document_id == document.id)
    ).all()

    print("\nPages:", len(pages))

    for page in pages:
        entry_count = db.scalar(
            select(func.count())
            .select_from(LogEntry)
            .where(LogEntry.page_id == page.id)
        )

        measurement_count = db.scalar(
            select(func.count())
            .select_from(Measurement)
            .join(LogEntry)
            .where(LogEntry.page_id == page.id)
        )

        print(
            f"Page {page.page_number}: "
            f"{entry_count} log entries, "
            f"{measurement_count} measurements"
        )