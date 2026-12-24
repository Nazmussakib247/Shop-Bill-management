import os

from billing.store import BillingError, Store

SAMPLE = [
    ("P001", "Rice 1kg", 75, 50),
    ("P002", "Lentils 1kg", 120, 30),
    ("P003", "Soybean Oil 1L", 190, 20),
    ("P004", "Sugar 1kg", 130, 25),
    ("P005", "Tea 400g", 220, 15),
    ("P006", "Biscuit Pack", 30, 60),
    ("P007", "Soap Bar", 55, 40),
    ("P008", "Toothpaste", 95, 4),
]

store = Store(os.environ.get("SHOP_DB", "shop.db"))
for code, name, price, stock in SAMPLE:
    try:
        store.add_product(code, name, price, stock)
    except BillingError:
        pass
store.close()
print("Sample products added.")
