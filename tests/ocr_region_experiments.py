from pathlib import Path
import json

from PIL import Image, ImageOps, ImageEnhance
import pytesseract
from pytesseract import Output


# =========================================================
# TESSERACT CONFIGURATION
# =========================================================

TESSERACT_EXE = Path(
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

if not TESSERACT_EXE.exists():
    raise FileNotFoundError(
        f"Tesseract executable not found at: {TESSERACT_EXE}"
    )

pytesseract.pytesseract.tesseract_cmd = str(
    TESSERACT_EXE
)


# =========================================================
# FILE PATHS
# =========================================================

IMAGE_PATH = Path(
    "data/raw/originals/"
    "98db61805ee5f53a8096b98e77e195eca981713d6e99c9e3883b571f45decc94.jpeg"
)

OUTPUT_DIR = Path(
    "data/processed/ocr/document_2/experiments"
)


# =========================================================
# IMAGE PREPROCESSING
# =========================================================

def preprocess(image):
    """
    Prepare a cropped image region for OCR.

    The original image is never modified.
    """

    grayscale = ImageOps.grayscale(image)

    grayscale = ImageEnhance.Contrast(
        grayscale
    ).enhance(1.5)

    grayscale = ImageEnhance.Sharpness(
        grayscale
    ).enhance(1.5)

    return grayscale.resize(
        (
            grayscale.width * 2,
            grayscale.height * 2
        )
    )


# =========================================================
# OCR REGION PROCESSING
# =========================================================

def run_ocr(name, image, config):
    """
    Run OCR on one document region.

    Saves:
    - processed image
    - raw OCR text
    - word-level OCR data
    """

    output_image = (
        OUTPUT_DIR / f"{name}.png"
    )

    output_text = (
        OUTPUT_DIR / f"{name}.txt"
    )

    output_json = (
        OUTPUT_DIR / f"{name}_ocr_data.json"
    )

    # Save the processed region.
    image.save(output_image)

    # -----------------------------------------------------
    # RAW TEXT OCR
    # -----------------------------------------------------

    text = pytesseract.image_to_string(
        image,
        config=config,
    )

    output_text.write_text(
        text,
        encoding="utf-8",
    )

    # -----------------------------------------------------
    # WORD-LEVEL OCR
    # -----------------------------------------------------

    data = pytesseract.image_to_data(
        image,
        config=config,
        output_type=Output.DICT,
    )

    words = []

    for index in range(len(data["text"])):

        text_value = data["text"][index].strip()

        if not text_value:
            continue

        try:
            confidence = float(
                data["conf"][index]
            )
        except (
            ValueError,
            TypeError,
        ):
            confidence = -1.0

        words.append(
            {
                "text": text_value,
                "confidence": confidence,
                "left": int(
                    data["left"][index]
                ),
                "top": int(
                    data["top"][index]
                ),
                "width": int(
                    data["width"][index]
                ),
                "height": int(
                    data["height"][index]
                ),
                "block_num": int(
                    data["block_num"][index]
                ),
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

    output_json.write_text(
        json.dumps(
            words,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    # -----------------------------------------------------
    # DIAGNOSTIC SUMMARY
    # -----------------------------------------------------

    valid_confidences = [
        item["confidence"]
        for item in words
        if item["confidence"] >= 0
    ]

    if valid_confidences:
        average_confidence = (
            sum(valid_confidences)
            / len(valid_confidences)
        )

        low_confidence_count = sum(
            1
            for confidence in valid_confidences
            if confidence < 60
        )

        high_confidence_count = sum(
            1
            for confidence in valid_confidences
            if confidence >= 90
        )
    else:
        average_confidence = 0.0
        low_confidence_count = 0
        high_confidence_count = 0

    print("\n" + "=" * 60)
    print(name)
    print("=" * 60)

    print(text)

    print("-" * 60)
    print(
        f"Recognised words: {len(words)}"
    )

    print(
        f"Average confidence: "
        f"{average_confidence:.2f}"
    )

    print(
        f"Low-confidence words (<60): "
        f"{low_confidence_count}"
    )

    print(
        f"High-confidence words (>=90): "
        f"{high_confidence_count}"
    )

    print(
        f"Saved OCR data to: "
        f"{output_json}"
    )


# =========================================================
# MAIN EXPERIMENT
# =========================================================

def main():

    if not IMAGE_PATH.exists():
        raise FileNotFoundError(
            f"Image not found: {IMAGE_PATH}"
        )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    with Image.open(IMAGE_PATH) as original:

        # -------------------------------------------------
        # REGION 1: DOCUMENT HEADER
        # -------------------------------------------------

        header = original.crop(
            (400, 0, 1250, 105)
        )

        header_processed = preprocess(
            header
        )

        run_ocr(
            "header_psm6",
            header_processed,
            "--oem 3 --psm 6",
        )

        # -------------------------------------------------
        # REGION 2: TABLE HEADER
        # -------------------------------------------------

        table_header = original.crop(
            (30, 95, 1240, 145)
        )

        table_header_processed = preprocess(
            table_header
        )

        run_ocr(
            "table_header_psm6",
            table_header_processed,
            "--oem 3 --psm 6",
        )

        # -------------------------------------------------
        # REGION 3: MAIN TABLE
        # -------------------------------------------------

        table = original.crop(
            (30, 100, 1240, 825)
        )

        table_processed = preprocess(
            table
        )

        run_ocr(
            "main_table_psm6",
            table_processed,
            "--oem 3 --psm 6",
        )

        # -------------------------------------------------
        # REGION 4: NUMERIC TABLE AREA
        # -------------------------------------------------

        numeric_table = original.crop(
            (500, 100, 1240, 825)
        )

        numeric_processed = preprocess(
            numeric_table
        )

        run_ocr(
            "numeric_table_psm6",
            numeric_processed,
            "--oem 3 --psm 6",
        )


if __name__ == "__main__":
    main()