
from pathlib import Path
import csv

from PIL import Image, ImageDraw

PROJECT_DIR = Path(__file__).resolve().parent.parent

IMAGE_PATH = (
    PROJECT_DIR
    / "data/raw/originals"
    / "98db61805ee5f53a8096b98e77e195eca981713d6e99c9e3883b571f45decc94.jpeg"
)

RESULTS_PATH = (
    PROJECT_DIR
    / "data/processed/ocr/document_2/evaluation/"
    "ocr_evaluation_predictions.csv"
)

OUTPUT_PATH = (
    PROJECT_DIR
    / "data/processed/ocr/document_2/evaluation/"
    "incorrect_ocr_cells.png"
)

GROUND_TRUTH = PROJECT_DIR / "data/synthetic/logintel_ocr_ground_truth.csv"

COLUMN_BOUNDARIES = [510, 615, 710, 815, 910, 1018, 1115]

ROW_BOUNDARIES = {
    "D16": (417, 438),
    "D10": (438, 457),
    "D21": (457, 477),
    "D11": (477, 497),
    "D28": (497, 517),
}


def main():
    with RESULTS_PATH.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        results = list(csv.DictReader(file))

    incorrect = [
        row for row in results
        if row["method"] == "grayscale"
        and row["psm"] == "7"
        and row["exact_match"].lower() != "true"
    ]

    image = Image.open(IMAGE_PATH).convert("RGB")

    cell_width = 300
    cell_height = 120
    padding = 15

    canvas = Image.new(
        "RGB",
        (cell_width * 2, cell_height * len(incorrect)),
        "white",
    )

    draw = ImageDraw.Draw(canvas)

    for index, result in enumerate(incorrect):
        parameter = result["parameter_code"]
        date = result["reading_date"]

        ground_truth_row = None

        with GROUND_TRUTH.open(
            "r", encoding="utf-8-sig", newline=""
        ) as file:
            ground_truth_rows = list(csv.DictReader(file))

        for row in ground_truth_rows:
            if (
                row["parameter_code"] == parameter
                and row["reading_date"] == date
            ):
                ground_truth_row = row
                break

        day_index = int(date[-2:]) - 20

        left = COLUMN_BOUNDARIES[day_index]
        right = COLUMN_BOUNDARIES[day_index + 1]

        top, bottom = ROW_BOUNDARIES[parameter]

        crop = image.crop((left, top, right, bottom))
        crop = crop.resize((cell_width, 70))

        x = (index % 2) * cell_width
        y = (index // 2) * cell_height

        canvas.paste(crop, (x, y + 35))

        expected = (
            ground_truth_row["expected_value"]
            if ground_truth_row else "Unknown"
        )

        predicted = result["ocr_prediction"].strip() or "[EMPTY]"

        label = (
            f"{parameter} | {date} | "
            f"Expected: {expected} | OCR: {predicted}"
        )

        draw.text((x + 5, y + 5), label, fill="black")

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(OUTPUT_PATH)

    print(f"Saved error inspection image to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
