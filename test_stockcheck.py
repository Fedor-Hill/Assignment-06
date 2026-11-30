"""Unit and regression tests for StockCheck Lite (Common Suite + Task 05 Fixes)."""

import tempfile
import unittest
from pathlib import Path

from stockcheck import _sanitize_csv_cell, evaluate_reorder_status, main


class TestStockCheck(unittest.TestCase):
    # --- Common Test Suite Cases (TC-01 .. TC-10) ---

    def test_tc01_normal_ok_status(self) -> None:
        res = evaluate_reorder_status(" item-101 ", 80, 5, 4, 10)
        self.assertTrue(res.ok)
        self.assertEqual(res.sku, "ITEM-101")
        self.assertEqual(res.status, "OK")
        self.assertEqual(res.reorder_point, 30)
        self.assertEqual(res.days_of_cover, 16.0)
        self.assertEqual(res.recommended_order_qty, 0)

    def test_tc02_normal_reorder_now(self) -> None:
        res = evaluate_reorder_status("SKU-202", 25, 5, 4, 10)
        self.assertTrue(res.ok)
        self.assertEqual(res.status, "REORDER_NOW")
        self.assertEqual(res.reorder_point, 30)
        self.assertEqual(res.days_of_cover, 5.0)
        self.assertEqual(res.recommended_order_qty, 40)

    def test_tc03_boundary_exact_reorder_point(self) -> None:
        res = evaluate_reorder_status("SKU_02", 30, 5, 4, 10)
        self.assertTrue(res.ok)
        self.assertEqual(res.status, "REORDER_NOW")
        self.assertEqual(res.recommended_order_qty, 35)

    def test_tc04_boundary_exact_safety_stock(self) -> None:
        res = evaluate_reorder_status("SKU_03", 10, 5, 4, 10)
        self.assertTrue(res.ok)
        self.assertEqual(res.status, "CRITICAL_LOW")
        self.assertEqual(res.recommended_order_qty, 55)

    def test_tc05_boundary_zero_stock(self) -> None:
        res = evaluate_reorder_status("SKU_04", 0, 5, 4, 10)
        self.assertTrue(res.ok)
        self.assertEqual(res.status, "OUT_OF_STOCK")
        self.assertEqual(res.days_of_cover, 0.0)
        self.assertEqual(res.recommended_order_qty, 65)

    def test_tc06_boundary_max_limits_and_half_up_rounding(self) -> None:
        # 13 / 4 = 3.25 -> ROUND_HALF_UP yields 3.3 (matches Google Sheets ROUND)
        res = evaluate_reorder_status("A1B2C3D4E5F6G7H8I9J0", 13, 4, 365, 50000)
        self.assertTrue(res.ok)
        self.assertEqual(res.days_of_cover, 3.3)
        self.assertEqual(res.reorder_point, 51460)
        self.assertEqual(res.status, "CRITICAL_LOW")
        self.assertEqual(res.recommended_order_qty, 51475)

    def test_tc07_invalid_zero_usage_and_negative_stock(self) -> None:
        res = evaluate_reorder_status("SKU-07", -5, 0, 2, 5)
        self.assertFalse(res.ok)
        self.assertEqual(len(res.errors), 2)
        self.assertIn("current_stock must be between 0 and 100000", res.message)
        self.assertIn("daily_usage must be between 1 and 10000", res.message)

    def test_tc08_invalid_formula_like_sku_and_float(self) -> None:
        res = evaluate_reorder_status("-123", 10.5, 2, 1, 0)
        self.assertFalse(res.ok)
        self.assertEqual(len(res.errors), 2)
        self.assertTrue(res.message.startswith("INVALID_INPUT:"))

    def test_tc09_repeated_idempotent_runs(self) -> None:
        first = evaluate_reorder_status("BOX-09", 40, 5, 3, 10)
        second = evaluate_reorder_status("BOX-09", 40, 5, 3, 10)
        third = evaluate_reorder_status("box-09", "40", "5", "3", "10")
        self.assertEqual(first, second)
        self.assertEqual(first, third)

    def test_tc10_error_feedback_missing_fields(self) -> None:
        res = evaluate_reorder_status("", "", "", "", "")
        self.assertFalse(res.ok)
        self.assertEqual(len(res.errors), 5)
        self.assertTrue(res.message.startswith("INVALID_INPUT:"))

    # --- Task #05 Regression Tests ---

    def test_rejects_boolean_as_integer(self) -> None:
        res = evaluate_reorder_status("SKU-1", True, True, False, False)
        self.assertFalse(res.ok)
        self.assertEqual(len(res.errors), 4)

    def test_csv_formula_neutralization(self) -> None:
        self.assertEqual(_sanitize_csv_cell("=SUM(A1:A2)"), "'=SUM(A1:A2)")
        self.assertEqual(_sanitize_csv_cell("+cmd"), "'+cmd")
        self.assertEqual(_sanitize_csv_cell("-123"), "'-123")
        self.assertEqual(_sanitize_csv_cell("@evil"), "'@evil")
        self.assertEqual(_sanitize_csv_cell("ITEM-101"), "ITEM-101")

    def test_cli_exit_codes_and_csv_io_error(self) -> None:
        ok_code = main(
            ["--sku", "ITEM-1", "--stock", "50", "--usage", "5", "--lead-time", "2", "--safety-stock", "5"]
        )
        self.assertEqual(ok_code, 0)

        err_code = main(
            ["--sku", "", "--stock", "50", "--usage", "5", "--lead-time", "2", "--safety-stock", "5"]
        )
        self.assertEqual(err_code, 1)

        with tempfile.TemporaryDirectory() as tmpdir:
            bad_path = Path(tmpdir) / "missing_dir" / "out.csv"
            io_code = main(
                [
                    "--sku",
                    "ITEM-1",
                    "--stock",
                    "50",
                    "--usage",
                    "5",
                    "--lead-time",
                    "2",
                    "--safety-stock",
                    "5",
                    "--export-csv",
                    str(bad_path),
                ]
            )
            self.assertEqual(io_code, 2)


if __name__ == "__main__":
    unittest.main()
