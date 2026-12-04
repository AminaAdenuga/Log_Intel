
PARAMETER_REGISTRY = {
    "D10": {
        "name": "First stage discharge temperature",
        "unit": "°C",
    },
    "D11": {
        "name": "Second stage discharge temperature",
        "unit": "°C",
    },
    "D16": {
        "name": "Oil temperature",
        "unit": "°C",
    },
    "D21": {
        "name": "Second stage inlet temperature",
        "unit": "°C",
    },
    "D28": {
        "name": "Third stage inlet temperature",
        "unit": "°C",
    },
}


def get_parameter(code: str) -> dict | None:
    """
    Return parameter metadata using a case-insensitive lookup.
    """
    normalised_code = code.strip().upper()
    return PARAMETER_REGISTRY.get(normalised_code)
