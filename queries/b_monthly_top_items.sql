WITH monthly_sales AS (
    SELECT d.month_start, f.item_id, sum(f.quantity) AS tickets_sold
    FROM fact_event AS f
    JOIN dim_date AS d USING (date_key)
    GROUP BY d.month_start, f.item_id
)
SELECT s.month_start, s.item_id, i.title, s.tickets_sold,
       dense_rank() OVER (
           PARTITION BY s.month_start ORDER BY s.tickets_sold DESC
       ) AS sales_rank
FROM monthly_sales AS s
JOIN dim_item AS i USING (item_id)
QUALIFY sales_rank <= :top_levels
ORDER BY s.month_start, sales_rank, s.item_id;
