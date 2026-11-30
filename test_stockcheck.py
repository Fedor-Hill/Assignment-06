"""Baseline unit tests for StockCheck Lite."""

import unittest

from stockcheck import evaluate_reorder_status


class TestStockCheckBaseline(unittest.TestCase):
    def test_ok_status(self) -> None:
        res = evaluate_reorder_status("item-101", 80, 5, 4, 10)
        self.assertTrue(res.ok)
        self.assertEqual(res.sku, "ITEM-101")
        self.assertEqual(res.status, "OK")
        self.assertEqual(res.reorder_point, 30)
        self.assertEqual(res.days_of_cover, 16.0)
        self.assertEqual(res.recommended_order_qty, 0)

    def test_reorder_now_boundary(self) -> None:
        res = evaluate_reorder_status("SKU_02", 30, 5, 4, 10)
        self.assertTrue(res.ok)
        self.assertEqual(res.status, "REORDER_NOW")
        self.assertEqual(res.recommended_order_qty, 35)

    def test_critical_low_boundary(self) -> None:
        res = evaluate_reorder_status("SKU_03", 10, 5, 4, 10)
        self.assertTrue(res.ok)
        self.assertEqual(res.status, "CRITICAL_LOW")
        self.assertEqual(res.recommended_order_qty, 55)

    def test_out_of_stock(self) -> None:
        res = evaluate_reorder_status("SKU_04", 0, 5, 4, 10)
        self.assertTrue(res.ok)
        self.assertEqual(res.status, "OUT_OF_STOCK")
        self.assertEqual(res.days_of_cover, 0.0)
        self.assertEqual(res.recommended_order_qty, 65)

    def test_invalid_inputs(self) -> None:
        res = evaluate_reorder_status("", -1, 0, 400, "abc")
        self.assertFalse(res.ok)
        self.assertEqual(len(res.errors), 5)
        self.assertTrue(res.message.startswith("INVALID_INPUT:"))


if __name__ == "__main__":
    unittest.main()
