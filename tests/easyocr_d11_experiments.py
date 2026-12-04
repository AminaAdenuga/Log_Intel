
from pathlib import Path
import csv

import easyocr
import numpy as np
from PIL import Image, ImageEnhance, ImageOps, ImageFilter


PROJECT_DIR = Path(__file__).resolve().parent.parent

IMAGE_PATH = (
    PROJECT_DIR
    / "data/raw/originals"
    / "98db61805ee5f53a8096b98e77e195eca981713d6e99c9e3883b571f45decc94.jpeg"
)

OUTPUT_DIR = (
    PROJECT_DIR
    / "data/processed/ocr/document_2/experiments/"
    "easyocr_d11_experiments"
)

COLUMN_BOUNDARIES = [510, 615, 710, 815, 910, 1018, 1115]

TEST_CELLS = [
    {
        "date": "2024-11-20",
        "expected": "148",
        "day_index": 0,
    },
    {
        "date": "2024-11-21",
        "expected": "125",
        "day_index": 1,
    },
]

ROW_TOP = 477
ROW_BOTTOM = 497


def prepare_variants(crop):
    grayscale = ImageOps.grayscale(crop)

    contrast_125 = ImageEnhance.Contrast(
        grayscale
    ).enhance(1.25)

    contrast_150 = ImageEnhance.Contrast(
        grayscale
    ).enhance(1.5)

    contrast_175 = ImageEnhance.Contrast(
        grayscale
    ).enhance(1.75)

    sharpened = ImageEnhance.Sharpness(
        grayscale
    ).enhance(2.0)

    median_filtered = grayscale.filter(
        ImageFilter.MedianFilter(size=3)
    )

    threshold_120 = grayscale.point(
        lambda pixel: 255 if pixel > 120 else 0
    )

    threshold_140 = grayscale.point(
        lambda pixel: 255 if pixel > 140 else 0
    )

    threshold_160 = grayscale.point(
        lambda pixel: 255 if pixel > 160 else 0
    )

    return {
        "grayscale": grayscale,
        "contrast_125": contrast_125,
        "contrast_150": contrast_150,
        "contrast_175": contrast_175,
        "sharpened": sharpened,
        "median_filtered": median_filtered,
        "threshold_120": threshold_120,
        "threshold_140": threshold_140,
        "threshold_160": threshold_160,
    }


def prepare_for_easyocr(image):
    image = image.resize(
        (image.width * 6, image.height * 6)
    )

    image = image.convert("RGB")

    padded = Image.new(
        "RGB",
        (image.width + 80, image.height + 80),
        "white",
    )

    padded.paste(image, (40, 40))

    return np.array(padded)


def main():
    if not IMAGE_PATH.exists():
        raise FileNotFoundError(IMAGE_PATH)

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    print("Loading EasyOCR model...")

    reader = easyocr.Reader(
        ["en"],
        gpu=False,
    )

    print("EasyOCR model loaded.")

    image = Image.open(IMAGE_PATH).convert("RGB")

    results = []

    for cell in TEST_CELLS:
        left = COLUMN_BOUNDARIES[cell["day_index"]]
        right = COLUMN_BOUNDARIES[cell["day_index"] + 1]

        crop = image.crop(
            (left, ROW_TOP, right, ROW_BOTTOM)
        )

        variants = prepare_variants(crop)

        print("\n" + "=" * 65)
        print(
            f'D11 | {cell["date"]} | '
            f'Expected: {cell["expected"]}'
        )
        print("=" * 65)

        for method, variant in variants.items():
            prepared = prepare_for_easyocr(variant)

            predictions = reader.readtext(
                prepared,
                detail=0,
                paragraph=False,
                allowlist="0123456789",
            )

            prediction = "".join(
                str(part).strip()
                for part in predictions
            )

            correct = prediction == cell["expected"]

            results.append({
                "parameter": "D11",
                "date": cell["date"],
                "expected": cell["expected"],
                "method": method,
                "prediction": prediction,
                "exact_match": correct,
            })

            print(
                f"{method:18} | "
                f"Predicted: {prediction or '[EMPTY]':8} | "
                f"{'CORRECT' if correct else 'INCORRECT'}"
            )

            variant.save(
                OUTPUT_DIR
                / f'D11_{cell["date"]}_{method}.png'
            )

    results_path = OUTPUT_DIR / "d11_experiment_results.csv"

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
