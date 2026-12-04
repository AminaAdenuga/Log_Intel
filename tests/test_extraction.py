from decimal import Decimal

import pytest

from app.extraction import (
    clean_numeric_value,
    clean_text,
    extract_measurement,
)


def test_clean_text():
    assert clean_text("  148   ") == "148"


def test_clean_numeric_value():
    assert clean_numeric_value("148") == Decimal("148")


def test_decimal_numeric_value():
    assert clean_numeric_value("3.45") == Decimal("3.45")


def test_invalid_numeric_value():
    assert clean_numeric_value("abc") is None


def test_extract_measurement():
    result = extract_measurement(
        parameter_code="D11",
        raw_value="148",
        confidence=0.93,
        source_location={
            "page_number": 1,
            "cell": "D11_2024-11-20",
        },
    )

    assert result["parameter_code"] == "D11"
    assert result["parameter_name"] == (
        "Second stage discharge temperature"
    )
    assert result["raw_transcription"] == "148"
    assert result["cleaned_text"] == "148"
    assert result["numeric_value"] == Decimal("148")
    assert result["unit"] == "°C"
    assert result["confidence"] == 0.93


def test_unknown_parameter():
    with pytest.raises(ValueError):
        extract_measurement(
            parameter_code="UNKNOWN",
            raw_value="148",
        )