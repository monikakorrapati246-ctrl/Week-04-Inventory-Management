import tempfile
import unittest
from pathlib import Path

from repository import InventoryRepository, InventoryError


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db = Path(self.temp_dir.name) / "test_inventory.db"
        self.repo = InventoryRepository(self.db)
        self.repo.add_product("T1", "Test Item", "Testing", 5, 20.0)
        self.repo.add_product("T2", "No Sale Item", "Testing", 7, 15.0)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_sale_updates_stock_and_creates_audit(self):
        total = self.repo.sell_product("T1", 2)
        self.assertEqual(total, 40.0)
        self.assertEqual(self.repo.get_product("T1")["quantity"], 3)
        self.assertEqual(self.repo.counts_for_product("T1")[2], 1)

    def test_insufficient_stock_changes_neither_table(self):
        before = self.repo.counts_for_product("T1")
        with self.assertRaises(InventoryError):
            self.repo.sell_product("T1", 99)
        after = self.repo.counts_for_product("T1")
        self.assertEqual(before, after)

    def test_duplicate_id_fails(self):
        with self.assertRaises(Exception):
            self.repo.add_product("T1", "Duplicate", "Testing", 1, 1.0)

    def test_report_includes_products_with_no_sales(self):
        report = {r["product_id"]: r["total_quantity_sold"] for r in self.repo.sales_report()}
        self.assertEqual(report["T1"], 0)
        self.assertEqual(report["T2"], 0)

    def test_data_persists_after_reopening_repository(self):
        self.repo.add_product("T3", "Persistent Item", "Testing", 4, 8.0)
        reopened = InventoryRepository(self.db)
        self.assertIsNotNone(reopened.get_product("T3"))

    def test_soft_delete_hides_product_but_keeps_record(self):
        self.repo.delete_product("T1")
        self.assertIsNone(next((p for p in self.repo.list_products() if p["product_id"] == "T1"), None))
        self.assertIsNotNone(self.repo.get_product("T1"))


if __name__ == "__main__":
    unittest.main()
