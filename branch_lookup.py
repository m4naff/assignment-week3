"""Filial adı ilə axtarış üçün parametrli sorğu."""

from sqlalchemy import text

from load import sql_file


def search_branch(connection, branch_name, row_limit=5):
    return connection.execute(text(sql_file('queries/branch_lookup.sql')),
                              {'branch_name': branch_name, 'row_limit': row_limit}).all()
