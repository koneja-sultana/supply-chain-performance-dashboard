-- Q4b. Sales, profit and margin by market and department.
-- Cancelled/held orders excluded.
SELECT g.market, p.department_name,
       COUNT(*)                          AS order_items,
       ROUND(SUM(f.sales), 0)            AS sales,
       ROUND(SUM(f.profit), 0)           AS profit,
       ROUND(100.0 * SUM(f.profit) / SUM(f.sales), 1) AS margin_pct,
       ROUND(100.0 * SUM(f.sales) / SUM(SUM(f.sales)) OVER (PARTITION BY g.market), 1) AS pct_of_market_sales
FROM fact_order_items f
JOIN dim_product p ON p.product_key = f.product_key
JOIN dim_customer_geo g ON g.geo_key = f.geo_key
WHERE f.is_excluded = 0
GROUP BY g.market, p.department_name
ORDER BY g.market, profit DESC;
