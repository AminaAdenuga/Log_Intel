import os
from pathlib import Path

from dotenv import load_dotenv


# ---------------------------------------------------------
# PROJECT PATHS
# ---------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

APP_DIR = BASE_DIR / "app"

DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
SYNTHETIC_DATA_DIR = DATA_DIR / "synthetic"

DATABASE_DIR = BASE_DIR / "database"

TESTS_DIR = BASE_DIR / "tests"


# ---------------------------------------------------------
# ENVIRONMENT VARIABLES
# ---------------------------------------------------------

load_dotenv(BASE_DIR / ".env")


# ---------------------------------------------------------
# PROJECT INFORMATION
# ---------------------------------------------------------

PROJECT_NAME = os.getenv("APP_NAME", "LogIntel")
PROJECT_VERSION = os.getenv("APP_VERSION", "0.1.0")
APP_ENV = os.getenv("APP_ENV", "development")


# ---------------------------------------------------------
# DATABASE
# ---------------------------------------------------------

DATABASE_URL = os.getenv("DATABASE_URL")


if not DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL is not set. "
        "Please add DATABASE_URL to your .env file."
    )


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
        DATABASE_DIR,
        TESTS_DIR,
    ]

    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)