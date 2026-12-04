from pathlib import Path
import json

from PIL import Image, ImageDraw, ImageFont


# =========================================================
# FILE PATHS
# =========================================================

IMAGE_PATH = Path(
    "data/raw/originals/"
    "98db61805ee5f53a8096b98e77e195eca981713d6e99c9e3883b571f45decc94.jpeg"
)

OCR_DATA_PATH = Path(
    "data/processed/ocr/document_2/experiments/"
    "main_table_psm6_ocr_data.json"
)

OUTPUT_PATH = Path(
    "data/processed/ocr/document_2/experiments/"
    "main_table_bounding_boxes_corrected.png"
)


# =========================================================
# ORIGINAL CROP SETTINGS
# =========================================================

# These are the coordinates used in
# ocr_region_experiments.py

CROP_LEFT = 30
CROP_TOP = 100

RESIZE_FACTOR = 2


# =========================================================
# MAIN
# =========================================================

def main():

    if not IMAGE_PATH.exists():
        raise FileNotFoundError(
            f"Image not found: {IMAGE_PATH}"
        )

    if not OCR_DATA_PATH.exists():
        raise FileNotFoundError(
            f"OCR data not found: {OCR_DATA_PATH}"
        )

    # -----------------------------------------------------
    # LOAD ORIGINAL IMAGE
    # -----------------------------------------------------

    image = Image.open(
        IMAGE_PATH
    ).convert("RGB")

    # -----------------------------------------------------
    # LOAD OCR DATA
    # -----------------------------------------------------

    ocr_data = json.loads(
        OCR_DATA_PATH.read_text(
            encoding="utf-8"
        )
    )

    # -----------------------------------------------------
    # DRAWING SETUP
    # -----------------------------------------------------

    draw = ImageDraw.Draw(image)

    try:
        font = ImageFont.truetype(
            "arial.ttf",
            12
        )
    except OSError:
        font = ImageFont.load_default()

    # -----------------------------------------------------
    # DRAW OCR BOXES
    # -----------------------------------------------------

    for item in ocr_data:

        text = item["text"]

        # OCR coordinates are relative to the
        # 2× resized crop.

        ocr_left = item["left"]
        ocr_top = item["top"]
        ocr_width = item["width"]
        ocr_height = item["height"]

        # Convert coordinates back to the
        # ORIGINAL image coordinate system.

        left = (
            CROP_LEFT
            + ocr_left / RESIZE_FACTOR
        )

        top = (
            CROP_TOP
            + ocr_top / RESIZE_FACTOR
        )

        width = (
            ocr_width / RESIZE_FACTOR
        )

        height = (
            ocr_height / RESIZE_FACTOR
        )

        right = left + width
        bottom = top + height

        # Draw bounding box.

        draw.rectangle(
            [
                left,
                top,
                right,
                bottom,
            ],
            outline="red",
            width=2,
        )

        # Draw recognised OCR text.

        draw.text(
            (
                left,
                max(0, top - 14),
            ),
            text,
            fill="blue",
            font=font,
        )

    # -----------------------------------------------------
    # SAVE
    # -----------------------------------------------------

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    image.save(
        OUTPUT_PATH
    )

    print("=" * 60)
    print("CORRECTED OCR BOUNDING BOX VISUALIZATION")
    print("=" * 60)

    print(
        f"OCR words visualized: "
        f"{len(ocr_data)}"
    )

    print(
        f"Saved image to:\n"
        f"{OUTPUT_PATH}"
    )


if __name__ == "__main__":
    main()