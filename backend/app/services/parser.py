"""Parse dimension callouts out of drawing text.

Works on plain text (one line of a PDF text layer at a time). Recognises:

    120            linear
    120 ±0.5       linear with symmetric tolerance
    120 +0.2/-0.1  linear with asymmetric tolerance
    Ø25            diameter
    2x Ø6          diameter with quantity
    R10            radius
    45°            angle
    M8             thread (kind = other)
    120 mm         linear with explicit unit (cm / in are converted to mm)

Deliberately conservative: title-block noise such as ``SCALE 1:5``, ``REV 2``
or dates is ignored.
"""

import re
from dataclasses import dataclass

NUM = r"\d+(?:\.\d+)?"

_SYM_TOL = rf"(?:±|\+/-|\+-)\s*(?P<sym>{NUM})"
_ASYM_TOL = rf"\+\s*(?P<plus>{NUM})\s*/\s*-\s*(?P<minus>{NUM})"
_TOL = rf"(?:\s*(?:{_SYM_TOL}|{_ASYM_TOL}))?"

_DIA = r"(?:Ø|DIA\.?|⌀)"
_UNIT = r"(?:\s*(?P<unit>mm|cm|in)\b)?"

# Order matters: symbol-bearing patterns run first and claim their span, so the
# generic linear pattern cannot re-match the digits inside them.
_PATTERNS: list[tuple[str, re.Pattern[str], float]] = [
    ("diameter", re.compile(rf"(?P<qty>\d+)\s*[xX]\s*{_DIA}\s*(?P<num>{NUM}){_TOL}"), 0.92),
    ("diameter", re.compile(rf"{_DIA}\s*(?P<num>{NUM}){_TOL}"), 0.90),
    ("radius", re.compile(rf"(?<![A-Za-z0-9])R\s*(?P<num>{NUM}){_TOL}"), 0.88),
    ("angle", re.compile(rf"(?P<num>{NUM})\s*(?:°|deg\b)"), 0.90),
    ("other", re.compile(rf"(?<![A-Za-z0-9])M(?P<num>{NUM})(?:\s*[xX]\s*{NUM})?"), 0.80),
    (
        "linear",
        re.compile(rf"(?<![\w.:/+\-±])(?P<num>{NUM}){_TOL}{_UNIT}(?![\w.:/])"),
        0.65,
    ),
]

# Numbers preceded by these words are title-block metadata, not dimensions.
_SKIP_BEFORE = re.compile(
    r"(?i)\b(scale|rev|revision|sheet|page|date|drawn|checked|approved|material|finish|"
    r"part\s*no|drawing\s*no|dwg\s*no|qty|of|standard|iso|din|astm|weight|mass)\s*[:#.]?\s*$"
)

_TRANSLATE = str.maketrans(
    {
        "−": "-",
        "–": "-",
        "—": "-",
        "×": "x",
        "✕": "x",
        "∅": "Ø",
        "ø": "Ø",
        "φ": "Ø",
        "Φ": "Ø",
        "⌀": "Ø",
        "＋": "+",
        "－": "-",
        "／": "/",
    }
)

_UNIT_TO_MM = {"mm": 1.0, "cm": 10.0, "in": 25.4}


@dataclass(frozen=True)
class ParsedDimension:
    kind: str
    nominal: float
    tol_plus: float
    tol_minus: float
    unit: str
    label: str
    raw_text: str
    confidence: float
    start: int
    end: int


def _normalize(text: str) -> str:
    return " ".join(text.translate(_TRANSLATE).split())


def _fmt(value: float) -> str:
    return f"{value:g}"


def _tolerances(match: re.Match[str]) -> tuple[float, float]:
    groups = match.groupdict()
    if groups.get("sym") is not None:
        value = float(groups["sym"])
        return value, value
    if groups.get("plus") is not None and groups.get("minus") is not None:
        return float(groups["plus"]), float(groups["minus"])
    return 0.0, 0.0


def _label(kind: str, match: re.Match[str], nominal: float, raw: str) -> str:
    qty = match.groupdict().get("qty")
    if kind == "diameter":
        return f"{qty}x Ø{_fmt(nominal)}" if qty else f"Ø{_fmt(nominal)}"
    if kind == "radius":
        return f"R{_fmt(nominal)}"
    if kind == "angle":
        return f"{_fmt(nominal)}°"
    return raw.strip()


def parse_dimensions(text: str) -> list[ParsedDimension]:
    """Return every dimension callout found in ``text``, left to right."""
    normalized = _normalize(text)
    if not normalized.strip():
        return []

    taken: list[tuple[int, int]] = []
    results: list[ParsedDimension] = []

    for kind, pattern, confidence in _PATTERNS:
        for match in pattern.finditer(normalized):
            start, end = match.span()
            if any(start < t_end and end > t_start for t_start, t_end in taken):
                continue

            raw = match.group(0).strip()
            nominal = float(match.group("num"))
            if nominal <= 0 or nominal > 100_000:
                continue

            if kind == "linear":
                before = normalized[max(0, start - 24) : start]
                if _SKIP_BEFORE.search(before):
                    continue

            tol_plus, tol_minus = _tolerances(match)

            unit = "deg" if kind == "angle" else "mm"
            if kind == "linear":
                matched_unit = match.groupdict().get("unit")
                if matched_unit:
                    nominal = nominal * _UNIT_TO_MM[matched_unit]
                    tol_plus = tol_plus * _UNIT_TO_MM[matched_unit]
                    tol_minus = tol_minus * _UNIT_TO_MM[matched_unit]

            results.append(
                ParsedDimension(
                    kind=kind,
                    nominal=nominal,
                    tol_plus=tol_plus,
                    tol_minus=tol_minus,
                    unit=unit,
                    label=_label(kind, match, nominal, raw),
                    raw_text=raw,
                    confidence=confidence,
                    start=start,
                    end=end,
                )
            )
            taken.append((start, end))

    results.sort(key=lambda item: item.start)
    return results
