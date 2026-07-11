import pandas as pd
import re
from datetime import datetime

issues_report = []


def try_parse_date(value):
    value = str(value).strip()
    formats = ["%Y-%m-%d %H:%M:%S", "%d-%m-%Y", "%Y-%m-%d"]
    for fmt in formats:
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    return None


def clean_orders(df):
    df = df.copy()
    bad_dates = 0
    missing_customers = 0
    fixed_dates = []

    for i, row in df.iterrows():
        parsed = try_parse_date(row["order_date"])
        if parsed is None:
            fixed_dates.append(None)
            bad_dates += 1
        else:
            fixed_dates.append(parsed.strftime("%Y-%m-%d %H:%M:%S"))

    df["order_date"] = fixed_dates

    before_drop = len(df)
    df = df.dropna(subset=["order_date"])
    dropped = before_drop - len(df)
    if dropped > 0:
        issues_report.append(f"Dropped {dropped} orders with unparseable dates")

    missing_customers = df["customer_id"].isna().sum() + (df["customer_id"].astype(str).str.strip() == "").sum()
    df["customer_id"] = df["customer_id"].replace("", pd.NA)
    df["has_missing_customer"] = df["customer_id"].isna()

    issues_report.append(f"Found {missing_customers} orders with missing customer_id")
    issues_report.append(f"Found {bad_dates} orders with bad date format before fixing")

    return df


def clean_products(df):
    df = df.copy()
    df["product_name"] = df["product_name"].str.strip().str.title()
    return df


def validate_emails(df):
    pattern = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    invalid_ids = []
    for _, row in df.iterrows():
        email = str(row["email"])
        if not pattern.match(email):
            invalid_ids.append(row["customer_id"])
    issues_report.append(f"Found {len(invalid_ids)} customers with invalid emails")
    return invalid_ids


def check_referential_integrity(orders_df, order_items_df):
    valid_order_ids = set(orders_df["order_id"])
    bad_items = order_items_df[~order_items_df["order_id"].isin(valid_order_ids)]
    issues_report.append(f"Found {len(bad_items)} order_items referencing non-existent orders")
    return bad_items


def main():
    orders = pd.read_csv("orders.csv", dtype={"customer_id": "Int64"})
    products = pd.read_csv("products.csv")
    customers = pd.read_csv("customers.csv")
    order_items = pd.read_csv("order_items.csv")

    orders_clean = clean_orders(orders)
    products_clean = clean_products(products)
    invalid_email_ids = validate_emails(customers)
    bad_items = check_referential_integrity(orders_clean, order_items)

    order_items_clean = order_items[~order_items["item_id"].isin(bad_items["item_id"])]

    orders_clean.to_csv("orders_clean.csv", index=False)
    products_clean.to_csv("products_clean.csv", index=False)
    order_items_clean.to_csv("order_items_clean.csv", index=False)
    customers.to_csv("customers_clean.csv", index=False)

    with open("cleaning_report.txt", "w") as f:
        for line in issues_report:
            f.write(line + "\n")
        f.write(f"\nCustomer ids with invalid emails: {invalid_email_ids}\n")

    print("Cleaning done, see cleaning_report.txt")
    for line in issues_report:
        print(line)


if __name__ == "__main__":
    main()
