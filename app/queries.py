from datetime import date

from sqlalchemy import select

from app.database import SessionLocal
from app.models import Equipment, LogEntry, Measurement


def get_equipment_history(
    equipment_tag: str,
    start_date: date,
    end_date: date,
):
    """
    Retrieve equipment measurements within a date range.
    """

    db = SessionLocal()

    try:

        equipment = db.scalar(
            select(Equipment).where(
                Equipment.equipment_tag == equipment_tag
            )
        )

        if equipment is None:
            return []

        entries = db.scalars(
            select(LogEntry)
            .where(
                LogEntry.equipment_id == equipment.id,
                LogEntry.entry_date >= start_date,
                LogEntry.entry_date <= end_date,
            )
            .order_by(LogEntry.entry_date)
        ).all()

        results = []

        for entry in entries:

            measurements = db.scalars(
                select(Measurement)
                .where(
                    Measurement.log_entry_id == entry.id
                )
            ).all()

            for measurement in measurements:

                results.append(
                    {
                        "equipment": equipment.equipment_tag,
                        "date": entry.entry_date,
                        "shift": entry.shift,
                        "parameter": measurement.parameter_name,
                        "value": (
                            float(measurement.numeric_value)
                            if measurement.numeric_value is not None
                            else None
                        ),
                        "unit": measurement.unit,
                        "source_page_id": entry.page_id,
                    }
                )

        return results

    finally:
        db.close()