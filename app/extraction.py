from __future__ import annotations

from decimal import Decimal, InvalidOperation
import re

from app.parameter_registry import get_parameter


def clean_text(text: str) -> str:
    """
    Normalise OCR text without changing its meaning.
    """
    if not text:
        return ""

    return " ".join(text.strip().split())


def clean_numeric_value(raw_value: str) -> Decimal | None:
    """
    Convert an OCR numeric transcription into a Decimal.

    Examples:
        "148"   -> Decimal("148")
        " 125 " -> Decimal("125")
        "15.5"  -> Decimal("15.5")
        "O"     -> None
        ""      -> None
    """
    if not raw_value:
        return None

    cleaned = clean_text(raw_value)

    # Keep digits, decimal point and minus sign.
    cleaned = re.sub(r"[^0-9.\-]", "", cleaned)

    if not cleaned:
        return None

    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None


def extract_measurement(
    parameter_code: str,
    raw_value: str,
    confidence: float | None = None,
    source_location: dict | None = None,
) -> dict:
    """
    Convert an OCR parameter code and raw value into
    structured measurement data.

    Raw OCR text is preserved separately from cleaned values.
    """

    parameter = get_parameter(parameter_code)

    if parameter is None:
        raise ValueError(
            f"Unknown parameter code: {parameter_code}"
        )

    cleaned_value = clean_text(raw_value)

    numeric_value = clean_numeric_value(raw_value)

    return {
        "parameter_code": parameter_code.strip().upper(),
        "parameter_name": parameter["name"],
        "raw_transcription": raw_value,
        "cleaned_text": cleaned_value,
        "numeric_value": numeric_value,
        "unit": parameter["unit"],
        "confidence": confidence,
        "source_location": source_location,
    }