-- Q7. Does paying for a faster shipping mode actually deliver faster?
-- Compares promised vs real days, late rate and delay by mode, and the real-days
-- gap to Standard Class (window function). Cancelled/held orders excluded.
WITH m AS (
    SELECT s.shipping_mode, s.mode_rank,
           COUNT(*)                                AS order_items,
           AVG(f.scheduled_days * 1.0)             AS avg_scheduled_days,
           AVG(f.real_days * 1.0)                  AS avg_real_days,
           AVG(f.delay_days * 1.0)                 AS avg_delay_days,
           100.0 * SUM(f.is_late) / COUNT(*)       AS late_pct,
           100.0 * SUM(CASE WHEN f.delay_days < 0 THEN 1 ELSE 0 END) / COUNT(*) AS early_pct
    FROM fact_order_items f
    JOIN dim_shipping s ON s.shipping_key = f.shipping_key
    WHERE f.is_excluded = 0
    GROUP BY s.shipping_mode, s.mode_rank
)
SELECT shipping_mode, order_items,
       ROUND(avg_scheduled_days, 2) AS avg_scheduled_days,
       ROUND(avg_real_days, 2)      AS avg_real_days,
       ROUND(avg_delay_days, 2)     AS avg_delay_days,
       ROUND(late_pct, 1)           AS late_pct,
       ROUND(early_pct, 1)          AS early_pct,
       ROUND(avg_real_days - MAX(CASE WHEN shipping_mode = 'Standard Class' THEN avg_real_days END) OVER (), 2) AS real_days_vs_standard,
       ROUND(avg_scheduled_days - MAX(CASE WHEN shipping_mode = 'Standard Class' THEN avg_scheduled_days END) OVER (), 2) AS promised_days_vs_standard
FROM m
ORDER BY mode_rank;
