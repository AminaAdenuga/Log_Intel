from sqlalchemy import select

from app.database import SessionLocal
from app.models import Equipment, LogEntry, Measurement


def retrieve_data() -> None:

    db = SessionLocal()

    try:

        # -----------------------------------------------
        # FIND EQUIPMENT
        # -----------------------------------------------

        equipment = db.scalar(
            select(Equipment).where(
                Equipment.equipment_tag == "CE5"
            )
        )

        if equipment is None:
            print("Equipment not found.")
            return

        print("\nEQUIPMENT")
        print("-" * 40)
        print(f"Tag: {equipment.equipment_tag}")
        print(f"Type: {equipment.equipment_type}")
        print(f"Location: {equipment.location}")

        # -----------------------------------------------
        # FIND LOG ENTRIES
        # -----------------------------------------------

        entries = db.scalars(
            select(LogEntry)
            .where(
                LogEntry.equipment_id == equipment.id
            )
        ).all()

        print("\nLOG ENTRIES")
        print("-" * 40)

        for entry in entries:

            print(f"Date: {entry.entry_date}")
            print(f"Shift: {entry.shift}")
            print(f"Technician: {entry.technician}")
            print(f"Status: {entry.status}")

            # -------------------------------------------
            # FIND MEASUREMENTS
            # -------------------------------------------

            measurements = db.scalars(
                select(Measurement)
                .where(
                    Measurement.log_entry_id == entry.id
                )
            ).all()

            print("\nMeasurements:")

            for measurement in measurements:

                print(
                    f"  {measurement.parameter_name}: "
                    f"{measurement.numeric_value} "
                    f"{measurement.unit}"
                )

            print()

    finally:
        db.close()


if __name__ == "__main__":
    retrieve_data()