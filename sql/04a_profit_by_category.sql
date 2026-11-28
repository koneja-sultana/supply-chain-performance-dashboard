-- Q4a. Sales, profit and profit margin by department and category;
-- which categories are loss-making? Cancelled/held orders excluded.
-- Margin = profit / sales (sales is list price x quantity, before discount).
WITH cat AS (
    SELECT p.department_name, p.category_name,
           COUNT(*)            AS order_items,
           SUM(f.sales)        AS sales,
           SUM(f.profit)       AS profit,
           SUM(CASE WHEN f.profit < 0 THEN 1 ELSE 0 END) AS loss_items
    FROM fact_order_items f
    JOIN dim_product p ON p.product_key = f.product_key
    WHERE f.is_excluded = 0
    GROUP BY p.department_name, p.category_name
)
SELECT department_name, category_name, order_items,
       ROUND(sales, 0) AS sales, ROUND(profit, 0) AS profit,
       ROUND(100.0 * profit / sales, 1)              AS margin_pct,
       ROUND(100.0 * loss_items / order_items, 1)    AS pct_items_loss_making,
       CASE WHEN profit < 0 THEN 'Loss-making' ELSE 'Profitable' END AS category_status,
       RANK() OVER (ORDER BY profit DESC)            AS profit_rank
FROM cat
ORDER BY profit DESC;
