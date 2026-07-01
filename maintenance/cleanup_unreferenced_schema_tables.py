"""
Clean old bronze_schema_* tables after migrating to folder-based tables.

Default mode is dry-run. Use --apply to drop bronze_schema_* tables that are
not referenced by a successful file_catalog load.
"""

import argparse
import re
import sys
from pathlib import Path

from sqlalchemy import text

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from common.postgres import db  # noqa: E402


TABLE_PATTERN = re.compile(r"^bronze_schema_\d+$")


def validate_table_name(table_name):
    if not TABLE_PATTERN.fullmatch(table_name):
        raise ValueError(f"Unsafe bronze table name: {table_name}")


def fetch_schema_tables(conn):
    sql = text("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'bronze'
          AND table_type = 'BASE TABLE'
          AND table_name LIKE 'bronze_schema_%'
        ORDER BY table_name
    """)

    return [row[0] for row in conn.execute(sql).fetchall()]


def is_referenced_by_successful_load(conn, table_name):
    sql = text("""
        SELECT 1
        FROM bronze.file_catalog
        WHERE bronze_table = :table_name
          AND status = 'SUCCESS'
          AND COALESCE(rows_loaded, 0) > 0
        LIMIT 1
    """)

    return conn.execute(
        sql,
        {
            "table_name": table_name
        }
    ).fetchone() is not None


def find_candidates(conn):
    candidates = []

    for table_name in fetch_schema_tables(conn):

        if not is_referenced_by_successful_load(conn, table_name):

            candidates.append(table_name)

    return candidates


def drop_table(conn, table_name):
    validate_table_name(table_name)

    conn.execute(
        text(f'DROP TABLE IF EXISTS bronze."{table_name}"')
    )

    conn.execute(
        text("""
            DELETE FROM bronze.schema_registry
            WHERE bronze_table = :table_name
        """),
        {
            "table_name": table_name
        }
    )


def main():
    parser = argparse.ArgumentParser(
        description="Clean old unreferenced bronze_schema_* tables."
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually drop unreferenced old schema tables."
    )

    args = parser.parse_args()

    db.connect()

    with db.get_engine().begin() as conn:
        candidates = find_candidates(conn)

        print(f"Unreferenced old schema tables: {len(candidates)}")

        for table_name in candidates:
            print(f"  bronze.{table_name}")

        if not args.apply:
            print("Dry run only. Re-run with --apply to drop these tables.")
            return

        for table_name in candidates:
            drop_table(conn, table_name)

        print(f"Dropped old schema tables: {len(candidates)}")


if __name__ == "__main__":
    main()
