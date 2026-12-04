
from pathlib import Path
import csv
import numpy as np

import easyocr
from PIL import Image, ImageOps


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
    "easyocr_grayscale_evaluation_predictions.csv"
)
DEBUG_IMAGE_DIR = (
    PROJECT_DIR
    / "data/processed/ocr/document_2/evaluation/"
    "grayscale_cell_images"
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
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        return list(csv.DictReader(file))


def main():
    if not IMAGE_PATH.exists():
        raise FileNotFoundError(IMAGE_PATH)

    if not GROUND_TRUTH_PATH.exists():
        raise FileNotFoundError(GROUND_TRUTH_PATH)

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

        crop = image.crop((left, top, right, bottom))

       # Enlarge the cell.
        crop = ImageOps.grayscale(crop)
        crop = crop.resize(
    (crop.width * 6, crop.height * 6)
)

        # Add white space around the cell.
        padded = Image.new(
            "RGB",
            (crop.width + 80, crop.height + 80),
            "white",
        )

        padded.paste(crop, (40, 40))
                        # Save the exact image sent to EasyOCR.
        if (
            (parameter == "D10" and reading_date == "2024-11-22")
            or
            (parameter == "D11" and reading_date == "2024-11-24")
        ):
            DEBUG_IMAGE_DIR.mkdir(
                parents=True,
                exist_ok=True,
            )

            padded.save(
                DEBUG_IMAGE_DIR
                / f"{parameter}_{reading_date}_grayscale.png"
            )


        
        padded_array = np.array(padded)
        prediction_parts = reader.readtext(
            padded_array,
            detail=0,
            paragraph=False,
            allowlist="0123456789",
        )

        prediction = "".join(
            str(part).strip()
            for part in prediction_parts
        )

        expected = str(row["expected_value"]).strip()

        exact_match = prediction == expected

        results.append({
            "document_id": row["document_id"],
            "page_number": row["page_number"],
            "parameter_code": parameter,
            "parameter_name": row["parameter_name"],
            "reading_date": reading_date,
            "expected_value": expected,
            "ocr_prediction": prediction,
            "exact_match": exact_match,
        })

        print(
            f"{parameter} | {reading_date} | "
            f"Expected: {expected} | "
            f"Predicted: {prediction or '[EMPTY]'} | "
            f"{'CORRECT' if exact_match else 'INCORRECT'}"
        )

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with OUTPUT_PATH.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=results[0].keys(),
        )
        writer.writeheader()
        writer.writerows(results)

    correct = sum(
        result["exact_match"]
        for result in results
    )

    blanks = sum(
        not result["ocr_prediction"]
        for result in results
    )

    incorrect_nonempty = len(results) - correct - blanks

    print("\n" + "=" * 60)
    print("EASYOCR BENCHMARK")
    print("=" * 60)
    print(f"Total readings: {len(results)}")
    print(f"Correct: {correct}")
    print(f"Accuracy: {correct / len(results) * 100:.2f}%")
    print(f"Blank predictions: {blanks}")
    print(f"Incorrect non-empty predictions: {incorrect_nonempty}")
    print(f"\nResults saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
