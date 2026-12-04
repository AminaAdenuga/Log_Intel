
from pathlib import Path
import csv
from collections import defaultdict


RESULTS_PATH = Path(
    "data/processed/ocr/document_2/evaluation/"
    "ocr_evaluation_predictions.csv"
)


def main():

    if not RESULTS_PATH.exists():
        raise FileNotFoundError(RESULTS_PATH)

    with RESULTS_PATH.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:

        results = list(csv.DictReader(file))

    # Analyse our best-performing configuration.
    selected = [
        row for row in results
        if row["method"] == "grayscale"
        and row["psm"] == "7"
    ]

    by_parameter = defaultdict(list)

    for row in selected:
        by_parameter[row["parameter_code"]].append(row)

    print("=" * 70)
    print("LOGINTEL OCR ERROR ANALYSIS")
    print("Configuration: Grayscale + PSM 7")
    print("=" * 70)

    total_correct = 0
    total_blank = 0

    print("\nPERFORMANCE BY PARAMETER")
    print("-" * 70)

    for parameter, rows in by_parameter.items():

        correct = sum(
            row["exact_match"].lower() == "true"
            for row in rows
        )

        blank = sum(
            not row["ocr_prediction"].strip()
            for row in rows
        )

        total_correct += correct
        total_blank += blank

        print(
            f"{parameter}: "
            f"{correct}/{len(rows)} correct | "
            f"{blank} blank predictions"
        )

    print("\nINCORRECT READINGS")
    print("-" * 70)

    for row in selected:

        if row["exact_match"].lower() != "true":

            prediction = (
                row["ocr_prediction"].strip()
                or "[EMPTY]"
            )

            print(
                f'{row["parameter_code"]} | '
                f'{row["reading_date"]} | '
                f'Expected: {row["expected_value"]} | '
                f'Predicted: {prediction}'
            )

    print("\nSUMMARY")
    print("-" * 70)

    print(f"Total readings: {len(selected)}")
    print(f"Correct: {total_correct}")
    print(f"Blank predictions: {total_blank}")
    print(
        f"Non-empty incorrect predictions: "
        f"{len(selected) - total_correct - total_blank}"
    )

    print("=" * 70)


if __name__ == "__main__":
    main()
