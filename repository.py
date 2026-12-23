"""Database operations for the inventory application."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(__file__).with_name("inventory.db")
SCHEMA_PATH = Path(__file__).with_name("schema.sql")


class InventoryError(Exception):
    """Raised when an inventory operation cannot be completed."""


class InventoryRepository:
    def __init__(self, db_path=DB_PATH):
        self.db_path = str(db_path)
        self.initialize_database()

    def connect(self):
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    @contextmanager
    def connection(self):
        conn = self.connect()
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def initialize_database(self):
        with self.connection() as conn:
            conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

    def add_product(self, product_id, name, category, quantity, unit_price):
        if quantity < 0 or unit_price < 0:
            raise InventoryError("Quantity and price cannot be negative.")
        with self.connection() as conn:
            conn.execute(
                """INSERT INTO products
                   (product_id, name, category, quantity, unit_price)
                   VALUES (?, ?, ?, ?, ?)""",
                (product_id, name, category, quantity, unit_price),
            )
            if quantity:
                conn.execute(
                    """INSERT INTO stock_movements
                       (product_id, movement_type, quantity_change, note)
                       VALUES (?, 'OPENING', ?, ?)""",
                    (product_id, quantity, "Initial stock"),
                )

    def list_products(self, include_deleted=False):
        sql = "SELECT * FROM products"
        if not include_deleted:
            sql += " WHERE is_deleted = 0"
        sql += " ORDER BY name"
        with self.connection() as conn:
            return conn.execute(sql).fetchall()

    def get_product(self, product_id):
        with self.connection() as conn:
            return conn.execute(
                "SELECT * FROM products WHERE product_id = ?", (product_id,)
            ).fetchone()

    def update_product(self, product_id, name, category, unit_price):
        if unit_price < 0:
            raise InventoryError("Price cannot be negative.")
        with self.connection() as conn:
            cursor = conn.execute(
                """UPDATE products SET name = ?, category = ?, unit_price = ?
                   WHERE product_id = ? AND is_deleted = 0""",
                (name, category, unit_price, product_id),
            )
            if cursor.rowcount == 0:
                raise InventoryError("Product not found or already deleted.")

    def delete_product(self, product_id):
        """Soft delete: retain history, but hide product from normal listing."""
        with self.connection() as conn:
            cursor = conn.execute(
                "UPDATE products SET is_deleted = 1 WHERE product_id = ? AND is_deleted = 0",
                (product_id,),
            )
            if cursor.rowcount == 0:
                raise InventoryError("Product not found or already deleted.")

    def restock(self, product_id, quantity, note="Stock replenishment"):
        if quantity <= 0:
            raise InventoryError("Restock quantity must be greater than zero.")
        with self.connection() as conn:
            cursor = conn.execute(
                "UPDATE products SET quantity = quantity + ? WHERE product_id = ? AND is_deleted = 0",
                (quantity, product_id),
            )
            if cursor.rowcount == 0:
                raise InventoryError("Product not found or deleted.")
            conn.execute(
                """INSERT INTO stock_movements
                   (product_id, movement_type, quantity_change, note)
                   VALUES (?, 'RESTOCK', ?, ?)""",
                (product_id, quantity, note),
            )

    def sell_product(self, product_id, quantity):
        if quantity <= 0:
            raise InventoryError("Sale quantity must be greater than zero.")
        # The context manager commits only if every statement succeeds.
        with self.connection() as conn:
            product = conn.execute(
                """SELECT quantity, unit_price FROM products
                   WHERE product_id = ? AND is_deleted = 0""",
                (product_id,),
            ).fetchone()
            if product is None:
                raise InventoryError("Product not found or deleted.")
            if product["quantity"] < quantity:
                raise InventoryError("Insufficient stock. Sale was not recorded.")

            total = product["unit_price"] * quantity
            conn.execute(
                "UPDATE products SET quantity = quantity - ? WHERE product_id = ?",
                (quantity, product_id),
            )
            conn.execute(
                """INSERT INTO stock_movements
                   (product_id, movement_type, quantity_change, note)
                   VALUES (?, 'SALE', ?, ?)""",
                (product_id, -quantity, "Product sale"),
            )
            conn.execute(
                """INSERT INTO sales_audit
                   (product_id, quantity_sold, unit_price, total_amount)
                   VALUES (?, ?, ?, ?)""",
                (product_id, quantity, product["unit_price"], total),
            )
            return total

    def sales_report(self):
        """Include products with no sales by using LEFT JOIN and COALESCE."""
        with self.connection() as conn:
            return conn.execute(
                """SELECT p.product_id, p.name,
                          COALESCE(SUM(a.quantity_sold), 0) AS total_quantity_sold
                   FROM products AS p
                   LEFT JOIN sales_audit AS a ON a.product_id = p.product_id
                   WHERE p.is_deleted = 0
                   GROUP BY p.product_id, p.name
                   ORDER BY p.name"""
            ).fetchall()

    def counts_for_product(self, product_id):
        with self.connection() as conn:
            product = conn.execute(
                "SELECT quantity FROM products WHERE product_id = ?", (product_id,)
            ).fetchone()
            movements = conn.execute(
                "SELECT COUNT(*) AS n FROM stock_movements WHERE product_id = ?",
                (product_id,),
            ).fetchone()["n"]
            audits = conn.execute(
                "SELECT COUNT(*) AS n FROM sales_audit WHERE product_id = ?",
                (product_id,),
            ).fetchone()["n"]
            return (None if product is None else product["quantity"], movements, audits)
