-- Q2a. Lead-time variance: how spread out are scheduled vs real shipping days,
-- and what is the standard deviation by shipping mode?
-- Cancelled/held orders excluded.
SELECT s.shipping_mode,
       COUNT(*)                                        AS order_items,
       ROUND(AVG(f.scheduled_days * 1.0), 2)           AS avg_scheduled_days,
       ROUND(AVG(f.real_days * 1.0), 2)                AS avg_real_days,
       ROUND(STDDEV_SAMP(f.scheduled_days), 3)         AS sd_scheduled_days,
       ROUND(STDDEV_SAMP(f.real_days), 3)              AS sd_real_days,
       ROUND(STDDEV_SAMP(f.delay_days), 3)             AS sd_delay_days,
       MIN(f.real_days)                                AS min_real_days,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY f.real_days) AS median_real_days,
       PERCENTILE_CONT(0.9) WITHIN GROUP (ORDER BY f.real_days) AS p90_real_days,
       MAX(f.real_days)                                AS max_real_days
FROM fact_order_items f
JOIN dim_shipping s ON s.shipping_key = f.shipping_key
WHERE f.is_excluded = 0
GROUP BY s.shipping_mode, s.mode_rank
ORDER BY s.mode_rank;
