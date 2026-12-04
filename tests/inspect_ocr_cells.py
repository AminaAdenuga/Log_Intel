
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


CELL_DIR = Path(
    "data/processed/ocr/document_2/experiments/"
    "oil_temperature_cells"
)

OUTPUT_PATH = CELL_DIR / "oil_temperature_contact_sheet.png"


def main():

    images = []

    for day in range(1, 8):

        image_path = (
            CELL_DIR
            / f"oil_temperature_day_{day}.png"
        )

        if not image_path.exists():
            raise FileNotFoundError(
                f"Missing cell image: {image_path}"
            )

        image = Image.open(
            image_path
        ).convert("RGB")

        # Enlarge for visual inspection.
        image = image.resize(
            (
                image.width * 2,
                image.height * 2
            )
        )

        images.append((day, image))

    cell_width = max(
        image.width
        for _, image in images
    )

    cell_height = max(
        image.height
        for _, image in images
    )

    label_height = 35
    gap = 15

    canvas = Image.new(
        "RGB",
        (
            cell_width + 40,
            7 * (cell_height + label_height + gap),
        ),
        "white",
    )

    draw = ImageDraw.Draw(canvas)

    try:
        font = ImageFont.truetype(
            "arial.ttf",
            22
        )
    except OSError:
        font = ImageFont.load_default()

    for index, (day, image) in enumerate(images):

        y = index * (
            cell_height + label_height + gap
        )

        draw.text(
            (10, y),
            f"DAY {day}",
            fill="black",
            font=font,
        )

        canvas.paste(
            image,
            (10, y + label_height)
        )

    canvas.save(OUTPUT_PATH)

    print("Contact sheet created:")
    print(OUTPUT_PATH)


if __name__ == "__main__":
    main()
