"""
Generate SYNTHETIC industrial documents for testing LogIntel.

Every document is invented and stamped "SYNTHETIC TEST DOCUMENT". The
names, equipment tags and readings are fictitious.

The handwriting-style document uses a handwriting-like computer font
(Segoe Print / Ink Free on Windows). It is NOT real handwriting; real
handwriting is tested with the project's real compressor sheet.

Usage:
    python -m tests.sample_documents data/synthetic/samples
"""

from __future__ import annotations

import sys
import zipfile
from pathlib import Path

import pymupdf as fitz
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_DIR = Path("C:/Windows/Fonts")
STAMP = "SYNTHETIC TEST DOCUMENT - not a real record"


def _font(names: list[str], size: int):
    for name in names:
        for folder in (FONT_DIR, Path("/usr/share/fonts/truetype/dejavu")):
            path = folder / name
            if path.exists():
                return ImageFont.truetype(str(path), size)
    return ImageFont.load_default(size=size)


def _typed_page(lines: list[str], size=(1654, 2339), font_size=34, font=None, title_size=48):
    image = Image.new("RGB", size, "white")
    draw = ImageDraw.Draw(image)
    body = font or _font(["arial.ttf", "DejaVuSans.ttf"], font_size)
    heading = _font(["arialbd.ttf", "DejaVuSans-Bold.ttf"], title_size)
    y = 140
    for index, line in enumerate(lines):
        use = heading if index == 0 else body
        draw.text((120, y), line, fill="black", font=use)
        y += int((title_size if index == 0 else font_size) * 1.9)
    draw.text((120, size[1] - 120), STAMP, fill=(120, 120, 120), font=_font(["arial.ttf"], 24))
    return image


MAINTENANCE = [
    "MAINTENANCE RECORD",
    "Date: 14/03/2025          Equipment No: P-104A",
    "Technician: Musa Ibrahim          Department: Utilities",
    "Reported problem: Pump vibrating and leaking at mechanical seal",
    "Findings: Seal faces worn, coupling misaligned by 0.4 mm",
    "Action taken: Replaced mechanical seal and realigned coupling.",
    "Parts replaced: Mechanical seal 45 mm x1, coupling rubber x2",
    "Downtime: 3.5 hours",
    "Status: Completed",
    "Remarks: Monitor vibration for 48 hours",
]

WORK_ORDER = [
    "WORK ORDER",
    "Work Order No: WO-58213          Priority: High",
    "Date raised: 02/09/2025",
    "Equipment: CV-3 Conveyor drive motor",
    "Department: Packaging",
    "Requested by: Chinedu Obi",
    "Assigned to: Fatima Yusuf",
    "Job description: Replace worn drive belt and check motor bearings",
    "Status: Open",
]

PRODUCTION = [
    "DAILY PRODUCTION REPORT",
    "Production date: 21/07/2025          Department: Bottling Line 2",
    "Supervisor: Adaeze Nwosu",
    "Product: Table water 75cl",
    "Quantity produced: 48,600 bottles          Target: 50,000 bottles",
    "Operating period: 06:00 - 18:00",
    "Equipment: Filler F-02",
    "Losses: 410 bottles rejected (underfill), 35 min downtime on labeller",
    "Remarks: Labeller glue nozzle cleaned",
]

INCIDENT = [
    "INCIDENT REPORT",
    "Date of incident: 11 August 2025",
    "Location: Boiler House",
    "Reported by: Ibrahim Sule",
    "Type of incident: Near miss",
    "Description: Steam leak from flange on header near walkway.",
    "Immediate action: Area barricaded, line isolated.",
    "Corrective action: Replace flange gasket during next shutdown.",
]

SHIFT_HANDWRITING = [
    "Night Shift Log",
    "Date: 05/08/2025     Shift: Night",
    "Unit: Boiler House",
    "Operator: A. Bello",
    "Equipment: Boiler B-2",
    "Observations: Boiler tripped on low",
    "water level, restarted at 2.10am",
    "Handover notes: Feed pump B on standby",
]


def make_samples(output: Path) -> dict[str, Path]:
    output.mkdir(parents=True, exist_ok=True)
    files: dict[str, Path] = {}

    # 1. Typed maintenance record, PNG
    path = output / "maintenance_record_P-104A.png"
    _typed_page(MAINTENANCE).save(path)
    files["maintenance_png"] = path

    # 2. Typed work order, JPG
    path = output / "work_order_WO-58213.jpg"
    _typed_page(WORK_ORDER).save(path, quality=90)
    files["work_order_jpg"] = path

    # 3. Laboratory test sheet, digital PDF (real text layer, with a table)
    path = output / "lab_test_sheet_LAB-2291.pdf"
    pdf = fitz.open()
    page = pdf.new_page(width=595, height=842)
    y = 70
    page.insert_text((50, y), "LABORATORY TEST SHEET", fontsize=18, fontname="helv")
    y += 40
    for text in [
        "Sample ID: LAB-2291", "Sample date: 3 June 2025",
        "Analyst: Grace Eze", "Laboratory: Central QC Lab",
        "Test method: ASTM D445", "Instrument: Viscometer V-07",
    ]:
        page.insert_text((50, y), text, fontsize=11, fontname="helv")
        y += 20
    y += 15
    columns = [50, 220, 300, 380]
    rows = [
        ["Parameter", "Result", "Unit", "Specification"],
        ["Viscosity at 40C", "46.2", "cSt", "41.4 - 50.6"],
        ["Water content", "120", "ppm", "< 200"],
        ["Total acid number", "0.42", "mgKOH/g", "< 0.5"],
        ["Flash point", "218", "C", "> 200"],
    ]
    for row in rows:
        for x, cell in zip(columns, row):
            page.insert_text((x, y), cell, fontsize=11, fontname="helv")
        y += 20
    y += 15
    page.insert_text((50, y), "Remarks: Sample within specification", fontsize=11, fontname="helv")
    page.insert_text((50, 800), STAMP, fontsize=8, fontname="helv", color=(0.5, 0.5, 0.5))
    pdf.save(path)
    pdf.close()
    files["lab_pdf"] = path

    # 4. Production report, SCANNED PDF (picture only, no text layer)
    image_path = output / "_production_scan.png"
    _typed_page(PRODUCTION).save(image_path)
    path = output / "production_report_scanned.pdf"
    pdf = fitz.open()
    page = pdf.new_page(width=595, height=842)
    page.insert_image(page.rect, filename=str(image_path))
    pdf.save(path)
    pdf.close()
    image_path.unlink()
    files["production_scanned_pdf"] = path

    # 5. Shift log in a handwriting-style font on lined paper, JPG
    path = output / "night_shift_log_handwriting_style.jpg"
    hand = _font(["segoepr.ttf", "Inkfree.ttf", "comic.ttf"], 40)
    image = Image.new("RGB", (1654, 2000), (250, 248, 240))
    draw = ImageDraw.Draw(image)
    for y in range(130, 1900, 80):
        draw.line([(60, y + 55), (1600, y + 55)], fill=(170, 190, 220), width=2)
    for index, text in enumerate(SHIFT_HANDWRITING):
        draw.text((110, 130 + index * 80), text, fill=(20, 40, 120), font=hand)
    draw.text((110, 1900), STAMP, fill=(120, 120, 120), font=_font(["arial.ttf"], 24))
    image.save(path, quality=88)
    files["shift_handwriting_jpg"] = path

    # 6. Unclear "phone photo" of an incident report: tilted, blurred, dim
    path = output / "incident_report_unclear_photo.jpg"
    image = _typed_page(INCIDENT).rotate(2.5, expand=True, fillcolor=(200, 200, 195))
    image = image.filter(ImageFilter.GaussianBlur(2.2))
    image = Image.eval(image, lambda v: int(70 + v * 0.55))
    image = image.resize((image.width // 2, image.height // 2))
    image.save(path, quality=60)
    files["incident_unclear_jpg"] = path

    # 7. Inspection sheet, DOCX (paragraphs + checklist table)
    path = output / "inspection_sheet_C-201.docx"
    _write_docx(path, [
        "EQUIPMENT INSPECTION SHEET",
        "Inspection date: 18/09/2025",
        "Equipment: C-201 Air compressor",
        "Inspector: Halima Danjuma",
        "Location: Compressor House",
        STAMP,
    ], [
        ["Item", "Condition", "Comment"],
        ["Oil level", "OK", "Topped up"],
        ["Belt tension", "Not OK", "Belt worn, replace"],
        ["Safety valve", "OK", "Tested at 10 bar"],
    ], [
        "Overall result: Satisfactory with one defect",
        "Recommendations: Replace drive belt within 7 days",
    ])
    files["inspection_docx"] = path

    # 8. Invalid files
    path = output / "not_really_an_image.png"
    path.write_text("This is plain text pretending to be a PNG.")
    files["invalid_png"] = path

    path = output / "broken.pdf"
    path.write_bytes(b"%PDF-1.4\n% truncated and corrupt")
    files["invalid_pdf"] = path

    path = output / "notes.txt"
    path.write_text("Plain text files are not supported.")
    files["unsupported_txt"] = path

    return files


def _escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _write_docx(path: Path, before: list[str], table: list[list[str]], after: list[str]):
    ns = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'

    def paragraph(text):
        return f"<w:p><w:r><w:t xml:space=\"preserve\">{_escape(text)}</w:t></w:r></w:p>"

    rows = "".join(
        "<w:tr>" + "".join(f"<w:tc>{paragraph(c)}</w:tc>" for c in row) + "</w:tr>"
        for row in table
    )
    body = (
        "".join(paragraph(t) for t in before)
        + f"<w:tbl>{rows}</w:tbl>"
        + "".join(paragraph(t) for t in after)
    )
    document = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {ns}><w:body>{body}</w:body></w:document>'
    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        "</Types>"
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        "</Relationships>"
    )
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", content_types)
        archive.writestr("_rels/.rels", rels)
        archive.writestr("word/document.xml", document)


if __name__ == "__main__":
    target = Path(sys.argv[1] if len(sys.argv) > 1 else "data/synthetic/samples")
    for name, file in make_samples(target).items():
        print(f"{name:28s} {file}")
