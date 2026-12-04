import argparse
import hashlib
import shutil
from pathlib import Path
from zipfile import BadZipFile, ZipFile

import pymupdf as fitz
from PIL import Image, UnidentifiedImageError
from sqlalchemy import select

from app.config import BASE_DIR, RAW_DATA_DIR
from app.database import SessionLocal
from app.models import Document, Logbook, Page


# ---------------------------------------------------------
# SUPPORTED FILE TYPES
# ---------------------------------------------------------

IMAGE_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".tif",
    ".tiff",
    ".bmp",
}

SUPPORTED_EXTENSIONS = IMAGE_EXTENSIONS | {
    ".pdf",
    ".docx",
}

IMAGE_MIME_TYPES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".tif": "image/tiff",
    ".tiff": "image/tiff",
    ".bmp": "image/bmp",
}

MAX_FILE_SIZE_MB = 100


# ---------------------------------------------------------
# FILE HASHING
# ---------------------------------------------------------

def calculate_sha256(file_path: Path) -> str:
    """Calculate a SHA-256 hash without loading the whole file into memory."""

    sha256 = hashlib.sha256()

    with file_path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


# ---------------------------------------------------------
# FILE VALIDATION
# ---------------------------------------------------------

def validate_document(file_path: Path) -> str:
    """
    Check that the file exists, has a supported extension,
    and contains a recognisable file format.

    Returns the detected file type.
    """

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    if not file_path.is_file():
        raise ValueError("The supplied path is not a file.")

    extension = file_path.suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type: {extension}. "
            f"Supported types: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
        )

    file_size_mb = file_path.stat().st_size / (1024 * 1024)

    if file_size_mb > MAX_FILE_SIZE_MB:
        raise ValueError(
            f"File is too large ({file_size_mb:.1f} MB). "
            f"Maximum size is {MAX_FILE_SIZE_MB} MB."
        )

    if file_size_mb == 0:
        raise ValueError("The file is empty.")

    if extension in IMAGE_EXTENSIONS:
        try:
            with Image.open(file_path) as image:
                image.verify()
        except (UnidentifiedImageError, OSError, SyntaxError) as error:
            raise ValueError("The image file is invalid or corrupted.") from error

        return IMAGE_MIME_TYPES[extension]

    if extension == ".pdf":
        try:
            with fitz.open(file_path) as pdf:
                if pdf.is_encrypted:
                    raise ValueError("Encrypted PDFs are not supported yet.")

                if pdf.page_count < 1:
                    raise ValueError("The PDF contains no pages.")
        except ValueError:
            raise
        except Exception as error:
            raise ValueError("The PDF file is invalid or corrupted.") from error

        return "application/pdf"

    if extension == ".docx":
        try:
            with ZipFile(file_path) as document:
                if "word/document.xml" not in document.namelist():
                    raise ValueError("The DOCX file has no valid document content.")
        except (BadZipFile, OSError) as error:
            raise ValueError("The DOCX file is invalid or corrupted.") from error

        return (
            "application/vnd.openxmlformats-officedocument."
            "wordprocessingml.document"
        )

    raise ValueError("Unsupported document format.")


# ---------------------------------------------------------
# STORAGE PATHS
# ---------------------------------------------------------

def get_relative_path(path: Path) -> str:
    """Return a path relative to the LogIntel project directory."""

    return path.relative_to(BASE_DIR).as_posix()


# ---------------------------------------------------------
# PDF PAGE IMAGE GENERATION
# ---------------------------------------------------------

def create_pdf_page_images(
    pdf_path: Path,
    document_hash: str,
) -> list[dict]:
    """
    Create PNG images from each PDF page.

    The original PDF is never modified.
    """

    page_directory = RAW_DATA_DIR / "pages" / document_hash
    page_directory.mkdir(parents=True, exist_ok=True)

    created_pages = []

    with fitz.open(pdf_path) as pdf:
        for page_index, pdf_page in enumerate(pdf, start=1):

            image_path = page_directory / f"page_{page_index:04d}.png"

            # Render at approximately 150 DPI.
            matrix = fitz.Matrix(150 / 72, 150 / 72)

            pixmap = pdf_page.get_pixmap(
                matrix=matrix,
                alpha=False,
            )

            pixmap.save(image_path)

            created_pages.append({
                "page_number": page_index,
                "image_path": image_path,
                "image_hash": calculate_sha256(image_path),
            })

    return created_pages


# ---------------------------------------------------------
# DOCUMENT INGESTION
# ---------------------------------------------------------

def ingest_document(
    source_path: str,
    logbook_id: int,
) -> dict:
    """
    Preserve an original document and register it in PostgreSQL.

    Supported formats:
    JPG, JPEG, PNG, PDF and DOCX.

    Duplicate files are rejected using SHA-256.
    """

    source = Path(source_path).expanduser().resolve()

    # Step 1: Validate the file.
    file_type = validate_document(source)

    # Step 2: Calculate its fingerprint.
    file_hash = calculate_sha256(source)

    # Step 3: Open a database session.
    db = SessionLocal()

    original_destination = None
    created_page_files = []

    try:
        # Step 4: Confirm that the selected logbook exists.
        logbook = db.get(Logbook, logbook_id)

        if logbook is None:
            raise ValueError(
                f"No logbook exists with ID {logbook_id}."
            )

        # Step 5: Check for duplicate content.
        existing_document = db.scalar(
            select(Document).where(Document.file_hash == file_hash)
        )

        if existing_document is not None:
            raise ValueError(
                "This document has already been uploaded. "
                f"Existing document ID: {existing_document.id}"
            )

        # Step 6: Prepare the original-file storage location.
        original_directory = RAW_DATA_DIR / "originals"
        original_directory.mkdir(parents=True, exist_ok=True)

        original_destination = (
            original_directory / f"{file_hash}{source.suffix.lower()}"
        )

        # Copy the original without changing its contents.
        shutil.copy2(source, original_destination)

        # Step 7: Determine the page count and prepare page records.
        page_data = []
        page_count = None

        if source.suffix.lower() in {".jpg", ".jpeg", ".png"}:
            page_count = 1

            page_data.append({
                "page_number": 1,
                "image_path": original_destination,
                "image_hash": file_hash,
            })

        elif source.suffix.lower() == ".pdf":
            with fitz.open(source) as pdf:
                page_count = pdf.page_count

            page_data = create_pdf_page_images(source, file_hash)

            created_page_files = [
                item["image_path"] for item in page_data
            ]

        # DOCX page count remains unknown until a later rendering stage.

        # Step 8: Register the document.
        document = Document(
            logbook_id=logbook_id,
            original_filename=source.name,
            file_type=file_type,
            storage_path=get_relative_path(original_destination),
            file_hash=file_hash,
            page_count=page_count,
        )

        db.add(document)
        db.flush()

        # Step 9: Register the available pages.
        for item in page_data:
            page = Page(
                document_id=document.id,
                page_number=item["page_number"],
                image_path=get_relative_path(item["image_path"]),
                image_hash=item["image_hash"],
            )

            db.add(page)

        db.commit()

        result = {
            "document_id": document.id,
            "logbook_id": logbook_id,
            "original_filename": source.name,
            "file_type": file_type,
            "file_hash": file_hash,
            "page_count": page_count,
            "registered_pages": len(page_data),
            "storage_path": document.storage_path,
        }

        return result

    except Exception:
        db.rollback()

        # Remove files created by this unsuccessful ingestion.
        if original_destination and original_destination.exists():
            original_destination.unlink()

        for page_file in created_page_files:
            if page_file.exists():
                page_file.unlink()

        raise

    finally:
        db.close()


# ---------------------------------------------------------
# COMMAND-LINE INTERFACE
# ---------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Add an industrial logbook document to LogIntel."
    )

    parser.add_argument(
        "file_path",
        help="Full path to the JPG, PNG, PDF or DOCX file.",
    )

    parser.add_argument(
        "--logbook-id",
        type=int,
        required=True,
        help="ID of the existing LogIntel logbook.",
    )

    args = parser.parse_args()

    try:
        result = ingest_document(
            source_path=args.file_path,
            logbook_id=args.logbook_id,
        )

        print("\nDocument successfully registered.")
        print("----------------------------------")

        for key, value in result.items():
            print(f"{key}: {value}")

    except Exception as error:
        print(f"\nDocument ingestion failed: {error}")


if __name__ == "__main__":
    main()