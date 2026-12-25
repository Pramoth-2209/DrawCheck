"""Unit tests for the dimension callout parser."""

from app.services.parser import parse_dimensions


def one(text: str):
    results = parse_dimensions(text)
    assert len(results) == 1, f"expected 1 result for {text!r}, got {results}"
    return results[0]


def test_plain_linear():
    d = one("120")
    assert d.kind == "linear"
    assert d.nominal == 120
    assert d.tol_plus == 0
    assert d.tol_minus == 0


def test_symmetric_tolerance():
    d = one("120 ±0.5")
    assert d.nominal == 120
    assert d.tol_plus == 0.5
    assert d.tol_minus == 0.5


def test_ascii_plus_minus():
    d = one("120 +/-0.5")
    assert d.tol_plus == 0.5
    assert d.tol_minus == 0.5


def test_asymmetric_tolerance():
    d = one("120 +0.2/-0.1")
    assert d.tol_plus == 0.2
    assert d.tol_minus == 0.1


def test_diameter():
    d = one("Ø25")
    assert d.kind == "diameter"
    assert d.nominal == 25


def test_diameter_with_quantity():
    d = one("2x Ø6")
    assert d.kind == "diameter"
    assert d.nominal == 6
    assert d.label == "2x Ø6"


def test_radius():
    d = one("R10")
    assert d.kind == "radius"
    assert d.nominal == 10


def test_angle():
    d = one("45°")
    assert d.kind == "angle"
    assert d.nominal == 45
    assert d.unit == "deg"


def test_thread():
    d = one("M8")
    assert d.kind == "other"
    assert d.nominal == 8


def test_unit_suffix():
    d = one("120mm")
    assert d.nominal == 120
    assert d.unit == "mm"


def test_cm_converted_to_mm():
    d = one("12 cm")
    assert d.nominal == 120


def test_ignores_title_block_noise():
    assert parse_dimensions("SCALE 1:5") == []
    assert parse_dimensions("REV 2") == []
    assert parse_dimensions("SHEET 1 OF 2") == []
    assert parse_dimensions("DATE 2026-12-16") == []


def test_multiple_callouts_on_one_line():
    results = parse_dimensions("120 ±0.5  Ø25")
    assert [r.kind for r in results] == ["linear", "diameter"]
    assert results[0].nominal == 120
    assert results[1].nominal == 25


def test_empty_text():
    assert parse_dimensions("   ") == []
