-- Q6. Top 10 product categories by sales, with cumulative share (Pareto)
-- and late-delivery rate versus the overall rate. Cancelled/held excluded.
WITH cat AS (
    SELECT p.category_name,
           SUM(f.sales)                          AS sales,
           SUM(f.profit)                         AS profit,
           COUNT(*)                              AS order_items,
           100.0 * SUM(f.is_late) / COUNT(*)     AS late_pct
    FROM fact_order_items f
    JOIN dim_product p ON p.product_key = f.product_key
    WHERE f.is_excluded = 0
    GROUP BY p.category_name
),
overall AS (
    SELECT 100.0 * SUM(is_late) / COUNT(*) AS overall_late_pct,
           SUM(sales) AS total_sales
    FROM fact_order_items WHERE is_excluded = 0
),
ranked AS (
    SELECT c.*, o.overall_late_pct, o.total_sales,
           RANK() OVER (ORDER BY c.sales DESC) AS sales_rank,
           SUM(c.sales) OVER (ORDER BY c.sales DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS cum_sales
    FROM cat c CROSS JOIN overall o
)
SELECT sales_rank, category_name, order_items,
       ROUND(sales, 0)                              AS sales,
       ROUND(100.0 * sales / total_sales, 1)        AS pct_of_sales,
       ROUND(100.0 * cum_sales / total_sales, 1)    AS cumulative_pct,
       ROUND(100.0 * profit / sales, 1)             AS margin_pct,
       ROUND(late_pct, 1)                           AS late_pct,
       ROUND(late_pct - overall_late_pct, 1)        AS late_pct_vs_overall
FROM ranked
WHERE sales_rank <= 10
ORDER BY sales_rank;
