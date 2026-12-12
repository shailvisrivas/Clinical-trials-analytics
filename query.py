"""
query.py - run every query in a .sql file against data/trials.db and print the results.

Usage:
    python query.py sql/analysis.sql
"""
import sqlite3
import sys

import pandas as pd

DB_FILE = "data/trials.db"


def read_statements(text):
    """Split a .sql file into (title, statement) pairs.

    Comment lines never end a statement, so a ';' inside a comment is harmless.
    The first comment line before a statement is used as its title.
    """
    statements, title, lines = [], None, []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("--"):
            if not lines and title is None:
                title = stripped
            continue
        if not stripped:
            continue
        lines.append(line)
        if stripped.endswith(";"):
            statements.append((title or "", "\n".join(lines)))
            title, lines = None, []
    if lines:
        statements.append((title or "", "\n".join(lines)))
    return statements


def main(sql_path):
    with open(sql_path, encoding="utf-8") as f:
        text = f.read()

    conn = sqlite3.connect(DB_FILE)
    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", None)

    for title, statement in read_statements(text):
        print(f"\n{title}")
        print(pd.read_sql_query(statement, conn).to_string(index=False))

    conn.close()


if __name__ == "__main__":
    main(sys.argv[1])