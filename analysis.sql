-- 1. Total revenue per category
SELECT p.category,
       ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_percent / 100.0)), 2) AS total_revenue
FROM order_items oi
JOIN products p ON p.product_id = oi.product_id
GROUP BY p.category
ORDER BY total_revenue DESC;


-- 2. Top 10 customers by total order value
SELECT o.customer_id,
       ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_percent / 100.0)), 2) AS order_value
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
WHERE o.customer_id IS NOT NULL
GROUP BY o.customer_id
ORDER BY order_value DESC
LIMIT 10;


-- 3. Month-wise order count for the last 12 months
SELECT strftime('%Y-%m', order_date) AS order_month,
       COUNT(*) AS order_count
FROM orders
WHERE order_date >= date((SELECT MAX(order_date) FROM orders), '-12 months')
GROUP BY order_month
ORDER BY order_month;


-- 4. Customers who placed orders but never had any item delivered
SELECT DISTINCT o.customer_id
FROM orders o
WHERE o.customer_id IS NOT NULL
AND o.customer_id NOT IN (
    SELECT customer_id FROM orders WHERE status = 'DELIVERED' AND customer_id IS NOT NULL
);


-- 5. Products that were ordered but had more returns than purchases
SELECT p.product_id,
       p.product_name,
       SUM(CASE WHEN oi.quantity > 0 THEN oi.quantity ELSE 0 END) AS purchased_qty,
       SUM(CASE WHEN oi.quantity < 0 THEN -oi.quantity ELSE 0 END) AS returned_qty
FROM order_items oi
JOIN products p ON p.product_id = oi.product_id
GROUP BY p.product_id, p.product_name
HAVING returned_qty > purchased_qty;


-- 6. Return rate (returned items / total items) per category
SELECT p.category,
       ROUND(
           SUM(CASE WHEN oi.quantity < 0 THEN -oi.quantity ELSE 0 END) * 1.0 /
           NULLIF(SUM(ABS(oi.quantity)), 0), 4
       ) AS return_rate
FROM order_items oi
JOIN products p ON p.product_id = oi.product_id
GROUP BY p.category;


-- 7. Running total of revenue per region, ordered by date
WITH daily_rev AS (
    SELECT o.region_code,
           date(o.order_date) AS order_day,
           SUM(oi.quantity * oi.unit_price * (1 - oi.discount_percent / 100.0)) AS daily_revenue
    FROM orders o
    JOIN order_items oi ON oi.order_id = o.order_id
    GROUP BY o.region_code, order_day
)
SELECT region_code,
       order_day,
       ROUND(daily_revenue, 2) AS daily_revenue,
       ROUND(SUM(daily_revenue) OVER (
           PARTITION BY region_code ORDER BY order_day
           ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
       ), 2) AS running_total
FROM daily_rev
ORDER BY region_code, order_day;


-- 8. Rank products by total revenue within each category (DENSE_RANK)
WITH product_rev AS (
    SELECT p.category,
           p.product_name,
           SUM(oi.quantity * oi.unit_price * (1 - oi.discount_percent / 100.0)) AS total_revenue
    FROM order_items oi
    JOIN products p ON p.product_id = oi.product_id
    GROUP BY p.category, p.product_name
)
SELECT category,
       product_name,
       ROUND(total_revenue, 2) AS total_revenue,
       DENSE_RANK() OVER (PARTITION BY category ORDER BY total_revenue DESC) AS rank_in_category
FROM product_rev
ORDER BY category, rank_in_category;


-- 9. Days between consecutive orders per customer, flag "At Risk" if avg gap > 30
WITH order_gaps AS (
    SELECT customer_id,
           order_date,
           LAG(order_date) OVER (PARTITION BY customer_id ORDER BY order_date) AS previous_order_date
    FROM orders
    WHERE customer_id IS NOT NULL
),
gaps_calc AS (
    SELECT customer_id,
           order_date,
           previous_order_date,
           CASE WHEN previous_order_date IS NOT NULL
                THEN julianday(order_date) - julianday(previous_order_date)
                ELSE NULL END AS days_gap
    FROM order_gaps
),
avg_gaps AS (
    SELECT customer_id, AVG(days_gap) AS avg_gap
    FROM gaps_calc
    WHERE days_gap IS NOT NULL
    GROUP BY customer_id
)
SELECT g.customer_id,
       g.order_date,
       g.previous_order_date,
       ROUND(g.days_gap, 1) AS days_gap,
       CASE WHEN a.avg_gap > 30 THEN 'At Risk' ELSE 'Normal' END AS risk_flag
FROM gaps_calc g
JOIN avg_gaps a ON a.customer_id = g.customer_id
ORDER BY g.customer_id, g.order_date;


-- 10. CTE with multiple levels: monthly revenue per customer -> category -> count per month
WITH monthly_customer_revenue AS (
    SELECT o.customer_id,
           strftime('%Y-%m', o.order_date) AS order_month,
           SUM(oi.quantity * oi.unit_price * (1 - oi.discount_percent / 100.0)) AS monthly_revenue
    FROM orders o
    JOIN order_items oi ON oi.order_id = o.order_id
    WHERE o.customer_id IS NOT NULL
    GROUP BY o.customer_id, order_month
),
categorized AS (
    SELECT customer_id,
           order_month,
           monthly_revenue,
           CASE
               WHEN monthly_revenue > 10000 THEN 'High'
               WHEN monthly_revenue >= 5000 THEN 'Medium'
               ELSE 'Low'
           END AS revenue_category
    FROM monthly_customer_revenue
)
SELECT order_month,
       revenue_category,
       COUNT(DISTINCT customer_id) AS customer_count
FROM categorized
GROUP BY order_month, revenue_category
ORDER BY order_month, revenue_category;


-- 11. NTILE quartiles based on total lifetime value
WITH customer_value AS (
    SELECT o.customer_id,
           SUM(oi.quantity * oi.unit_price * (1 - oi.discount_percent / 100.0)) AS total_value
    FROM orders o
    JOIN order_items oi ON oi.order_id = o.order_id
    WHERE o.customer_id IS NOT NULL
    GROUP BY o.customer_id
)
SELECT customer_id,
       ROUND(total_value, 2) AS total_value,
       NTILE(4) OVER (ORDER BY total_value DESC) AS quartile,
       CASE NTILE(4) OVER (ORDER BY total_value DESC)
           WHEN 1 THEN 'Platinum'
           WHEN 2 THEN 'Gold'
           WHEN 3 THEN 'Silver'
           ELSE 'Bronze'
       END AS quartile_label
FROM customer_value
ORDER BY total_value DESC;


-- 12. Year-over-year comparison of monthly revenue
WITH monthly_rev AS (
    SELECT strftime('%Y', o.order_date) AS year,
           strftime('%m', o.order_date) AS month,
           SUM(oi.quantity * oi.unit_price * (1 - oi.discount_percent / 100.0)) AS revenue
    FROM orders o
    JOIN order_items oi ON oi.order_id = o.order_id
    GROUP BY year, month
)
SELECT curr.year,
       curr.month,
       ROUND(curr.revenue, 2) AS revenue,
       ROUND(prev.revenue, 2) AS prev_year_revenue,
       CASE WHEN prev.revenue IS NOT NULL AND prev.revenue != 0
            THEN ROUND((curr.revenue - prev.revenue) * 100.0 / prev.revenue, 2)
            ELSE NULL END AS yoy_growth_percent
FROM monthly_rev curr
LEFT JOIN monthly_rev prev
       ON prev.month = curr.month
      AND CAST(prev.year AS INTEGER) = CAST(curr.year AS INTEGER) - 1
ORDER BY curr.year, curr.month;


-- 13. First and most recent purchased category per customer
WITH customer_categories AS (
    SELECT o.customer_id,
           o.order_date,
           p.category,
           FIRST_VALUE(p.category) OVER (
               PARTITION BY o.customer_id ORDER BY o.order_date
               ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
           ) AS first_category,
           FIRST_VALUE(p.category) OVER (
               PARTITION BY o.customer_id ORDER BY o.order_date DESC
               ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
           ) AS last_category
    FROM orders o
    JOIN order_items oi ON oi.order_id = o.order_id
    JOIN products p ON p.product_id = oi.product_id
    WHERE o.customer_id IS NOT NULL
)
SELECT DISTINCT customer_id,
       first_category,
       last_category,
       CASE WHEN first_category != last_category THEN 'Yes' ELSE 'No' END AS category_shift
FROM customer_categories
ORDER BY customer_id;


-- 14. Cumulative revenue distribution across customers
WITH customer_value AS (
    SELECT o.customer_id,
           SUM(oi.quantity * oi.unit_price * (1 - oi.discount_percent / 100.0)) AS revenue
    FROM orders o
    JOIN order_items oi ON oi.order_id = o.order_id
    WHERE o.customer_id IS NOT NULL
    GROUP BY o.customer_id
),
ranked AS (
    SELECT customer_id,
           revenue,
           SUM(revenue) OVER (ORDER BY revenue DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS cumulative_revenue,
           SUM(revenue) OVER () AS total_revenue
    FROM customer_value
)
SELECT customer_id,
       ROUND(revenue, 2) AS revenue,
       ROUND(cumulative_revenue, 2) AS cumulative_revenue,
       ROUND(cumulative_revenue * 100.0 / total_revenue, 2) AS cumulative_percent
FROM ranked
ORDER BY revenue DESC;


-- 15. Cohort analysis by registration month
WITH cohorts AS (
    SELECT customer_id, strftime('%Y-%m', registration_date) AS cohort_month
    FROM customers
),
customer_orders AS (
    SELECT o.customer_id,
           strftime('%Y-%m', o.order_date) AS order_month
    FROM orders o
    WHERE o.customer_id IS NOT NULL
),
cohort_activity AS (
    SELECT c.cohort_month,
           co.customer_id,
           CAST(
               (strftime('%Y', co.order_month || '-01') - strftime('%Y', c.cohort_month || '-01')) * 12 +
               (strftime('%m', co.order_month || '-01') - strftime('%m', c.cohort_month || '-01'))
           AS INTEGER) AS month_number
    FROM cohorts c
    JOIN customer_orders co ON co.customer_id = c.customer_id
),
cohort_sizes AS (
    SELECT cohort_month, COUNT(DISTINCT customer_id) AS cohort_size
    FROM cohorts
    GROUP BY cohort_month
)
SELECT ca.cohort_month,
       ca.month_number,
       COUNT(DISTINCT ca.customer_id) AS active_customers,
       cs.cohort_size,
       ROUND(COUNT(DISTINCT ca.customer_id) * 100.0 / cs.cohort_size, 2) AS retention_rate
FROM cohort_activity ca
JOIN cohort_sizes cs ON cs.cohort_month = ca.cohort_month
WHERE ca.month_number BETWEEN 0 AND 3
GROUP BY ca.cohort_month, ca.month_number
ORDER BY ca.cohort_month, ca.month_number;


-- 16. Products frequently bought together (self join)
SELECT a.product_id AS product_a,
       b.product_id AS product_b,
       COUNT(*) AS times_bought_together
FROM order_items a
JOIN order_items b ON a.order_id = b.order_id AND a.product_id < b.product_id
GROUP BY a.product_id, b.product_id
ORDER BY times_bought_together DESC;
