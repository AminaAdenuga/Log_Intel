from pathlib import Path
import csv

import easyocr
import numpy as np
from PIL import Image


PROJECT_DIR = Path(__file__).resolve().parent.parent

IMAGE_PATH = (
    PROJECT_DIR
    / "data/raw/originals"
    / "98db61805ee5f53a8096b98e77e195eca981713d6e99c9e3883b571f45decc94.jpeg"
)

OUTPUT_PATH = (
    PROJECT_DIR
    / "data/processed/ocr/document_2/experiments/"
    "easyocr_detection_experiments.csv"
)

COLUMN_BOUNDARIES = [510, 615, 710, 815, 910, 1018, 1115]

TEST_CELLS = [
    {
        "parameter": "D10",
        "date": "2024-11-22",
        "expected": "224",
        "row": (438, 457),
        "day_index": 2,
    },
    {
        "parameter": "D11",
        "date": "2024-11-24",
        "expected": "122",
        "row": (477, 497),
        "day_index": 4,
    },
]


def main():
    if not IMAGE_PATH.exists():
        raise FileNotFoundError(IMAGE_PATH)

    print("Loading EasyOCR model...")

    reader = easyocr.Reader(
        ["en"],
        gpu=False,
    )

    print("EasyOCR model loaded.")

    image = Image.open(IMAGE_PATH).convert("RGB")

    experiments = [
        {
            "name": "default",
            "text_threshold": 0.7,
            "low_text": 0.4,
            "link_threshold": 0.4,
            "mag_ratio": 1.0,
        },
        {
            "name": "lower_text_threshold",
            "text_threshold": 0.5,
            "low_text": 0.4,
            "link_threshold": 0.4,
            "mag_ratio": 1.0,
        },
        {
            "name": "higher_text_threshold",
            "text_threshold": 0.9,
            "low_text": 0.4,
            "link_threshold": 0.4,
            "mag_ratio": 1.0,
        },
        {
            "name": "lower_link_threshold",
            "text_threshold": 0.7,
            "low_text": 0.4,
            "link_threshold": 0.2,
            "mag_ratio": 1.0,
        },
        {
            "name": "higher_link_threshold",
            "text_threshold": 0.7,
            "low_text": 0.4,
            "link_threshold": 0.7,
            "mag_ratio": 1.0,
        },
        {
            "name": "larger_mag_ratio",
            "text_threshold": 0.7,
            "low_text": 0.4,
            "link_threshold": 0.4,
            "mag_ratio": 1.5,
        },
    ]

    results = []

    for cell in TEST_CELLS:
        left = COLUMN_BOUNDARIES[cell["day_index"]]
        right = COLUMN_BOUNDARIES[cell["day_index"] + 1]

        top, bottom = cell["row"]

        crop = image.crop(
            (left, top, right, bottom)
        )

        crop = crop.resize(
            (crop.width * 6, crop.height * 6)
        )

        crop_array = np.array(crop)

        print("\n" + "=" * 70)
        print(
            f'{cell["parameter"]} | {cell["date"]} | '
            f'Expected: {cell["expected"]}'
        )
        print("=" * 70)

        for experiment in experiments:

            detections = reader.readtext(
                crop_array,
                detail=1,
                paragraph=False,
                allowlist="0123456789",
                text_threshold=experiment["text_threshold"],
                low_text=experiment["low_text"],
                link_threshold=experiment["link_threshold"],
                mag_ratio=experiment["mag_ratio"],
            )

            prediction = "".join(
                str(item[1]).strip()
                for item in detections
            )

            exact_match = prediction == cell["expected"]

            print(
                f'{experiment["name"]:25} | '
                f'Prediction: {prediction or "[EMPTY]":8} | '
                f'{"CORRECT" if exact_match else "INCORRECT"}'
            )

            results.append({
                "parameter": cell["parameter"],
                "date": cell["date"],
                "expected": cell["expected"],
                "experiment": experiment["name"],
                "prediction": prediction,
                "exact_match": exact_match,
            })

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with OUTPUT_PATH.open(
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

    print("\n" + "=" * 70)
    print("EXPERIMENT COMPLETE")
    print("=" * 70)
    print(f"Results saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()