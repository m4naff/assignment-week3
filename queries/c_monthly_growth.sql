WITH months AS (
    SELECT DISTINCT month_start FROM dim_date
), monthly AS (
    SELECT d.month_start, f.event_branch AS branch_name, count(*) AS event_count,
           sum(f.quantity * f.unit_price) AS revenue
    FROM fact_event AS f
    JOIN dim_date AS d USING (date_key)
    GROUP BY d.month_start, f.event_branch
), filled AS (
    SELECT m.month_start, b.branch_name, coalesce(s.event_count, 0) AS event_count,
           coalesce(s.revenue, 0) AS revenue
    FROM months AS m
    CROSS JOIN dim_branch AS b
    LEFT JOIN monthly AS s USING (month_start, branch_name)
), history AS (
    SELECT *, lag(event_count) OVER branch_months AS previous_events,
           lag(revenue) OVER branch_months AS previous_revenue
    FROM filled
    WINDOW branch_months AS (PARTITION BY branch_name ORDER BY month_start)
)
SELECT month_start, branch_name, event_count, previous_events,
       round(100.0 * (event_count - previous_events) / nullif(previous_events, 0), 2)
           AS event_growth_pct,
       round(100.0 * (revenue - previous_revenue) / nullif(previous_revenue, 0), 2)
           AS revenue_growth_pct
FROM history
ORDER BY month_start, branch_name;
