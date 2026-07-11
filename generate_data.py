import csv
import random
from datetime import datetime, timedelta

random.seed(42)

NUM_CUSTOMERS = 300
NUM_PRODUCTS = 120
NUM_ORDERS = 600
STATUSES = ["PLACED", "SHIPPED", "DELIVERED", "CANCELLED", "RETURNED"]
CUSTOMER_TYPES = ["REGULAR", "PREMIUM", "VIP"]
CATEGORIES = {
    "Electronics": ["Mobiles", "Laptops", "Headphones", "Cameras"],
    "Clothing": ["Men", "Women", "Kids", "Footwear"],
    "Home": ["Kitchen", "Furniture", "Decor", "Bedding"],
    "Books": ["Fiction", "Non-Fiction", "Comics", "Academic"]
}

FIRST_NAMES = ["Rahul", "Priya", "Amit", "Sneha", "Vikram", "Neha", "Arjun", "Pooja", "Rohit", "Kavya",
               "Sanjay", "Anita", "Karan", "Divya", "Manish", "Ritu", "Suresh", "Meera", "Ajay", "Simran"]
LAST_NAMES = ["Sharma", "Verma", "Gupta", "Singh", "Patel", "Reddy", "Iyer", "Nair", "Das", "Chopra"]

PRODUCT_WORDS = ["Pro", "Max", "Lite", "Plus", "Mini", "Ultra", "Classic", "Smart", "Air", "Elite"]


def random_date(start, end):
    delta = end - start
    seconds = random.randint(0, int(delta.total_seconds()))
    return start + timedelta(seconds=seconds)


def make_customers():
    rows = []
    start = datetime(2023, 1, 1)
    end = datetime(2026, 6, 1)
    for cid in range(1, NUM_CUSTOMERS + 1):
        first = random.choice(FIRST_NAMES)
        last = random.choice(LAST_NAMES)
        name = f"{first} {last}"
        email = f"{first.lower()}.{last.lower()}{cid}@example.com"
        if random.random() < 0.02:
            bad_choice = random.choice(["no_at", "no_domain"])
            if bad_choice == "no_at":
                email = f"{first.lower()}{last.lower()}{cid}example.com"
            else:
                email = f"{first.lower()}.{last.lower()}{cid}@"
        reg_date = random_date(start, end)
        ctype = random.choices(CUSTOMER_TYPES, weights=[0.6, 0.3, 0.1])[0]
        rows.append({
            "customer_id": cid,
            "customer_name": name,
            "email": email,
            "registration_date": reg_date.strftime("%Y-%m-%d %H:%M:%S"),
            "customer_type": ctype
        })
    return rows


def make_products():
    rows = []
    pid = 1
    for category, subcats in CATEGORIES.items():
        for _ in range(NUM_PRODUCTS // len(CATEGORIES)):
            subcat = random.choice(subcats)
            base_name = f"{category[:-1] if category.endswith('s') else category} {random.choice(PRODUCT_WORDS)} {pid}"
            name = base_name
            r = random.random()
            if r < 0.15:
                name = "  " + base_name + "  "
            elif r < 0.3:
                name = base_name.upper()
            elif r < 0.4:
                name = base_name.lower()
            cost = round(random.uniform(50, 5000), 2)
            rows.append({
                "product_id": pid,
                "product_name": name,
                "category": category,
                "subcategory": subcat,
                "cost_price": cost
            })
            pid += 1
    return rows


def make_orders(customer_ids):
    rows = []
    start = datetime(2024, 1, 1)
    end = datetime(2026, 7, 10)
    for oid in range(1, NUM_ORDERS + 1):
        if random.random() < 0.05:
            cust = ""
        else:
            cust = random.choice(customer_ids)
        odate = random_date(start, end)
        if random.random() < 0.08:
            date_str = odate.strftime("%d-%m-%Y")
        else:
            date_str = odate.strftime("%Y-%m-%d %H:%M:%S")
        status = random.choices(STATUSES, weights=[0.15, 0.2, 0.45, 0.1, 0.1])[0]
        region = random.choice(["N1", "N2", "S1", "S2", "E1", "W1"])
        rows.append({
            "order_id": oid,
            "customer_id": cust,
            "order_date": date_str,
            "status": status,
            "region_code": region
        })
    return rows


def make_order_items(order_ids, product_ids):
    rows = []
    item_id = 1
    for oid in order_ids:
        n_items = random.randint(1, 4)
        for _ in range(n_items):
            pid = random.choice(product_ids)
            qty = random.randint(1, 5)
            if random.random() < 0.03:
                qty = -qty
            unit_price = round(random.uniform(50, 5000), 2)
            discount = random.choice([0, 0, 0, 5, 10, 15, 20, 25, 30])
            rows.append({
                "item_id": item_id,
                "order_id": oid,
                "product_id": pid,
                "quantity": qty,
                "unit_price": unit_price,
                "discount_percent": discount
            })
            item_id += 1

    extra_rows = int(len(rows) * 0.01)
    max_real_order = max(order_ids)
    for _ in range(extra_rows):
        fake_order_id = max_real_order + random.randint(1, 50)
        pid = random.choice(product_ids)
        rows.append({
            "item_id": item_id,
            "order_id": fake_order_id,
            "product_id": pid,
            "quantity": random.randint(1, 3),
            "unit_price": round(random.uniform(50, 5000), 2),
            "discount_percent": random.choice([0, 10, 20])
        })
        item_id += 1

    return rows


def write_csv(filename, rows, fieldnames):
    with open(filename, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main():
    customers = make_customers()
    products = make_products()
    orders = make_orders([c["customer_id"] for c in customers])
    order_items = make_order_items([o["order_id"] for o in orders], [p["product_id"] for p in products])

    write_csv("customers.csv", customers, ["customer_id", "customer_name", "email", "registration_date", "customer_type"])
    write_csv("products.csv", products, ["product_id", "product_name", "category", "subcategory", "cost_price"])
    write_csv("orders.csv", orders, ["order_id", "customer_id", "order_date", "status", "region_code"])
    write_csv("order_items.csv", order_items, ["item_id", "order_id", "product_id", "quantity", "unit_price", "discount_percent"])

    print(f"customers: {len(customers)} rows")
    print(f"products: {len(products)} rows")
    print(f"orders: {len(orders)} rows")
    print(f"order_items: {len(order_items)} rows")


if __name__ == "__main__":
    main()
