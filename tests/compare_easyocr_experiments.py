
from pathlib import Path
import csv


PROJECT_DIR = Path(__file__).resolve().parent.parent

EVALUATION_DIR = (
    PROJECT_DIR
    / "data/processed/ocr/document_2/evaluation"
)

BASELINE_PATH = (
    EVALUATION_DIR / "easyocr_evaluation_predictions.csv"
)

SHARPENED_PATH = (
    EVALUATION_DIR / "easyocr_sharpened_evaluation_predictions.csv"
)


def load_results(path):
    if not path.exists():
        raise FileNotFoundError(
            f"Results file not found: {path}"
        )

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        return list(csv.DictReader(file))


def main():
    baseline = load_results(BASELINE_PATH)
    sharpened = load_results(SHARPENED_PATH)

    if len(baseline) != len(sharpened):
        raise ValueError(
            "The two experiments have different numbers of readings."
        )

    comparisons = []

    for original, enhanced in zip(baseline, sharpened):

        identity_fields = [
            "parameter_code",
            "reading_date",
            "expected_value",
        ]

        for field in identity_fields:
            if original[field] != enhanced[field]:
                raise ValueError(
                    f"Mismatch in {field}: "
                    f"{original[field]} != {enhanced[field]}"
                )

        baseline_correct = (
            original["exact_match"].strip().lower() == "true"
        )

        sharpened_correct = (
            enhanced["exact_match"].strip().lower() == "true"
        )

        if baseline_correct and sharpened_correct:
            category = "CORRECT_IN_BOTH"

        elif not baseline_correct and sharpened_correct:
            category = "FIXED_BY_SHARPENING"

        elif baseline_correct and not sharpened_correct:
            category = "DAMAGED_BY_SHARPENING"

        else:
            category = "INCORRECT_IN_BOTH"

        comparisons.append({
            "parameter_code": original["parameter_code"],
            "reading_date": original["reading_date"],
            "expected_value": original["expected_value"],
            "baseline_prediction": original["ocr_prediction"],
            "sharpened_prediction": enhanced["ocr_prediction"],
            "baseline_correct": baseline_correct,
            "sharpened_correct": sharpened_correct,
            "comparison": category,
        })

    categories = [
        "CORRECT_IN_BOTH",
        "FIXED_BY_SHARPENING",
        "DAMAGED_BY_SHARPENING",
        "INCORRECT_IN_BOTH",
    ]

    print("\n" + "=" * 75)
    print("EASYOCR EXPERIMENT COMPARISON")
    print("=" * 75)

    for category in categories:
        matching = [
            row for row in comparisons
            if row["comparison"] == category
        ]

        print(f"\n{category}: {len(matching)}")

        for row in matching:
            print(
                f'  {row["parameter_code"]} | '
                f'{row["reading_date"]} | '
                f'Expected: {row["expected_value"]} | '
                f'Baseline: {row["baseline_prediction"] or "[EMPTY]"} | '
                f'Sharpened: {row["sharpened_prediction"] or "[EMPTY]"}'
            )

    baseline_correct = sum(
        row["baseline_correct"] for row in comparisons
    )

    sharpened_correct = sum(
        row["sharpened_correct"] for row in comparisons
    )

    print("\n" + "=" * 75)
    print("SUMMARY")
    print("=" * 75)
    print(f"Total readings: {len(comparisons)}")
    print(
        f"Baseline: {baseline_correct}/{len(comparisons)} "
        f"({baseline_correct / len(comparisons) * 100:.2f}%)"
    )
    print(
        f"Sharpened: {sharpened_correct}/{len(comparisons)} "
        f"({sharpened_correct / len(comparisons) * 100:.2f}%)"
    )

    output_path = (
        EVALUATION_DIR / "easyocr_experiment_comparison.csv"
    )

    with output_path.open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=comparisons[0].keys(),
        )
        writer.writeheader()
        writer.writerows(comparisons)

    print(f"\nComparison saved to: {output_path}")


if __name__ == "__main__":
    main()
