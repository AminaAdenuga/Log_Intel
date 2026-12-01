import unittest

from app.config import (
    BASE_DIR,
    APP_DIR,
    DATA_DIR,
    RAW_DATA_DIR,
    SYNTHETIC_DATA_DIR,
    DATABASE_DIR,
    TESTS_DIR,
)


class TestProjectStructure(unittest.TestCase):

    def test_project_root_exists(self):
        self.assertTrue(BASE_DIR.exists())
        self.assertTrue(BASE_DIR.is_dir())

    def test_app_directory_exists(self):
        self.assertTrue(APP_DIR.exists())
        self.assertTrue(APP_DIR.is_dir())

    def test_data_directories_exist(self):
        self.assertTrue(DATA_DIR.exists())
        self.assertTrue(RAW_DATA_DIR.exists())
        self.assertTrue(SYNTHETIC_DATA_DIR.exists())

    def test_database_directory_exists(self):
        self.assertTrue(DATABASE_DIR.exists())
        self.assertTrue(DATABASE_DIR.is_dir())

    def test_tests_directory_exists(self):
        self.assertTrue(TESTS_DIR.exists())
        self.assertTrue(TESTS_DIR.is_dir())


if __name__ == "__main__":
    unittest.main()