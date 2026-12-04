from sqlalchemy import JSON, create_engine, event
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import DATABASE_URL


# ---------------------------------------------------------
# DATABASE ENGINE
# ---------------------------------------------------------

IS_SQLITE = DATABASE_URL.startswith("sqlite")

if IS_SQLITE:
    # Make sure the folder for the SQLite file exists.
    from pathlib import Path

    _db_path = DATABASE_URL.split("///", 1)[-1]
    if _db_path and _db_path != ":memory:":
        Path(_db_path).parent.mkdir(parents=True, exist_ok=True)

engine = create_engine(
    DATABASE_URL,
    echo=False,
    pool_pre_ping=True,
    # Streamlit serves each browser session on its own thread.
    connect_args={"check_same_thread": False} if IS_SQLITE else {},
)


if IS_SQLITE:
    @event.listens_for(engine, "connect")
    def _sqlite_pragmas(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.close()


# JSON column type: JSONB on PostgreSQL, plain JSON elsewhere (SQLite).
PortableJSON = JSON().with_variant(JSONB(), "postgresql")


# ---------------------------------------------------------
# BASE MODEL
# ---------------------------------------------------------

class Base(DeclarativeBase):
    pass


# ---------------------------------------------------------
# DATABASE SESSION
# ---------------------------------------------------------

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)


def get_db():
    """
    Create a database session.

    The caller is responsible for closing the session.
    """
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()