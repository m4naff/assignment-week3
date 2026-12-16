WITH version_counts AS (
    SELECT person_id, count(*) - 1 AS actual_changes
    FROM dim_person
    GROUP BY person_id
), selected AS (
    SELECT person_id, actual_changes
    FROM version_counts
    ORDER BY actual_changes DESC, person_id
    LIMIT 1
)
SELECT d.person_id, d.name, d.person_sk, d.home_branch, d.plan,
       d.valid_from, d.valid_to, s.actual_changes
FROM dim_person AS d
JOIN selected AS s USING (person_id)
ORDER BY d.valid_from;
