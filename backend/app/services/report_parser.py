"""Finds known lab tests in lines of text. When a line is not clear it leaves a gap and says so, and never guesses."""

import re
import unicodedata
from datetime import date, datetime
from typing import NamedTuple

from app.core.biomarkers import BY_ID, TESTS

NUMBER = r"(?:\d{1,3}(?:,\d{2,3})*,\d{3}|\d+)(?:\.\d+)?"
# How labs write each unit, after µ has become u.
UNITS = {
    "g/dL": r"gms?/dl|g/dl|gms?%|g%", "g/L": r"g/l", "ng/mL": r"ng/ml", "pg/mL": r"pg/ml", "ng/L": r"ng/l",
    "µg/L": r"(?:u|mc)g/l", "µg/dL": r"(?:u|mc)g/dl", "mg/dL": r"mgs?/dl|mgs?%", "nmol/L": r"nmol/l", "pmol/L": r"pmol/l",
    "µmol/L": r"(?:u|mc)mol/l", "mmol/mol": r"mmol/mol", "mmol/L": r"mmol/l", "mEq/L": r"meq/l", "fL": r"fl", "%": r"%",
}
UNIT = r"(?<![a-z])(?:" + "|".join(f"(?P<u{i}>{p})" for i, p in enumerate(UNITS.values())) + r")(?![a-z/])"
_unit = re.compile(UNIT, re.I)
_plain_unit = r"(?:" + "|".join(UNITS.values()) + r")(?![a-z/])"
_names = [
    (t.id, re.compile(rf"(?:\d{{1,2}}[.)]\s*)?(?:(?:serum|plasma|blood|sr\.?|s\.)[\s,-]*)?(?:{t.names})(?![a-z0-9])", re.I)) for t in TESTS
]
_marker = re.compile(r"[\s*+•·#°]+")  # marks some labs print before a test name, such as "* Ferritin"
_bracket = re.compile(r"\s*[\[(]([^\])]*)[\])]")
_other_test = re.compile(r"urin|ratio|random|post|\bpp\b|1\s*[,.]\s*25|ioni[sz]ed|\bcsf\b|\bd2\b|corrected", re.I)
_qualifier = re.compile(
    r"[\s:=,.*-]*(?:25[\s-]*(?:oh|hydroxy)(?:[\s-]*(?:vitamin|vit\.?)[\s-]*d3?)?|serum|plasma|blood|whole|edta|total|level|result|direct|"
    r"calculated|fasting|method|by|clia|cmia|eclia|elisa|hplc|icp[\s-]*ms|photometry|spectrophotometry|colou?rimetric|"
    r"turbidimetry|immunoassay|ferrozine|biuret|bcg|ise|god[\s-]*pod|high|low|[hl])(?![a-z0-9])", re.I,
)
_result = re.compile(rf"[\s:=,*-]*(?P<limit>[<>]=?)?\s*(?P<number>{NUMBER})(?=\s|$|\*|\(|[hl](?:\s|$)|{_plain_unit})", re.I)
_flag = re.compile(r"\s*(?:\*+|\(?\b(?:high|low|h|l)\b\)?)", re.I)
_range = re.compile(
    rf"(?P<low>{NUMBER})\s*(?:-|to)\s*(?P<high>{NUMBER})|(?:<=?|less than|below|up\s*to)\s*(?P<max>{NUMBER})|"
    rf"(?:>=?|more than|greater than|above)\s*(?P<min>{NUMBER})", re.I,
)
# Words that mean a range only applies to some people or is one band of several.
_banded = re.compile(
    r"defici|insuff|suffic|toxic|desir|border|optim|\bmales?\b|female|\bmen\b|women|\b[mf]\s*:|child|infant|pregnan|risk|diabet|year|yrs|high|low", re.I
)
# The name labs give to the healthy band when they print several.
_normal = re.compile(r"[\s:;,=()/-]*(?:non[\s-]*diabetic|normal|desirable|sufficient|sufficiency|optimal|adequate)(?:\s+(?:range|level))?[\s:;,=()/-]*", re.I)
_date = re.compile(r"\b(\d{1,2}[/.-]\d{1,2}[/.-]\d{4}|\d{4}-\d{2}-\d{2}|\d{1,2}[\s/-]+[a-z]{3,9}[\s,/-]+\d{4})\b", re.I)
_date_labels = [re.compile(p, re.I) for p in (r"collect|sample|drawn", r"receiv|regist", r"report")]


class Found(NamedTuple):
    test: str
    value: float | None
    unit: str | None
    ref_low: float | None
    ref_high: float | None
    source_line: str
    unclear: bool


def _clean(line: str) -> str:
    text = unicodedata.normalize("NFKC", line).replace("μ", "u").replace("≤", "<=").replace("≥", ">=")
    return " ".join(re.sub(r"[|_\u2010-\u2015\u2212]", lambda m: " " if m[0] in "|_" else "-", text).split())


def _number(text: str) -> float:
    return float(text.replace(",", ""))


def _normal_band(text: str, found: list[re.Match]) -> re.Match | None:
    """The one range the lab itself names as normal, such as "Non-diabetic: <= 5.6", or None."""
    if len(found) == 1:
        return found[0] if _normal.fullmatch(_range.sub(" ", text)) else None
    if not found or text[found[-1].end():].strip(" .,;)"):  # names may come after their ranges, so we cannot tell which is which
        return None
    starts = [0, *(m.end() for m in found)]
    named = [m for start, m in zip(starts, found, strict=False) if _normal.fullmatch(text[start:m.start()])]
    return named[0] if len(named) == 1 else None


def _read_range(text: str) -> tuple[float | None, float | None, bool]:
    """Returns low, high and whether something was printed that we could not use safely."""
    text = _unit.sub(" ", text)
    found = list(_range.finditer(text))
    normal = _normal_band(text, found)
    if normal is None and (len(found) != 1 or _banded.search(text)):
        return None, None, bool(re.search(r"\d", text))
    match = normal or found[0]
    low = next((_number(match[g]) for g in ("low", "min") if match[g]), None)
    high = next((_number(match[g]) for g in ("high", "max") if match[g]), None)
    if low is not None and high is not None and low >= high:
        return None, None, True
    # With several bands the person is asked to look at the one we chose.
    return low, high, len(found) > 1 or bool(re.search(r"\d", _range.sub(" ", text)))


def read_line(line: str) -> Found | None:
    text = _clean(line)
    if marker := _marker.match(text):
        text = text[marker.end():]
    names = [(m.end(), test) for test, pattern in _names if (m := pattern.match(text))]
    if not names:
        return None
    end, test = max(names)
    rest = text[end:]
    if test == "vitamin_d" and re.match(r"[\s,-]*1\s*[,.]\s*25(?!\d)", rest):  # 1,25-dihydroxy vitamin D is a different test
        return None
    while match := _bracket.match(rest) or _qualifier.match(rest):
        if _other_test.search(match[0]):
            return None
        rest = rest[match.end():]
    result = _result.match(rest)
    if result is None:
        # A damaged number still tells the person where to look. Any other words mean this is not a result row.
        damaged = re.match(r"[\s:=,*-]*\d", rest) and _unit.search(rest)
        return Found(test, None, None, None, None, line[:200], True) if damaged else None

    value, unclear = _number(result["number"]), False
    after = rest[result.end():]
    if result["limit"]:  # "<3.0" is not an exact value
        value, unclear = None, True
    elif re.match(rf"\s*(?:-|to\b)\s*{NUMBER}", after, re.I):  # the range comes first, so the result is elsewhere
        value, unclear, after = None, True, rest[result.start("number"):]
    elif re.match(r"\s*[.,]\s*\d", after):  # a split decimal such as "11 .2"
        value, unclear = None, True
    if flag := _flag.match(after):
        after = after[flag.end():]
    if re.match(rf"\s*{NUMBER}(?![\d.,]|\s*(?:-|to\b))", after, re.I):  # a second number, maybe an older result
        unclear = True

    unit = None
    if match := _unit.search(after):
        unit = next(name for i, name in enumerate(UNITS) if match[f"u{i}"])
        if unit not in BY_ID[test].units:
            unit, unclear = None, True
    low, high, range_unclear = _read_range(after)
    return Found(test, value, unit, low, high, line[:200], unclear or range_unclear)


def find_results(rows: list[str]) -> list[Found]:
    results: dict[str, Found] = {}
    for found in filter(None, map(read_line, rows)):
        first = results.setdefault(found.test, found)
        if first.value != found.value:
            results[found.test] = first._replace(unclear=True)
    return list(results.values())


def find_date(rows: list[str], today: date) -> date | None:
    """The sample date if labelled, otherwise the report date. Numeric dates are read day first, as in India."""
    for label in _date_labels:
        for row in rows:
            named = label.search(row)
            match = _date.search(row, named.end()) if named else None
            if not match:
                continue
            text = re.sub(r"[\s/.,-]+", "-", match[1])
            for style in ("%d-%m-%Y", "%Y-%m-%d", "%d-%b-%Y", "%d-%B-%Y"):
                try:
                    day = datetime.strptime(text, style).date()
                except ValueError:
                    continue
                if date(1950, 1, 1) <= day <= today:
                    return day
    return None
