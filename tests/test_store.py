import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from billing.store import BillingError, Store, format_receipt


@pytest.fixture
def store():
    s = Store(":memory:")
    s.add_product("P001", "Rice 1kg", 75, 50)
    s.add_product("P002", "Oil 1L", 190, 10)
    yield s
    s.close()


def test_add_and_list(store):
    codes = [r["code"] for r in store.list_products()]
    assert codes == ["P001", "P002"]


def test_duplicate_code(store):
    with pytest.raises(BillingError):
        store.add_product("p001", "Other", 10, 1)


def test_bill_totals(store):
    bill_id = store.create_bill("Rahim", [("P001", 2), ("P002", 1)], discount_percent=10)
    bill, items = store.get_bill(bill_id)
    assert bill["subtotal"] == 340
    assert bill["discount"] == 34
    assert bill["vat"] == 15.3
    assert bill["total"] == 321.3
    assert len(items) == 2


def test_stock_goes_down(store):
    store.create_bill("", [("P002", 3)])
    assert store.get_product("P002")["stock"] == 7


def test_same_item_twice_is_merged(store):
    bill_id = store.create_bill("", [("P001", 1), ("p001", 2)])
    _, items = store.get_bill(bill_id)
    assert len(items) == 1
    assert items[0]["quantity"] == 3


def test_not_enough_stock(store):
    with pytest.raises(BillingError):
        store.create_bill("", [("P002", 11)])
    assert store.get_product("P002")["stock"] == 10


def test_underpaid(store):
    with pytest.raises(BillingError):
        store.create_bill("", [("P001", 1)], paid=50)


def test_receipt_shows_change(store):
    bill_id = store.create_bill("Karim", [("P001", 1)], paid=100)
    bill, items = store.get_bill(bill_id)
    text = format_receipt(bill, items, "Test Shop")
    assert "Test Shop" in text
    assert "21.25" in text


def test_daily_report(store):
    store.create_bill("", [("P001", 2)], bill_date="2026-01-01")
    store.create_bill("", [("P002", 1)], bill_date="2026-01-01")
    store.create_bill("", [("P001", 1)], bill_date="2026-01-02")
    r = store.daily_report("2026-01-01")
    assert r["bills"] == 2
    assert r["sales"] == round(150 * 1.05 + 190 * 1.05, 2)
    assert r["top"][0]["name"] == "Rice 1kg"


def test_low_stock(store):
    store.create_bill("", [("P002", 8)])
    low = [p["code"] for p in store.low_stock()]
    assert low == ["P002"]
