from datetime import date, datetime, time
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    LargeBinary,
    Numeric,
    String,
    Text,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, PortableJSON


# =========================================================
# EQUIPMENT
# =========================================================

class Equipment(Base):
    __tablename__ = "equipment"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    equipment_tag: Mapped[Optional[str]] = mapped_column(
        String(100),
        unique=True,
        nullable=True,
    )

    equipment_type: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )

    manufacturer: Mapped[Optional[str]] = mapped_column(
        String(150),
        nullable=True,
    )

    model: Mapped[Optional[str]] = mapped_column(
        String(150),
        nullable=True,
    )

    serial_number: Mapped[Optional[str]] = mapped_column(
        String(150),
        nullable=True,
    )

    location: Mapped[Optional[str]] = mapped_column(
        String(200),
        nullable=True,
    )

    active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    log_entries: Mapped[list["LogEntry"]] = relationship(
        back_populates="equipment"
    )


# =========================================================
# LOGBOOK
# =========================================================

class Logbook(Base):
    __tablename__ = "logbooks"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    year: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    site: Mapped[Optional[str]] = mapped_column(
        String(200),
        nullable=True,
    )

    logbook_type: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    documents: Mapped[list["Document"]] = relationship(
        back_populates="logbook",
        cascade="all, delete-orphan",
    )


# =========================================================
# DOCUMENT
# =========================================================

class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    logbook_id: Mapped[int] = mapped_column(
        ForeignKey("logbooks.id"),
        nullable=False,
    )

    original_filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    file_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    storage_path: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    file_hash: Mapped[str] = mapped_column(
        String(64),
        unique=True,
        nullable=False,
    )

    page_count: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
    )

    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    logbook: Mapped["Logbook"] = relationship(
        back_populates="documents"
    )

    pages: Mapped[list["Page"]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
    )


# =========================================================
# PAGE
# =========================================================

class Page(Base):
    __tablename__ = "pages"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id"),
        nullable=False,
    )

    page_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    image_path: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    image_hash: Mapped[Optional[str]] = mapped_column(
        String(64),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    document: Mapped["Document"] = relationship(
        back_populates="pages"
    )

    log_entries: Mapped[list["LogEntry"]] = relationship(
        back_populates="page",
    )

    __table_args__ = (
        UniqueConstraint(
            "document_id",
            "page_number",
            name="uq_document_page",
        ),
    )


# =========================================================
# LOG ENTRY
# =========================================================

class LogEntry(Base):
    __tablename__ = "log_entries"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    page_id: Mapped[int] = mapped_column(
        ForeignKey("pages.id"),
        nullable=False,
    )

    equipment_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("equipment.id"),
        nullable=True,
    )

    entry_date: Mapped[Optional[date]] = mapped_column(
        Date,
        nullable=True,
    )

    entry_time: Mapped[Optional[time]] = mapped_column(
        Time,
        nullable=True,
    )

    shift: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
    )

    technician: Mapped[Optional[str]] = mapped_column(
        String(200),
        nullable=True,
    )

    observation: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    action_taken: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    status: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    page: Mapped["Page"] = relationship(
        back_populates="log_entries"
    )

    equipment: Mapped[Optional["Equipment"]] = relationship(
        back_populates="log_entries"
    )

    measurements: Mapped[list["Measurement"]] = relationship(
        back_populates="log_entry",
        cascade="all, delete-orphan",
    )

    parts_replaced: Mapped[list["PartReplaced"]] = relationship(
        back_populates="log_entry",
        cascade="all, delete-orphan",
    )


# =========================================================
# MEASUREMENT
# =========================================================

class Measurement(Base):
    __tablename__ = "measurements"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    log_entry_id: Mapped[int] = mapped_column(
        ForeignKey("log_entries.id"),
        nullable=False,
    )

    parameter_code: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )

    parameter_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    raw_transcription: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    cleaned_text: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    numeric_value: Mapped[Optional[Decimal]] = mapped_column(
        Numeric,
        nullable=True,
    )

    unit: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
    )

    confidence: Mapped[Optional[Decimal]] = mapped_column(
        Numeric,
        nullable=True,
    )

    source_location: Mapped[Optional[dict]] = mapped_column(
        PortableJSON,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    log_entry: Mapped["LogEntry"] = relationship(
        back_populates="measurements"
    )


# =========================================================
# PART REPLACED
# =========================================================

class PartReplaced(Base):
    __tablename__ = "parts_replaced"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    log_entry_id: Mapped[int] = mapped_column(
        ForeignKey("log_entries.id"),
        nullable=False,
    )

    part_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    quantity: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
    )

    raw_transcription: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    log_entry: Mapped["LogEntry"] = relationship(
        back_populates="parts_replaced"
    )


# =========================================================
# REVIEW
# =========================================================

class Review(Base):
    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    table_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    record_id: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    field_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    original_value: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    corrected_value: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    reviewer: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    reason: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    reviewed_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )


# =========================================================
# AUDIT EVENT
# =========================================================

class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    entity_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    entity_id: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    action: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    actor: Mapped[Optional[str]] = mapped_column(
        String(200),
        nullable=True,
    )

    before_data: Mapped[Optional[dict]] = mapped_column(
        PortableJSON,
        nullable=True,
    )

    after_data: Mapped[Optional[dict]] = mapped_column(
        PortableJSON,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

# =========================================================
# UNIVERSAL INDUSTRIAL RECORDS
# =========================================================
#
# One row per submitted document (maintenance record, lab sheet,
# shift log, inspection sheet, ...).
#
# Columns hold the information every record shares and that people
# search by (date, person, equipment, department, filename, type,
# status). Document-specific information lives in the JSON
# columns ``fields`` and ``tables`` so that different document types
# can coexist without forcing them into one fixed template.
#
# ``fields`` is a list of dictionaries:
#   {
#     "key": "sample_id", "label": "Sample ID",
#     "value": "S-1043",            # current value (after any correction)
#     "extracted_value": "S-1O43",  # exactly what was read; never changed
#     "confidence": 0.62,           # 0-1, None when typed by a person
#     "status": "extracted" | "uncertain" | "not_found"
#               | "corrected" | "added",
#     "source_line": "Sample ID: S-1O43"
#   }
#
# ``tables`` is a list of {"title", "columns", "rows", "flags"}.


class Record(Base):
    __tablename__ = "records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    record_uid: Mapped[str] = mapped_column(
        String(36), unique=True, nullable=False, index=True,
    )

    document_type: Mapped[str] = mapped_column(
        String(60), nullable=False, index=True,
    )
    suggested_type: Mapped[Optional[str]] = mapped_column(String(60))
    type_confidence: Mapped[Optional[float]] = mapped_column(Float)

    title: Mapped[Optional[str]] = mapped_column(String(300))

    # Original file
    original_filename: Mapped[str] = mapped_column(
        String(255), nullable=False, index=True,
    )
    file_type: Mapped[str] = mapped_column(String(120), nullable=False)
    file_hash: Mapped[str] = mapped_column(
        String(64), nullable=False, index=True,
    )
    file_size: Mapped[Optional[int]] = mapped_column(Integer)
    storage_path: Mapped[str] = mapped_column(Text, nullable=False)
    page_count: Mapped[Optional[int]] = mapped_column(Integer)
    capture_method: Mapped[Optional[str]] = mapped_column(String(20))

    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False, index=True,
    )
    uploaded_by: Mapped[Optional[str]] = mapped_column(String(200), index=True)

    # Searchable core information (kept in step with ``fields``)
    document_date: Mapped[Optional[date]] = mapped_column(Date, index=True)
    operator_name: Mapped[Optional[str]] = mapped_column(String(200), index=True)
    department: Mapped[Optional[str]] = mapped_column(String(200), index=True)
    equipment_ref: Mapped[Optional[str]] = mapped_column(String(200), index=True)

    # Extraction results
    fields: Mapped[list] = mapped_column(PortableJSON, nullable=False, default=list)
    tables: Mapped[list] = mapped_column(PortableJSON, nullable=False, default=list)
    extracted_text: Mapped[Optional[str]] = mapped_column(Text)
    reading_method: Mapped[Optional[str]] = mapped_column(String(60))
    read_confidence: Mapped[Optional[float]] = mapped_column(Float)
    processing_notes: Mapped[Optional[list]] = mapped_column(PortableJSON)

    # Workflow
    processing_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="processed",
    )
    verification_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="needs_review", index=True,
    )
    verified_by: Mapped[Optional[str]] = mapped_column(String(200))
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    notes: Mapped[Optional[str]] = mapped_column(Text)

    # Lower-case text used for keyword search across every field.
    search_text: Mapped[Optional[str]] = mapped_column(Text)

    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow,
        nullable=False,
    )

    pages: Mapped[list["RecordPage"]] = relationship(
        back_populates="record",
        cascade="all, delete-orphan",
        order_by="RecordPage.page_number",
    )


class RecordPage(Base):
    __tablename__ = "record_pages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    record_id: Mapped[int] = mapped_column(
        ForeignKey("records.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    page_number: Mapped[int] = mapped_column(Integer, nullable=False)
    image_path: Mapped[Optional[str]] = mapped_column(Text)
    text: Mapped[Optional[str]] = mapped_column(Text)
    # Positioned text as read: [[text, confidence, left, top, right, bottom], ...]
    # per line. Kept so a record can be re-structured (for example when
    # a person corrects the document type) without reading it again.
    lines: Mapped[Optional[list]] = mapped_column(PortableJSON)
    reading_method: Mapped[Optional[str]] = mapped_column(String(60))
    confidence: Mapped[Optional[float]] = mapped_column(Float)

    record: Mapped["Record"] = relationship(back_populates="pages")

    __table_args__ = (
        UniqueConstraint("record_id", "page_number", name="uq_record_page"),
    )


class StoredFile(Base):
    """
    A copy of an original document or page image kept inside the
    database. Hosting such as Streamlit Community Cloud wipes its disk
    when the app restarts, so the database is the lasting copy; files on
    disk are rebuilt from here whenever they are missing.
    """

    __tablename__ = "stored_files"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    # The path the file is served from, as stored in records.storage_path
    # or record_pages.image_path.
    path: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    size: Mapped[int] = mapped_column(Integer, nullable=False)
    data: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False,
    )
