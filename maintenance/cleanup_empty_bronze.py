"""
Clean empty Bronze schema tables left behind by failed loads.

Default mode is dry-run. Use --apply to delete empty bronze_schema_* tables
that have no successful file_catalog record with rows_loaded > 0.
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


def fetch_bronze_schema_tables(conn):
    sql = text("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'bronze'
          AND table_type = 'BASE TABLE'
          AND table_name LIKE 'bronze_schema_%'
        ORDER BY table_name
    """)

    return [row[0] for row in conn.execute(sql).fetchall()]


def fetch_registered_tables(conn):
    sql = text("""
        SELECT bronze_table
        FROM bronze.schema_registry
        WHERE bronze_table LIKE 'bronze_schema_%'
    """)

    return {row[0] for row in conn.execute(sql).fetchall()}


def count_table_rows(conn, table_name):
    validate_table_name(table_name)

    sql = text(f'SELECT COUNT(*) FROM bronze."{table_name}"')

    return conn.execute(sql).scalar()


def has_successful_catalog_load(conn, table_name):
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


def find_empty_cleanup_candidates(conn):
    candidates = []

    for table_name in fetch_bronze_schema_tables(conn):
        row_count = count_table_rows(conn, table_name)

        if row_count != 0:
            continue

        if has_successful_catalog_load(conn, table_name):
            continue

        candidates.append(table_name)

    return candidates


def drop_table_and_registry(conn, table_name):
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


def delete_orphan_registry_rows(conn, existing_tables):
    registered_tables = fetch_registered_tables(conn)
    orphan_tables = sorted(registered_tables - existing_tables)

    for table_name in orphan_tables:
        validate_table_name(table_name)

        if has_successful_catalog_load(conn, table_name):
            continue

        conn.execute(
            text("""
                DELETE FROM bronze.schema_registry
                WHERE bronze_table = :table_name
            """),
            {
                "table_name": table_name
            }
        )

    return orphan_tables


def main():
    parser = argparse.ArgumentParser(
        description="Clean empty bronze_schema_* tables from PostgreSQL."
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually drop empty tables and delete stale registry rows."
    )

    args = parser.parse_args()

    db.connect()

    with db.get_engine().begin() as conn:
        candidates = find_empty_cleanup_candidates(conn)
        existing_tables = set(fetch_bronze_schema_tables(conn))
        orphan_tables = sorted(fetch_registered_tables(conn) - existing_tables)

        print(f"Empty cleanup candidates: {len(candidates)}")

        for table_name in candidates:
            print(f"  bronze.{table_name}")

        if orphan_tables:
            print(f"Orphan registry rows: {len(orphan_tables)}")

            for table_name in orphan_tables:
                print(f"  {table_name}")

        if not args.apply:
            print("Dry run only. Re-run with --apply to clean these records.")
            return

        for table_name in candidates:
            drop_table_and_registry(conn, table_name)

        orphan_tables = delete_orphan_registry_rows(
            conn,
            set(fetch_bronze_schema_tables(conn))
        )

        print(f"Dropped empty tables: {len(candidates)}")
        print(f"Deleted orphan registry rows: {len(orphan_tables)}")


if __name__ == "__main__":
    main()
