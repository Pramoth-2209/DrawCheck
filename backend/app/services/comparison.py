"""Comparison and tolerance engine.

Pure functions with no database or framework dependencies, so the rules can be
unit-tested in isolation and quoted directly in the project report.

Rules
-----
deviation      = measured - nominal
PASS           = -tol_minus <= deviation <= tol_plus
accuracy %     = 100 * (1 - |deviation| / nominal)   (floored at 0)
pass rate      = passed / measured * 100
RMS deviation  = sqrt(mean(deviation^2))
overall acc.   = mean(accuracy %)
"""

import math
from typing import Any

EPSILON = 1e-9


def evaluate(
    nominal: float,
    tol_plus: float,
    tol_minus: float,
    measured: float,
) -> dict[str, Any]:
    """Compare one measured value against its specified nominal and tolerance."""
    deviation = measured - nominal
    within = (-tol_minus - EPSILON) <= deviation <= (tol_plus + EPSILON)
    accuracy = max(0.0, 100.0 * (1.0 - abs(deviation) / nominal)) if nominal > 0 else 0.0
    return {
        "deviation": round(deviation, 4),
        "accuracy_pct": round(accuracy, 2),
        "status": "pass" if within else "fail",
    }


def summarize(items: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate per-dimension results into a summary."""
    measured = [item for item in items if item["status"] != "unmeasured"]
    passed = sum(1 for item in measured if item["status"] == "pass")
    failed = len(measured) - passed
    deviations = [item["deviation"] for item in measured]
    accuracies = [item["accuracy_pct"] for item in measured]

    return {
        "total": len(items),
        "measured": len(measured),
        "passed": passed,
        "failed": failed,
        "unmeasured": len(items) - len(measured),
        "pass_rate": round(100.0 * passed / len(measured), 2) if measured else None,
        "max_abs_deviation": (
            round(max(abs(value) for value in deviations), 4) if deviations else None
        ),
        "rms_deviation": (
            round(math.sqrt(sum(value * value for value in deviations) / len(deviations)), 4)
            if deviations
            else None
        ),
        "overall_accuracy": (
            round(sum(accuracies) / len(accuracies), 2) if accuracies else None
        ),
    }


def compare_dimensions(
    dimensions: list[Any],
    measurements: list[Any],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Build per-dimension comparison items and a summary.

    ``dimensions`` and ``measurements`` are ORM objects (or anything with the
    same attributes). If several measurements are linked to one dimension, the
    latest one (highest id) wins.
    """
    latest_by_dimension: dict[int, Any] = {}
    for measurement in measurements:
        if measurement.dimension_id is not None:
            latest_by_dimension[measurement.dimension_id] = measurement

    items: list[dict[str, Any]] = []
    for dimension in dimensions:
        measurement = latest_by_dimension.get(dimension.id)
        base = {
            "dimension_id": dimension.id,
            "label": dimension.label,
            "kind": dimension.kind.value
            if hasattr(dimension.kind, "value")
            else dimension.kind,
            "nominal": dimension.nominal,
            "tol_plus": dimension.tol_plus,
            "tol_minus": dimension.tol_minus,
            "unit": dimension.unit,
        }

        if measurement is None:
            items.append(
                {
                    **base,
                    "measured": None,
                    "deviation": None,
                    "accuracy_pct": None,
                    "status": "unmeasured",
                    "measurement_id": None,
                }
            )
            continue

        result = evaluate(
            dimension.nominal,
            dimension.tol_plus,
            dimension.tol_minus,
            measurement.value_mm,
        )
        items.append(
            {
                **base,
                "measured": measurement.value_mm,
                "deviation": result["deviation"],
                "accuracy_pct": result["accuracy_pct"],
                "status": result["status"],
                "measurement_id": measurement.id,
            }
        )

    return items, summarize(items)
