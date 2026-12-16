WITH monthly AS (
    SELECT d.month_start, f.event_branch,
           count(*) AS event_count,
           sum(f.quantity * f.unit_price) AS revenue
    FROM fact_event AS f
    JOIN dim_date AS d USING (date_key)
    GROUP BY d.month_start, f.event_branch
)
SELECT month_start, event_branch, event_count, revenue
FROM monthly
ORDER BY month_start, event_branch;
