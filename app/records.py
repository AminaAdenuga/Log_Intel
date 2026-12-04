"""
Industrial records service.

The complete workflow, independent of the user interface:

    submit_document  -> validate, detect duplicates, preserve the original,
                        read the text, structure it, save a draft record
    save_review      -> apply corrections, record who changed what, approve
    change_type      -> re-structure for the document type a person chose
    search_records   -> find records by keyword, date, person, equipment ...
    export helpers   -> CSV / JSON for one record or a filtered list

A draft is saved as soon as a document is processed so that work is not
lost if the browser closes. It is clearly marked "Needs review" until a
person approves it.
"""

from __future__ import annotations

import csv
import io
import json
import shutil
import uuid
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

import pymupdf as fitz
from PIL import Image, ImageOps
from sqlalchemy import func, or_, select

from app.config import BASE_DIR, RAW_DATA_DIR
from app.database import Base, SessionLocal, engine
from app.document_reader import Cell, DocumentReading, Line, read_document
from app.document_types import get_type, type_label
from app.ingest_document import (
    IMAGE_EXTENSIONS,
    MAX_FILE_SIZE_MB,
    SUPPORTED_EXTENSIONS,
    calculate_sha256,
    create_pdf_page_images,
    validate_document,
)
from app.models import AuditEvent, Document, Record, RecordPage, StoredFile
from app.structuring import (
    core_values,
    merge_fields_for_new_type,
    parse_date,
    structure_document,
)


ORIGINALS_DIR = RAW_DATA_DIR / "originals"
PAGES_DIR = RAW_DATA_DIR / "pages"
INCOMING_DIR = RAW_DATA_DIR / "incoming"

BROWSER_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}

STATUS_LABELS = {
    "needs_review": "Needs review",
    "verified": "Verified",
}

FIELD_STATUS_LABELS = {
    "extracted": "As read",
    "uncertain": "Check this",
    "not_found": "Not found",
    "corrected": "Corrected",
    "added": "Added by person",
    "confirmed": "Confirmed",
}


# =========================================================
# SET-UP
# =========================================================

def init_db() -> None:
    """Create any missing tables. Existing tables and data are untouched."""
    from app import models  # noqa: F401
    Base.metadata.create_all(bind=engine)


def relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(BASE_DIR).as_posix()
    except ValueError:
        return str(path)


def absolute(stored: str | None) -> Path | None:
    if not stored:
        return None
    path = Path(stored)
    return path if path.is_absolute() else BASE_DIR / path


# =========================================================
# FILES KEPT IN THE DATABASE
# =========================================================

def _store_file(db, stored_path: str, path: Path) -> None:
    """Keep a copy of a file in the database (once per path)."""
    exists = db.scalar(select(func.count()).select_from(StoredFile).where(StoredFile.path == stored_path))
    if exists:
        return
    data = path.read_bytes()
    import hashlib
    db.add(StoredFile(
        path=stored_path, sha256=hashlib.sha256(data).hexdigest(),
        size=len(data), data=data,
    ))


def local_file(stored: str | None) -> Path | None:
    """
    The file on disk for a stored path. When the disk copy is missing
    (for example after a cloud server restart) it is rebuilt from the
    copy in the database. Returns None if neither exists.
    """

    path = absolute(stored)
    if path is None:
        return None
    if path.exists():
        return path
    with SessionLocal() as db:
        item = db.scalar(select(StoredFile).where(StoredFile.path == stored))
        if item is None:
            return None
        data = item.data
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + f".{uuid.uuid4().hex}.tmp")
    temporary.write_bytes(data)
    temporary.replace(path)   # atomic, safe if two sessions restore at once
    return path


def file_bytes(stored: str | None) -> bytes | None:
    path = local_file(stored)
    return path.read_bytes() if path else None


def display_id(record: Record) -> str:
    return f"LI-{record.id:05d}"


# =========================================================
# HELPERS
# =========================================================

def _lines_to_json(lines: list[Line]) -> list:
    return [
        [[c.text, c.confidence, round(c.left, 1), round(c.top, 1),
          round(c.right, 1), round(c.bottom, 1)] for c in line.cells]
        for line in lines
    ]


def _lines_from_json(data: list, page_number: int) -> list[Line]:
    return [
        Line([Cell(c[0], c[1], c[2], c[3], c[4], c[5]) for c in cells], page_number)
        for cells in (data or [])
    ]


def build_search_text(record: Record) -> str:
    parts = [
        record.original_filename, type_label(record.document_type),
        record.title, record.uploaded_by, record.operator_name,
        record.department, record.equipment_ref, record.notes,
        record.document_date.isoformat() if record.document_date else None,
        display_id(record) if record.id else None,
    ]
    for field in record.fields or []:
        parts += [field.get("label"), field.get("value"), field.get("extracted_value")]
    for table in record.tables or []:
        parts += table.get("columns", [])
        for row in table.get("rows", []):
            parts += [str(cell) for cell in row]
    parts.append(record.extracted_text)
    text = " ".join(str(p) for p in parts if p)
    return " ".join(text.lower().split())


def _sync_core(record: Record) -> None:
    core = core_values(record.fields or [])
    record.document_date = core["document_date"]
    record.operator_name = core["operator_name"]
    record.department = core["department"]
    record.equipment_ref = core["equipment_ref"]
    record.search_text = build_search_text(record)


def _audit(db, record_id: int, action: str, actor: str | None,
           before: dict | None = None, after: dict | None = None) -> None:
    db.add(AuditEvent(
        entity_type="Record", entity_id=record_id, action=action,
        actor=actor or None, before_data=before, after_data=after,
    ))


def _safe_filename(name: str) -> str:
    name = Path(name or "document").name.strip()
    return name[:200] or "document"


# =========================================================
# STORING ORIGINALS AND PAGE IMAGES
# =========================================================

def _page_images_for(original: Path, extension: str, file_hash: str) -> list[Path]:
    """
    Images used to show each page on screen.

    JPG/PNG/WebP originals are shown directly. PDFs are rendered page by
    page. TIFF/BMP (which browsers cannot show) are converted to PNG.
    The original file is never changed.
    """

    if extension == ".pdf":
        return [item["image_path"] for item in create_pdf_page_images(original, file_hash)]

    if extension in BROWSER_IMAGE_EXTENSIONS:
        return [original]

    if extension in IMAGE_EXTENSIONS:
        folder = PAGES_DIR / file_hash
        folder.mkdir(parents=True, exist_ok=True)
        pages = []
        with Image.open(original) as image:
            frames = getattr(image, "n_frames", 1)
            for index in range(frames):
                image.seek(index)
                frame = ImageOps.exif_transpose(image.copy()).convert("RGB")
                target = folder / f"page_{index + 1:04d}.png"
                frame.save(target)
                pages.append(target)
        return pages

    return []  # DOCX: shown as text


# =========================================================
# SUBMISSION
# =========================================================

@dataclass
class SubmitResult:
    record: Record | None
    duplicate_of: Record | None = None
    error: str | None = None


def find_by_hash(file_hash: str) -> Record | None:
    with SessionLocal() as db:
        return db.scalar(select(Record).where(Record.file_hash == file_hash))


def submit_document(
    data: bytes,
    filename: str,
    uploaded_by: str | None = None,
    capture_method: str = "upload",
    progress=None,
) -> SubmitResult:
    """
    Process one submitted file into a draft record.

    ``progress`` is an optional callable receiving short messages for the
    person waiting (for example "Reading the document").
    """

    def say(message: str):
        if progress:
            progress(message)

    filename = _safe_filename(filename)
    extension = Path(filename).suffix.lower()

    if not data:
        return SubmitResult(None, error="The file is empty.")
    if extension not in SUPPORTED_EXTENSIONS:
        allowed = ", ".join(sorted(e.lstrip(".").upper() for e in SUPPORTED_EXTENSIONS))
        return SubmitResult(None, error=f"This type of file cannot be used ({extension or 'no extension'}). Please use: {allowed}.")
    if len(data) > MAX_FILE_SIZE_MB * 1024 * 1024:
        return SubmitResult(None, error=f"The file is larger than {MAX_FILE_SIZE_MB} MB.")

    INCOMING_DIR.mkdir(parents=True, exist_ok=True)
    temporary = INCOMING_DIR / f"{uuid.uuid4().hex}{extension}"
    temporary.write_bytes(data)

    created_files: list[Path] = []
    try:
        say("Checking the file")
        try:
            file_type = validate_document(temporary)
        except (ValueError, FileNotFoundError) as error:
            return SubmitResult(None, error=f"The file could not be opened: {error}")

        file_hash = calculate_sha256(temporary)
        existing = find_by_hash(file_hash)
        if existing is not None:
            return SubmitResult(None, duplicate_of=existing)

        # Preserve the original, named by its fingerprint.
        ORIGINALS_DIR.mkdir(parents=True, exist_ok=True)
        original = ORIGINALS_DIR / f"{file_hash}{extension}"
        if not original.exists():
            shutil.move(str(temporary), original)
            created_files.append(original)

        page_images = _page_images_for(original, extension, file_hash)
        created_files += [p for p in page_images if p != original]

        say("Reading the document")
        reading: DocumentReading = read_document(original, extension, page_images)

        say("Organising the information")
        structured = structure_document(reading.lines)

        notes = list(reading.notes)
        text_found = bool(reading.text.strip())
        if not text_found:
            notes.append(
                "No readable text was found. You can still type the "
                "information in by hand while looking at the original."
            )

        record = Record(
            record_uid=str(uuid.uuid4()),
            document_type=structured["document_type"],
            suggested_type=structured["suggested_type"],
            type_confidence=structured["type_confidence"],
            title=structured["title"] or type_label(structured["document_type"]),
            original_filename=filename,
            file_type=file_type,
            file_hash=file_hash,
            file_size=len(data),
            storage_path=relative(original),
            page_count=max(len(reading.pages), len(page_images)) or 1,
            capture_method=capture_method,
            uploaded_by=(uploaded_by or "").strip() or None,
            fields=structured["fields"],
            tables=structured["tables"],
            extracted_text=reading.text,
            reading_method=reading.method,
            read_confidence=reading.confidence,
            processing_notes=notes,
            processing_status="processed" if text_found else "no_text_found",
            verification_status="needs_review",
        )
        _sync_core(record)

        pages_by_number = {p.page_number: p for p in reading.pages}
        total_pages = max(len(page_images), len(reading.pages))
        for number in range(1, total_pages + 1):
            page = pages_by_number.get(number)
            image = page_images[number - 1] if number - 1 < len(page_images) else None
            record.pages.append(RecordPage(
                page_number=number,
                image_path=relative(image) if image else None,
                text=page.text if page else None,
                lines=_lines_to_json(page.lines) if page else None,
                reading_method=page.method if page else "not_read",
                confidence=page.confidence if page else None,
            ))

        with SessionLocal() as db:
            db.add(record)
            # Lasting copies of the original and the page images.
            to_store = {record.storage_path: original}
            for page_image in page_images:
                to_store.setdefault(relative(page_image), page_image)
            for stored_path, file_path in to_store.items():
                _store_file(db, stored_path, file_path)
            db.flush()
            record.search_text = build_search_text(record)
            _audit(db, record.id, "created", record.uploaded_by, after={
                "filename": filename,
                "document_type": record.document_type,
                "reading_method": record.reading_method,
            })
            db.commit()
            db.refresh(record)
            record_id = record.id

        return SubmitResult(get_record(record_id))

    except Exception:
        for path in created_files:
            if path.exists():
                path.unlink()
        raise
    finally:
        if temporary.exists():
            temporary.unlink()


# =========================================================
# READING RECORDS
# =========================================================

def get_record(record_id: int) -> Record | None:
    with SessionLocal() as db:
        record = db.get(Record, record_id)
        if record is not None:
            _ = record.pages  # load pages before the session closes
            db.expunge_all()
        return record


def get_record_by_uid(uid: str) -> Record | None:
    with SessionLocal() as db:
        record = db.scalar(select(Record).where(Record.record_uid == uid))
        if record is not None:
            _ = record.pages
            db.expunge_all()
        return record


def get_history(record_id: int) -> list[AuditEvent]:
    with SessionLocal() as db:
        events = db.scalars(
            select(AuditEvent)
            .where(AuditEvent.entity_type == "Record", AuditEvent.entity_id == record_id)
            .order_by(AuditEvent.created_at, AuditEvent.id)
        ).all()
        db.expunge_all()
        return list(events)


def possible_duplicates(record: Record) -> list[Record]:
    """
    Other records that look like the same paperwork: same type, same
    document date and same equipment (or same original filename).
    """

    with SessionLocal() as db:
        conditions = []
        if record.document_date and record.equipment_ref:
            conditions.append(
                (Record.document_date == record.document_date)
                & (func.lower(Record.equipment_ref) == record.equipment_ref.lower())
                & (Record.document_type == record.document_type)
            )
        conditions.append(Record.original_filename == record.original_filename)
        found = db.scalars(
            select(Record).where(Record.id != record.id, or_(*conditions)).limit(5)
        ).all()
        db.expunge_all()
        return list(found)


# =========================================================
# REVIEW AND CORRECTION
# =========================================================

def _field_status_after_edit(field: dict, new_value: str) -> str:
    extracted = str(field.get("extracted_value") or "").strip()
    old_status = field.get("status")

    if field.get("kind") == "date" and extracted:
        parsed = parse_date(extracted)
        extracted_normal = parsed.isoformat() if parsed else extracted
    else:
        extracted_normal = extracted

    if not new_value:
        return "corrected" if extracted else "not_found"
    if not extracted:
        return "added"
    if new_value == extracted_normal or new_value == extracted:
        return old_status if old_status in ("extracted", "uncertain", "confirmed") else "extracted"
    return "corrected"


def save_review(
    record_id: int,
    *,
    reviewer: str,
    approve: bool,
    document_type: str | None = None,
    title: str | None = None,
    field_values: dict[str, str] | None = None,
    new_fields: list[tuple[str, str]] | None = None,
    removed_fields: list[str] | None = None,
    tables: list[dict] | None = None,
    notes: str | None = None,
) -> Record:
    """
    Save a person's review of a record.

    * Corrected values replace ``value``; what was originally read stays
      in ``extracted_value``.
    * Every change is written to the audit trail with the reviewer's name.
    * ``approve=True`` marks the record Verified; otherwise it stays
      "Needs review".
    """

    reviewer = (reviewer or "").strip()
    if approve and not reviewer:
        raise ValueError("Please enter your name to approve this record.")

    field_values = field_values or {}
    changes = {}

    with SessionLocal() as db:
        record = db.get(Record, record_id)
        if record is None:
            raise ValueError("Record not found.")

        fields = [dict(f) for f in record.fields or []]

        # Validate dates before changing anything.
        for field in fields:
            if field["key"] in field_values and field.get("kind") == "date":
                typed = str(field_values[field["key"]] or "").strip()
                if typed:
                    parsed = parse_date(typed)
                    if parsed is None:
                        raise ValueError(
                            f"'{typed}' in {field['label']} is not a date "
                            "that can be understood. Please use a format "
                            "such as 2025-03-14 or 14/03/2025."
                        )
                    field_values[field["key"]] = parsed.isoformat()

        for field in fields:
            if field["key"] not in field_values:
                continue
            new_value = " ".join(str(field_values[field["key"]] or "").split())
            if new_value != (field.get("value") or ""):
                changes[field["label"]] = {"from": field.get("value"), "to": new_value}
                field["value"] = new_value
                field["status"] = _field_status_after_edit(field, new_value)
                if field["status"] == "corrected":
                    field["note"] = "Corrected by a person during review."
                elif field["status"] == "added":
                    field["note"] = "Entered by a person during review."

        if removed_fields:
            removed = set(removed_fields)
            for field in fields:
                if field["key"] in removed:
                    changes[field["label"]] = {"from": field.get("value"), "to": "(removed)"}
            fields = [f for f in fields if f["key"] not in removed]

        existing_keys = {f["key"] for f in fields}
        for label, value in new_fields or []:
            label = " ".join((label or "").split())[:80]
            value = " ".join((value or "").split())
            if not label:
                continue
            base = "x_" + "".join(ch if ch.isalnum() else "_" for ch in label.lower()).strip("_")[:40]
            key, n = base, 2
            while key in existing_keys:
                key, n = f"{base}_{n}", n + 1
            existing_keys.add(key)
            fields.append({
                "key": key, "label": label, "kind": "text", "role": None,
                "value": value, "extracted_value": "", "confidence": None,
                "status": "added", "source_line": "",
                "note": "Entered by a person during review.",
            })
            changes[label] = {"from": None, "to": value}

        if approve:
            for field in fields:
                if field.get("status") in ("extracted", "uncertain") and str(field.get("value") or "").strip():
                    field["status"] = "confirmed"
                    field["note"] = "Checked and confirmed by a person."

        if document_type and document_type != record.document_type:
            changes["Document type"] = {"from": record.document_type, "to": document_type}
            record.document_type = document_type

        if title is not None and title.strip() != (record.title or ""):
            changes["Title"] = {"from": record.title, "to": title.strip()}
            record.title = title.strip()

        if notes is not None and notes.strip() != (record.notes or ""):
            changes["Notes"] = {"from": record.notes, "to": notes.strip()}
            record.notes = notes.strip() or None

        if tables is not None:
            cleaned_tables = []
            for old, new in zip(record.tables or [], tables):
                rows = [[("" if c is None else str(c)).strip() for c in row] for row in new["rows"]]
                old_rows = old.get("rows", [])
                if rows != old_rows:
                    changed_cells = sum(
                        1
                        for r, row in enumerate(rows)
                        for c, cell in enumerate(row)
                        if r >= len(old_rows) or c >= len(old_rows[r]) or old_rows[r][c] != cell
                    )
                    changes[old.get("title", "Table")] = {"cells_changed": changed_cells}
                # Keep a low-certainty flag only while the cell is unchanged.
                flags = [
                    f for f in old.get("flags", [])
                    if f[0] < len(rows) and f[0] < len(old_rows)
                    and f[1] < len(rows[f[0]]) and f[1] < len(old_rows[f[0]])
                    and rows[f[0]][f[1]] == old_rows[f[0]][f[1]]
                ]
                if approve:
                    flags = []
                cleaned_tables.append({
                    "title": new.get("title", old.get("title")),
                    "columns": list(new.get("columns", old.get("columns", []))),
                    "rows": rows,
                    "flags": flags,
                    "original_rows": old.get("original_rows", old_rows),
                })
            record.tables = cleaned_tables

        record.fields = fields
        before_status = record.verification_status

        if approve:
            record.verification_status = "verified"
            record.verified_by = reviewer
            record.verified_at = datetime.utcnow()
        else:
            record.verification_status = "needs_review"
            record.verified_by = None
            record.verified_at = None

        _sync_core(record)
        record.updated_at = datetime.utcnow()

        action = "approved" if approve else "saved_for_review"
        if changes or before_status != record.verification_status or approve:
            _audit(db, record.id, action, reviewer, before={"status": before_status},
                   after={"status": record.verification_status, "changes": changes})

        db.commit()

    return get_record(record_id)


def change_document_type(record_id: int, new_type: str, actor: str | None = None) -> Record:
    """
    Re-organise a record for the document type a person selected, using
    the text already read (no second OCR pass). Anything a person had
    already typed or corrected is kept.
    """

    get_type(new_type)  # falls back to "other" for unknown keys

    with SessionLocal() as db:
        record = db.get(Record, record_id)
        if record is None:
            raise ValueError("Record not found.")

        lines = []
        for page in record.pages:
            lines += _lines_from_json(page.lines, page.page_number)

        structured = structure_document(lines, type_key=new_type)
        fields = merge_fields_for_new_type(
            [dict(f) for f in record.fields or []], structured["fields"],
        )

        old_type = record.document_type
        record.document_type = new_type
        record.fields = fields
        record.verification_status = "needs_review"
        record.verified_by = None
        record.verified_at = None
        _sync_core(record)
        _audit(db, record.id, "type_changed", actor,
               before={"document_type": old_type}, after={"document_type": new_type})
        db.commit()

    return get_record(record_id)


def delete_record(record_id: int, actor: str | None = None) -> None:
    """
    Remove an unapproved record and its stored files (used when a person
    discards a draft). Verified records are protected.
    """

    with SessionLocal() as db:
        record = db.get(Record, record_id)
        if record is None:
            return
        if record.verification_status == "verified":
            raise ValueError("Verified records cannot be discarded.")

        file_hash = record.file_hash
        stored_paths = [record.storage_path] + [p.image_path for p in record.pages if p.image_path]
        paths = [absolute(p) for p in stored_paths]
        _audit(db, record.id, "discarded", actor, before={
            "filename": record.original_filename, "document_type": record.document_type,
        })
        db.delete(record)
        db.commit()

        # Keep files still used by another record or by the earlier
        # logbook pipeline (documents table).
        still_used = db.scalar(select(func.count()).select_from(Record).where(Record.file_hash == file_hash))
        try:
            legacy_used = db.scalar(select(func.count()).select_from(Document).where(Document.file_hash == file_hash))
        except Exception:
            legacy_used = 0

    if not still_used:
        with SessionLocal() as db:
            for item in db.scalars(select(StoredFile).where(StoredFile.path.in_(stored_paths))).all():
                db.delete(item)
            db.commit()

    if not still_used and not legacy_used:
        for path in paths:
            if path and path.exists() and RAW_DATA_DIR in path.resolve().parents:
                path.unlink()


# =========================================================
# SEARCH
# =========================================================

@dataclass
class SearchFilters:
    keywords: str = ""
    document_type: str | None = None
    date_from: date | None = None
    date_to: date | None = None
    date_basis: str = "document"   # "document" or "added"
    person: str = ""
    filename: str = ""
    equipment: str = ""
    department: str = ""
    status: str | None = None


def _like(value: str) -> str:
    escaped = value.lower().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def search_records(filters: SearchFilters, limit: int = 50, offset: int = 0) -> tuple[list[Record], int]:
    """Return (matching records newest first, total number of matches)."""

    query = select(Record)

    for term in (filters.keywords or "").split():
        query = query.where(Record.search_text.like(_like(term), escape="\\"))

    if filters.document_type:
        query = query.where(Record.document_type == filters.document_type)

    if filters.status:
        query = query.where(Record.verification_status == filters.status)

    if filters.person.strip():
        pattern = _like(filters.person.strip())
        query = query.where(or_(
            func.lower(Record.operator_name).like(pattern, escape="\\"),
            func.lower(Record.uploaded_by).like(pattern, escape="\\"),
            func.lower(Record.verified_by).like(pattern, escape="\\"),
        ))

    if filters.filename.strip():
        query = query.where(func.lower(Record.original_filename).like(_like(filters.filename.strip()), escape="\\"))

    if filters.equipment.strip():
        query = query.where(func.lower(Record.equipment_ref).like(_like(filters.equipment.strip()), escape="\\"))

    if filters.department.strip():
        query = query.where(func.lower(Record.department).like(_like(filters.department.strip()), escape="\\"))

    if filters.date_basis == "added":
        if filters.date_from:
            query = query.where(Record.uploaded_at >= datetime.combine(filters.date_from, datetime.min.time()))
        if filters.date_to:
            query = query.where(Record.uploaded_at < datetime.combine(filters.date_to + timedelta(days=1), datetime.min.time()))
    else:
        if filters.date_from:
            query = query.where(Record.document_date >= filters.date_from)
        if filters.date_to:
            query = query.where(Record.document_date <= filters.date_to)

    with SessionLocal() as db:
        total = db.scalar(select(func.count()).select_from(query.subquery()))
        records = db.scalars(
            query.order_by(
                Record.document_date.desc().nulls_last()
                if filters.date_basis != "added" else Record.uploaded_at.desc(),
                Record.uploaded_at.desc(),
            ).limit(limit).offset(offset)
        ).all()
        db.expunge_all()
    return list(records), int(total or 0)


def recent_records(limit: int = 8) -> list[Record]:
    with SessionLocal() as db:
        records = db.scalars(select(Record).order_by(Record.updated_at.desc()).limit(limit)).all()
        db.expunge_all()
        return list(records)


def count_records() -> dict:
    with SessionLocal() as db:
        rows = db.execute(
            select(Record.verification_status, func.count()).group_by(Record.verification_status)
        ).all()
    counts = {status: n for status, n in rows}
    counts["total"] = sum(counts.values())
    return counts


# =========================================================
# EXPORT
# =========================================================

def record_to_dict(record: Record) -> dict:
    return {
        "record_id": display_id(record),
        "record_uid": record.record_uid,
        "document_type": type_label(record.document_type),
        "document_type_key": record.document_type,
        "title": record.title,
        "document_date": record.document_date.isoformat() if record.document_date else None,
        "operator_name": record.operator_name,
        "department": record.department,
        "equipment": record.equipment_ref,
        "original_filename": record.original_filename,
        "file_type": record.file_type,
        "file_sha256": record.file_hash,
        "pages": record.page_count,
        "uploaded_at": record.uploaded_at.isoformat(timespec="seconds") if record.uploaded_at else None,
        "uploaded_by": record.uploaded_by,
        "capture_method": record.capture_method,
        "verification_status": STATUS_LABELS.get(record.verification_status, record.verification_status),
        "verified_by": record.verified_by,
        "verified_at": record.verified_at.isoformat(timespec="seconds") if record.verified_at else None,
        "reading_method": record.reading_method,
        "notes": record.notes,
        "fields": [
            {
                "label": f.get("label"), "value": f.get("value"),
                "as_read": f.get("extracted_value"),
                "status": FIELD_STATUS_LABELS.get(f.get("status"), f.get("status")),
                "confidence": f.get("confidence"),
            }
            for f in record.fields or []
        ],
        "tables": [
            {"title": t.get("title"), "columns": t.get("columns"), "rows": t.get("rows")}
            for t in record.tables or []
        ],
        "extracted_text": record.extracted_text,
    }


def record_to_json(record: Record) -> bytes:
    return json.dumps(record_to_dict(record), indent=2, ensure_ascii=False).encode("utf-8")


def record_to_csv(record: Record) -> bytes:
    """One record as a spreadsheet: details, fields, then any tables."""

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    info = record_to_dict(record)

    writer.writerow(["Section", "Item", "Value", "As read from document", "Status"])
    for key in ("record_id", "document_type", "title", "document_date", "operator_name",
                "department", "equipment", "original_filename", "uploaded_at",
                "uploaded_by", "verification_status", "verified_by", "verified_at", "notes"):
        writer.writerow(["Record", key.replace("_", " ").capitalize(), info[key] or "", "", ""])
    for field in info["fields"]:
        writer.writerow(["Field", field["label"], field["value"] or "", field["as_read"] or "", field["status"]])
    for table in info["tables"]:
        writer.writerow([])
        writer.writerow([table["title"]] + list(table["columns"]))
        for row in table["rows"]:
            writer.writerow([""] + list(row))

    return buffer.getvalue().encode("utf-8-sig")


def records_to_csv(records: list[Record]) -> bytes:
    """
    A list of records as one spreadsheet: one row per record, the shared
    columns first and then a column for every field label found.
    """

    import pandas as pd

    rows = []
    for record in records:
        info = record_to_dict(record)
        row = {
            "Record ID": info["record_id"],
            "Document type": info["document_type"],
            "Title": info["title"],
            "Document date": info["document_date"],
            "Operator / person": info["operator_name"],
            "Department / facility": info["department"],
            "Equipment": info["equipment"],
            "Original filename": info["original_filename"],
            "Added on": info["uploaded_at"],
            "Added by": info["uploaded_by"],
            "Status": info["verification_status"],
            "Verified by": info["verified_by"],
        }
        for field in info["fields"]:
            if field["value"]:
                row.setdefault(f"Field: {field['label']}", field["value"])
        rows.append(row)

    frame = pd.DataFrame(rows)
    return frame.to_csv(index=False).encode("utf-8-sig")


def records_to_json(records: list[Record]) -> bytes:
    return json.dumps([record_to_dict(r) for r in records], indent=2, ensure_ascii=False).encode("utf-8")


def table_to_csv(table: dict) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(table.get("columns", []))
    writer.writerows(table.get("rows", []))
    return buffer.getvalue().encode("utf-8-sig")
