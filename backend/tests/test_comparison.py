"""Unit tests for the comparison and tolerance engine."""

import math
from types import SimpleNamespace

from app.services.comparison import compare_dimensions, evaluate, summarize


def test_evaluate_within_tolerance_passes():
    result = evaluate(nominal=100, tol_plus=1, tol_minus=1, measured=100.5)
    assert result["status"] == "pass"
    assert result["deviation"] == 0.5
    assert result["accuracy_pct"] == 99.5


def test_evaluate_outside_tolerance_fails():
    result = evaluate(nominal=100, tol_plus=1, tol_minus=1, measured=102)
    assert result["status"] == "fail"
    assert result["deviation"] == 2
    assert result["accuracy_pct"] == 98.0


def test_evaluate_boundaries_are_inclusive():
    assert evaluate(100, 1, 1, 101)["status"] == "pass"
    assert evaluate(100, 1, 1, 99)["status"] == "pass"
    assert evaluate(100, 1, 1, 101.001)["status"] == "fail"
    assert evaluate(100, 1, 1, 98.999)["status"] == "fail"


def test_evaluate_asymmetric_tolerance():
    # +0.2 / -0.1
    assert evaluate(100, 0.2, 0.1, 100.15)["status"] == "pass"
    assert evaluate(100, 0.2, 0.1, 99.95)["status"] == "pass"
    assert evaluate(100, 0.2, 0.1, 100.25)["status"] == "fail"
    assert evaluate(100, 0.2, 0.1, 99.85)["status"] == "fail"


def test_accuracy_is_floored_at_zero():
    result = evaluate(nominal=10, tol_plus=1, tol_minus=1, measured=30)
    assert result["accuracy_pct"] == 0.0


def test_summarize_aggregates():
    items = [
        {"status": "pass", "deviation": 0.5, "accuracy_pct": 99.5},
        {"status": "fail", "deviation": -2.0, "accuracy_pct": 98.0},
        {"status": "unmeasured", "deviation": None, "accuracy_pct": None},
    ]
    summary = summarize(items)
    assert summary["total"] == 3
    assert summary["measured"] == 2
    assert summary["passed"] == 1
    assert summary["failed"] == 1
    assert summary["unmeasured"] == 1
    assert summary["pass_rate"] == 50.0
    assert summary["max_abs_deviation"] == 2.0
    assert summary["rms_deviation"] == round(math.sqrt((0.25 + 4.0) / 2), 4)
    assert summary["overall_accuracy"] == round((99.5 + 98.0) / 2, 2)


def test_summarize_with_nothing_measured():
    summary = summarize([{"status": "unmeasured", "deviation": None, "accuracy_pct": None}])
    assert summary["measured"] == 0
    assert summary["pass_rate"] is None
    assert summary["max_abs_deviation"] is None
    assert summary["rms_deviation"] is None
    assert summary["overall_accuracy"] is None


def _dimension(dim_id, nominal, tol_plus=1.0, tol_minus=1.0):
    return SimpleNamespace(
        id=dim_id,
        label=f"Dim {dim_id}",
        kind="linear",
        nominal=nominal,
        tol_plus=tol_plus,
        tol_minus=tol_minus,
        unit="mm",
    )


def _measurement(meas_id, dimension_id, value):
    return SimpleNamespace(id=meas_id, dimension_id=dimension_id, value_mm=value)


def test_compare_dimensions_links_and_marks_unmeasured():
    dimensions = [_dimension(1, 100), _dimension(2, 50)]
    measurements = [_measurement(10, 1, 100.4)]

    items, summary = compare_dimensions(dimensions, measurements)

    assert items[0]["status"] == "pass"
    assert items[0]["measured"] == 100.4
    assert items[0]["measurement_id"] == 10
    assert items[1]["status"] == "unmeasured"
    assert items[1]["measured"] is None
    assert summary["measured"] == 1
    assert summary["unmeasured"] == 1


def test_compare_dimensions_latest_measurement_wins():
    dimensions = [_dimension(1, 100)]
    measurements = [_measurement(10, 1, 100.0), _measurement(11, 1, 105.0)]

    items, _ = compare_dimensions(dimensions, measurements)
    assert items[0]["measured"] == 105.0
    assert items[0]["status"] == "fail"
    assert items[0]["measurement_id"] == 11


def test_compare_dimensions_ignores_unlinked_measurements():
    dimensions = [_dimension(1, 100)]
    measurements = [_measurement(10, None, 100.0)]

    items, summary = compare_dimensions(dimensions, measurements)
    assert items[0]["status"] == "unmeasured"
    assert summary["measured"] == 0
