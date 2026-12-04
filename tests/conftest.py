"""
Test isolation: every test session uses a throw-away SQLite database and
data folder, so tests never touch real records or the PostgreSQL
database configured in .env.

Set LOGINTEL_TEST_DATABASE_URL to run the tests against another database
(for example an empty PostgreSQL test database).
"""

import os
import tempfile
from pathlib import Path

_session_dir = Path(tempfile.mkdtemp(prefix="logintel_tests_"))

os.environ["DATABASE_URL"] = os.environ.get(
    "LOGINTEL_TEST_DATABASE_URL", f"sqlite:///{(_session_dir / 'test.db').as_posix()}"
)
os.environ["LOGINTEL_DATA_DIR"] = str(_session_dir / "data")

from app.config import ensure_directories  # noqa: E402
from app.records import init_db  # noqa: E402

ensure_directories()
init_db()

# These files are verification scripts for the earlier compressor-sheet
# pipeline: they run queries against the real database when imported.
# Run them directly (python -m tests.test_retrieval) rather than in pytest.
collect_ignore = [
    "test_queries.py",
    "test_retrieval.py",
    "test_reviewed_measurement_retrieval.py",
]
