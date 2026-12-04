# Project audit and work log

Audit date: 4 December 2026. This file covers the state of the project **before** the
universal records work, the decisions taken, and what changed.

## 1. State found at the start

| Area | Status | Finding |
|---|---|---|
| Project structure, settings (`config.py`) | COMPLETED | Clear layout. The app stopped at start-up if `DATABASE_URL` was missing. |
| PostgreSQL connection and models (`database.py`, `models.py`) | COMPLETED | Working, with 2 documents, 7 log entries and 32 measurements stored. |
| File validation, SHA-256 fingerprint, preserving originals (`ingest_document.py`) | COMPLETED | Sound and tested. Command line only. |
| Duplicate detection | PARTIALLY COMPLETED | Exact duplicates rejected by fingerprint, command line only. |
| OCR (`ocr.py`) | PARTIALLY COMPLETED | Tesseract only. The Tesseract path was hard-coded and the module failed to import without it. Tesseract could not read the handwritten sheet. |
| EasyOCR | PARTIALLY COMPLETED | Used only in experiment scripts, on single table cells cut out by hand. It gave the best results on handwriting. |
| Extraction and structuring (`extraction.py`, `parameter_registry.py`) | PARTIALLY COMPLETED | Limited to 5 parameter codes of one compressor sheet. |
| Document type identification | NOT IMPLEMENTED | |
| Database design for different document types | PARTIALLY COMPLETED | Built around shift logbooks (Logbook → Document → Page → LogEntry → Measurement). There was nowhere to store a laboratory or incident record. A document could not exist without a logbook. |
| Human review (`review_measurements.py`) | PARTIALLY COMPLETED | Command-line script tied to document 2 and a CSV file. |
| Upload and camera interface | NOT IMPLEMENTED | |
| Search (`retrieval.py`, `queries.py`) | PARTIALLY COMPLETED | Equipment + date only. |
| Export | NOT IMPLEMENTED | |
| `dashboard.py` | DEFECTIVE | Read the key `numeric_value`, but `get_equipment_readings` returns `value`, so the value column was always empty. The banner keys were also wrong. **Fixed.** |
| Tests | PARTIALLY COMPLETED | 18 unit tests passed. Three `test_*.py` files were scripts that query the real database when imported. Tests ran against the real database. |
| README | PARTIALLY COMPLETED | Described Stage 1 only. |

Other observations:

* `upload_package/` and `LogIntel_Source.zip` are copies of the code. They were left untouched.
* `.env.example` contained the real local database password. It was replaced with a placeholder.

## 2. Decisions

| Decision | Reason |
|---|---|
| Keep PostgreSQL and add a SQLite fallback | The existing database works and stays the default through `.env`. Without `DATABASE_URL` the app now uses `database/logintel.db`, so it runs on any computer. |
| Add `records` and `record_pages` tables next to the existing ones | New tables are added; existing tables and data are not altered. Shared, searchable information has its own columns, and the information specific to each type of document is stored as JSON. |
| EasyOCR as the main reader, Tesseract as fallback | Measured on the real sheet, Tesseract produced mostly noise. EasyOCR read the handwritten figures. |
| Remove grid lines before OCR | On the real sheet, EasyOCR's text detector skipped most values inside ruled cells. Removing the lines first took the oil-temperature row from 0 of 7 values found to 7 of 7. |
| Read text directly from digital PDFs and Word files | This text is exact and needs no OCR. |
| Rule-based classification and field extraction, no external AI service | Works offline and needs no credentials. Its behaviour is predictable and explainable. A person confirms every result. |
| Save a draft as soon as a document is read | Work is not lost if the browser closes. Drafts are clearly marked "Needs review" until approved. |
| Keep what was read separate from corrections | `extracted_value` is never overwritten, every correction is written to `audit_events` with the reviewer's name. |

## 3. Work completed

New modules: `document_reader.py`, `document_types.py`, `structuring.py`, `records.py` and
`streamlit_app.py`.

Changed modules: `config.py`, `database.py`, `models.py` (new tables; portable JSON),
`ocr.py` (Tesseract made optional), `ingest_document.py` (TIFF, WebP and BMP accepted) and
`dashboard.py` (defect fixed).

Tests: `tests/conftest.py` (isolated test database), `tests/test_records_workflow.py`,
`tests/sample_documents.py` (synthetic documents) and `tests/evaluate_full_page_reading.py`.

See the README for test results and limitations.
