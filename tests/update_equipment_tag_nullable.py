from sqlalchemy import inspect, text

from app.database import engine


def update_equipment_tag() -> None:
    with engine.begin() as connection:
        connection.execute(
            text("""
                ALTER TABLE equipment
                ALTER COLUMN equipment_tag DROP NOT NULL
            """)
        )

    column = next(
        column
        for column in inspect(engine).get_columns("equipment")
        if column["name"] == "equipment_tag"
    )

    print("Equipment tag nullable:", column["nullable"])


if __name__ == "__main__":
    update_equipment_tag()