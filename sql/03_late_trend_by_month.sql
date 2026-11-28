-- Q3. Is the late-delivery rate improving month by month?
-- Adds month-on-month change and a 3-month moving average (window functions)
-- and the same-month year-ago comparison. Cancelled/held orders excluded.
WITH monthly AS (
    SELECT f.order_month,
           COUNT(*)                                   AS order_items,
           100.0 * SUM(f.is_late) / COUNT(*)          AS late_pct,
           AVG(f.delay_days * 1.0)                    AS avg_delay_days
    FROM fact_order_items f
    WHERE f.is_excluded = 0
    GROUP BY f.order_month
)
SELECT order_month, order_items,
       ROUND(late_pct, 1)                                                     AS late_pct,
       ROUND(late_pct - LAG(late_pct) OVER (ORDER BY order_month), 1)         AS mom_change_pts,
       ROUND(AVG(late_pct) OVER (ORDER BY order_month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 1) AS late_pct_3m_avg,
       ROUND(late_pct - LAG(late_pct, 12) OVER (ORDER BY order_month), 1)     AS yoy_change_pts,
       ROUND(avg_delay_days, 2)                                               AS avg_delay_days
FROM monthly
ORDER BY order_month;
