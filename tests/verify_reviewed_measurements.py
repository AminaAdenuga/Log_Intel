
from decimal import Decimal
from datetime import date

from sqlalchemy import select

from app.database import SessionLocal
from app.models import (
    Measurement,
    LogEntry,
    Review,
    AuditEvent,
)

EXPECTED = {
    "D16": {
        "original": "53",
        "corrected": Decimal("57"),
    },
    "D10": {
        "original": "315",
        "corrected": Decimal("215"),
    },
}

with SessionLocal() as db:
    print("\nREVIEWED MEASUREMENT VERIFICATION")
    print("=" * 55)

    for code, expected in EXPECTED.items():
        measurement = db.scalar(
            select(Measurement)
            .join(LogEntry)
            .where(
                LogEntry.page_id == 2,
                LogEntry.entry_date == date(2024, 11, 21),
                Measurement.parameter_code == code,
            )
        )

        if measurement is None:
            raise ValueError(f"Measurement not found: {code}")

        reviews = db.scalars(
            select(Review).where(
                Review.table_name == "measurements",
                Review.record_id == measurement.id,
                Review.field_name == "numeric_value",
            )
        ).all()

        audits = db.scalars(
            select(AuditEvent).where(
                AuditEvent.entity_id == measurement.id,
                AuditEvent.entity_type == "Measurement",
            )
        ).all()

        print(f"\nParameter: {code}")
        print("Measurement ID:", measurement.id)
        print("Original OCR:", measurement.raw_transcription)
        print("Current cleaned value:", measurement.cleaned_text)
        print("Current numeric value:", measurement.numeric_value)
        print("Review records:", len(reviews))
        print("Audit events:", len(audits))

        for review in reviews:
            print("Reviewer:", review.reviewer)
            print("Recorded original:", review.original_value)
            print("Recorded correction:", review.corrected_value)
            print("Reason:", review.reason)

        assert measurement.raw_transcription == expected["original"], (
            f"{code}: Original OCR transcription was changed."
        )

        assert measurement.numeric_value == expected["corrected"], (
            f"{code}: Corrected numeric value was not saved."
        )

        assert len(reviews) >= 1, (
            f"{code}: Review record missing."
        )

        assert any(
            review.original_value == expected["original"]
            and review.corrected_value == str(expected["corrected"])
            for review in reviews
        ), f"{code}: Review correction does not match."

        assert len(audits) >= 1, (
            f"{code}: Audit event missing."
        )

    print("\nALL REVIEW VERIFICATION CHECKS PASSED.")
