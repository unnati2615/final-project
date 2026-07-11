import pandas as pd
from datetime import datetime, timedelta


def test_order_items_with_missing_order():
    orders = pd.DataFrame({"order_id": [1, 2, 3]})
    order_items = pd.DataFrame({
        "item_id": [1, 2, 3],
        "order_id": [1, 2, 99],
        "quantity": [2, 1, 3]
    })
    orphaned = order_items[~order_items["order_id"].isin(orders["order_id"])]
    assert len(orphaned) == 1
    assert orphaned.iloc[0]["order_id"] == 99
    print("test_order_items_with_missing_order passed")


def test_discount_percent_over_100():
    order_items = pd.DataFrame({
        "item_id": [1, 2],
        "discount_percent": [50, 150]
    })
    invalid = order_items[order_items["discount_percent"] > 100]
    assert len(invalid) == 1
    assert invalid.iloc[0]["item_id"] == 2
    print("test_discount_percent_over_100 passed")


def test_quantity_zero():
    order_items = pd.DataFrame({
        "item_id": [1, 2, 3],
        "quantity": [5, 0, -3]
    })
    zero_qty = order_items[order_items["quantity"] == 0]
    assert len(zero_qty) == 1
    assert zero_qty.iloc[0]["item_id"] == 2
    print("test_quantity_zero passed")


def test_order_date_in_future():
    today = datetime.now()
    orders = pd.DataFrame({
        "order_id": [1, 2],
        "order_date": [
            (today - timedelta(days=5)).strftime("%Y-%m-%d %H:%M:%S"),
            (today + timedelta(days=10)).strftime("%Y-%m-%d %H:%M:%S")
        ]
    })
    orders["order_date"] = pd.to_datetime(orders["order_date"])
    future_orders = orders[orders["order_date"] > today]
    assert len(future_orders) == 1
    assert future_orders.iloc[0]["order_id"] == 2
    print("test_order_date_in_future passed")


if __name__ == "__main__":
    test_order_items_with_missing_order()
    test_discount_percent_over_100()
    test_quantity_zero()
    test_order_date_in_future()
    print("all tests passed")
