INSERT INTO dim_person (person_sk, person_id, name, home_branch, plan, valid_from, valid_to)
WITH latest_in_day AS (
    SELECT person_id, new_branch, new_plan, changed_at
    FROM stage_changes
    QUALIFY row_number() OVER (
        PARTITION BY person_id, changed_at ORDER BY source_row DESC
    ) = 1
), observed_states AS (
    SELECT person_id, branch AS home_branch, plan,
           CAST(:first_date AS DATE) AS valid_from, 0 AS observation_order
    FROM stage_people
    UNION ALL
    SELECT person_id, new_branch, new_plan, changed_at, 1
    FROM latest_in_day
), daily_states AS (
    SELECT person_id, home_branch, plan, valid_from
    FROM observed_states
    QUALIFY row_number() OVER (
        PARTITION BY person_id, valid_from ORDER BY observation_order DESC
    ) = 1
), compared AS (
    SELECT *,
           lag(home_branch) OVER history AS previous_branch,
           lag(plan) OVER history AS previous_plan
    FROM daily_states
    WINDOW history AS (PARTITION BY person_id ORDER BY valid_from)
), actual_changes AS (
    SELECT person_id, home_branch, plan, valid_from
    FROM compared
    WHERE home_branch IS DISTINCT FROM previous_branch
       OR plan IS DISTINCT FROM previous_plan
)
SELECT row_number() OVER (ORDER BY a.person_id, a.valid_from),
       a.person_id, p.name, a.home_branch, a.plan, a.valid_from,
       lead(a.valid_from) OVER (PARTITION BY a.person_id ORDER BY a.valid_from)
FROM actual_changes AS a
JOIN stage_people AS p USING (person_id);
