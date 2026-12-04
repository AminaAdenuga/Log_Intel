"""
Turn the text read from a document into structured information.

Steps:

1. Suggest the document type from its words (``classify``).
2. Find labelled information ("Technician: J. Okafor") for the fields
   that type usually has, plus any other "label: value" pairs.
3. Rebuild tables of readings from rows of separated values.
4. Flag everything read with low certainty, and every expected field
   that was not found.

Principles:

* Values are copied from the document text only; nothing is guessed.
* What was read is kept unchanged in ``extracted_value``. Corrections
  made during review change ``value`` only.
* Rule-based and local: no external service, no credentials.
"""

from __future__ import annotations

import re
from datetime import date
from difflib import SequenceMatcher
from statistics import mean

from app.config import DATE_ORDER, LOW_CONFIDENCE_THRESHOLD
from app.document_reader import Line
from app.document_types import DOCUMENT_TYPES, get_type


# =========================================================
# SMALL HELPERS
# =========================================================

_NUMBER_RE = re.compile(r"^[-+]?\d+(?:[.,]\d+)?\s*%?$")
_NUMERIC_LIKE_RE = re.compile(r"^(?:[<>≤≥~±]=?\s*)?[-+]?\d[\d.,/:\-\s]*%?$")
_BLANK_VALUE_RE = re.compile(r"^[\s_.\-–—:|]*$")


def is_number(text: str) -> bool:
    return bool(_NUMBER_RE.match(text.strip()))


def is_numeric_like(text: str) -> bool:
    return bool(_NUMERIC_LIKE_RE.match(text.strip()))


def clean_value(text: str) -> str:
    """Remove separators and empty-form filler such as '______'."""
    text = text.strip()
    text = re.sub(r"^[\s:=;\-–—|.]+", "", text)
    text = re.sub(r"[\s_|]+$", "", text)
    if _BLANK_VALUE_RE.match(text):
        return ""
    return " ".join(text.split())


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return slug[:50] or "field"


def status_for(confidence: float | None) -> str:
    if confidence is not None and confidence < LOW_CONFIDENCE_THRESHOLD:
        return "uncertain"
    return "extracted"


# =========================================================
# DATES
# =========================================================

_MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "sept": 9, "oct": 10, "nov": 11, "dec": 12,
}
_MONTH_RE = (
    r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|"
    r"aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
)

_DATE_PATTERNS = [
    ("ymd", re.compile(r"\b(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})\b")),
    ("dmy_num", re.compile(r"\b(\d{1,2})[-/.](\d{1,2})[-/.](\d{2,4})\b")),
    ("d_mon_y", re.compile(
        r"\b(\d{1,2})(?:st|nd|rd|th)?[\s\-./,]*" + _MONTH_RE + r"[\s\-./,]*(\d{2,4})\b",
        re.I)),
    ("mon_d_y", re.compile(
        _MONTH_RE + r"[\s\-./]*(\d{1,2})(?:st|nd|rd|th)?[\s,\-./]*(\d{2,4})\b",
        re.I)),
]


def _year(value: str) -> int:
    year = int(value)
    if year < 100:
        year += 2000
    return year


def parse_date(text: str) -> date | None:
    """
    Read a date written in common formats. Returns None when the text
    does not contain a valid date. Ambiguous numeric dates such as
    03/04/2024 follow DATE_ORDER (day first by default).
    """

    if not text:
        return None

    for kind, pattern in _DATE_PATTERNS:
        match = pattern.search(text)
        if not match:
            continue
        try:
            if kind == "ymd":
                y, m, d = int(match[1]), int(match[2]), int(match[3])
            elif kind == "dmy_num":
                a, b, y = int(match[1]), int(match[2]), _year(match[3])
                if DATE_ORDER == "month_first":
                    m, d = a, b
                else:
                    d, m = a, b
                # Unambiguous cases override the preference.
                if m > 12 and d <= 12:
                    d, m = m, d
            elif kind == "d_mon_y":
                d, m, y = int(match[1]), _MONTHS[match[2].lower()[:3]], _year(match[3])
            else:
                m, d, y = _MONTHS[match[1].lower()[:3]], int(match[2]), _year(match[3])
            if not 1900 <= y <= 2100:
                continue
            return date(y, m, d)
        except (ValueError, KeyError):
            continue
    return None


# =========================================================
# CLASSIFICATION
# =========================================================

def _keyword_regex(keyword: str) -> re.Pattern:
    body = r"\s+".join(re.escape(part) for part in keyword.split())
    return re.compile(r"(?<![a-z0-9])" + body + r"(?![a-z0-9])", re.I)


_KEYWORD_PATTERNS = {
    key: [(kw, _keyword_regex(kw)) for kw in spec["keywords"]]
    for key, spec in DOCUMENT_TYPES.items()
}


def classify(lines: list[Line]) -> tuple[str, float, list[tuple[str, float]]]:
    """
    Suggest a document type.

    Returns (type_key, confidence 0-1, ranked scores). Words in the first
    lines (the heading) count three times. When there is too little
    evidence the suggestion is "other", for the person to choose.
    """

    heading = " ".join(line.text for line in lines[:6]).lower()
    body = " ".join(line.text for line in lines[6:]).lower()

    scores = {}
    for key, patterns in _KEYWORD_PATTERNS.items():
        score = 0.0
        for _, pattern in patterns:
            score += 3 * min(len(pattern.findall(heading)), 2)
            score += min(len(pattern.findall(body)), 3)
        scores[key] = score

    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    best_key, best = ranked[0]
    second = ranked[1][1] if len(ranked) > 1 else 0

    if best < 3:
        return "other", 0.0, ranked

    confidence = best / (best + second) if (best + second) else 0.0
    # Little evidence overall also lowers certainty.
    confidence *= min(1.0, best / 8)
    return best_key, round(confidence, 2), ranked


# =========================================================
# FIELD EXTRACTION
# =========================================================

_SEPARATOR_RE = re.compile(r"^\s*(?:[:=;]|-{1,2}(?!\d)|–|—|\.{2,})\s*")
_UNKNOWN_PAIR_RE = re.compile(
    r"^\s*(?P<label>[A-Za-z][A-Za-z0-9 /&().#'\-]{1,40}?)(?<!\d)\s*[:=]\s*(?P<value>\S.*)$"
)


def unknown_pair(text: str):
    """A 'Label: value' pair whose label is not in the catalogue."""
    match = _UNKNOWN_PAIR_RE.match(text)
    if not match or len(match.group("label").split()) > 5:
        return None
    return match


def _label_regex(synonyms: list[str]) -> re.Pattern:
    ordered = sorted(set(synonyms), key=len, reverse=True)
    parts = []
    for synonym in ordered:
        words = [re.escape(w) for w in synonym.split()]
        parts.append(r"[\s.]*".join(words))
    return re.compile(
        r"^\s*(?:\d{1,2}[.)]\s*|[-•*]\s*)?(?P<label>" + "|".join(parts) + r")(?![a-z0-9])\.?",
        re.I,
    )


def _normalise_label(text: str) -> str:
    return " ".join(re.sub(r"[.\s]+", " ", text.lower()).split())


class _LabelIndex:
    def __init__(self, type_key: str):
        self.fields = {f["key"]: f for f in get_type(type_key)["fields"]}
        self.by_synonym: dict[str, str] = {}
        for field in self.fields.values():
            for synonym in field["synonyms"] + [field["label"]]:
                self.by_synonym.setdefault(_normalise_label(synonym), field["key"])
        self.regex = _label_regex(list(self.by_synonym))

    def match(self, text: str):
        match = self.regex.match(text)
        if not match:
            return None
        key = self.by_synonym.get(_normalise_label(match.group("label")))
        if key is None:
            return None
        return key, match

    def fuzzy_key(self, label: str) -> str | None:
        """
        Match a label damaged by OCR ("Customor", "Senal number") to a
        known label. Only used for 'label: value' pairs, and only when
        the spelling is very close.
        """
        label = _normalise_label(label)
        if len(label) < 5:
            return None
        best_key, best_ratio = None, 0.0
        for synonym, key in self.by_synonym.items():
            if abs(len(synonym) - len(label)) > 3 or len(synonym) < 5:
                continue
            ratio = SequenceMatcher(None, label, synonym).ratio()
            if ratio > best_ratio:
                best_key, best_ratio = key, ratio
        return best_key if best_ratio >= 0.82 else None

    def find_inner_label(self, text: str) -> int | None:
        """Position of another 'Label:' inside a value, if any."""
        for position in [m.start() for m in re.finditer(r"\s{1,}", text)]:
            rest = text[position:].lstrip()
            found = self.match(rest)
            if found and _SEPARATOR_RE.match(rest[found[1].end():]):
                return position
            unknown = unknown_pair(rest)
            if unknown and len(unknown.group("label").split()) <= 3 and re.match(r"^[A-Z]", rest):
                return position
        return None


def is_table_row(line: Line) -> bool:
    cells = [c.text for c in line.cells]
    labelled = sum(1 for c in cells if re.search(r"[A-Za-z]\s*:\s*\S", c))
    if labelled >= 2:
        return False
    numeric = sum(1 for c in cells if is_numeric_like(c))
    return len(cells) >= 3 and (numeric >= 1 or len(cells) >= 5)


def _new_field(spec: dict) -> dict:
    return {
        "key": spec["key"],
        "label": spec["label"],
        "kind": spec["kind"],
        "role": spec["role"],
        "value": "",
        "extracted_value": "",
        "confidence": None,
        "status": "not_found",
        "source_line": "",
        "note": "Not found in the document.",
    }


def _set_value(field: dict, value: str, confidence: float | None, source: str, note: str = ""):
    value = clean_value(value)
    if not value:
        return
    field["extracted_value"] = value
    field["value"] = value
    field["confidence"] = round(confidence, 3) if confidence is not None else None
    field["source_line"] = source[:300]
    field["status"] = status_for(confidence)
    field["note"] = note

    if field["kind"] == "date":
        parsed = parse_date(value)
        if parsed:
            field["value"] = parsed.isoformat()
        else:
            field["status"] = "uncertain"
            field["note"] = "Could not be read as a date. Please check."

    if field["status"] == "uncertain" and not field["note"]:
        field["note"] = "Read with low certainty. Please check against the original."


def extract_fields(
    lines: list[Line],
    type_key: str,
    table_line_ids: set[int] | None = None,
) -> list[dict]:
    """
    Find labelled information for the given document type.

    Returns the type's expected fields (found or "not found") followed by
    any other labelled information found in the document.
    """

    index = _LabelIndex(type_key)
    fields = {key: _new_field(spec) for key, spec in index.fields.items()}
    extras: list[dict] = []
    table_line_ids = table_line_ids or set()

    open_longtext: dict | None = None
    open_count = 0
    consumed: set[int] = set()   # lines already used as a value

    def add_extra(label: str, value: str, confidence, source):
        value = clean_value(value)
        label = clean_value(label)
        if not value or not label or len(label.split()) > 6:
            return
        key = "x_" + slugify(label)
        existing = {f["key"] for f in extras} | set(fields)
        base, n = key, 2
        while key in existing:
            key = f"{base}_{n}"
            n += 1
        field = {
            "key": key, "label": label[:80], "kind": "text", "role": None,
            "value": "", "extracted_value": "", "confidence": None,
            "status": "not_found", "source_line": "", "note": "",
        }
        _set_value(field, value, confidence, source)
        field["note"] = field["note"] or "Labelled information found in the document."
        extras.append(field)

    def assign(key, value, confidence, source, penalty=1.0):
        nonlocal open_longtext, open_count
        field = fields[key]
        confidence = confidence * penalty if confidence is not None else None
        if field["status"] == "not_found":
            _set_value(field, value, confidence, source)
            if field["kind"] == "longtext" and field["value"]:
                open_longtext, open_count = field, 0
        else:
            add_extra(field["label"], value, confidence, source)

    for line_number, line in enumerate(lines):
        if id(line) in table_line_ids or line_number in consumed:
            open_longtext = None
            continue

        cells = [(c.text, c.confidence) for c in line.cells]
        if not cells:
            continue

        first_text = cells[0][0]
        starts_with_label = bool(index.match(first_text)) or bool(
            unknown_pair(first_text)
        )

        # Continue a multi-line note ("Action taken: ..." over several
        # lines), but not across a large gap such as before a footer.
        if open_longtext is not None and line_number > 0:
            previous = lines[line_number - 1]
            if previous.cells and line.cells and previous.cells[0].bottom:
                height = max(1.0, previous.cells[0].bottom - previous.cells[0].top)
                if line.cells[0].top - previous.cells[0].bottom > 2.5 * height:
                    open_longtext = None
        if open_longtext is not None and not starts_with_label and open_count < 6:
            extra_text = clean_value(line.text)
            if extra_text:
                open_longtext["value"] += " " + extra_text
                open_longtext["extracted_value"] += " " + extra_text
                if line.confidence is not None and open_longtext["confidence"] is not None:
                    open_longtext["confidence"] = round(
                        (open_longtext["confidence"] + line.confidence) / 2, 3
                    )
                    open_longtext["status"] = status_for(open_longtext["confidence"])
                open_count += 1
                continue
        open_longtext = None

        i = 0
        while i < len(cells):
            text, confidence = cells[i]
            found = index.match(text)

            if found is None:
                unknown = unknown_pair(text)
                if unknown and not is_numeric_like(unknown.group("label")):
                    fuzzy = index.fuzzy_key(unknown.group("label"))
                    if fuzzy and fields[fuzzy]["status"] == "not_found":
                        assign(fuzzy, unknown.group("value"), confidence, line.text, 0.9)
                        if fields[fuzzy]["status"] != "not_found":
                            fields[fuzzy]["note"] = (
                                f"Label read as '{unknown.group('label').strip()}'. "
                                + (fields[fuzzy]["note"] or "")
                            ).strip()
                    else:
                        add_extra(unknown.group("label"), unknown.group("value"), confidence, line.text)
                elif text.rstrip().endswith(":") and i + 1 < len(cells):
                    add_extra(text.rstrip(": "), cells[i + 1][0],
                              _avg(confidence, cells[i + 1][1]), line.text)
                    i += 1
                i += 1
                continue

            key, match = found
            rest = text[match.end():]
            has_separator = bool(_SEPARATOR_RE.match(rest))
            value = clean_value(rest)

            if value:
                inner = index.find_inner_label(value)
                if inner is not None:
                    cells.insert(i + 1, (value[inner:].strip(), confidence))
                    value = value[:inner]
                penalty = 1.0
                if not has_separator:
                    # "Date 12/03/2024" with no colon: accept only at the
                    # start of a line and never for long free-text fields.
                    if i != 0 or fields[key]["kind"] == "longtext":
                        i += 1
                        continue
                    if fields[key]["kind"] == "date" and parse_date(value) is None:
                        i += 1
                        continue
                    # Headings such as "EQUIPMENT INSPECTION SHEET" are
                    # not "Equipment = INSPECTION SHEET". Without a colon,
                    # only values containing a figure (tags, dates,
                    # numbers) are accepted.
                    if not re.search(r"\d", value) or line.text.isupper():
                        i += 1
                        continue
                    penalty = 0.85
                assign(key, value, confidence, line.text, penalty)
            elif i + 1 < len(cells) and index.match(cells[i + 1][0]) is None:
                # Label in one cell, value in the next.
                assign(key, cells[i + 1][0], _avg(confidence, cells[i + 1][1]), line.text)
                i += 1
            elif i + 1 >= len(cells) and line_number + 1 < len(lines):
                # Label alone at the end of a line: value on the next line.
                following = lines[line_number + 1]
                if (
                    id(following) not in table_line_ids
                    and following.cells
                    and index.match(following.cells[0].text) is None
                    and not unknown_pair(following.cells[0].text)
                    and fields[key]["status"] == "not_found"
                ):
                    assign(key, following.text, following.confidence,
                           line.text + " / " + following.text)
                    consumed.add(line_number + 1)
            i += 1

    # The document date matters for searching. When no labelled date was
    # found, offer the first date written anywhere, clearly flagged.
    date_field = fields.get("document_date")
    if date_field and date_field["status"] == "not_found":
        for line in lines:
            parsed = parse_date(line.text)
            if parsed:
                _set_value(date_field, parsed.isoformat(), line.confidence, line.text)
                date_field["extracted_value"] = line.text.strip()[:120]
                date_field["status"] = "uncertain"
                date_field["note"] = (
                    "A date was found in the document but it was not labelled "
                    "as the document date. Please confirm."
                )
                break

    return list(fields.values()) + extras


def _avg(*values):
    present = [v for v in values if v is not None]
    return mean(present) if present else None


# =========================================================
# TABLES
# =========================================================

def _cluster_columns(cells: list, gap: float) -> list[float]:
    """Group cell left edges into column positions."""
    lefts = sorted(c.left for c in cells)
    groups: list[list[float]] = []
    for left in lefts:
        if groups and left - groups[-1][-1] <= gap:
            groups[-1].append(left)
        else:
            groups.append([left])
    # Columns with a single stray cell are merged into a neighbour.
    if len(groups) > 2:
        groups = [g for g in groups if len(g) > 1] or groups
    return [min(g) for g in groups]


def extract_tables(lines: list[Line]) -> tuple[list[dict], set[int]]:
    """
    Rebuild tables from rows of separated values.

    A table region starts and ends with rows that look like readings
    (three or more separate pieces, several of them numbers); lines
    between them belong to the table too. Columns are lined up by their
    position on the page when positions are known.
    """

    tables: list[dict] = []
    used: set[int] = set()

    # Tables the file itself defines (Word tables) are taken as they are.
    explicit: dict[int, list[Line]] = {}
    for line in lines:
        if line.table_id is not None:
            explicit.setdefault(line.table_id, []).append(line)
    for rows_of_lines in explicit.values():
        width = max(len(line.cells) for line in rows_of_lines)
        grid = [[c.text for c in line.cells] + [""] * (width - len(line.cells)) for line in rows_of_lines]
        header = grid[0]
        has_header = len(grid) > 1 and not any(is_number(c) for c in header) and all(header)
        tables.append(_finish_table(len(tables) + 1, grid, [], has_header))
        used.update(id(line) for line in rows_of_lines)

    strong = [is_table_row(line) and id(line) not in used for line in lines]
    regions: list[tuple[int, int]] = []
    start = last = None

    for index, is_strong in enumerate(strong):
        if not is_strong:
            continue
        if start is None:
            start = last = index
        elif index - last <= 4 and lines[index].page_number == lines[last].page_number:
            last = index
        else:
            regions.append((start, last))
            start = last = index
    if start is not None:
        regions.append((start, last))

    for first, final in regions:
        region = lines[first:final + 1]
        if sum(strong[first:final + 1]) < 2:
            continue

        # Heading rows just above the first reading row (e.g. "Code |
        # Parameter | Unit | 20/11/24 ...") belong to the table.
        for back in (1, 2):
            above = first - back
            if above < 0 or id(lines[above]) in used or len(lines[above].cells) < 3:
                break
            if lines[above].page_number != lines[first].page_number:
                break
            region = [lines[above]] + region

        header_cells = region[0].cells
        has_header = sum(1 for c in header_cells if is_number(c.text)) <= 1 and len(header_cells) >= 3

        all_cells = [c for line in region for c in line.cells]
        positioned = any(c.left or c.right for c in all_cells)

        if positioned:
            heights = sorted(max(1.0, c.bottom - c.top) for c in all_cells)
            gap = max(12.0, heights[len(heights) // 2] * 1.3)
            anchors = _cluster_columns(all_cells, gap)

            def column_of(cell):
                best = 0
                for position, anchor in enumerate(anchors):
                    if cell.left >= anchor - gap / 2:
                        best = position
                return best

            grid = []
            flags = []
            for row_index, line in enumerate(region):
                row = [""] * len(anchors)
                for cell in line.cells:
                    column = column_of(cell)
                    row[column] = (row[column] + " " + cell.text).strip()
                    if cell.confidence is not None and cell.confidence < LOW_CONFIDENCE_THRESHOLD:
                        flags.append([row_index, column, round(cell.confidence, 2)])
                grid.append(row)
        else:
            width = max(len(line.cells) for line in region)
            grid, flags = [], []
            for row_index, line in enumerate(region):
                row = [c.text for c in line.cells] + [""] * (width - len(line.cells))
                for column, cell in enumerate(line.cells):
                    if cell.confidence is not None and cell.confidence < LOW_CONFIDENCE_THRESHOLD:
                        flags.append([row_index, column, round(cell.confidence, 2)])
                grid.append(row)

        grid, flags = _drop_sparse_columns(grid, flags)
        grid = _spread_joined_values(grid, has_header)
        tables.append(_finish_table(len(tables) + 1, grid, flags, has_header))
        used.update(id(line) for line in region)

    return tables, used


def _drop_sparse_columns(grid: list[list[str]], flags: list) -> tuple[list[list[str]], list]:
    """
    Columns holding almost nothing (stray marks, a word that started a
    little to the right) are merged into the column on their left, and
    empty columns are removed. No text is discarded.
    """

    if not grid:
        return grid, flags
    width = len(grid[0])
    rows = len(grid)
    limit = max(1, rows // 8)
    keep = []
    for column in range(width):
        filled = sum(1 for row in grid if row[column].strip())
        if filled == 0:
            continue
        if filled <= limit and keep:
            target = keep[-1]
            for row in grid:
                if row[column].strip():
                    row[target] = (row[target] + " " + row[column]).strip()
            flags = [[r, target if c == column else c, conf] for r, c, conf in flags]
            continue
        keep.append(column)
    position = {old: new for new, old in enumerate(keep)}
    new_grid = [[row[c] for c in keep] for row in grid]
    new_flags = [[r, position[c], conf] for r, c, conf in flags if c in position]
    return new_grid, new_flags


def _spread_joined_values(grid: list[list[str]], has_header: bool) -> list[list[str]]:
    """
    OCR sometimes reads two neighbouring values as one ("65127 65133")
    and leaves the next column empty. When a cell holds exactly as many
    separate values as there are empty cells beside it, spread them out.
    Values are moved, never changed or invented.
    """

    for row_index, row in enumerate(grid):
        column = 0
        while column < len(row):
            tokens = row[column].split()
            count = len(tokens)
            if count >= 2 and column + count <= len(row):
                beside = row[column + 1: column + count]
                header_row = has_header and row_index == 0
                if all(not cell.strip() for cell in beside) and (
                    header_row or all(is_numeric_like(t) for t in tokens)
                ):
                    row[column: column + count] = tokens
                    column += count
                    continue
            column += 1
    return grid


def _finish_table(number: int, grid: list[list[str]], flags: list, has_header: bool) -> dict:
    if has_header and len(grid) > 1:
        columns = [text or f"Column {i + 1}" for i, text in enumerate(grid[0])]
        rows = grid[1:]
        flags = [[r - 1, c, conf] for r, c, conf in flags if r > 0]
    else:
        columns = [f"Column {i + 1}" for i in range(len(grid[0]))]
        rows = grid

    # Column names must be unique so that the table can be edited.
    seen: dict[str, int] = {}
    unique = []
    for name in columns:
        seen[name] = seen.get(name, 0) + 1
        unique.append(name if seen[name] == 1 else f"{name} ({seen[name]})")

    return {"title": f"Table {number}", "columns": unique, "rows": rows, "flags": flags}


# =========================================================
# WHOLE-DOCUMENT STRUCTURING
# =========================================================

def guess_title(lines: list[Line], table_ids: set[int]) -> str:
    for line in lines[:6]:
        text = line.text.strip()
        if id(line) in table_ids or ":" in text:
            continue
        words = re.findall(r"[A-Za-z]{2,}", text)
        if len(words) >= 2 and len(text) >= 6:
            return " ".join(text.split())[:150]
    return ""


def core_values(fields: list[dict]) -> dict:
    """The searchable columns shared by every record."""

    def value_for(role):
        for field in fields:
            if field.get("role") == role and str(field.get("value") or "").strip():
                return str(field["value"]).strip()
        return None

    raw_date = value_for("date")
    return {
        "document_date": parse_date(raw_date) if raw_date else None,
        "operator_name": value_for("person"),
        "department": value_for("department"),
        "equipment_ref": value_for("equipment"),
    }


def structure_document(lines: list[Line], type_key: str | None = None) -> dict:
    """
    Produce the structured result for a document.

    When ``type_key`` is given (a person confirmed the type) it is used
    instead of the suggestion.
    """

    suggested, confidence, ranked = classify(lines)
    chosen = type_key or suggested

    tables, table_ids = extract_tables(lines)
    fields = extract_fields(lines, chosen, table_ids)

    return {
        "document_type": chosen,
        "suggested_type": suggested,
        "type_confidence": confidence,
        "type_scores": ranked[:4],
        "title": guess_title(lines, table_ids),
        "fields": fields,
        "tables": tables,
    }


def merge_fields_for_new_type(
    old_fields: list[dict],
    new_fields: list[dict],
) -> list[dict]:
    """
    When a person changes the document type, keep what they already
    typed or corrected. Old information with no place in the new type is
    kept as an extra field so that nothing is lost.
    """

    personal = {
        f["key"]: f for f in old_fields
        if f.get("status") in ("corrected", "added", "confirmed")
        and str(f.get("value") or "").strip()
    }
    by_key = {f["key"]: f for f in new_fields}
    roles = {f.get("role"): f for f in new_fields if f.get("role")}

    for key, old in personal.items():
        target = by_key.get(key) or (roles.get(old.get("role")) if old.get("role") else None)
        if target is not None:
            target.update({
                "value": old["value"], "status": old["status"],
                "note": old.get("note", ""),
            })
        else:
            kept = dict(old)
            kept["key"] = key if key.startswith("x_") else "x_" + key
            new_fields.append(kept)
    return new_fields
