
from pathlib import Path

import pytesseract
from PIL import (
    Image,
    ImageOps,
    ImageEnhance,
    ImageFilter,
)


# =========================================================
# CONFIGURATION
# =========================================================

TESSERACT_EXE = Path(
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

if not TESSERACT_EXE.exists():
    raise FileNotFoundError(
        f"Tesseract not found: {TESSERACT_EXE}"
    )

pytesseract.pytesseract.tesseract_cmd = str(
    TESSERACT_EXE
)


IMAGE_PATH = Path(
    "data/raw/originals/"
    "98db61805ee5f53a8096b98e77e195eca981713d6e99c9e3883b571f45decc94.jpeg"
)

OUTPUT_DIR = Path(
    "data/processed/ocr/document_2/experiments/"
    "oil_temperature_preprocessing"
)


# =========================================================
# CELL COORDINATES
# =========================================================

COLUMN_BOUNDARIES = [
    510, 615, 710, 815, 910, 1018, 1115, 1210
]

ROW_TOP = 417
ROW_BOTTOM = 438

CELL_PADDING = 5

EXPECTED_VALUES = [
    "55", "57", "54", "56", "46", "56", "54"
]


# =========================================================
# PREPROCESSING METHODS
# =========================================================

def prepare_variants(cell):

    grayscale = ImageOps.grayscale(cell)

    contrast = ImageEnhance.Contrast(
        grayscale
    ).enhance(1.8)

    enlarged = contrast.resize(
        (
            contrast.width * 6,
            contrast.height * 6,
        ),
        Image.Resampling.LANCZOS,
    )

    # Black and white threshold variants.
    threshold_140 = enlarged.point(
        lambda pixel: 255 if pixel > 140 else 0
    )

    threshold_170 = enlarged.point(
        lambda pixel: 255 if pixel > 170 else 0
    )

    threshold_190 = enlarged.point(
        lambda pixel: 255 if pixel > 190 else 0
    )

    # Add white padding around the images.
    variants = {
        "grayscale": enlarged,
        "threshold_140": threshold_140,
        "threshold_170": threshold_170,
        "threshold_190": threshold_190,
    }

    padded_variants = {}

    for name, image in variants.items():

        padded_variants[name] = ImageOps.expand(
            image,
            border=35,
            fill="white",
        )

    return padded_variants


# =========================================================
# OCR
# =========================================================

def recognise(image, psm):

    config = (
        f"--oem 3 --psm {psm} "
        "-c tessedit_char_whitelist=0123456789"
    )

    return pytesseract.image_to_string(
        image,
        config=config,
    ).strip()


# =========================================================
# MAIN
# =========================================================

def main():

    if not IMAGE_PATH.exists():
        raise FileNotFoundError(
            f"Original image not found: {IMAGE_PATH}"
        )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    with Image.open(IMAGE_PATH) as original:

        print("=" * 75)
        print("OIL TEMPERATURE PREPROCESSING EXPERIMENT")
        print("=" * 75)

        for index in range(7):

            left = (
                COLUMN_BOUNDARIES[index]
                + CELL_PADDING
            )

            right = (
                COLUMN_BOUNDARIES[index + 1]
                - CELL_PADDING
            )

            cell = original.crop(
                (
                    left,
                    ROW_TOP + 2,
                    right,
                    ROW_BOTTOM - 2,
                )
            )

            variants = prepare_variants(cell)

            print(
                f"\nDAY {index + 1} "
                f"| Reference: {EXPECTED_VALUES[index]}"
            )

            for name, processed in variants.items():

                image_path = (
                    OUTPUT_DIR
                    / f"day_{index + 1}_{name}.png"
                )

                processed.save(image_path)

                results = []

                for psm in [7, 8, 13]:

                    result = recognise(
                        processed,
                        psm,
                    )

                    results.append(
                        f"PSM {psm}: {result!r}"
                    )

                print(f"\n{name}")

                for result in results:
                    print(f"  {result}")

        print("\n" + "=" * 75)
        print("EXPERIMENT COMPLETED")


if __name__ == "__main__":
    main()
