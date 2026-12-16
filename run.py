"""Həftə 3 tapşırığının bütün analitik sorğularını icra et."""

import argparse
from pathlib import Path

from sqlalchemy import create_engine, text

from benchmark import compare_index, run_query
from branch_lookup import search_branch
from load import load_warehouse, sql_file
from report import print_index_result, print_results, write_report


QUERIES = {
    'a': 'queries/a_monthly_branch.sql',
    'b': 'queries/b_monthly_top_items.sql',
    'c': 'queries/c_monthly_growth.sql',
    'd': 'queries/d_unused_items.sql',
    'e': 'queries/e_scd_revenue.sql',
}


def count_rows(connection):
    result = connection.execute(text('''
        SELECT 'dim_branch' AS table_name, count(*) AS rows FROM dim_branch
        UNION ALL SELECT 'dim_date', count(*) FROM dim_date
        UNION ALL SELECT 'dim_item', count(*) FROM dim_item
        UNION ALL SELECT 'dim_person', count(*) FROM dim_person
        UNION ALL SELECT 'fact_event', count(*) FROM fact_event
    '''))
    return dict(result.all())


def scd_source_counts(connection):
    return connection.execute(text('''
        SELECT count(*) AS total_changes,
               count(DISTINCT (person_id, changed_at)) AS daily_observations,
               (SELECT count(*) FROM dim_person WHERE valid_to IS NOT NULL) AS new_versions
        FROM stage_changes
    ''')).one()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('student_id')
    parser.add_argument('--data-dir', type=Path, default=Path.cwd())
    parser.add_argument('--top', type=int, default=3, help='Müdafiə üçün neçə reytinq pilləsi seçilsin.')
    parser.add_argument('--report', action='store_true', help='REPORT.md faylını yarat.')
    args = parser.parse_args()
    try:
        sid = int(args.student_id.removeprefix('M'))
    except ValueError:
        parser.error('Tələbə ID-sinin rəqəm hissəsi tam ədəd olmalıdır.')
    if args.top < 1:
        parser.error('--top üçün müsbət tam ədəd daxil edin.')

    statements = {name: sql_file(path) for name, path in QUERIES.items()}
    params = {'b': {'top_levels': args.top}}
    engine = create_engine('duckdb:///:memory:')
    with engine.begin() as connection:
        domain, first_date, last_date = load_warehouse(connection, sid, args.data_dir.resolve())
        counts = count_rows(connection)
        source_counts = scd_source_counts(connection)
        scd_versions = run_query(connection, sql_file('queries/scd2_most_changed.sql'), {})
        results = {name: run_query(connection, statement, params.get(name, {}))
                   for name, statement in statements.items()}
        branches = connection.execute(text('SELECT branch_name FROM dim_branch ORDER BY branch_name')).scalars().all()
        sample_branch = branches[0]
        lookup_results = (sample_branch, search_branch(connection, sample_branch),
                          search_branch(connection, sample_branch + "'"))
        if not lookup_results[1] or lookup_results[2]:
            raise ValueError('Parametrli filial axtarışı gözlənilən nəticəni qaytarmadı.')
        print_results(args.student_id, domain, branches, counts, source_counts, scd_versions,
                      results, lookup_results, args.top)

        if args.report:
            index_result = compare_index(connection, statements, params, results)
            print_index_result(index_result)
            write_report(args.student_id, sid, domain, branches, first_date, last_date, counts,
                         source_counts, scd_versions, results, QUERIES, lookup_results,
                         args.top, index_result)
    engine.dispose()


if __name__ == '__main__':
    main()
