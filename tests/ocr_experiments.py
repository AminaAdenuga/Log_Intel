
from pathlib import Path

import pytesseract
from PIL import Image, ImageEnhance, ImageOps

# Importing app.ocr configures the Tesseract executable.
import app.ocr


PROJECT_ROOT = Path(__file__).resolve().parent.parent

IMAGE_PATH = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "originals"
    / "98db61805ee5f53a8096b98e77e195eca981713d6e99c9e3883b571f45decc94.jpeg"
)


def prepare_image_variants(image: Image.Image) -> dict:
    """Create experimental image versions without changing the original."""

    grayscale = ImageOps.grayscale(image)

    enhanced = ImageOps.autocontrast(grayscale)
    enhanced = enhanced.resize(
        (enhanced.width * 2, enhanced.height * 2),
        Image.Resampling.LANCZOS,
    )
    enhanced = ImageEnhance.Contrast(enhanced).enhance(1.5)
    enhanced = ImageEnhance.Sharpness(enhanced).enhance(1.5)

    return {
        "Original": image.copy(),
        "Grayscale": grayscale,
        "Enhanced grayscale, 2x": enhanced,
    }


def run_ocr_experiments() -> None:
    """Compare OCR output across image versions and page segmentation modes."""

    if not IMAGE_PATH.exists():
        raise FileNotFoundError(
            f"Test image not found: {IMAGE_PATH}"
        )

    with Image.open(IMAGE_PATH) as original:
        print(f"Image dimensions: {original.size}")
        print(f"Image mode: {original.mode}")

        variants = prepare_image_variants(original)

    page_segmentation_modes = {
        "PSM 3 - Automatic page segmentation": 3,
        "PSM 6 - Assume one uniform text block": 6,
        "PSM 11 - Sparse text": 11,
    }

    for image_name, image in variants.items():

        for mode_name, mode_number in page_segmentation_modes.items():

            config = f"--oem 3 --psm {mode_number}"

            extracted_text = pytesseract.image_to_string(
                image,
                config=config,
            )

            print("\n" + "=" * 70)
            print(f"IMAGE: {image_name}")
            print(f"CONFIGURATION: {mode_name}")
            print("=" * 70)

            if extracted_text.strip():
                print(extracted_text)
            else:
                print("[No text detected]")


if __name__ == "__main__":
    run_ocr_experiments()
