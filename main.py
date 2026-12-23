"""Command-line entry point for the inventory application."""
from repository import InventoryRepository, InventoryError


def seed_sample_data(repo):
    samples = [
        ("P001", "Notebook", "Stationery", 50, 45.00),
        ("P002", "Pen", "Stationery", 100, 10.00),
        ("P003", "Water Bottle", "Accessories", 25, 120.00),
        ("P004", "USB Drive", "Electronics", 15, 350.00),
        ("P005", "Desk Lamp", "Electronics", 8, 499.00),
    ]
    for item in samples:
        if repo.get_product(item[0]) is None:
            repo.add_product(*item)


def show_products(repo):
    rows = repo.list_products()
    if not rows:
        print("No products found.")
        return
    print("\nID    | Product          | Category     | Stock | Price")
    print("-" * 62)
    for p in rows:
        print(f"{p['product_id']:<5} | {p['name']:<16} | {p['category']:<12} | "
              f"{p['quantity']:<5} | Rs. {p['unit_price']:.2f}")


def main():
    repo = InventoryRepository()
    seed_sample_data(repo)
    while True:
        print("""
===== INVENTORY MANAGEMENT =====
1. List products
2. Add product
3. Update product
4. Soft-delete product
5. Restock product
6. Sell product
7. Sales report
0. Exit
""")
        choice = input("Choose an option: ").strip()
        try:
            if choice == "1":
                show_products(repo)
            elif choice == "2":
                repo.add_product(
                    input("Product ID: ").strip(),
                    input("Name: ").strip(),
                    input("Category: ").strip(),
                    int(input("Opening quantity: ")),
                    float(input("Unit price: ")),
                )
                print("Product added.")
            elif choice == "3":
                repo.update_product(
                    input("Product ID: ").strip(),
                    input("New name: ").strip(),
                    input("New category: ").strip(),
                    float(input("New unit price: ")),
                )
                print("Product updated.")
            elif choice == "4":
                repo.delete_product(input("Product ID: ").strip())
                print("Product soft-deleted.")
            elif choice == "5":
                repo.restock(input("Product ID: ").strip(), int(input("Quantity to add: ")))
                print("Stock updated.")
            elif choice == "6":
                total = repo.sell_product(
                    input("Product ID: ").strip(), int(input("Quantity to sell: "))
                )
                print(f"Sale recorded. Total amount: Rs. {total:.2f}")
            elif choice == "7":
                print("\nProduct | Total quantity sold")
                for row in repo.sales_report():
                    print(f"{row['name']} | {row['total_quantity_sold']}")
            elif choice == "0":
                print("Goodbye.")
                break
            else:
                print("Please choose a valid option.")
        except Exception as exc:
            print(f"Operation could not be completed: {exc}")


if __name__ == "__main__":
    main()
