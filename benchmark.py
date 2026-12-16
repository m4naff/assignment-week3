"""Ən yavaş analitik sorğunun planını əlavə indekslə müqayisə et."""

from statistics import median
from time import perf_counter

from sqlalchemy import text


INDEX_SQL = {
    'a': 'CREATE INDEX ix_fact_event_branch ON fact_event(event_branch)',
    'b': 'CREATE INDEX ix_fact_event_item ON fact_event(item_id)',
    'c': 'CREATE INDEX ix_fact_event_branch ON fact_event(event_branch)',
    'd': 'CREATE INDEX ix_fact_event_item ON fact_event(item_id)',
    'e': 'CREATE INDEX ix_fact_event_person ON fact_event(person_sk)',
}
REPEATS = 7


def run_query(connection, statement, params):
    result = connection.execute(text(statement), params)
    columns = tuple(result.keys())
    return columns, result.fetchall()


def time_query(connection, statement, params):
    timings = []
    for _ in range(REPEATS):
        start = perf_counter()
        run_query(connection, statement, params)
        timings.append((perf_counter() - start) * 1000)
    return median(timings)


def compare_index(connection, queries, params, results):
    timings = {name: time_query(connection, statement, params.get(name, {}))
               for name, statement in queries.items()}
    slowest = max(timings, key=timings.__getitem__)
    statement = queries[slowest]
    query_params = params.get(slowest, {})
    explain = text('EXPLAIN ANALYZE ' + statement)
    before_plan = connection.execute(explain, query_params).one()[1]
    index_sql = INDEX_SQL[slowest]
    connection.execute(text(index_sql))
    after_plan = connection.execute(explain, query_params).one()[1]
    after_median = time_query(connection, statement, query_params)
    if run_query(connection, statement, query_params) != results[slowest]:
        raise ValueError('İndeksdən əvvəlki və sonrakı nəticələr fərqlənir.')
    return timings, slowest, index_sql, after_median, before_plan, after_plan
