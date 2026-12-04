
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


IMAGE_PATH = Path(
    "data/raw/originals/"
    "98db61805ee5f53a8096b98e77e195eca981713d6e99c9e3883b571f45decc94.jpeg"
)

OUTPUT_PATH = Path(
    "data/processed/ocr/document_2/experiments/"
    "ground_truth_30_cells.png"
)

# Approximate row boundaries from the original document.
ROWS = [
    ("D16 Oil temperature", 417, 438),
    ("D10 First stage discharge", 438, 457),
    ("D21 Second stage inlet", 457, 477),
    ("D11 Second stage discharge", 477, 497),
    ("D28 Third stage inlet", 497, 517),
]

COLUMN_BOUNDARIES = [
    510, 615, 710, 815, 910, 1018, 1115
]

DATES = [
    "20 Nov", "21 Nov", "22 Nov",
    "23 Nov", "24 Nov", "25 Nov"
]

VALUES = [
    ["55", "57", "54", "56", "46", "56"],
    ["224", "215", "224", "223", "154", "221"],
    ["44", "44", "44", "44", "40", "42"],
    ["148", "125", "149", "146", "122", "145"],
    ["40", "40", "40", "40", "36", "40"],
]


def main():

    if not IMAGE_PATH.exists():
        raise FileNotFoundError(IMAGE_PATH)

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with Image.open(IMAGE_PATH) as original:

        original = original.convert("RGB")

        cell_width = 300
        cell_height = 105
        label_height = 35
        gap = 12
        margin = 15

        canvas = Image.new(
            "RGB",
            (
                margin * 2 + 6 * (cell_width + gap),
                margin * 2 + 5 * (cell_height + label_height + gap),
            ),
            "white"
        )

        draw = ImageDraw.Draw(canvas)

        try:
            font = ImageFont.truetype("arial.ttf", 17)
        except OSError:
            font = ImageFont.load_default()

        for row_index, (name, top, bottom) in enumerate(ROWS):

            for col_index in range(6):

                left = COLUMN_BOUNDARIES[col_index]
                right = COLUMN_BOUNDARIES[col_index + 1]

                cell = original.crop(
                    (
                        left + 4,
                        top + 2,
                        right - 4,
                        bottom - 2
                    )
                )

                cell = cell.resize(
                    (cell.width * 3, cell.height * 3),
                    Image.Resampling.LANCZOS
                )

                x = margin + col_index * (cell_width + gap)
                y = margin + row_index * (
                    cell_height + label_height + gap
                )

                label = (
                    f"{name} | {DATES[col_index]} "
                    f"| Ref: {VALUES[row_index][col_index]}"
                )

                draw.text(
                    (x, y),
                    label,
                    fill="black",
                    font=font
                )

                canvas.paste(
                    cell,
                    (x, y + label_height)
                )

        canvas.save(OUTPUT_PATH)

    print("30-cell inspection sheet created:")
    print(OUTPUT_PATH)


if __name__ == "__main__":
    main()

print("\nCELLS TO INVESTIGATE")
print("D16 | 2024-11-21 | Expected: 57 | EasyOCR: 53")
print("D10 | 2024-11-21 | Expected: 215 | EasyOCR: 315")