import os

from billing.store import BillingError, Store, format_receipt

SHOP_NAME = os.environ.get("SHOP_NAME", "My Shop")
DB_PATH = os.environ.get("SHOP_DB", "shop.db")


def ask(prompt, cast=str, default=None):
    while True:
        value = input(prompt).strip()
        if value == "" and default is not None:
            return default
        try:
            return cast(value)
        except ValueError:
            print("Invalid input, try again.")


def show_products(store):
    rows = store.list_products()
    if not rows:
        print("No products yet.")
        return
    print(f"{'Code':<8}{'Name':<22}{'Price':>10}{'Stock':>8}")
    for r in rows:
        print(f"{r['code']:<8}{r['name']:<22}{r['price']:>10.2f}{r['stock']:>8}")


def add_product(store):
    code = ask("Code: ")
    name = ask("Name: ")
    price = ask("Price: ", float)
    stock = ask("Stock: ", int)
    store.add_product(code, name, price, stock)
    print("Product added.")


def restock(store):
    code = ask("Code: ")
    amount = ask("Amount to add: ", int)
    store.restock(code, amount)
    print("Stock updated.")


def new_bill(store):
    customer = ask("Customer name (Enter for walk-in): ", str, "Walk-in")
    items = []
    print("Enter product code and quantity. Leave code empty to finish.")
    while True:
        code = input("Code: ").strip()
        if not code:
            break
        try:
            product = store.get_product(code)
        except BillingError as e:
            print(e)
            continue
        qty = ask(f"Quantity of {product['name']}: ", int)
        items.append((code, qty))
    if not items:
        print("No items, bill cancelled.")
        return
    discount = ask("Discount % (Enter for 0): ", float, 0)
    paid = ask("Amount paid (Enter for exact): ", float, -1)
    bill_id = store.create_bill(customer, items, discount, None if paid < 0 else paid)
    bill, lines = store.get_bill(bill_id)
    print()
    print(format_receipt(bill, lines, SHOP_NAME))


def view_bill(store):
    bill_id = ask("Bill id: ", int)
    bill, lines = store.get_bill(bill_id)
    print(format_receipt(bill, lines, SHOP_NAME))


def report(store):
    day = ask("Date YYYY-MM-DD (Enter for today): ", str, "")
    r = store.daily_report(day or None)
    print(f"Date: {r['date']}")
    print(f"Bills: {r['bills']}")
    print(f"Sales: {r['sales']:.2f}")
    print(f"VAT collected: {r['vat']:.2f}")
    for row in r["top"]:
        print(f"  {row['name']}: {row['qty']} sold")
    low = store.low_stock()
    if low:
        print("Low stock:")
        for p in low:
            print(f"  {p['code']} {p['name']} ({p['stock']} left)")


MENU = [
    ("Show products", show_products),
    ("Add product", add_product),
    ("Restock product", restock),
    ("New bill", new_bill),
    ("View bill", view_bill),
    ("Daily report", report),
]


def main():
    store = Store(DB_PATH)
    print(f"{SHOP_NAME} - Billing")
    while True:
        print()
        for i, (label, _) in enumerate(MENU, 1):
            print(f"{i}. {label}")
        print("0. Exit")
        choice = ask("Choose: ", int, -1)
        if choice == 0:
            break
        if 1 <= choice <= len(MENU):
            try:
                MENU[choice - 1][1](store)
            except BillingError as e:
                print("Error:", e)
        else:
            print("Unknown option.")
    store.close()


if __name__ == "__main__":
    main()
