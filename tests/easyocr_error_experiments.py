
from pathlib import Path
import csv

import easyocr
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter, ImageOps


PROJECT_DIR = Path(__file__).resolve().parent.parent

IMAGE_PATH = (
    PROJECT_DIR
    / "data/raw/originals"
    / "98db61805ee5f53a8096b98e77e195eca981713d6e99c9e3883b571f45decc94.jpeg"
)

OUTPUT_DIR = (
    PROJECT_DIR
    / "data/processed/ocr/document_2/experiments/"
    "easyocr_error_experiments"
)

COLUMN_BOUNDARIES = [510, 615, 710, 815, 910, 1018, 1115]

TEST_CELLS = [
    {
        "parameter": "D16",
        "date": "2024-11-21",
        "expected": "57",
        "row": (417, 438),
        "day_index": 1,
    },
    {
        "parameter": "D10",
        "date": "2024-11-21",
        "expected": "215",
        "row": (438, 457),
        "day_index": 1,
    },
]


def prepare_variants(crop):
    """Create alternative image versions for OCR comparison."""

    grayscale = ImageOps.grayscale(crop)

    contrast = ImageEnhance.Contrast(grayscale).enhance(1.5)

    sharpened = ImageEnhance.Sharpness(contrast).enhance(2.0)

    threshold_140 = grayscale.point(
        lambda pixel: 255 if pixel > 140 else 0
    )

    threshold_170 = grayscale.point(
        lambda pixel: 255 if pixel > 170 else 0
    )

    threshold_190 = grayscale.point(
        lambda pixel: 255 if pixel > 190 else 0
    )

    return {
        "grayscale": grayscale,
        "contrast": contrast,
        "sharpened": sharpened,
        "threshold_140": threshold_140,
        "threshold_170": threshold_170,
        "threshold_190": threshold_190,
    }


def prepare_for_easyocr(image):
    """Enlarge an image and add white padding."""

    image = image.resize(
        (image.width * 6, image.height * 6)
    )

    padded = Image.new(
        "RGB",
        (image.width + 80, image.height + 80),
        "white",
    )

    if image.mode != "RGB":
        image = image.convert("RGB")

    padded.paste(image, (40, 40))

    return np.array(padded)


def main():
    if not IMAGE_PATH.exists():
        raise FileNotFoundError(IMAGE_PATH)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading EasyOCR model...")

    reader = easyocr.Reader(
        ["en"],
        gpu=False,
    )

    print("EasyOCR model loaded.")

    image = Image.open(IMAGE_PATH).convert("RGB")

    results = []

    for cell in TEST_CELLS:
        parameter = cell["parameter"]
        date = cell["date"]
        expected = cell["expected"]

        left = COLUMN_BOUNDARIES[cell["day_index"]]
        right = COLUMN_BOUNDARIES[cell["day_index"] + 1]
        top, bottom = cell["row"]

        crop = image.crop((left, top, right, bottom))

        variants = prepare_variants(crop)

        print("\n" + "=" * 60)
        print(f"{parameter} | {date} | Expected: {expected}")
        print("=" * 60)

        for method, variant in variants.items():
            prepared = prepare_for_easyocr(variant)

            prediction_parts = reader.readtext(
                prepared,
                detail=0,
                paragraph=False,
                allowlist="0123456789",
            )

            prediction = "".join(
                str(part).strip()
                for part in prediction_parts
            )

            correct = prediction == expected

            results.append({
                "parameter": parameter,
                "date": date,
                "expected": expected,
                "method": method,
                "prediction": prediction,
                "exact_match": correct,
            })

            print(
                f"{method:15} | "
                f"Predicted: {prediction or '[EMPTY]':8} | "
                f"{'CORRECT' if correct else 'INCORRECT'}"
            )

            variant.save(
                OUTPUT_DIR
                / f"{parameter}_{method}.png"
            )

    results_path = OUTPUT_DIR / "experiment_results.csv"

    with results_path.open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=results[0].keys(),
        )
        writer.writeheader()
        writer.writerows(results)

    print("\nExperiment complete.")
    print(f"Results saved to: {results_path}")


if __name__ == "__main__":
    main()
