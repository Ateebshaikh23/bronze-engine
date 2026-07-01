"""
Bronze Loader

Responsible only for loading prepared DataFrames
into PostgreSQL Bronze tables.
"""

import csv
from io import StringIO

from sqlalchemy import inspect, text

from common.logger import logger
from common.postgres import db


class BronzeLoader:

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

    @property
    def inspector(self):
        return inspect(self.engine)

    ############################################################

    def get_table_columns(self, table_name):
        """
        Get all columns from the Bronze table.
        """

        columns = self.inspector.get_columns(
            table_name,
            schema="bronze"
        )

        return [column["name"] for column in columns]

    ############################################################

    def align_dataframe(
        self,
        table_name,
        dataframe
    ):
        """
        Align DataFrame columns with the Bronze table.
        """

        table_columns = self.get_table_columns(
            table_name
        )

        generated_columns = {
            "id"
        }

        load_columns = [
            column
            for column in table_columns
            if column not in generated_columns
        ]

        dataframe = dataframe.reindex(
            columns=load_columns,
            fill_value=None
        )

        return dataframe

    ############################################################

    def quote_identifier(
        self,
        identifier
    ):
        """
        Quote a PostgreSQL identifier.
        """

        return '"' + identifier.replace('"', '""') + '"'

    ############################################################

    def copy_dataframe(
        self,
        table_name,
        dataframe,
        chunksize=50000
    ):
        """
        Load a DataFrame with PostgreSQL COPY for large Bronze files.
        """

        if dataframe.empty:

            return 0

        columns = dataframe.columns.tolist()

        quoted_columns = ", ".join(
            self.quote_identifier(column)
            for column in columns
        )

        copy_sql = (
            f'COPY bronze.{self.quote_identifier(table_name)} '
            f'({quoted_columns}) '
            "FROM STDIN WITH (FORMAT CSV, NULL '\\N', QUOTE '\"', ESCAPE '\"')"
        )

        raw_connection = self.engine.raw_connection()
        rows_loaded = 0

        try:

            with raw_connection.cursor() as cursor:

                for start in range(0, len(dataframe), chunksize):

                    chunk = dataframe.iloc[start:start + chunksize]
                    buffer = StringIO()

                    chunk.to_csv(
                        buffer,
                        index=False,
                        header=False,
                        na_rep="\\N",
                        quoting=csv.QUOTE_MINIMAL,
                        lineterminator="\n"
                    )

                    buffer.seek(0)
                    cursor.copy_expert(copy_sql, buffer)

                    rows_loaded += len(chunk)

                    logger.info(
                        f"COPY progress | bronze.{table_name} | "
                        f"{rows_loaded}/{len(dataframe)} rows"
                    )

            raw_connection.commit()

        except Exception:

            raw_connection.rollback()
            raise

        finally:

            raw_connection.close()

        return rows_loaded
    ############################################################

    def load(
        self,
        table_name,
        dataframe
    ):
        """
        Load a prepared DataFrame into PostgreSQL.
        """

        try:

            dataframe = self.align_dataframe(
                table_name,
                dataframe
            )

            rows_loaded = self.copy_dataframe(
                table_name,
                dataframe
            )

            logger.info(
                f"SUCCESS | bronze.{table_name} | {rows_loaded} rows"
            )

            return rows_loaded

        except Exception as e:

            logger.exception(
                f"FAILED loading bronze.{table_name}"
            )

            raise

    ############################################################

    def truncate(
        self,
        table_name
    ):
        """
        Truncate Bronze table.
        """

        sql = text(
            f'TRUNCATE TABLE bronze."{table_name}" RESTART IDENTITY;'
        )

        with self.engine.begin() as conn:

            conn.execute(sql)

        logger.info(
            f"bronze.{table_name} truncated."
        )

    ############################################################

    def count_rows(
        self,
        table_name
    ):
        """
        Return row count.
        """

        sql = text(
            f'SELECT COUNT(*) FROM bronze."{table_name}"'
        )

        with self.engine.begin() as conn:

            return conn.execute(sql).scalar()

    ############################################################

    def delete_source_path(
        self,
        table_name,
        source_path
    ):
        """
        Delete rows for one MinIO object before reprocessing it.
        """

        table_columns = self.get_table_columns(
            table_name
        )

        if "source_path" not in table_columns:

            return 0

        sql = text(
            f'''
            DELETE FROM bronze."{table_name}"
            WHERE source_path = :source_path
            '''
        )

        with self.engine.begin() as conn:

            result = conn.execute(
                sql,
                {
                    "source_path": source_path
                }
            )

        deleted = result.rowcount or 0

        if deleted:

            logger.info(
                f"Deleted {deleted} existing row(s) from bronze.{table_name} "
                f"for {source_path}"
            )

        return deleted


loader = BronzeLoader()


