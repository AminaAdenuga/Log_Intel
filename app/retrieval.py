
from datetime import date

from sqlalchemy import select

from app.database import SessionLocal
from app.models import Equipment, LogEntry, Measurement


def get_equipment_readings(
    serial_number: str,
    reading_date: date,
) -> list[dict]:

    with SessionLocal() as db:
        equipment = db.scalar(
            select(Equipment).where(
                Equipment.serial_number == serial_number
            )
        )

        if equipment is None:
            raise ValueError(
                f"Equipment not found: {serial_number}"
            )

        measurements = db.scalars(
            select(Measurement)
            .join(LogEntry)
            .where(
                LogEntry.equipment_id == equipment.id,
                LogEntry.entry_date == reading_date,
            )
            .order_by(Measurement.parameter_code)
        ).all()

        return [
            {
                "equipment_serial_number": equipment.serial_number,
                "equipment_model": equipment.model,
                "reading_date": reading_date.isoformat(),
                "parameter_code": item.parameter_code,
                "parameter_name": item.parameter_name,
                "value": float(item.numeric_value),
                "unit": item.unit,
                "original_ocr": item.raw_transcription,
                "confidence": float(item.confidence)
                if item.confidence is not None
                else None,
            }
            for item in measurements
        ]
