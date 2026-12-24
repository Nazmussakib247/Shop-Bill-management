# Shop Bill Management

A command-line billing system for a small grocery or retail shop. It keeps products and stock in SQLite, makes bills with discount and VAT, prints a receipt with change, and shows a daily sales report.

I made this to practice working with a database from Python and to model how a real shop counter bill is calculated.

## Features

- Add products with a code, price and stock
- Restock products
- Create a bill by entering product codes and quantities
- Discount in percent, 5% VAT on the amount after discount
- Paid amount and change, underpayment is rejected
- Stock is checked and reduced after each bill
- Same product entered twice in one bill is merged into one line
- Printable text receipt
- Daily report: number of bills, total sales, VAT collected, top 3 items and low stock list

## Example receipt

This is real output from the program with the sample products:

```
----------------------------------------
Bill #1   Date: 2026-12-24
Customer: Rahim
----------------------------------------
Rice 1kg             2 x  75.00   150.00
Soybean Oil 1L       1 x 190.00   190.00
----------------------------------------
Subtotal                          340.00
Discount                          -17.00
VAT (5%)                           16.15
Total                             339.15
Paid                              500.00
Change                            160.85
----------------------------------------
         Thank you, come again!
```

## Tech stack

- Python 3 (standard library only for the app)
- SQLite
- pytest for tests

## Project structure

```
main.py             menu based command-line app
seed.py             adds sample products
billing/store.py    database, billing logic and receipt formatting
tests/              pytest tests
```

## Setup

```bash
git clone https://github.com/Nazmussakib247/Shop-Bill-management.git
cd Shop-Bill-management
python -m venv venv
source venv/bin/activate      # on Windows: venv\Scripts\activate
pip install -r requirements.txt
python seed.py                # optional, adds 8 sample products
python main.py
```

You can set `SHOP_NAME` and `SHOP_DB` as environment variables to change the shop name on the receipt and the database file. See `.env.example`.

## Running tests

```bash
pytest
```

## How the total is calculated

```
subtotal = sum of price x quantity
discount = subtotal x discount% / 100
vat      = (subtotal - discount) x 5%
total    = subtotal - discount + vat
```

## Limitations

- Command line only, no GUI or web interface yet.
- One user, no login.
- VAT rate is fixed at 5% in `billing/store.py`.
- Bills cannot be edited or cancelled after they are saved.
