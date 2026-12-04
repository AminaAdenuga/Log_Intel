import os
from pathlib import Path

from dotenv import load_dotenv


# ---------------------------------------------------------
# PROJECT PATHS
# ---------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

# Settings from .env (existing environment variables take precedence).
load_dotenv(BASE_DIR / ".env")

APP_DIR = BASE_DIR / "app"

# LOGINTEL_DATA_DIR lets tests (or a deployment) keep documents elsewhere.
DATA_DIR = Path(os.getenv("LOGINTEL_DATA_DIR") or BASE_DIR / "data")
RAW_DATA_DIR = DATA_DIR / "raw"
SYNTHETIC_DATA_DIR = DATA_DIR / "synthetic"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
EXPORTS_DIR = DATA_DIR / "exports"

DATABASE_DIR = BASE_DIR / "database"

TESTS_DIR = BASE_DIR / "tests"


# ---------------------------------------------------------
# PROJECT INFORMATION
# ---------------------------------------------------------

PROJECT_NAME = os.getenv("APP_NAME", "LogIntel")
PROJECT_VERSION = os.getenv("APP_VERSION", "0.1.0")
APP_ENV = os.getenv("APP_ENV", "development")


# ---------------------------------------------------------
# DATABASE
# ---------------------------------------------------------

# PostgreSQL is used when DATABASE_URL is set (see .env.example).
# Without it, LogIntel falls back to a local SQLite file so the
# application can run on any computer with no database server.

DEFAULT_SQLITE_PATH = DATABASE_DIR / "logintel.db"

_raw_url = (os.getenv("DATABASE_URL") or "").strip()
# Neon's dashboard can show the address wrapped as  psql 'postgresql://...'
if _raw_url.startswith("psql "):
    _raw_url = _raw_url[5:].strip()
_raw_url = _raw_url.strip("'\"").strip()

DATABASE_URL = _raw_url or f"sqlite:///{DEFAULT_SQLITE_PATH.as_posix()}"

# Hosted providers (Neon, Supabase, ...) give "postgres://" or
# "postgresql://" addresses; SQLAlchemy needs the driver name added.
for _prefix in ("postgres://", "postgresql://"):
    if DATABASE_URL.startswith(_prefix):
        DATABASE_URL = "postgresql+psycopg://" + DATABASE_URL[len(_prefix):]
        break


# ---------------------------------------------------------
# DOCUMENT READING (OCR)
# ---------------------------------------------------------

# "auto"      : EasyOCR when installed (best for handwriting), else Tesseract
# "easyocr"   : always EasyOCR
# "tesseract" : always Tesseract (faster, weaker on handwriting)
OCR_ENGINE = os.getenv("OCR_ENGINE", "auto").strip().lower()

# Optional explicit path to tesseract.exe when it is not on PATH.
TESSERACT_CMD = os.getenv("TESSERACT_CMD", "").strip()

# EasyOCR text-detection magnification. 1.5 found more handwritten
# values on the real sheet; 1.0 is faster and uses less memory (useful
# on small cloud servers).
OCR_MAG_RATIO = float(os.getenv("OCR_MAG_RATIO", "1.5"))

# Pages of a scanned PDF that are read automatically. Every page is
# still stored; only reading time is limited.
MAX_OCR_PAGES = int(os.getenv("MAX_OCR_PAGES", "10"))

# Values read with less certainty than this are flagged for checking.
LOW_CONFIDENCE_THRESHOLD = float(os.getenv("LOW_CONFIDENCE_THRESHOLD", "0.70"))

# How to read ambiguous dates such as 03/04/2024: "day_first" or "month_first".
DATE_ORDER = os.getenv("DATE_ORDER", "day_first").strip().lower()


# ---------------------------------------------------------
# DIRECTORY SETUP
# ---------------------------------------------------------

def ensure_directories() -> None:
    """Create required project directories if they do not exist."""

    directories = [
        APP_DIR,
        DATA_DIR,
        RAW_DATA_DIR,
        SYNTHETIC_DATA_DIR,
        PROCESSED_DATA_DIR,
        EXPORTS_DIR,
        DATABASE_DIR,
        TESTS_DIR,
    ]

    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)