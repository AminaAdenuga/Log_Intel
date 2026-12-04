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

GROUND_TRUTH_PATH = (
    PROJECT_DIR
    / "data/synthetic/logintel_ocr_ground_truth.csv"
)

OUTPUT_PATH = (
    PROJECT_DIR
    / "data/processed/ocr/document_2/evaluation/"
    "easyocr_confidence_evaluation.csv"
)

COLUMN_BOUNDARIES = [510, 615, 710, 815, 910, 1018, 1115]

ROW_BOUNDARIES = {
    "D16": (417, 438),
    "D10": (438, 457),
    "D21": (457, 477),
    "D11": (477, 497),
    "D28": (497, 517),
}


def load_ground_truth():
    with GROUND_TRUTH_PATH.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        return list(csv.DictReader(file))


def main():

    print("Loading EasyOCR model...")

    reader = easyocr.Reader(
        ["en"],
        gpu=False,
    )

    print("EasyOCR model loaded.")

    image = Image.open(IMAGE_PATH).convert("RGB")
    ground_truth = load_ground_truth()

    results = []

    for row in ground_truth:

        parameter = row["parameter_code"]
        reading_date = row["reading_date"]

        day_index = int(reading_date[-2:]) - 20

        left = COLUMN_BOUNDARIES[day_index]
        right = COLUMN_BOUNDARIES[day_index + 1]

        top, bottom = ROW_BOUNDARIES[parameter]

        crop = image.crop(
            (left, top, right, bottom)
        )

        crop = crop.resize(
            (crop.width * 6, crop.height * 6)
        )

        padded = Image.new(
            "RGB",
            (crop.width + 80, crop.height + 80),
            "white",
        )

        padded.paste(crop, (40, 40))

        padded_array = np.array(padded)

        detections = reader.readtext(
            padded_array,
            detail=1,
            paragraph=False,
            allowlist="0123456789",
        )

        prediction = "".join(
            str(item[1]).strip()
            for item in detections
        )

        confidences = [
            float(item[2])
            for item in detections
        ]

        if confidences:
            average_confidence = (
                sum(confidences) / len(confidences)
            )
        else:
            average_confidence = 0.0

        expected = str(
            row["expected_value"]
        ).strip()

        exact_match = prediction == expected

        results.append({
            "parameter": parameter,
            "reading_date": reading_date,
            "expected": expected,
            "prediction": prediction,
            "detection_count": len(detections),
            "average_confidence": round(
                average_confidence,
                4,
            ),
            "exact_match": exact_match,
        })

        print(
            f"{parameter} | {reading_date} | "
            f"Expected: {expected} | "
            f"Predicted: {prediction or '[EMPTY]'} | "
            f"Confidence: {average_confidence:.4f} | "
            f"{'CORRECT' if exact_match else 'INCORRECT'}"
        )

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

    correct = sum(
        row["exact_match"]
        for row in results
    )

    print("\n" + "=" * 70)
    print("EASYOCR CONFIDENCE EVALUATION")
    print("=" * 70)
    print(f"Total readings: {len(results)}")
    print(f"Correct: {correct}")
    print(
        f"Accuracy: {correct / len(results) * 100:.2f}%"
    )
    print(
        f"Results saved to: {OUTPUT_PATH}"
    )


if __name__ == "__main__":
    main()