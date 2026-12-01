from pathlib import Path


# Project root
BASE_DIR = Path(__file__).resolve().parent.parent


# Main project directories
APP_DIR = BASE_DIR / "app"
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
SYNTHETIC_DATA_DIR = DATA_DIR / "synthetic"
DATABASE_DIR = BASE_DIR / "database"
TESTS_DIR = BASE_DIR / "tests"


# Project information
PROJECT_NAME = "LogIntel"
PROJECT_VERSION = "0.1.0"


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