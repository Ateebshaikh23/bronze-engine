"""
Schema Registry

Maintains a registry of all unique schemas discovered
during Bronze ingestion.

Files with identical schemas are automatically loaded
into the same Bronze table regardless of dataset.
"""

import hashlib
import re

from sqlalchemy import text

from common.logger import logger
from common.postgres import db
from common.utils import normalize_columns


class SchemaRegistry:

    @property
    def engine(self):
        """
        Always return the active PostgreSQL engine.
        """
        engine = db.get_engine()

        if engine is None:
            raise RuntimeError(
                "Database not connected. Call db.connect() first."
            )

        return engine

    def generate_schema_hash(self, dataframe):
        """
        Generate a stable schema fingerprint
        based only on normalized column names.
        """

        dataframe = normalize_columns(dataframe)

        columns = sorted(dataframe.columns.tolist())

        schema_string = "|".join(columns)

        return hashlib.sha256(
            schema_string.encode("utf-8")
        ).hexdigest()

    def get_table(self, schema_hash):
        """
        Return Bronze table for an existing schema.
        """

        sql = text("""
            SELECT bronze_table
            FROM bronze.schema_registry
            WHERE schema_hash = :schema_hash
        """)

        with self.engine.begin() as conn:

            result = conn.execute(
                sql,
                {
                    "schema_hash": schema_hash
                }
            ).fetchone()

        if result:
            return result[0]

        return None

    def next_table_name(self):
        """
        Generate sequential Bronze table names.

        bronze_schema_001
        bronze_schema_002
        """

        sql = text("""
            SELECT bronze_table
            FROM bronze.schema_registry
            WHERE bronze_table LIKE 'bronze_schema_%'
        """)

        with self.engine.begin() as conn:

            rows = conn.execute(sql).fetchall()

        max_schema_number = 0

        for row in rows:

            match = re.fullmatch(
                r"bronze_schema_(\d+)",
                row[0]
            )

            if match:

                max_schema_number = max(
                    max_schema_number,
                    int(match.group(1))
                )

        return f"bronze_schema_{max_schema_number + 1:03d}"

    def register_schema(
        self,
        dataset,
        schema_hash,
        bronze_table,
        dataframe
    ):
        """
        Register a new schema only if it doesn't already exist.
        """

        existing = self.get_table(schema_hash)

        if existing:

            logger.info(
                f"Schema already registered -> {existing}"
            )

            return existing

        sql = text("""
            INSERT INTO bronze.schema_registry
            (
                schema_hash,
                dataset,
                bronze_table,
                column_count
            )
            VALUES
            (
                :schema_hash,
                :dataset,
                :bronze_table,
                :column_count
            )
        """)

        with self.engine.begin() as conn:

            conn.execute(
                sql,
                {
                    "schema_hash": schema_hash,
                    "dataset": dataset,
                    "bronze_table": bronze_table,
                    "column_count": len(dataframe.columns)
                }
            )

        logger.info(
            f"Registered new schema -> {bronze_table}"
        )

        return bronze_table

    def resolve(
        self,
        dataset,
        dataframe
    ):
        """
        Resolve dataframe to Bronze table.

        Returns
        -------
        (
            schema_hash,
            bronze_table,
            is_new_schema
        )
        """

        schema_hash = self.generate_schema_hash(
            dataframe
        )

        bronze_table = self.get_table(
            schema_hash
        )

        if bronze_table:

            logger.info(
                f"Existing schema -> {bronze_table}"
            )

            return (
                schema_hash,
                bronze_table,
                False
            )

        bronze_table = self.next_table_name()

        bronze_table = self.register_schema(
            dataset,
            schema_hash,
            bronze_table,
            dataframe
        )

        logger.info(
            f"New schema mapped -> {bronze_table}"
        )

        return (
            schema_hash,
            bronze_table,
            True
        )


schema_registry = SchemaRegistry()
