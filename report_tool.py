import sqlite3
import sys
from datetime import datetime, timedelta

DB_FILE = "ecommerce.db"


def get_period_dates(report_type, start_str):
    start = datetime.strptime(start_str, "%Y-%m-%d")
    if report_type == "daily":
        end = start + timedelta(days=1)
        prev_start = start - timedelta(days=1)
        prev_end = start
    elif report_type == "weekly":
        end = start + timedelta(days=7)
        prev_start = start - timedelta(days=7)
        prev_end = start
    elif report_type == "monthly":
        end = start + timedelta(days=30)
        prev_start = start - timedelta(days=30)
        prev_end = start
    else:
        raise ValueError("report type must be daily, weekly or monthly")
    return start, end, prev_start, prev_end


def get_summary(conn, start, end):
    cur = conn.cursor()

    cur.execute("""
        SELECT COUNT(DISTINCT o.order_id), COUNT(DISTINCT o.customer_id),
               SUM(oi.quantity * oi.unit_price * (1 - oi.discount_percent / 100.0))
        FROM orders o
        JOIN order_items oi ON oi.order_id = o.order_id
        WHERE o.order_date >= ? AND o.order_date < ?
    """, (start.strftime("%Y-%m-%d %H:%M:%S"), end.strftime("%Y-%m-%d %H:%M:%S")))
    total_orders, unique_customers, revenue = cur.fetchone()
    revenue = revenue or 0

    cur.execute("""
        SELECT p.product_name, SUM(oi.quantity * oi.unit_price * (1 - oi.discount_percent / 100.0)) AS rev
        FROM orders o
        JOIN order_items oi ON oi.order_id = o.order_id
        JOIN products p ON p.product_id = oi.product_id
        WHERE o.order_date >= ? AND o.order_date < ?
        GROUP BY p.product_name
        ORDER BY rev DESC
        LIMIT 3
    """, (start.strftime("%Y-%m-%d %H:%M:%S"), end.strftime("%Y-%m-%d %H:%M:%S")))
    top_products = cur.fetchall()

    return {
        "total_orders": total_orders or 0,
        "unique_customers": unique_customers or 0,
        "revenue": revenue,
        "top_products": top_products
    }


def print_report(report_type, start, end, current, previous):
    print("=" * 50)
    print(f"{report_type.upper()} REPORT")
    print(f"Period: {start.strftime('%Y-%m-%d')} to {end.strftime('%Y-%m-%d')}")
    print("=" * 50)
    print(f"Total Orders     : {current['total_orders']}")
    print(f"Total Revenue    : {current['revenue']:.2f}")
    print(f"Unique Customers : {current['unique_customers']}")
    print()
    print("Top 3 Products:")
    if current["top_products"]:
        for name, rev in current["top_products"]:
            print(f"  - {name}: {rev:.2f}")
    else:
        print("  No products found in this period")
    print()

    if previous["revenue"]:
        change = (current["revenue"] - previous["revenue"]) * 100.0 / previous["revenue"]
        print(f"Revenue vs previous period: {change:+.2f}%")
    else:
        print("Revenue vs previous period: no data for previous period")
    print("=" * 50)


def main():
    print("E-Commerce Report Generator")
    report_type = input("Enter report type (daily/weekly/monthly): ").strip().lower()
    if report_type not in ("daily", "weekly", "monthly"):
        print("Invalid report type")
        sys.exit(1)

    start_str = input("Enter start date (YYYY-MM-DD): ").strip()
    try:
        start, end, prev_start, prev_end = get_period_dates(report_type, start_str)
    except ValueError as e:
        print(f"Error: {e}")
        sys.exit(1)

    conn = sqlite3.connect(DB_FILE)
    current = get_summary(conn, start, end)
    previous = get_summary(conn, prev_start, prev_end)
    conn.close()

    print_report(report_type, start, end, current, previous)


if __name__ == "__main__":
    main()
