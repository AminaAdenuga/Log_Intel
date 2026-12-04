import json
from pathlib import Path


OCR_FILE = Path(
    "data/processed/ocr/document_2/page_1_ocr_data.json"
)


def main():
    if not OCR_FILE.exists():
        raise FileNotFoundError(
            f"OCR data file not found: {OCR_FILE}"
        )

    data = json.loads(
        OCR_FILE.read_text(encoding="utf-8")
    )

    print("=" * 70)
    print("LOGINTEL OCR DIAGNOSTIC")
    print("=" * 70)

    print(f"\nTotal recognised words: {len(data)}")

    if not data:
        print("No OCR results found.")
        return

    confidences = [
        item["confidence"]
        for item in data
        if item["confidence"] >= 0
    ]

    if confidences:
        average_confidence = (
            sum(confidences) / len(confidences)
        )

        print(
            f"Average OCR confidence: "
            f"{average_confidence:.2f}"
        )

    # -----------------------------------------------------
    # LOW-CONFIDENCE WORDS
    # -----------------------------------------------------

    low_confidence = [
        item
        for item in data
        if 0 <= item["confidence"] < 60
    ]

    print(
        f"\nLow-confidence words (<60): "
        f"{len(low_confidence)}"
    )

    print("\nLOW-CONFIDENCE OCR RESULTS")
    print("-" * 70)

    for item in low_confidence:
        print(
            f'Text: "{item["text"]}" | '
            f'Confidence: {item["confidence"]:.1f} | '
            f'Position: '
            f'({item["left"]}, {item["top"]})'
        )

    # -----------------------------------------------------
    # HIGH-CONFIDENCE WORDS
    # -----------------------------------------------------

    high_confidence = [
        item
        for item in data
        if item["confidence"] >= 90
    ]

    print(
        f"\nHigh-confidence words (>=90): "
        f"{len(high_confidence)}"
    )

    print("\nHIGH-CONFIDENCE OCR RESULTS")
    print("-" * 70)

    for item in high_confidence[:30]:
        print(
            f'Text: "{item["text"]}" | '
            f'Confidence: {item["confidence"]:.1f}'
        )

    print("\n" + "=" * 70)


if __name__ == "__main__":
    main()