
from pathlib import Path
import csv

import pytesseract
from PIL import Image, ImageOps, ImageEnhance


# =========================================================
# CONFIGURATION
# =========================================================

TESSERACT_EXE = Path(
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

if not TESSERACT_EXE.exists():
    raise FileNotFoundError(
        f"Tesseract not found: {TESSERACT_EXE}"
    )

pytesseract.pytesseract.tesseract_cmd = str(
    TESSERACT_EXE
)


IMAGE_PATH = Path(
    "data/raw/originals/"
    "98db61805ee5f53a8096b98e77e195eca981713d6e99c9e3883b571f45decc94.jpeg"
)

GROUND_TRUTH_PATH = Path(
    "data/synthetic/logintel_ocr_ground_truth.csv"
)

OUTPUT_DIR = Path(
    "data/processed/ocr/document_2/evaluation"
)

PREDICTIONS_PATH = (
    OUTPUT_DIR / "ocr_evaluation_predictions.csv"
)


# =========================================================
# TABLE COORDINATES
# =========================================================

ROWS = [
    ("D16", 417, 438),
    ("D10", 438, 457),
    ("D21", 457, 477),
    ("D11", 477, 497),
    ("D28", 497, 517),
]

COLUMN_BOUNDARIES = [
    510, 615, 710, 815, 910, 1018, 1115
]

DATES = [
    "2024-11-20",
    "2024-11-21",
    "2024-11-22",
    "2024-11-23",
    "2024-11-24",
    "2024-11-25",
]

CELL_PADDING = 4

PSM_MODES = [7, 8, 13]


# =========================================================
# PREPROCESSING
# =========================================================

def prepare_variants(cell):

    grayscale = ImageOps.grayscale(cell)

    contrast = ImageEnhance.Contrast(
        grayscale
    ).enhance(1.8)

    enlarged = contrast.resize(
        (
            contrast.width * 6,
            contrast.height * 6,
        ),
        Image.Resampling.LANCZOS,
    )

    variants = {
        "grayscale": enlarged,
        "threshold_140": enlarged.point(
            lambda pixel: 255 if pixel > 140 else 0
        ),
        "threshold_170": enlarged.point(
            lambda pixel: 255 if pixel > 170 else 0
        ),
        "threshold_190": enlarged.point(
            lambda pixel: 255 if pixel > 190 else 0
        ),
    }

    return {
        name: ImageOps.expand(
            image,
            border=35,
            fill="white",
        )
        for name, image in variants.items()
    }


# =========================================================
# OCR
# =========================================================

def recognise(image, psm):

    config = (
        f"--oem 3 --psm {psm} "
        "-c tessedit_char_whitelist=0123456789"
    )

    return pytesseract.image_to_string(
        image,
        config=config,
    ).strip()


# =========================================================
# LOAD GROUND TRUTH
# =========================================================

def load_ground_truth():

    if not GROUND_TRUTH_PATH.exists():
        raise FileNotFoundError(
            f"Ground truth not found: {GROUND_TRUTH_PATH}"
        )

    ground_truth = {}

    with GROUND_TRUTH_PATH.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:

            key = (
                row["parameter_code"],
                row["reading_date"],
            )

            ground_truth[key] = str(
                int(float(row["expected_value"]))
            )

    if len(ground_truth) != 30:
        raise ValueError(
            f"Expected 30 reference readings, "
            f"but found {len(ground_truth)}."
        )

    return ground_truth


# =========================================================
# MAIN EVALUATION
# =========================================================

def main():

    if not IMAGE_PATH.exists():
        raise FileNotFoundError(
            f"Original image not found: {IMAGE_PATH}"
        )

    ground_truth = load_ground_truth()

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    predictions = []

    with Image.open(IMAGE_PATH) as original:

        print("=" * 75)
        print("LOGINTEL OCR BENCHMARK")
        print("=" * 75)

        for parameter_code, row_top, row_bottom in ROWS:

            for column_index, reading_date in enumerate(DATES):

                left = (
                    COLUMN_BOUNDARIES[column_index]
                    + CELL_PADDING
                )

                right = (
                    COLUMN_BOUNDARIES[column_index + 1]
                    - CELL_PADDING
                )

                cell = original.crop(
                    (
                        left,
                        row_top + 2,
                        right,
                        row_bottom - 2,
                    )
                )

                variants = prepare_variants(cell)

                key = (
                    parameter_code,
                    reading_date,
                )

                expected = ground_truth[key]

                for method, processed in variants.items():

                    for psm in PSM_MODES:

                        prediction = recognise(
                            processed,
                            psm,
                        )

                        exact_match = (
                            prediction == expected
                        )

                        predictions.append({
                            "parameter_code": parameter_code,
                            "reading_date": reading_date,
                            "method": method,
                            "psm": psm,
                            "expected_value": expected,
                            "ocr_prediction": prediction,
                            "exact_match": exact_match,
                        })

        # Save every individual OCR attempt.
        with PREDICTIONS_PATH.open(
            "w",
            encoding="utf-8-sig",
            newline="",
        ) as file:

            fieldnames = list(
                predictions[0].keys()
            )

            writer = csv.DictWriter(
                file,
                fieldnames=fieldnames,
            )

            writer.writeheader()
            writer.writerows(predictions)

    # =====================================================
    # SUMMARY BY CONFIGURATION
    # =====================================================

    print("\nRESULTS BY OCR CONFIGURATION")
    print("-" * 75)

    configurations = sorted({
        (row["method"], row["psm"])
        for row in predictions
    })

    for method, psm in configurations:

        results = [
            row
            for row in predictions
            if row["method"] == method
            and row["psm"] == psm
        ]

        correct = sum(
            row["exact_match"]
            for row in results
        )

        total = len(results)

        accuracy = correct / total * 100

        print(
            f"{method:16} | "
            f"PSM {psm:2} | "
            f"{correct:2}/{total} correct | "
            f"{accuracy:6.2f}%"
        )

    print("\n" + "=" * 75)
    print(f"Total OCR attempts: {len(predictions)}")
    print(f"Saved predictions: {PREDICTIONS_PATH}")
    print("=" * 75)


if __name__ == "__main__":
    main()
