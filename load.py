"""CSV fayllarını SQLAlchemy vasitəsilə lokal DuckDB-yə yüklə."""

from pathlib import Path

from sqlalchemy import text


ROOT = Path(__file__).resolve().parent
DOMAINS = ('kitabxana', 'kinoteatr', 'fitnes', 'onlayn_kurs')
CSV_STAGING = {
    'people': """
        CREATE TEMP TABLE stage_people AS
        SELECT * FROM read_csv(:csv_path, header = true, columns = {
            'person_id': 'INTEGER', 'name': 'VARCHAR', 'branch': 'VARCHAR', 'plan': 'VARCHAR'
        })
    """,
    'items': """
        CREATE TEMP TABLE stage_items AS
        SELECT * FROM read_csv(:csv_path, header = true, columns = {
            'item_id': 'INTEGER', 'title': 'VARCHAR', 'category': 'VARCHAR', 'price': 'DECIMAL(10,2)'
        })
    """,
    'events': """
        CREATE TEMP TABLE stage_events AS
        SELECT * FROM read_csv(:csv_path, header = true, columns = {
            'event_id': 'INTEGER', 'person_id': 'INTEGER', 'item_id': 'INTEGER',
            'branch': 'VARCHAR', 'event_date': 'DATE', 'quantity': 'INTEGER'
        })
    """,
    'changes': """
        CREATE TEMP TABLE stage_changes AS
        SELECT row_number() OVER () AS source_row, *
        FROM read_csv(:csv_path, header = true, parallel = false, columns = {
            'person_id': 'INTEGER', 'new_branch': 'VARCHAR', 'new_plan': 'VARCHAR', 'changed_at': 'DATE'
        })
    """,
}


def sql_file(relative_path):
    return (ROOT / relative_path).read_text(encoding='utf-8').strip().removesuffix(';')


def load_base(connection, sid, source_directory):
    for statement in sql_file('schema.sql').split(';'):
        connection.execute(text(statement))

    domain = DOMAINS[sid % len(DOMAINS)]
    for table, statement in CSV_STAGING.items():
        csv_path = source_directory / f'{domain}_{table}_{sid}.csv'
        connection.execute(text(statement), {'csv_path': str(csv_path)})

    connection.execute(text('''
        INSERT INTO dim_branch
        SELECT branch FROM stage_people
        UNION SELECT branch FROM stage_events
        UNION SELECT new_branch FROM stage_changes
    '''))
    connection.execute(text('''
        INSERT INTO dim_item (item_id, title, category, price)
        SELECT item_id, title, category, price FROM stage_items
    '''))

    first_date, last_date = connection.execute(text('''
        SELECT min(activity_date), max(activity_date)
        FROM (
            SELECT event_date AS activity_date FROM stage_events
            UNION ALL SELECT changed_at FROM stage_changes
        )
    ''')).one()
    connection.execute(text('''
        INSERT INTO dim_date (date_key, month_start)
        SELECT CAST(day AS DATE), CAST(date_trunc('month', day) AS DATE)
        FROM range(CAST(:first_date AS TIMESTAMP),
                   CAST(:last_date AS TIMESTAMP) + INTERVAL '1 day',
                   INTERVAL '1 day') AS calendar(day)
    '''), {'first_date': first_date, 'last_date': last_date})
    return domain, first_date, last_date


def load_warehouse(connection, sid, source_directory):
    domain, first_date, last_date = load_base(connection, sid, source_directory)
    connection.execute(text(sql_file('scd2.sql')), {'first_date': first_date})
    connection.execute(text('''
        INSERT INTO fact_event (event_id, person_sk, item_id, event_branch, date_key,
                                quantity, unit_price)
        SELECT e.event_id, p.person_sk, e.item_id, e.branch, e.event_date,
               e.quantity, i.price
        FROM stage_events AS e
        JOIN dim_person AS p
          ON e.person_id = p.person_id
         AND e.event_date >= p.valid_from
         AND (e.event_date < p.valid_to OR p.valid_to IS NULL)
        JOIN dim_item AS i USING (item_id)
    '''))
    events, facts, people, current_people, unknown_changes = connection.execute(text('''
        SELECT (SELECT count(*) FROM stage_events),
               (SELECT count(*) FROM fact_event),
               (SELECT count(*) FROM stage_people),
               (SELECT count(*) FROM dim_person WHERE valid_to IS NULL),
               (SELECT count(*) FROM stage_changes ANTI JOIN stage_people USING (person_id))
    ''')).one()
    if events != facts or people != current_people or unknown_changes:
        raise ValueError('Fakt sətirləri və ya cari şəxs versiyaları mənbə ilə uyğun gəlmir.')
    return domain, first_date, last_date
