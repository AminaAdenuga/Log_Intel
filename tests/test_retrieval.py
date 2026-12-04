
from datetime import date

from sqlalchemy import select

from app.database import SessionLocal
from app.models import Equipment, LogEntry, Measurement


def retrieve_data(
    serial_number: str = "20JA0950",
    reading_date: date = date(2024, 11, 21),
) -> None:

    with SessionLocal() as db:

        # FIND EQUIPMENT
        equipment = db.scalar(
            select(Equipment).where(
                Equipment.serial_number == serial_number
            )
        )

        if equipment is None:
            print("Equipment not found.")
            return

        print("\nEQUIPMENT")
        print("-" * 45)
        print(f"Serial number: {equipment.serial_number}")
        print(f"Model: {equipment.model}")
        print(f"Type: {equipment.equipment_type}")
        print(f"Location: {equipment.location}")

        # FIND LOG ENTRY FOR THE REQUESTED DATE
        entry = db.scalar(
            select(LogEntry).where(
                LogEntry.equipment_id == equipment.id,
                LogEntry.entry_date == reading_date,
            )
        )

        if entry is None:
            print(f"No log entry found for {reading_date}.")
            return

        print("\nLOG ENTRY")
        print("-" * 45)
        print(f"Date: {entry.entry_date}")
        print(f"Shift: {entry.shift}")

        # FIND MEASUREMENTS
        measurements = db.scalars(
            select(Measurement)
            .where(
                Measurement.log_entry_id == entry.id
            )
            .order_by(Measurement.parameter_code)
        ).all()

        print("\nMEASUREMENTS")
        print("-" * 45)

        for measurement in measurements:

            print(
                f"{measurement.parameter_code} - "
                f"{measurement.parameter_name}: "
                f"{measurement.numeric_value} "
                f"{measurement.unit}"
            )

            print(
                f"  Original OCR: "
                f"{measurement.raw_transcription}"
            )

        print("\nTotal measurements:", len(measurements))


if __name__ == "__main__":
    retrieve_data()
