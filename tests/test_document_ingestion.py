import tempfile
import unittest
from pathlib import Path

from PIL import Image

from app.ingest_document import (
    calculate_sha256,
    validate_document,
)


class TestDocumentIngestion(unittest.TestCase):

    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.test_directory = Path(self.temp_directory.name)

    def tearDown(self):
        self.temp_directory.cleanup()

    def test_sha256_returns_consistent_hash(self):
        file_path = self.test_directory / "sample.txt"
        file_path.write_text("LogIntel test content")

        first_hash = calculate_sha256(file_path)
        second_hash = calculate_sha256(file_path)

        self.assertEqual(first_hash, second_hash)
        self.assertEqual(len(first_hash), 64)

    def test_valid_png_is_accepted(self):
        file_path = self.test_directory / "sample.png"

        image = Image.new("RGB", (100, 100))
        image.save(file_path)

        file_type = validate_document(file_path)

        self.assertEqual(file_type, "image/png")

    def test_unsupported_file_is_rejected(self):
        file_path = self.test_directory / "sample.txt"
        file_path.write_text("This is not a supported document.")

        with self.assertRaises(ValueError):
            validate_document(file_path)

    def test_missing_file_is_rejected(self):
        file_path = self.test_directory / "missing.png"

        with self.assertRaises(FileNotFoundError):
            validate_document(file_path)

    def test_corrupted_png_is_rejected(self):
        file_path = self.test_directory / "corrupted.png"
        file_path.write_text("This is not a real image.")

        with self.assertRaises(ValueError):
            validate_document(file_path)


if __name__ == "__main__":
    unittest.main()