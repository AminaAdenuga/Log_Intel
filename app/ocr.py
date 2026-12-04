from pathlib import Path
import json
import shutil

import pytesseract
from PIL import Image
from pytesseract import Output

from app.config import BASE_DIR, TESSERACT_CMD


# =========================================================
# TESSERACT CONFIGURATION
# =========================================================

# Checked in this order: TESSERACT_CMD in .env, the PATH, then the
# default Windows install folder. A missing Tesseract no longer stops
# the application from starting; it is reported when OCR is attempted.

_WINDOWS_DEFAULT = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")


def find_tesseract() -> Path | None:
    candidates = []
    if TESSERACT_CMD:
        candidates.append(Path(TESSERACT_CMD))
    on_path = shutil.which("tesseract")
    if on_path:
        candidates.append(Path(on_path))
    candidates.append(_WINDOWS_DEFAULT)

    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None


TESSERACT_EXE = find_tesseract()
TESSERACT_AVAILABLE = TESSERACT_EXE is not None

if TESSERACT_AVAILABLE:
    pytesseract.pytesseract.tesseract_cmd = str(TESSERACT_EXE)


# =========================================================
# OCR STORAGE
# =========================================================

OCR_OUTPUT_DIR = (
    BASE_DIR / "data" / "processed" / "ocr"
)


# Initial baseline selected from our OCR experiments.
DEFAULT_OCR_CONFIG = "--oem 3 --psm 6"


# =========================================================
# TESSERACT INFORMATION
# =========================================================

def get_tesseract_version() -> str:
    """Return the installed Tesseract version."""
    return str(pytesseract.get_tesseract_version())


# =========================================================
# RAW TEXT EXTRACTION
# =========================================================

def extract_text_from_image(
    image_path: Path,
    config: str = DEFAULT_OCR_CONFIG,
) -> str:
    """
    Extract raw text from an image.

    The original image is opened read-only and is not modified.
    """

    if not image_path.exists():
        raise FileNotFoundError(
            f"Image not found: {image_path}"
        )

    try:
        with Image.open(image_path) as image:
            text = pytesseract.image_to_string(
                image,
                config=config,
            )

    except Exception as error:
        raise RuntimeError(
            f"OCR extraction failed for {image_path}"
        ) from error

    return text


# =========================================================
# WORD-LEVEL OCR DATA
# =========================================================

def extract_ocr_data(
    image_path: Path,
    config: str = DEFAULT_OCR_CONFIG,
) -> list[dict]:
    """
    Extract word-level OCR information.

    Each recognised word includes:
    - text
    - confidence
    - bounding-box position
    - page/block/paragraph/line information

    The original image is not modified.
    """

    if not image_path.exists():
        raise FileNotFoundError(
            f"Image not found: {image_path}"
        )

    try:
        with Image.open(image_path) as image:
            data = pytesseract.image_to_data(
                image,
                config=config,
                output_type=Output.DICT,
            )

    except Exception as error:
        raise RuntimeError(
            f"Detailed OCR extraction failed for {image_path}"
        ) from error

    results = []

    total_items = len(data["text"])

    for index in range(total_items):
        text = data["text"][index].strip()

        # Tesseract can return empty entries for spaces
        # or locations where no text was recognised.
        if not text:
            continue

        try:
            confidence = float(data["conf"][index])
        except (ValueError, TypeError):
            confidence = -1.0

        results.append(
            {
                "text": text,
                "confidence": confidence,
                "left": int(data["left"][index]),
                "top": int(data["top"][index]),
                "width": int(data["width"][index]),
                "height": int(data["height"][index]),
                "block_num": int(data["block_num"][index]),
                "paragraph_num": int(
                    data["par_num"][index]
                ),
                "line_num": int(
                    data["line_num"][index]
                ),
                "word_num": int(
                    data["word_num"][index]
                ),
            }
        )

    return results


# =========================================================
# SAVE RAW OCR TEXT
# =========================================================

def save_ocr_text(
    raw_text: str,
    document_id: int,
    page_number: int,
) -> Path:
    """
    Save the raw OCR output separately from the original document.
    """

    if document_id < 1 or page_number < 1:
        raise ValueError(
            "Document ID and page number must be positive integers."
        )

    output_directory = (
        OCR_OUTPUT_DIR / f"document_{document_id}"
    )

    output_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path = (
        output_directory / f"page_{page_number}.txt"
    )

    output_path.write_text(
        raw_text,
        encoding="utf-8",
    )

    return output_path


# =========================================================
# SAVE WORD-LEVEL OCR DATA
# =========================================================

def save_ocr_data(
    ocr_data: list[dict],
    document_id: int,
    page_number: int,
) -> Path:
    """
    Save detailed OCR results as JSON.

    This preserves the OCR text together with its
    confidence score and location on the page.
    """

    if document_id < 1 or page_number < 1:
        raise ValueError(
            "Document ID and page number must be positive integers."
        )

    output_directory = (
        OCR_OUTPUT_DIR / f"document_{document_id}"
    )

    output_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path = (
        output_directory / f"page_{page_number}_ocr_data.json"
    )

    output_path.write_text(
        json.dumps(
            ocr_data,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    return output_path