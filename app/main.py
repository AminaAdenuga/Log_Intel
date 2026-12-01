from app.config import (
    PROJECT_NAME,
    PROJECT_VERSION,
    BASE_DIR,
    RAW_DATA_DIR,
    SYNTHETIC_DATA_DIR,
    DATABASE_DIR,
    ensure_directories,
)


def main() -> None:
    """Run the LogIntel application."""

    ensure_directories()

    print("=" * 50)
    print(f"{PROJECT_NAME} v{PROJECT_VERSION}")
    print("=" * 50)

    print("\nProject foundation is working.")

    print(f"\nProject directory:")
    print(BASE_DIR)

    print("\nData directories:")
    print(f"Raw data:       {RAW_DATA_DIR}")
    print(f"Synthetic data: {SYNTHETIC_DATA_DIR}")

    print("\nDatabase directory:")
    print(DATABASE_DIR)

    print("\nLogIntel is ready for Stage 2.")


if __name__ == "__main__":
    main()