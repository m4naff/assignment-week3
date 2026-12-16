SELECT event_id, d.date_key AS event_date, event_branch, quantity
FROM fact_event AS f
JOIN dim_date AS d USING (date_key)
WHERE event_branch = :branch_name
ORDER BY event_id
LIMIT :row_limit;
