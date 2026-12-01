from app.database import Base, engine

# Import models so SQLAlchemy knows about all tables.
from app import models  # noqa: F401


def create_tables() -> None:
    """Create all LogIntel database tables."""

    print("Creating LogIntel database tables...")

    Base.metadata.create_all(bind=engine)

    print("Database tables created successfully.")


if __name__ == "__main__":
    create_tables()