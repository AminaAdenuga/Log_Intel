
from pathlib import Path
import csv

from sqlalchemy import select, func

from app.database import SessionLocal
from app.models import Page, LogEntry, Measurement


BASE_DIR = Path(__file__).resolve().parent.parent

OCR_FILE = (
    BASE_DIR
    / "data/processed/ocr/document_2/evaluation/"
    / "easyocr_confidence_evaluation.csv"
)

GROUND_TRUTH_FILE = (
    BASE_DIR
    / "data/synthetic/logintel_ocr_ground_truth.csv"
)


def inspect_csv(path: Path, label: str) -> None:
    print(f"\n{'=' * 60}")
    print(label)
    print("=" * 60)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        print("File:", path)
        print("Columns:", reader.fieldnames)

        rows = list(reader)

        print("Rows:", len(rows))
        print("\nFirst five rows:")

        for row in rows[:5]:
            print(row)


def inspect_database() -> None:
    print(f"\n{'=' * 60}")
    print("DATABASE CHECK")
    print("=" * 60)

    with SessionLocal() as db:
        page = db.scalar(
            select(Page).where(
                Page.document_id == 2,
                Page.page_number == 1,
            )
        )

        if page is None:
            raise ValueError("Real document page was not found.")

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

        print("Page ID:", page.id)
        print("Log entries:", entry_count)
        print("Measurements:", measurement_count)


if __name__ == "__main__":
    inspect_csv(OCR_FILE, "OCR PREDICTIONS")
    inspect_csv(GROUND_TRUTH_FILE, "HUMAN-VERIFIED REFERENCE")
    inspect_database()
