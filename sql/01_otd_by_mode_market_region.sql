-- Q1. What is the on-time delivery rate and average delay by shipping mode,
-- market and region, and which combinations are worst?
-- On time = not late (on-time or early). Cancelled/held orders excluded.
-- Combinations with fewer than 300 order items are ranked as NULL (too small to trust).
WITH base AS (
    SELECT s.shipping_mode, g.market, g.region,
           COUNT(*)                                        AS order_items,
           SUM(1 - f.is_late)                              AS on_time_items,
           AVG(f.delay_days * 1.0)                         AS avg_delay_days,
           AVG(CASE WHEN f.is_late = 1 THEN f.delay_days * 1.0 END) AS avg_delay_when_late
    FROM fact_order_items f
    JOIN dim_shipping s ON s.shipping_key = f.shipping_key
    JOIN dim_customer_geo g ON g.geo_key = f.geo_key
    WHERE f.is_excluded = 0
    GROUP BY s.shipping_mode, g.market, g.region
),
scored AS (
    SELECT *, ROUND(100.0 * on_time_items / order_items, 1) AS on_time_pct
    FROM base
)
SELECT shipping_mode, market, region, order_items, on_time_pct,
       ROUND(avg_delay_days, 2) AS avg_delay_days,
       ROUND(avg_delay_when_late, 2) AS avg_delay_when_late,
       CASE WHEN order_items >= 300
            THEN RANK() OVER (ORDER BY CASE WHEN order_items >= 300 THEN 0 ELSE 1 END,
                                       on_time_pct ASC, avg_delay_days DESC, order_items DESC)
       END AS worst_rank
FROM scored
ORDER BY worst_rank IS NULL, worst_rank, shipping_mode, market, region;
