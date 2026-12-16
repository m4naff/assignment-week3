WITH historical AS (
    SELECT p.home_branch AS branch_name, sum(f.quantity * f.unit_price) AS revenue
    FROM fact_event AS f
    JOIN dim_person AS p USING (person_sk)
    GROUP BY p.home_branch
), current_assignment AS (
    SELECT current_person.home_branch AS branch_name,
           sum(f.quantity * f.unit_price) AS revenue
    FROM fact_event AS f
    JOIN dim_person AS historical_person USING (person_sk)
    JOIN dim_person AS current_person
      ON current_person.person_id = historical_person.person_id
     AND current_person.valid_to IS NULL
    GROUP BY current_person.home_branch
)
SELECT b.branch_name, coalesce(h.revenue, 0) AS scd2_revenue,
       coalesce(c.revenue, 0) AS scd1_revenue,
       coalesce(h.revenue, 0) - coalesce(c.revenue, 0) AS difference
FROM dim_branch AS b
LEFT JOIN historical AS h USING (branch_name)
LEFT JOIN current_assignment AS c USING (branch_name)
ORDER BY b.branch_name;
