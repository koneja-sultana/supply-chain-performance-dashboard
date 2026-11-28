-- Q2b. Distribution of scheduled vs real shipping days by mode, as share of
-- order items (a window function gives each mode's total). Cancelled/held excluded.
WITH counts AS (
    SELECT s.shipping_mode, s.mode_rank, f.scheduled_days, f.real_days, COUNT(*) AS order_items
    FROM fact_order_items f
    JOIN dim_shipping s ON s.shipping_key = f.shipping_key
    WHERE f.is_excluded = 0
    GROUP BY s.shipping_mode, s.mode_rank, f.scheduled_days, f.real_days
)
SELECT shipping_mode, scheduled_days, real_days, real_days - scheduled_days AS delay_days, order_items,
       ROUND(100.0 * order_items / SUM(order_items) OVER (PARTITION BY shipping_mode), 2) AS pct_of_mode
FROM counts
ORDER BY mode_rank, scheduled_days, real_days;
