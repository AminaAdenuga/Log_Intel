"""
Read the text of a submitted document, whatever its format.

Every format ends up as the same structure: pages made of lines, and
lines made of cells (pieces of text that sit apart from each other on
the page, such as a label and its value, or the columns of a table).
Each cell keeps its reading confidence so that later steps can flag
values that need checking.

How each format is read:

* Digital PDF and DOCX: the text is taken directly from the file. It is
  exact, so its confidence is 1.0.
* Photos, scans and scanned PDFs: optical character recognition (OCR).
  EasyOCR is preferred because, in this project's experiments, it read
  handwritten figures far better than Tesseract. Tesseract is used when
  EasyOCR is not installed or fails.

Nothing here alters the original file.
"""

from __future__ import annotations

import re
import threading
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from statistics import mean, median
from zipfile import ZipFile

import pymupdf as fitz
from PIL import Image, ImageOps

from app.config import MAX_OCR_PAGES, OCR_ENGINE, OCR_MAG_RATIO
from app import ocr as tesseract_ocr


# =========================================================
# DATA STRUCTURES
# =========================================================

@dataclass
class Cell:
    text: str
    confidence: float | None
    left: float = 0
    top: float = 0
    right: float = 0
    bottom: float = 0


@dataclass
class Line:
    cells: list[Cell]
    page_number: int = 1
    # Set when the source file itself says the line is a table row
    # (Word tables). Rows of the same table share the number.
    table_id: int | None = None

    @property
    def text(self) -> str:
        return "  ".join(c.text for c in self.cells)

    @property
    def confidence(self) -> float | None:
        values = [c.confidence for c in self.cells if c.confidence is not None]
        return round(mean(values), 3) if values else None


@dataclass
class PageReading:
    page_number: int
    lines: list[Line]
    method: str
    image_path: Path | None = None

    @property
    def text(self) -> str:
        return "\n".join(line.text for line in self.lines)

    @property
    def confidence(self) -> float | None:
        values = [
            c.confidence for line in self.lines for c in line.cells
            if c.confidence is not None
        ]
        return round(mean(values), 3) if values else None


@dataclass
class DocumentReading:
    pages: list[PageReading] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def lines(self) -> list[Line]:
        return [line for page in self.pages for line in page.lines]

    @property
    def text(self) -> str:
        parts = []
        for page in self.pages:
            if len(self.pages) > 1:
                parts.append(f"--- Page {page.page_number} ---")
            parts.append(page.text)
        return "\n".join(parts).strip()

    @property
    def method(self) -> str:
        methods = sorted({p.method for p in self.pages if p.method != "not_read"})
        return " + ".join(methods) if methods else "not_read"

    @property
    def confidence(self) -> float | None:
        values = [
            c.confidence for line in self.lines for c in line.cells
            if c.confidence is not None
        ]
        return round(mean(values), 3) if values else None


# =========================================================
# GROUPING POSITIONED TEXT INTO LINES AND CELLS
# =========================================================

# A box is (text, confidence, left, top, right, bottom).

def group_boxes_into_lines(boxes: list[tuple], page_number: int = 1) -> list[Line]:
    """
    Arrange positioned pieces of text into visual lines.

    Boxes whose vertical centres are close belong to the same line.
    Within a line, pieces separated by a small gap are joined into one
    cell ("Oil" + "temperature"); a wide gap starts a new cell, which is
    how labels, values and table columns are told apart.
    """

    boxes = [b for b in boxes if str(b[0]).strip()]
    if not boxes:
        return []

    heights = [max(1.0, b[5] - b[3]) for b in boxes]
    typical_height = median(heights)
    tolerance = typical_height * 0.55

    boxes.sort(key=lambda b: (b[3] + b[5]) / 2)

    rows: list[list[tuple]] = []
    row_centres: list[float] = []

    for box in boxes:
        centre = (box[3] + box[5]) / 2
        if rows and abs(centre - row_centres[-1]) <= tolerance:
            rows[-1].append(box)
            row_centres[-1] = mean((b[3] + b[5]) / 2 for b in rows[-1])
        else:
            rows.append([box])
            row_centres.append(centre)

    lines = []
    for row in rows:
        row.sort(key=lambda b: b[2])
        cells: list[Cell] = []
        current: list[tuple] = []

        for box in row:
            if current:
                gap = box[2] - current[-1][4]
                height = max(1.0, box[5] - box[3], current[-1][5] - current[-1][3])
                if gap > height * 0.75:
                    cells.append(_merge(current))
                    current = []
            current.append(box)
        if current:
            cells.append(_merge(current))

        lines.append(Line(cells=cells, page_number=page_number))

    return lines


def _merge(boxes: list[tuple]) -> Cell:
    confidences = [b[1] for b in boxes if b[1] is not None]
    return Cell(
        text=" ".join(str(b[0]).strip() for b in boxes),
        confidence=round(float(mean(confidences)), 3) if confidences else None,
        left=float(min(b[2] for b in boxes)),
        top=float(min(b[3] for b in boxes)),
        right=float(max(b[4] for b in boxes)),
        bottom=float(max(b[5] for b in boxes)),
    )


# =========================================================
# IMAGE PREPARATION
# =========================================================

def prepare_image(image_path: Path) -> Image.Image:
    """
    Load a working copy of an image for reading.

    Phone photos are rotated according to their orientation tag, very
    large photos are reduced (faster, with no loss of legibility) and
    very small camera captures are enlarged.
    """

    with Image.open(image_path) as original:
        image = ImageOps.exif_transpose(original)
        image = image.convert("RGB")

    longest = max(image.size)
    if longest > 2400:
        scale = 2400 / longest
    elif longest < 1000:
        scale = 1600 / longest
    else:
        scale = 1.0

    if scale != 1.0:
        image = image.resize(
            (int(image.width * scale), int(image.height * scale)),
            Image.LANCZOS,
        )

    return image


def remove_ruled_lines(image: Image.Image) -> Image.Image:
    """
    Paint out long horizontal and vertical lines (table grids, ruled
    paper) before OCR.

    On the project's real compressor sheet, grid lines stopped the text
    detector from finding most handwritten values inside table cells;
    removing them first raised the values found in, for example, the oil
    temperature row from 0 of 7 to 7 of 7. Only the temporary working
    copy is changed, never the stored original.
    """

    try:
        import cv2
        import numpy as np
    except ImportError:
        return image

    rgb = np.array(image)
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    binary = cv2.adaptiveThreshold(
        ~gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 15, -2,
    )
    height, width = gray.shape
    horizontal = cv2.getStructuringElement(cv2.MORPH_RECT, (max(20, width // 30), 1))
    vertical = cv2.getStructuringElement(cv2.MORPH_RECT, (1, max(20, height // 30)))
    lines = (
        cv2.morphologyEx(binary, cv2.MORPH_OPEN, horizontal)
        | cv2.morphologyEx(binary, cv2.MORPH_OPEN, vertical)
    )
    lines = cv2.dilate(lines, np.ones((3, 3), np.uint8))
    rgb = rgb.copy()
    rgb[lines > 0] = 255
    return Image.fromarray(rgb)


# =========================================================
# OCR ENGINES
# =========================================================

_easyocr_reader = None
_easyocr_lock = threading.Lock()


def easyocr_available() -> bool:
    try:
        import easyocr  # noqa: F401
        return True
    except Exception:
        return False


def get_easyocr_reader():
    """Load EasyOCR once per process (loading takes several seconds)."""

    global _easyocr_reader
    with _easyocr_lock:
        if _easyocr_reader is None:
            import easyocr
            try:
                import torch
                use_gpu = torch.cuda.is_available()
            except Exception:
                use_gpu = False
            _easyocr_reader = easyocr.Reader(["en"], gpu=use_gpu, verbose=False)
    return _easyocr_reader


def ocr_with_easyocr(image: Image.Image, page_number: int) -> list[Line]:
    import numpy as np

    reader = get_easyocr_reader()
    with _easyocr_lock:
        # mag_ratio 1.5 found more handwritten values than 1.0 on the
        # real sheet, at roughly twice the reading time.
        results = reader.readtext(np.array(image), mag_ratio=OCR_MAG_RATIO)

    boxes = []
    for points, text, confidence in results:
        xs = [float(p[0]) for p in points]
        ys = [float(p[1]) for p in points]
        boxes.append(
            (text, float(confidence), min(xs), min(ys), max(xs), max(ys))
        )
    return group_boxes_into_lines(boxes, page_number)


def ocr_with_tesseract(image: Image.Image, page_number: int) -> list[Line]:
    if not tesseract_ocr.TESSERACT_AVAILABLE:
        raise RuntimeError("Tesseract is not installed.")

    data = tesseract_ocr.pytesseract.image_to_data(
        image.convert("L"),
        config=tesseract_ocr.DEFAULT_OCR_CONFIG,
        output_type=tesseract_ocr.Output.DICT,
    )

    boxes = []
    for i, text in enumerate(data["text"]):
        text = str(text).strip()
        if not text:
            continue
        try:
            confidence = float(data["conf"][i])
        except (TypeError, ValueError):
            confidence = -1
        left, top = float(data["left"][i]), float(data["top"][i])
        boxes.append((
            text,
            confidence / 100 if confidence >= 0 else None,
            left, top,
            left + data["width"][i], top + data["height"][i],
        ))
    return group_boxes_into_lines(boxes, page_number)


def choose_engines() -> list[str]:
    """Engines to try, in order of preference."""

    has_easy = easyocr_available()
    has_tess = tesseract_ocr.TESSERACT_AVAILABLE

    if OCR_ENGINE == "tesseract":
        order = ["tesseract", "easyocr"]
    else:
        order = ["easyocr", "tesseract"]

    return [
        name for name in order
        if (name == "easyocr" and has_easy) or (name == "tesseract" and has_tess)
    ]


def ocr_image(image_path: Path, page_number: int = 1) -> PageReading:
    image = remove_ruled_lines(prepare_image(image_path))
    errors = []

    for engine in choose_engines():
        try:
            if engine == "easyocr":
                lines = ocr_with_easyocr(image, page_number)
            else:
                lines = ocr_with_tesseract(image, page_number)
            return PageReading(page_number, lines, f"ocr:{engine}", image_path)
        except Exception as error:  # try the next engine
            errors.append(f"{engine}: {error}")

    detail = "; ".join(errors) if errors else "no OCR engine is installed"
    raise RuntimeError(f"The document could not be read ({detail}).")


# =========================================================
# FORMAT-SPECIFIC READERS
# =========================================================

def read_image_file(path: Path) -> DocumentReading:
    reading = DocumentReading()
    try:
        reading.pages.append(ocr_image(path, 1))
    except RuntimeError as error:
        reading.pages.append(PageReading(1, [], "not_read", path))
        reading.notes.append(str(error))
    return reading


def read_pdf_file(path: Path, page_images: list[Path]) -> DocumentReading:
    """
    Use the PDF's own text where it has one (typed/digital PDFs) and
    OCR for pages that are only pictures (scanned PDFs).
    """

    reading = DocumentReading()
    ocr_pages_used = 0

    with fitz.open(path) as pdf:
        for index, page in enumerate(pdf):
            number = index + 1
            image_path = page_images[index] if index < len(page_images) else None

            words = page.get_text("words")
            native_text = "".join(w[4] for w in words)

            if len(native_text.strip()) >= 20:
                boxes = [(w[4], 1.0, w[0], w[1], w[2], w[3]) for w in words]
                reading.pages.append(PageReading(
                    number, group_boxes_into_lines(boxes, number),
                    "pdf_text", image_path,
                ))
                continue

            if image_path is None:
                reading.pages.append(PageReading(number, [], "not_read", None))
                continue

            if ocr_pages_used >= MAX_OCR_PAGES:
                reading.pages.append(PageReading(number, [], "not_read", image_path))
                continue

            try:
                reading.pages.append(ocr_image(image_path, number))
                ocr_pages_used += 1
            except RuntimeError as error:
                reading.pages.append(PageReading(number, [], "not_read", image_path))
                reading.notes.append(f"Page {number}: {error}")

    unread = [p.page_number for p in reading.pages if p.method == "not_read"]
    if unread and ocr_pages_used >= MAX_OCR_PAGES:
        reading.notes.append(
            f"Only the first {MAX_OCR_PAGES} scanned pages were read "
            f"automatically. Pages not read: {', '.join(map(str, unread))}. "
            "They are stored and can be viewed."
        )
    return reading


_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _docx_paragraph_text(element) -> str:
    parts = []
    for node in element.iter():
        if node.tag == f"{_W}t" and node.text:
            parts.append(node.text)
        elif node.tag == f"{_W}tab":
            parts.append("\t")
        elif node.tag in (f"{_W}br", f"{_W}cr"):
            parts.append("\n")
    return "".join(parts)


def read_docx_file(path: Path) -> DocumentReading:
    """Read paragraphs and tables of a Word document, in order."""

    with ZipFile(path) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))

    body = root.find(f"{_W}body")
    lines: list[Line] = []

    def add_text(text: str):
        for raw in text.split("\n"):
            pieces = [p.strip() for p in re.split(r"\t+", raw) if p.strip()]
            if pieces:
                lines.append(Line([Cell(p, 1.0) for p in pieces]))

    table_number = 0
    for child in list(body) if body is not None else []:
        if child.tag == f"{_W}p":
            add_text(_docx_paragraph_text(child))
        elif child.tag == f"{_W}tbl":
            table_number += 1
            for row in child.iter(f"{_W}tr"):
                cells = []
                for cell in row.findall(f"{_W}tc"):
                    text = " ".join(
                        _docx_paragraph_text(p).strip()
                        for p in cell.findall(f"{_W}p")
                    ).strip()
                    cells.append(Cell(text, 1.0))
                if any(c.text for c in cells):
                    lines.append(Line(cells, table_id=table_number))

    reading = DocumentReading()
    reading.pages.append(PageReading(1, lines, "docx_text", None))
    return reading


def read_document(
    path: Path,
    extension: str,
    page_images: list[Path] | None = None,
) -> DocumentReading:
    extension = extension.lower()

    if extension in {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".bmp"}:
        return read_image_file(path)
    if extension == ".pdf":
        return read_pdf_file(path, page_images or [])
    if extension == ".docx":
        return read_docx_file(path)

    raise ValueError(f"Unsupported document format: {extension}")


def lines_from_plain_text(text: str, confidence: float | None = 1.0) -> list[Line]:
    """
    Build lines from plain text (cells separated by tabs or 2+ spaces).
    Used for tests and for text pasted or typed by a person.
    """

    lines = []
    for raw in text.splitlines():
        pieces = [p.strip() for p in re.split(r"\t+|\s{2,}", raw) if p.strip()]
        if pieces:
            lines.append(Line([Cell(p, confidence) for p in pieces]))
    return lines
