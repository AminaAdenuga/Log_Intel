import unittest

from sqlalchemy import inspect

from app.database import engine


class TestDatabase(unittest.TestCase):

    def test_database_connection(self):
        with engine.connect() as connection:
            result = connection.exec_driver_sql("SELECT 1")
            self.assertEqual(result.scalar(), 1)

    def test_required_tables_exist(self):
        inspector = inspect(engine)

        tables = inspector.get_table_names()

        required_tables = {
            "equipment",
            "logbooks",
            "documents",
            "pages",
            "log_entries",
            "measurements",
            "parts_replaced",
            "reviews",
            "audit_events",
        }

        for table in required_tables:
            self.assertIn(table, tables)


if __name__ == "__main__":
    unittest.main()