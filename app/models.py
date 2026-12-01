from datetime import date, datetime, time
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    Time,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


# =========================================================
# EQUIPMENT
# =========================================================

class Equipment(Base):
    __tablename__ = "equipment"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    equipment_tag: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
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
        JSONB,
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
        JSONB,
        nullable=True,
    )

    after_data: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )