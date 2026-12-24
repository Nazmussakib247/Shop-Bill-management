import sqlite3
from datetime import date

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    price REAL NOT NULL,
    stock INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS bills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer TEXT NOT NULL,
    subtotal REAL NOT NULL,
    discount REAL NOT NULL,
    vat REAL NOT NULL,
    total REAL NOT NULL,
    paid REAL NOT NULL,
    bill_date TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS bill_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    bill_id INTEGER NOT NULL REFERENCES bills(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity INTEGER NOT NULL,
    price REAL NOT NULL
);
"""

VAT_RATE = 0.05


class BillingError(Exception):
    pass


class Store:
    def __init__(self, path="shop.db"):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)

    def close(self):
        self.conn.close()

    def add_product(self, code, name, price, stock):
        if price <= 0:
            raise BillingError("Price must be more than 0")
        if stock < 0:
            raise BillingError("Stock cannot be negative")
        try:
            self.conn.execute(
                "INSERT INTO products (code, name, price, stock) VALUES (?, ?, ?, ?)",
                (code.upper(), name, price, stock),
            )
        except sqlite3.IntegrityError:
            raise BillingError(f"Product code {code} already exists")
        self.conn.commit()

    def restock(self, code, amount):
        product = self.get_product(code)
        if amount <= 0:
            raise BillingError("Amount must be more than 0")
        self.conn.execute("UPDATE products SET stock = stock + ? WHERE id = ?", (amount, product["id"]))
        self.conn.commit()

    def get_product(self, code):
        row = self.conn.execute("SELECT * FROM products WHERE code = ?", (code.upper(),)).fetchone()
        if row is None:
            raise BillingError(f"No product with code {code}")
        return row

    def list_products(self):
        return self.conn.execute("SELECT * FROM products ORDER BY code").fetchall()

    def low_stock(self, limit=5):
        return self.conn.execute("SELECT * FROM products WHERE stock <= ? ORDER BY stock", (limit,)).fetchall()

    def create_bill(self, customer, items, discount_percent=0, paid=None, bill_date=None):
        if not items:
            raise BillingError("Bill has no items")
        if not 0 <= discount_percent <= 100:
            raise BillingError("Discount must be between 0 and 100")

        merged = {}
        for code, qty in items:
            if qty <= 0:
                raise BillingError("Quantity must be more than 0")
            merged[code.upper()] = merged.get(code.upper(), 0) + qty

        lines = []
        for code, qty in merged.items():
            product = self.get_product(code)
            if qty > product["stock"]:
                raise BillingError(f"Only {product['stock']} {product['name']} in stock")
            lines.append((product, qty))

        subtotal = round(sum(p["price"] * q for p, q in lines), 2)
        discount = round(subtotal * discount_percent / 100, 2)
        vat = round((subtotal - discount) * VAT_RATE, 2)
        total = round(subtotal - discount + vat, 2)
        if paid is None:
            paid = total
        if paid < total:
            raise BillingError(f"Paid amount {paid} is less than total {total}")

        cur = self.conn.execute(
            "INSERT INTO bills (customer, subtotal, discount, vat, total, paid, bill_date) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (customer or "Walk-in", subtotal, discount, vat, total, paid, bill_date or date.today().isoformat()),
        )
        bill_id = cur.lastrowid
        for product, qty in lines:
            self.conn.execute(
                "INSERT INTO bill_items (bill_id, product_id, quantity, price) VALUES (?, ?, ?, ?)",
                (bill_id, product["id"], qty, product["price"]),
            )
            self.conn.execute("UPDATE products SET stock = stock - ? WHERE id = ?", (qty, product["id"]))
        self.conn.commit()
        return bill_id

    def get_bill(self, bill_id):
        bill = self.conn.execute("SELECT * FROM bills WHERE id = ?", (bill_id,)).fetchone()
        if bill is None:
            raise BillingError(f"No bill with id {bill_id}")
        items = self.conn.execute(
            "SELECT p.code, p.name, bi.quantity, bi.price FROM bill_items bi JOIN products p ON p.id = bi.product_id WHERE bi.bill_id = ?",
            (bill_id,),
        ).fetchall()
        return bill, items

    def daily_report(self, day=None):
        day = day or date.today().isoformat()
        row = self.conn.execute(
            "SELECT COUNT(*) AS bills, COALESCE(SUM(total), 0) AS sales, COALESCE(SUM(vat), 0) AS vat FROM bills WHERE bill_date = ?",
            (day,),
        ).fetchone()
        top = self.conn.execute(
            """SELECT p.name, SUM(bi.quantity) AS qty FROM bill_items bi
               JOIN bills b ON b.id = bi.bill_id JOIN products p ON p.id = bi.product_id
               WHERE b.bill_date = ? GROUP BY p.id ORDER BY qty DESC LIMIT 3""",
            (day,),
        ).fetchall()
        return {"date": day, "bills": row["bills"], "sales": round(row["sales"], 2), "vat": round(row["vat"], 2), "top": top}


def format_receipt(bill, items, shop_name="My Shop"):
    width = 40
    out = [shop_name.center(width), "-" * width]
    out.append(f"Bill #{bill['id']}   Date: {bill['bill_date']}")
    out.append(f"Customer: {bill['customer']}")
    out.append("-" * width)
    for item in items:
        amount = item["quantity"] * item["price"]
        out.append(f"{item['name'][:18]:<18} {item['quantity']:>3} x {item['price']:>6.2f} {amount:>8.2f}")
    out.append("-" * width)
    out.append(f"{'Subtotal':<28}{bill['subtotal']:>12.2f}")
    out.append(f"{'Discount':<28}{-bill['discount']:>12.2f}")
    out.append(f"{'VAT (5%)':<28}{bill['vat']:>12.2f}")
    out.append(f"{'Total':<28}{bill['total']:>12.2f}")
    out.append(f"{'Paid':<28}{bill['paid']:>12.2f}")
    out.append(f"{'Change':<28}{bill['paid'] - bill['total']:>12.2f}")
    out.append("-" * width)
    out.append("Thank you, come again!".center(width))
    return "\n".join(out)
