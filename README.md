# LogIntel — Industrial Records Digitisation and Retrieval

LogIntel turns paper industrial records into structured, searchable digital records.
You photograph or upload a document. LogIntel reads it, organises what it finds into
fields and tables, and shows you the result to check against the original. Approved
records are saved, with the original file, in a database you can search later by date,
name, equipment, filename, document type or any word from the document.

```
CAPTURE OR UPLOAD → EXTRACT → STRUCTURE → REVIEW → SAVE → SEARCH → RETRIEVE
```

![Add record](docs/screenshots/01_add_record.png)

> **Status:** a working prototype, tested on synthetic documents and on one real
> handwritten compressor sheet. It has not been deployed in an industrial facility.

---

## 1. The problem

Plants record a great deal on paper: shift logbooks, maintenance records, inspection
checklists, laboratory sheets, production reports and incident reports. Paper records are
hard to search. Finding one maintenance record can mean opening hundreds of files or
binders, and what is in them cannot easily be compared or exported.

## 2. Objectives

1. Accept photographs, scans, PDFs and Word files of **any** kind of industrial record.
2. Read the text, including handwriting where possible.
3. Organise it into structured fields and tables suited to the type of document, without
   forcing every document into one template.
4. Let a person check, correct and approve everything before it counts as verified.
5. Store records permanently, keep the original file, and detect duplicates.
6. Make records easy to find again and to export.
7. Be simple enough for someone with little computer experience.

## 3. Using the application

The application has three areas.

**Add record.** Choose *Take a photograph* or *Upload a document* (several files can be
chosen at once). LogIntel reads each file and opens **Check what was found**:

* The original appears beside the information read from it.
* Step 1: confirm the type of document. A type is suggested; changing it reorganises the
  fields.
* Step 2: check the details. Uncertain values are highlighted in yellow. Values the
  document does not contain are left empty, marked *Not found*, and never guessed.
* Step 3: check any table of readings. Low-certainty cells are highlighted, and *Correct
  values in this table* opens the table for editing.
* Approve and save, or save to check later.

**Find record.** One search bar plus filters for document type, date range (date on the
document, or date added), status, person, equipment, filename and department. The list of
results can be exported as CSV or JSON.

**View record.** The structured information, the original document (viewable and
downloadable), the record's status, its metadata and the history of changes. Export
buttons give CSV or JSON, and *Edit* corrects the record later. Each record has its own
link (`?record=…`).

| Find a record | View a record |
|---|---|
| ![Find](docs/screenshots/02_find_record.png) | ![View](docs/screenshots/03_view_record.png) |

Checking the real handwritten compressor sheet. Highlighted cells were read with low
certainty:

![Review of handwritten sheet](docs/screenshots/04_review_handwritten_sheet.png)

On a phone:

| Add | View |
|---|---|
| ![Mobile add](docs/screenshots/06_mobile_add.png) | ![Mobile view](docs/screenshots/07_mobile_view.png) |

## 4. Supported documents and formats

**Formats:** JPG, JPEG, PNG, PDF (digital or scanned), Word DOCX, TIFF (including
multi-page), WebP and BMP. The limit is 100 MB per file.

**Document types with suggested fields:**

| Type | Examples of fields looked for |
|---|---|
| Shift logbook | date, shift, unit, operator, equipment status, observations, abnormalities, handover notes |
| Daily operational report | report date, facility, prepared by, summary, issues |
| Maintenance record | date, equipment, technician, problem, findings, action taken, parts replaced, status, downtime |
| Equipment inspection sheet | date, equipment, inspector, result, findings, recommendations |
| Production report | date, department, supervisor, product, quantity, target, operating period, losses |
| Laboratory record | sample ID, sample date, parameter, value, unit, method, analyst, specification |
| Safety or incident report | date, time, location, reported by, people involved, type, description, root cause, corrective action |
| Equipment monitoring sheet | date, equipment or serial number, type, site, readings table |
| Work order | number, date raised, equipment, requested by, assigned to, priority, job description, status |
| Handover report | date, shift, handed over by, received by, plant status, pending tasks |
| Quality control record | date, batch or lot, product, inspector, parameter, result, specification, decision |
| Other document | date, name, department, equipment, subject, remarks |

These are suggestions, not templates:

* Any other `Label: value` information found in a document is kept as an extra field.
* Reviewers can add fields of their own.
* A new type can be added by editing `app/document_types.py`. No database change is needed.

## 5. How information is extracted

1. **Validate.** The file type, the file contents (not only its extension) and its size
   are checked. Empty and corrupted files are rejected with a plain message.
2. **Fingerprint.** A SHA-256 fingerprint of the file is calculated. If the same file was
   added before, it is not added again and the existing record is offered instead.
3. **Preserve.** The original is stored unchanged in `data/raw/originals/`. PDF and TIFF
   pages are also saved as images for viewing.
4. **Read** (`app/document_reader.py`):
   * Digital PDFs and Word files: the text is taken directly from the file. It is exact.
   * Photos and scans: OCR with EasyOCR, with Tesseract as the fallback. Before OCR, a
     working copy is rotated to match the phone's orientation, resized, and has table grid
     lines removed. On the real sheet, grid lines stopped most handwritten values from
     being detected.
   * Each piece of text keeps its position and a 0–1 confidence score.
5. **Structure** (`app/structuring.py`):
   * The type is suggested from weighted keywords, with words in the heading counting
     more.
   * Labelled values are found for the chosen type, including labels misspelt by OCR
     (for example, "Customor" is matched to "Customer").
   * Dates in common formats are converted to a standard form, and the text as read is
     kept.
   * Tables are rebuilt by grouping text into rows and lining columns up by their position
     on the page.
   * Anything with confidence below 0.70 is flagged *Check this*.
6. **Review.** A person confirms or corrects the information. Nothing is marked *Verified*
   without a named reviewer.

No external AI service is used, and no credentials are needed. Everything runs on the
local computer.

## 6. Data design

Three tables were added to the existing database. The tables built earlier for the
compressor sheet (`equipment`, `logbooks`, `documents`, `pages`, `log_entries`,
`measurements`, `reviews`) are unchanged. The existing `audit_events` table is reused for
the history of changes.

**`records`**: one row per submitted document.

| Group | Columns |
|---|---|
| Identity | `id`, `record_uid` (unique) |
| Type | `document_type`, `suggested_type`, `type_confidence`, `title` |
| Original file | `original_filename`, `file_type`, `file_hash` (SHA-256), `file_size`, `storage_path`, `page_count`, `capture_method` |
| Searchable core | `document_date`, `operator_name`, `department`, `equipment_ref`, `uploaded_at`, `uploaded_by` (all indexed) |
| Document-specific | `fields` (JSON), `tables` (JSON) |
| Reading | `extracted_text`, `reading_method`, `read_confidence`, `processing_notes` |
| Workflow | `processing_status`, `verification_status`, `verified_by`, `verified_at`, `notes`, `updated_at` |
| Search | `search_text`: lower-case text covering every field, table cell and the full text read |

The JSON columns hold what differs between document types:

* Each item in `fields` stores `value` (current), `extracted_value` (exactly as read, never
  overwritten), `confidence`, and a `status`: `extracted`, `uncertain`, `not_found`,
  `corrected`, `added` or `confirmed`.
* Each table in `tables` keeps its edited rows, its `original_rows` and the cells flagged
  as uncertain.

**`record_pages`**: one row per page, with its image, its text, and the positioned text as
read. Keeping the positioned text means a record can be re-organised for a different
document type without reading it again.

**`stored_files`**: a copy of every original file and page image (`path`, `sha256`,
`size`, `data`). Files are also written to `data/`, but on a server whose disk is wiped
on restart, such as Streamlit Community Cloud, LogIntel restores them from this table
when they are next needed. Originals therefore survive as long as the database does.

**`audit_events`**: who created, corrected, approved, re-typed or discarded each record,
with the before and after values.

**Database engine:** PostgreSQL when `DATABASE_URL` is set in `.env`; otherwise a SQLite
file at `database/logintel.db`. Both are tested. The new tables are created automatically
the first time the application starts.

## 7. Search

Search is implemented in `app/records.py` → `search_records`, as SQL with indexes on the
core columns.

* **Keywords:** every word must appear somewhere in the record (fields, tables, full text,
  filename, names, record ID).
* **Filters:** document type; date range, by date on the document or date added; status
  (Verified or Needs review); person (operator, uploader or approver); equipment;
  filename; department or facility.
* **Export:** the filtered list as CSV (one row per record, with a column for every field
  found) or JSON. A single record exports as CSV or JSON, and its tables as CSV.

## 8. Technologies

| Purpose | Technology |
|---|---|
| Application logic | Python 3 |
| Interface | Streamlit with custom styling (`.streamlit/config.toml`, CSS in `app/streamlit_app.py`) |
| Database | SQLAlchemy 2, PostgreSQL (psycopg) or SQLite |
| OCR | EasyOCR (PyTorch), Tesseract via pytesseract (fallback) |
| Image and PDF handling | Pillow, OpenCV (grid-line removal), PyMuPDF |
| Data and export | pandas, CSV, JSON |
| Tests | pytest; Playwright with Microsoft Edge for the browser test (not a project dependency) |

## 9. Installation

Requirements: Python 3.11 or newer.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows   (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
```

Notes:

* EasyOCR installs PyTorch, a large download. The first time a document is read, EasyOCR
  downloads its reading models (about 100 MB) into `~/.EasyOCR/`.
* Tesseract (optional fallback) must be installed separately. Set `TESSERACT_CMD` in
  `.env` if it is not on the PATH.
* Copy `.env.example` to `.env`. To use PostgreSQL, set `DATABASE_URL`. Remove that line to
  use SQLite.

## 10. Running

```bash
streamlit run app/streamlit_app.py
```

Then open http://localhost:8501.

* Synthetic documents for trying the application can be created with
  `python -m tests.sample_documents data/synthetic/samples`.
* **Phones on the same network:** open the *Network URL* Streamlit prints. Browsers only
  allow the camera on secure (`https://`) addresses or on `localhost`. Over a plain
  `http://` network address, use **Upload a document**: on a phone it offers *Take
  photo*, using the phone's own camera at full quality.

### Deploying to Streamlit Community Cloud

1. At https://share.streamlit.io choose **Create app → Deploy a public app from GitHub**,
   then select repository `AminaAdenuga/Log_Intel`, branch `main`, main file
   `app/streamlit_app.py`.
2. Create a free hosted PostgreSQL database, for example at https://neon.tech or
   https://supabase.com, and copy its connection string.
3. Under **Advanced settings**, select Python 3.12 and paste these secrets:
   ```toml
   DATABASE_URL = "postgresql://USER:PASSWORD@HOST/DBNAME?sslmode=require"
   OCR_MAG_RATIO = "1.0"
   OCR_ENGINE = "tesseract"
   ```
   The string can be pasted exactly as the provider gives it: `postgres://` and
   `postgresql://` are converted for the database driver automatically. Streamlit exposes
   top-level secrets as environment variables, which LogIntel reads. The password stays in
   Streamlit's secret settings and is never stored in the repository.
4. Deploy. The first build installs CPU-only PyTorch for EasyOCR (`requirements.txt`) and
   Tesseract (`packages.txt`). It takes several minutes.

Important on Streamlit Community Cloud:

* **Without `DATABASE_URL` everything is temporary.** The app uses SQLite on the server's
  disk, which is wiped whenever the app restarts or goes to sleep.
* **With `DATABASE_URL`, records, original files and page images are all kept** in the
  database (see `stored_files` in section 6) and survive restarts.
* **Database size.** Free database plans are small (about 0.5 GB at the time of writing;
  check the provider's current limits). Each document takes about its file size, plus page
  images for PDFs. The real compressor photo is 0.3 MB; full-resolution phone photos are
  often several MB. A free database therefore holds roughly a hundred to a few thousand
  documents, depending on the photos.
* **A public app can be used by anyone with the link.** There are no user accounts, so
  anyone can add, read, correct, approve and export records, and discard drafts.
  Approved records cannot be discarded. Use it with synthetic or non-confidential
  documents only, or make the app private in its settings.
* **Memory: handwriting reading does not fit on the free tier.** Handwriting recognition
  needs about 1.4–2.4 GB of memory, which exceeds the free Streamlit Community Cloud
  allowance. Measured on Windows, reading a photographed page peaked at about 2.4 GB with
  the default setting and about 1.4 GB with `OCR_MAG_RATIO = "1.0"` (which also lowered
  accuracy on the real sheet from 30 to 25 of 30 verified values). On Streamlit Community
  Cloud, with `OCR_MAG_RATIO = "1.0"`, the app stopped while loading the EasyOCR models
  after a photo was uploaded, with no error message in the log. This is consistent with the
  memory limit being exceeded.

  The online demo therefore uses Tesseract for photos and scans (`OCR_ENGINE =
  "tesseract"`). Tesseract needs far less memory and reads typed and printed documents,
  but it reads handwriting poorly, so those values must be corrected during review. Full
  handwriting reading runs locally. Digital PDFs and Word files need no OCR and are not
  affected. A server with more memory (for example 4 GB or more) would likely run
  EasyOCR online, but this has not been tested.

## 11. Testing and results

```bash
pytest -m "not ocr"     # 53 tests, about 3 seconds
pytest -m ocr           # 6 OCR tests, about 3 minutes
python -m tests.evaluate_full_page_reading   # accuracy on the real handwritten sheet
```

Tests use a temporary SQLite database and data folder (`tests/conftest.py`). They never
touch real records. All documents used in testing are **synthetic** and stamped as such,
except the real compressor sheet.

Results recorded on 4 December 2026 (Windows 11, CPU only):

* pytest: 59 of 59 passed (53 fast tests, 6 OCR tests).
* Browser end-to-end run (Edge): 23 of 23 checks passed.
* PostgreSQL: checked inside a transaction that was rolled back, so nothing was written.

| # | Test | Result | Evidence |
|---|---|---|---|
| 1 | Upload JPG | PASS | Work order JPG: type, number and people extracted (browser + pytest) |
| 2 | Upload PNG | PASS | Maintenance record PNG: all 11 fields found |
| 3 | Upload PDF | PASS | Digital lab PDF (exact text and table); scanned production PDF (OCR) |
| 4 | Camera capture | PARTIALLY WORKING / NOT VERIFIED on a phone | Passed in desktop Edge with a simulated camera showing a document. **Not tested on a physical phone or tablet.** |
| 5 | Handwritten information | PARTIALLY WORKING | Real compressor sheet: **30 of 30** human-verified values read exactly (5 temperature rows). Other rows contain misreadings (e.g. `Io6` for 106, `3 . 8` for 3.4), which are highlighted for checking. The handwriting-style font sample was read correctly. Free cursive writing has not been tested. |
| 6 | Typed documents | PASS | Typed PNG/JPG, scanned PDF, digital PDF, DOCX |
| 7 | Unclear handwriting or photo | PASS (as intended) | Blurred, tilted, dim photo: misread values, including a wrong date, were flagged *Check this*. Nothing was marked verified. |
| 8 | Different document types | PASS | 8 types identified correctly: maintenance, work order, laboratory, production, shift log, incident, inspection, monitoring |
| 9 | Review and correct | PASS | Corrected value saved; original reading kept; marked *Corrected*; recorded in the history |
| 10 | Save approved records | PASS | Verified with the reviewer's name and time |
| 11 | Search by date | PASS | Document-date range and date-added range |
| 12 | Search by operator name | PASS | Operator, uploader and approver names |
| 13 | Search by filename | PASS | |
| 14 | Search by equipment | PASS | |
| 15 | Retrieve original document | PASS | Downloaded file is byte-identical to the upload |
| 16 | Export | PASS | Record CSV/JSON, table CSV, filtered list CSV/JSON |
| 17 | Duplicate submissions | PASS | Exact duplicate refused and the existing record offered. A different photo of the same paperwork is flagged as a possible duplicate. |
| 18 | Invalid files | PASS | Fake PNG, corrupt PDF, empty file and `.txt` rejected with plain messages |
| 19 | Records kept after restart | PASS | A new process reads the saved record; the app restarted on the same database showed all records. With the disk copies deleted, original files and page images were restored byte-identical from the database (SQLite in pytest; PostgreSQL in a rolled-back transaction). |

Reading time on this computer (CPU only): 30–45 seconds per photographed or scanned
page, plus about 12 seconds when the reader first starts. Digital PDFs and Word files take
under a second.

## 12. Current limitations

* **No handwriting reading on the free online demo.** Handwriting recognition needs about
  1.4–2.4 GB of memory, which exceeds the free Streamlit Community Cloud allowance. The
  online demo uses Tesseract for photos; full handwriting reading runs locally. See
  section 10.
* **Handwriting accuracy varies.** Neat figures in a table are read well; untidy or cursive
  writing is not. Every record needs a person's check, and the application is designed
  around that.
* **Photos should be taken straight on.** There is no automatic correction of tilt or
  perspective. A strongly angled photo can misalign table columns.
* **Fields depend on labels.** Information is found where the document labels it
  ("Technician: …"). Paragraphs without labels are not split into fields, but every word
  in them is searchable.
* **The type suggestion is keyword-based.** It can be wrong for unusual documents. The
  reviewer confirms it.
* English only. Ambiguous dates such as 03/04/2025 are read day-first unless
  `DATE_ORDER=month_first` is set.
* Only the first 10 pages of a scanned PDF are read automatically (`MAX_OCR_PAGES`). All
  pages are stored and viewable.
* Word files are shown as their text, not as page images. Old `.doc` and spreadsheet files
  are not supported.
* **No user accounts.** Names are typed in, not authenticated. LogIntel should only be run
  on a trusted network.
* The browser camera needs `https://` or `localhost`; see section 10.
* Measurements from the earlier compressor-sheet pipeline (the `measurements` table) are
  not shown in the new search. The same sheet can be added through the application.

## 13. Possible future improvements

These are proposals and are not implemented:

* Automatic straightening and cropping of photographed pages.
* Saved layouts for forms that recur, so known cells map straight to named readings.
* A handwriting model fine-tuned on corrected records.
* User accounts and roles (operator, reviewer, supervisor).
* Full-text search indexes (PostgreSQL `tsvector` or SQLite FTS5) for very large
  collections.
* Reading documents in the background, so people can carry on while large batches are
  processed.
* Excel export, and importing the earlier compressor measurements into `records`.

## 14. Project structure

```
app/
  streamlit_app.py     Interface: Add / Find / View record
  records.py           Workflow: submit, review, search, export, audit trail
  document_reader.py   Reading PDF, DOCX and images (OCR) into positioned lines
  structuring.py       Type suggestion, field extraction, tables, dates
  document_types.py    Catalogue of document types and their fields
  ingest_document.py   File validation, fingerprinting, PDF page images
  models.py            Database tables (earlier pipeline + records)
  database.py, config.py
  ocr.py, extraction.py, dashboard.py, ...   Earlier compressor-sheet pipeline
tests/
  test_records_workflow.py      Workflow tests (pytest)
  sample_documents.py           Synthetic test documents
  evaluate_full_page_reading.py Accuracy on the real sheet
docs/
  AUDIT.md             Audit of the project before this work, and decisions
  screenshots/
```
