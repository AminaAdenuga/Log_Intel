
from sqlalchemy import select

from app.database import SessionLocal
from app.models import Equipment, Logbook, Document


def register_real_equipment() -> None:
    with SessionLocal() as db:
        try:
            # -------------------------------------------------
            # 1. Find or create the real compressor
            # -------------------------------------------------

            equipment = db.scalar(
                select(Equipment).where(
                    Equipment.serial_number == "20JA0950"
                )
            )

            if equipment is None:
                equipment = Equipment(
                    equipment_tag=None,
                    equipment_type="Compressor",
                    manufacturer=None,
                    model="CE6",
                    serial_number="20JA0950",
                    location="VIJU INDUSTRIES LTD",
                    active=True,
                )

                db.add(equipment)
                db.flush()

                print("Created real compressor equipment.")

            else:
                print("Compressor equipment already exists.")

            # -------------------------------------------------
            # 2. Find or create the 2024 logbook
            # -------------------------------------------------

            logbook = db.scalar(
                select(Logbook).where(
                    Logbook.name == "Compressor Daily Performance Record",
                    Logbook.year == 2024,
                    Logbook.site == "VIJU INDUSTRIES LTD",
                )
            )

            if logbook is None:
                logbook = Logbook(
                    name="Compressor Daily Performance Record",
                    year=2024,
                    site="VIJU INDUSTRIES LTD",
                    logbook_type="Daily Performance",
                )

                db.add(logbook)
                db.flush()

                print("Created 2024 compressor logbook.")

            else:
                print("2024 compressor logbook already exists.")

            # -------------------------------------------------
            # 3. Find the real document
            # -------------------------------------------------

            document = db.scalar(
                select(Document).where(
                    Document.id == 2,
                    Document.original_filename == "compressor_log.jpeg",
                )
            )

            if document is None:
                raise ValueError(
                    "Expected real compressor document ID 2 "
                    "was not found."
                )

            # -------------------------------------------------
            # 4. Correct the document-logbook relationship
            # -------------------------------------------------

            document.logbook_id = logbook.id

            # -------------------------------------------------
            # 5. Commit everything together
            # -------------------------------------------------

            db.commit()

            print("\nRegistration successful.")
            print("Equipment ID:", equipment.id)
            print("Equipment tag:", equipment.equipment_tag)
            print("Equipment type:", equipment.equipment_type)
            print("Model:", equipment.model)
            print("Serial number:", equipment.serial_number)
            print("Logbook ID:", logbook.id)
            print("Logbook year:", logbook.year)
            print("Document ID:", document.id)
            print("Document logbook ID:", document.logbook_id)

        except Exception:
            db.rollback()
            raise


if __name__ == "__main__":
    register_real_equipment()
