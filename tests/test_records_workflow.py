"""
Tests of the complete records workflow:

submit -> extract -> structure -> review -> save -> search -> retrieve -> export

Documents are SYNTHETIC (see tests/sample_documents.py) except the real
handwritten compressor sheet used in the OCR accuracy test.
Run quickly without OCR:  pytest -m "not ocr"
"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

from app import records as svc
from app.config import BASE_DIR
from app.document_reader import lines_from_plain_text
from app.structuring import classify, parse_date, structure_document
from tests.sample_documents import make_samples

REAL_SHEET = BASE_DIR / "data/raw/originals/98db61805ee5f53a8096b98e77e195eca981713d6e99c9e3883b571f45decc94.jpeg"


@pytest.fixture(scope="session")
def samples(tmp_path_factory):
    return make_samples(tmp_path_factory.mktemp("samples"))


def submit(path: Path, who="Test Uploader", method="upload"):
    return svc.submit_document(path.read_bytes(), path.name, uploaded_by=who, capture_method=method)


def field(record, key):
    return next(f for f in record.fields if f["key"] == key)


@pytest.fixture(scope="session")
def lab(samples):
    return submit(samples["lab_pdf"]).record


@pytest.fixture(scope="session")
def inspection(samples):
    return submit(samples["inspection_docx"]).record


# ---------------------------------------------------------
# Structuring (no OCR)
# ---------------------------------------------------------

@pytest.mark.parametrize("text, expected", [
    ("14/03/2025", date(2025, 3, 14)),
    ("2025-03-14", date(2025, 3, 14)),
    ("3 June 2025", date(2025, 6, 3)),
    ("June 3rd, 2025", date(2025, 6, 3)),
    ("05.08.25", date(2025, 8, 5)),
    ("12/25/2024", date(2024, 12, 25)),   # unambiguous month-first
    ("no date here", None),
    ("31/02/2025", None),                 # impossible date
])
def test_parse_date(text, expected):
    assert parse_date(text) == expected


@pytest.mark.parametrize("text, expected_type", [
    ("MAINTENANCE RECORD\nTechnician: A\nAction taken: replaced seal\nParts replaced: seal", "maintenance"),
    ("LABORATORY TEST SHEET\nSample ID: 22\nAnalyst: B\nTest method: ASTM D445", "laboratory"),
    ("NIGHT SHIFT LOGBOOK\nShift: Night\nOperator on duty: C", "shift_log"),
    ("INCIDENT REPORT\nNear miss at boiler\nInjury: none\nRoot cause: leak", "safety_incident"),
    ("WORK ORDER\nWork order no: 12\nPriority: High\nAssigned to: D", "work_order"),
    ("Shopping list\nbread\nmilk", "other"),
])
def test_classification(text, expected_type):
    assert classify(lines_from_plain_text(text))[0] == expected_type


def test_fields_are_only_taken_from_the_document():
    text = "MAINTENANCE RECORD\nDate: 14/03/2025\nTechnician: Musa Ibrahim\nAction taken: Replaced seal"
    result = structure_document(lines_from_plain_text(text))
    fields = {f["key"]: f for f in result["fields"]}
    assert fields["person"]["value"] == "Musa Ibrahim"
    assert fields["document_date"]["value"] == "2025-03-14"
    assert fields["document_date"]["extracted_value"] == "14/03/2025"
    # Not in the document -> empty and marked, never invented.
    assert fields["equipment"]["value"] == "" and fields["equipment"]["status"] == "not_found"
    assert fields["parts_replaced"]["status"] == "not_found"


def test_heading_is_not_mistaken_for_a_value():
    result = structure_document(lines_from_plain_text("EQUIPMENT INSPECTION SHEET\nInspector: H"), "inspection")
    assert {f["key"]: f for f in result["fields"]}["equipment"]["status"] == "not_found"


def test_low_confidence_values_are_flagged():
    lines = lines_from_plain_text("Technician: Musa Ibrahim", confidence=0.4)
    result = structure_document(lines, "maintenance")
    person = {f["key"]: f for f in result["fields"]}["person"]
    assert person["status"] == "uncertain"


def test_unknown_labels_are_kept_as_extra_fields():
    text = "MAINTENANCE RECORD\nTechnician: A\nPermit number: PTW-7781"
    result = structure_document(lines_from_plain_text(text), "maintenance")
    extra = [f for f in result["fields"] if f["key"].startswith("x_")]
    assert any(f["label"] == "Permit number" and f["value"] == "PTW-7781" for f in extra)


# ---------------------------------------------------------
# Submission: formats, duplicates, invalid files
# ---------------------------------------------------------

def test_digital_pdf_lab_record(lab):
    assert lab.document_type == "laboratory"
    assert lab.reading_method == "pdf_text"
    assert field(lab, "sample_id")["value"] == "LAB-2291"
    assert field(lab, "person")["value"] == "Grace Eze"
    assert lab.document_date == date(2025, 6, 3)
    table = lab.tables[0]
    assert table["columns"] == ["Parameter", "Result", "Unit", "Specification"]
    assert ["Water content", "120", "ppm", "< 200"] in table["rows"]
    assert lab.verification_status == "needs_review"
    assert svc.absolute(lab.pages[0].image_path).exists()   # page picture for viewing


def test_docx_inspection_sheet(inspection):
    assert inspection.document_type == "inspection"
    assert inspection.equipment_ref == "C-201 Air compressor"
    assert inspection.operator_name == "Halima Danjuma"
    assert inspection.tables[0]["rows"][1] == ["Belt tension", "Not OK", "Belt worn, replace"]


def test_original_is_preserved_byte_for_byte(samples, lab):
    stored = svc.absolute(lab.storage_path)
    assert stored.read_bytes() == samples["lab_pdf"].read_bytes()
    assert lab.original_filename == "lab_test_sheet_LAB-2291.pdf"


def test_duplicate_submission_is_detected(samples, lab):
    again = submit(samples["lab_pdf"])
    assert again.record is None and again.duplicate_of.id == lab.id


@pytest.mark.parametrize("key, message", [
    ("invalid_png", "invalid or corrupted"),
    ("invalid_pdf", "invalid or corrupted"),
    ("unsupported_txt", "cannot be used"),
])
def test_invalid_files_are_rejected(samples, key, message):
    result = submit(samples[key])
    assert result.record is None and message in result.error


def test_empty_file_is_rejected():
    assert "empty" in svc.submit_document(b"", "blank.png").error


# ---------------------------------------------------------
# Review, approval, audit trail
# ---------------------------------------------------------

def test_review_correction_and_approval(lab):
    with pytest.raises(ValueError):
        svc.save_review(lab.id, reviewer="", approve=True)

    with pytest.raises(ValueError):
        svc.save_review(lab.id, reviewer="Rev", approve=True, field_values={"document_date": "not a date"})

    saved = svc.save_review(
        lab.id, reviewer="Quality Supervisor", approve=True,
        field_values={"person": "Grace N. Eze", "unit": "cSt"},
        new_fields=[("Batch reference", "B-55")],
        notes="Checked against paper copy.",
    )
    person = field(saved, "person")
    assert person["value"] == "Grace N. Eze"
    assert person["extracted_value"] == "Grace Eze"          # what was read is kept
    assert person["status"] == "corrected"
    assert field(saved, "unit")["status"] == "added"
    assert field(saved, "sample_id")["status"] == "confirmed"
    assert any(f["label"] == "Batch reference" for f in saved.fields)
    assert saved.verification_status == "verified" and saved.verified_by == "Quality Supervisor"
    assert saved.operator_name == "Grace N. Eze"             # searchable column follows

    history = svc.get_history(lab.id)
    assert [e.action for e in history][:1] == ["created"]
    approved = [e for e in history if e.action == "approved"][-1]
    assert approved.actor == "Quality Supervisor"
    assert approved.after_data["changes"]["Analyst"] == {"from": "Grace Eze", "to": "Grace N. Eze"}


def test_table_correction_saved(inspection):
    tables = [dict(t) for t in inspection.tables]
    rows = [list(r) for r in tables[0]["rows"]]
    rows[0][2] = "Topped up 0.5 L"
    tables[0] = {**tables[0], "rows": rows}
    saved = svc.save_review(inspection.id, reviewer="Rev", approve=False, tables=tables)
    assert saved.tables[0]["rows"][0][2] == "Topped up 0.5 L"
    assert saved.tables[0]["original_rows"][0][2] == "Topped up"
    assert saved.verification_status == "needs_review"


def test_changing_type_keeps_what_a_person_typed(tmp_path):
    from tests.sample_documents import _write_docx
    path = tmp_path / "pump_check.docx"
    _write_docx(path, ["PUMP INSPECTION", "Inspector: Ade Okon", "Equipment: P-300"], [["Item", "Condition"], ["Seal", "OK"]], [])
    rec = submit(path).record
    assert rec.document_type == "inspection"
    rec = svc.save_review(rec.id, reviewer="R", approve=False, field_values={"person": "Ade B. Okon"})
    changed = svc.change_document_type(rec.id, "maintenance", "R")
    assert changed.document_type == "maintenance"
    assert field(changed, "person")["value"] == "Ade B. Okon"
    assert field(changed, "person")["label"] == "Maintenance operator"
    assert field(changed, "equipment")["value"] == "P-300"


# ---------------------------------------------------------
# Search and export
# ---------------------------------------------------------

def ids(found):
    return {r.id for r in found[0]}


def test_search(lab, inspection):
    S = svc.SearchFilters
    assert lab.id in ids(svc.search_records(S(keywords="LAB-2291")))
    assert lab.id in ids(svc.search_records(S(keywords="viscosity astm")))
    assert lab.id not in ids(svc.search_records(S(keywords="viscosity compressor")))
    assert lab.id in ids(svc.search_records(S(person="grace")))
    assert lab.id in ids(svc.search_records(S(person="test uploader")))       # uploader name
    assert inspection.id in ids(svc.search_records(S(equipment="c-201")))
    assert inspection.id in ids(svc.search_records(S(filename="inspection_sheet")))
    assert inspection.id in ids(svc.search_records(S(document_type="inspection")))
    by_date = ids(svc.search_records(S(date_from=date(2025, 6, 3), date_to=date(2025, 6, 3))))
    assert lab.id in by_date and inspection.id not in by_date
    today = ids(svc.search_records(S(date_basis="added", date_from=date.today(), date_to=date.today())))
    assert {lab.id, inspection.id} <= today
    assert lab.id in ids(svc.search_records(S(status="verified")))
    assert inspection.id in ids(svc.search_records(S(status="needs_review")))
    assert ids(svc.search_records(S(keywords="100%_"))) == set()               # wildcards escaped


def test_exports(lab, inspection):
    lab = svc.get_record(lab.id)
    single = svc.record_to_csv(lab).decode("utf-8-sig")
    assert "LAB-2291" in single and "Water content" in single
    data = json.loads(svc.record_to_json(lab))
    assert data["verification_status"] == "Verified" and data["tables"][0]["rows"]
    many = svc.records_to_csv([lab, svc.get_record(inspection.id)]).decode("utf-8-sig")
    assert many.count("\n") == 3 and "Field: Sample identification" in many


def test_records_survive_a_restart(lab):
    """A brand-new Python process (as after restarting the app) finds the record."""
    code = (
        "from app import records as s;"
        f"r = s.get_record({lab.id});"
        "print(r.verification_status, r.original_filename)"
    )
    output = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, cwd=BASE_DIR,
        env={**__import__("os").environ}, check=True,
    ).stdout.strip().splitlines()[-1]
    assert output == "verified lab_test_sheet_LAB-2291.pdf"


def test_discard_draft_but_not_verified(samples, lab):
    png = samples["maintenance_png"]
    copy = png.with_name("discard_me.png")
    from PIL import Image
    Image.open(png).convert("L").save(copy)              # different bytes, valid image
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr("app.records.read_document", lambda *a, **k: __import__(
            "app.document_reader", fromlist=["DocumentReading"]).DocumentReading())
        draft = submit(copy).record
    stored = svc.absolute(draft.storage_path)
    assert stored.exists()
    svc.delete_record(draft.id, "R")
    assert svc.get_record(draft.id) is None and not stored.exists()
    with pytest.raises(ValueError):
        svc.delete_record(lab.id, "R")


# ---------------------------------------------------------
# OCR (slower)
# ---------------------------------------------------------

@pytest.mark.ocr
@pytest.mark.parametrize("key, expected_type, checks", [
    ("maintenance_png", "maintenance", {"equipment": "P-104A", "person": "Musa Ibrahim", "document_date": "2025-03-14"}),
    ("work_order_jpg", "work_order", {"work_order_no": "WO-58213", "person": "Fatima Yusuf"}),
    ("production_scanned_pdf", "production", {"person": "Adaeze Nwosu", "document_date": "2025-07-21"}),
    ("shift_handwriting_jpg", "shift_log", {"department": "Boiler House", "document_date": "2025-08-05"}),
])
def test_ocr_documents(samples, key, expected_type, checks):
    record = submit(samples[key]).record
    assert record.reading_method.startswith("ocr:")
    assert record.document_type == expected_type
    for name, value in checks.items():
        assert field(record, name)["value"] == value, name


@pytest.mark.ocr
def test_unclear_photo_is_flagged_not_trusted(samples):
    record = submit(samples["incident_unclear_jpg"]).record
    assert record.verification_status == "needs_review"
    assert any(f["status"] == "uncertain" for f in record.fields)


@pytest.mark.ocr
@pytest.mark.skipif(not REAL_SHEET.exists(), reason="real compressor sheet not available")
def test_real_handwritten_sheet_accuracy():
    from tests.evaluate_full_page_reading import evaluate
    outcome = evaluate()
    assert outcome["correct"] >= 27, outcome   # 30/30 when last measured


# ---------------------------------------------------------
# Files kept in the database (cloud restarts wipe the disk)
# ---------------------------------------------------------

def test_files_survive_loss_of_the_disk_copy(samples, tmp_path):
    from app.database import SessionLocal
    from app.models import StoredFile
    from sqlalchemy import select

    source = samples["work_order_jpg"]
    copy = tmp_path / "wo_disk_test.png"
    from PIL import Image
    Image.open(source).save(copy)
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr("app.records.read_document", lambda *a, **k: __import__(
            "app.document_reader", fromlist=["DocumentReading"]).DocumentReading())
        record = submit(copy).record

    # PDF too: original plus a rendered page image.
    pdf_record = svc.get_record(svc.find_by_hash(svc.calculate_sha256(samples["lab_pdf"])).id)

    for rec in (record, pdf_record):
        paths = list(dict.fromkeys([rec.storage_path] + [p.image_path for p in rec.pages if p.image_path]))
        originals = {p: svc.absolute(p).read_bytes() for p in paths}
        for p in paths:                       # simulate a wiped server disk
            svc.absolute(p).unlink()
        for p, data in originals.items():
            assert svc.file_bytes(p) == data  # rebuilt from the database
            assert svc.absolute(p).exists()

    svc.delete_record(record.id, "R")
    with SessionLocal() as db:
        left = db.scalars(select(StoredFile).where(StoredFile.path == record.storage_path)).all()
    assert left == []


def test_hosted_postgres_address_is_accepted(monkeypatch):
    import importlib
    import app.config as config
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@ep-x.neon.tech/db?sslmode=require")
    try:
        assert importlib.reload(config).DATABASE_URL.startswith("postgresql+psycopg://u:p@ep-x")
        monkeypatch.setenv("DATABASE_URL", "postgres://u:p@host/db")
        assert importlib.reload(config).DATABASE_URL == "postgresql+psycopg://u:p@host/db"
    finally:
        monkeypatch.undo()
        importlib.reload(config)
