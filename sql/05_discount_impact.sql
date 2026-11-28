-- Q5. How does the discount band affect margin?
-- Bands use the item discount rate. Margin = profit / sales (list price x qty).
-- Cancelled/held orders excluded.
WITH banded AS (
    SELECT CASE WHEN f.discount_rate = 0    THEN '0 No discount'
                WHEN f.discount_rate <= 0.05 THEN '1 Up to 5%'
                WHEN f.discount_rate <= 0.10 THEN '2 6-10%'
                WHEN f.discount_rate <= 0.15 THEN '3 11-15%'
                WHEN f.discount_rate <= 0.20 THEN '4 16-20%'
                ELSE '5 21-25%' END AS discount_band,
           f.sales, f.profit, f.discount_amount
    FROM fact_order_items f
    WHERE f.is_excluded = 0
)
SELECT discount_band,
       COUNT(*)                                   AS order_items,
       ROUND(SUM(sales), 0)                       AS sales,
       ROUND(SUM(discount_amount), 0)             AS discount_given,
       ROUND(SUM(profit), 0)                      AS profit,
       ROUND(100.0 * SUM(profit) / SUM(sales), 2) AS margin_pct,
       ROUND(AVG(profit), 2)                      AS avg_profit_per_item,
       ROUND(100.0 * SUM(CASE WHEN profit < 0 THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_items_loss_making
FROM banded
GROUP BY discount_band
ORDER BY discount_band;
