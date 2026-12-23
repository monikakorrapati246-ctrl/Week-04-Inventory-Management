# Persistent Inventory Management System

A beginner-friendly Python + SQLite command-line application for managing products, stock movements, and sales.

## Requirements
- Python 3.9 or later
- No third-party Python packages

## Files
- `schema.sql` — database tables, primary keys, checks, and foreign keys
- `repository.py` — parameterized database operations
- `main.py` — command-line menu and five sample products
- `tests/test_inventory.py` — automated acceptance tests
- `inventory.db` — created automatically when the program runs

## Run the application
Open a terminal in this folder and run:

```bash
python main.py
```

The first run creates `inventory.db` and inserts five synthetic sample products. Later runs reuse the same database, demonstrating persistence.

## Run tests
```bash
python -m unittest discover -s tests -v
```

The tests verify successful sales, insufficient-stock safety, duplicate IDs, reporting products with no sales, persistence after reopening, and soft deletion.

## Design notes
- Product IDs are primary keys, so duplicate IDs are rejected by SQLite.
- Foreign keys connect stock movements and sales audit records to products.
- SQL values are passed using `?` placeholders.
- A sale updates stock, adds a stock movement, and writes an audit row in one transaction. If stock is insufficient, the operation raises an error before any write.
- Deletion is implemented as a documented soft delete (`is_deleted = 1`) so historical movement and audit records remain available.
- The sales report uses `LEFT JOIN` and `COALESCE` so products with no sales appear with a total of zero.

## Limitations
This is a local single-user learning project. It does not include login, network access, barcode scanning, or a graphical interface.
