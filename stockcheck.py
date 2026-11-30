"""StockCheck Lite: Reorder & Stock Status Evaluation (Baseline v1).

Separates input validation, core business logic, and output formatting.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

# Baseline regex (audited in Task #05 for leading dash risk)
SKU_PATTERN = re.compile(r"^[A-Za-z0-9_-]{3,20}$")


@dataclass(frozen=True)
class ValidatedStockInput:
    sku: str
    current_stock: int
    daily_usage: int
    lead_time_days: int
    safety_stock: int


@dataclass(frozen=True)
class StockEvaluationResult:
    ok: bool
    sku: str | None
    status: str | None
    reorder_point: int | None
    days_of_cover: float | None
    recommended_order_qty: int | None
    errors: list[str]
    message: str


def _validate_int_field(
    raw_value: Any,
    field_name: str,
    min_val: int,
    max_val: int,
) -> tuple[int | None, str | None]:
    """Validate an integer field within [min_val, max_val]."""
    if raw_value is None or raw_value == "":
        return None, f"{field_name} is required"

    if isinstance(raw_value, float):
        return None, f"{field_name} must be a whole integer"

    if isinstance(raw_value, str):
        stripped = raw_value.strip()
        if not re.fullmatch(r"-?\d+", stripped):
            return None, f"{field_name} must be a whole integer"
        value = int(stripped)
    elif isinstance(raw_value, int):
        value = raw_value
    else:
        return None, f"{field_name} must be a whole integer"

    if value < min_val or value > max_val:
        return None, f"{field_name} must be between {min_val} and {max_val}"

    return value, None


def validate_inputs(
    sku: Any,
    current_stock: Any,
    daily_usage: Any,
    lead_time_days: Any,
    safety_stock: Any,
) -> tuple[ValidatedStockInput | None, list[str]]:
    """Layer 1: Validate and normalize raw inputs."""
    errors: list[str] = []

    if not isinstance(sku, str) or not sku.strip():
        errors.append("sku is required")
        normalized_sku = ""
    else:
        normalized_sku = sku.strip().upper()
        if not SKU_PATTERN.fullmatch(normalized_sku):
            errors.append(
                "sku must be 3-20 characters using letters, digits, '-' or '_'"
            )

    stock_val, err = _validate_int_field(current_stock, "current_stock", 0, 100000)
    if err:
        errors.append(err)

    usage_val, err = _validate_int_field(daily_usage, "daily_usage", 1, 10000)
    if err:
        errors.append(err)

    lead_val, err = _validate_int_field(lead_time_days, "lead_time_days", 0, 365)
    if err:
        errors.append(err)

    safety_val, err = _validate_int_field(safety_stock, "safety_stock", 0, 50000)
    if err:
        errors.append(err)

    if errors:
        return None, errors

    assert stock_val is not None
    assert usage_val is not None
    assert lead_val is not None
    assert safety_val is not None

    return (
        ValidatedStockInput(
            sku=normalized_sku,
            current_stock=stock_val,
            daily_usage=usage_val,
            lead_time_days=lead_val,
            safety_stock=safety_val,
        ),
        [],
    )


def compute_reorder_status(validated: ValidatedStockInput) -> StockEvaluationResult:
    """Layer 2: Deterministic core business logic for reorder evaluation."""
    reorder_point = (validated.daily_usage * validated.lead_time_days) + validated.safety_stock
    days_of_cover = round(validated.current_stock / validated.daily_usage, 1)

    if validated.current_stock == 0:
        status = "OUT_OF_STOCK"
    elif validated.current_stock <= validated.safety_stock:
        status = "CRITICAL_LOW"
    elif validated.current_stock <= reorder_point:
        status = "REORDER_NOW"
    else:
        status = "OK"

    target_stock = (validated.daily_usage * (validated.lead_time_days + 7)) + validated.safety_stock
    if status == "OK":
        recommended_order_qty = 0
    else:
        recommended_order_qty = max(0, target_stock - validated.current_stock)

    return StockEvaluationResult(
        ok=True,
        sku=validated.sku,
        status=status,
        reorder_point=reorder_point,
        days_of_cover=days_of_cover,
        recommended_order_qty=recommended_order_qty,
        errors=[],
        message="",
    )


def format_result(result: StockEvaluationResult) -> StockEvaluationResult:
    """Layer 3: Build user-facing formatted message."""
    if not result.ok:
        msg = "INVALID_INPUT: " + "; ".join(result.errors)
        return StockEvaluationResult(
            ok=False,
            sku=None,
            status=None,
            reorder_point=None,
            days_of_cover=None,
            recommended_order_qty=None,
            errors=result.errors,
            message=msg,
        )

    msg = (
        f"[{result.status}] {result.sku}: "
        f"reorder_point={result.reorder_point}, "
        f"days_of_cover={result.days_of_cover:.1f}, "
        f"order_qty={result.recommended_order_qty}"
    )
    return StockEvaluationResult(
        ok=True,
        sku=result.sku,
        status=result.status,
        reorder_point=result.reorder_point,
        days_of_cover=result.days_of_cover,
        recommended_order_qty=result.recommended_order_qty,
        errors=[],
        message=msg,
    )


def evaluate_reorder_status(
    sku: Any,
    current_stock: Any,
    daily_usage: Any,
    lead_time_days: Any,
    safety_stock: Any,
) -> StockEvaluationResult:
    """Orchestrate validation -> business logic -> formatting."""
    validated, errors = validate_inputs(
        sku=sku,
        current_stock=current_stock,
        daily_usage=daily_usage,
        lead_time_days=lead_time_days,
        safety_stock=safety_stock,
    )
    if errors or validated is None:
        return format_result(
            StockEvaluationResult(
                ok=False,
                sku=None,
                status=None,
                reorder_point=None,
                days_of_cover=None,
                recommended_order_qty=None,
                errors=errors,
                message="",
            )
        )
    computed = compute_reorder_status(validated)
    return format_result(computed)


def export_csv_row(result: StockEvaluationResult, csv_path: Path) -> None:
    """Append an evaluation result to a CSV file."""
    file_exists = csv_path.exists()
    with csv_path.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        if not file_exists:
            writer.writerow(
                [
                    "ok",
                    "sku",
                    "status",
                    "reorder_point",
                    "days_of_cover",
                    "recommended_order_qty",
                    "message",
                ]
            )
        writer.writerow(
            [
                result.ok,
                result.sku or "",
                result.status or "",
                result.reorder_point if result.reorder_point is not None else "",
                f"{result.days_of_cover:.1f}" if result.days_of_cover is not None else "",
                result.recommended_order_qty if result.recommended_order_qty is not None else "",
                result.message,
            ]
        )


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="StockCheck Lite: Evaluate inventory reorder and stock status."
    )
    parser.add_argument("--sku", required=True, help="Item SKU (3-20 chars)")
    parser.add_argument("--stock", required=True, help="Current stock on hand (0..100000)")
    parser.add_argument("--usage", required=True, help="Daily usage rate (1..10000)")
    parser.add_argument("--lead-time", required=True, help="Supplier lead time in days (0..365)")
    parser.add_argument("--safety-stock", required=True, help="Safety stock buffer (0..50000)")
    parser.add_argument("--json", action="store_true", help="Output result as JSON")
    parser.add_argument("--export-csv", type=Path, help="Optional CSV path to append output")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    result = evaluate_reorder_status(
        sku=args.sku,
        current_stock=args.stock,
        daily_usage=args.usage,
        lead_time_days=args.lead_time,
        safety_stock=args.safety_stock,
    )
    if args.export_csv is not None:
        export_csv_row(result, args.export_csv)

    if args.json:
        print(json.dumps(asdict(result), indent=2))
    else:
        print(result.message)
    return 0


if __name__ == "__main__":
    sys.exit(main())
