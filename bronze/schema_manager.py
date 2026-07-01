"""
Schema Manager

Responsible for creating and evolving Bronze tables.
"""

from sqlalchemy import inspect, text

from common.logger import logger
from common.postgres import db


class SchemaManager:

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
        """
        SQLAlchemy Inspector.
        """
        return inspect(self.engine)

    ############################################################

    def metadata_columns(self):

        return {
            "schema_hash": "TEXT",
            "source_file": "TEXT",
            "source_path": "TEXT",
            "source_folder": "TEXT",
            "dataset": "TEXT",
            "sheet_name": "TEXT",
            "load_timestamp": "TIMESTAMP"
        }

    ############################################################

    def table_exists(self, table_name):

        return self.inspector.has_table(
            table_name,
            schema="bronze"
        )

    ############################################################

    def existing_columns(self, table_name):

        columns = self.inspector.get_columns(
            table_name,
            schema="bronze"
        )

        return {
            column["name"]
            for column in columns
        }

    ############################################################

    def create_table(
        self,
        table_name,
        dataframe
    ):
        """
        Create a Bronze table.
        """

        metadata_columns = [

            "id BIGSERIAL PRIMARY KEY",

            *[
                f"{column} {column_type}"
                for column, column_type
                in self.metadata_columns().items()
            ]

        ]

        data_columns = [

            f'"{column}" TEXT'

            for column in dataframe.columns

        ]

        sql = f"""

        CREATE SCHEMA IF NOT EXISTS bronze;

        CREATE TABLE IF NOT EXISTS bronze."{table_name}"
        (

            {",".join(metadata_columns + data_columns)}

        );

        """

        with self.engine.begin() as conn:

            conn.execute(text(sql))

        logger.info(
            f"Created bronze.{table_name}"
        )

    ############################################################

    def add_missing_metadata_columns(
        self,
        table_name
    ):
        """
        Keep Bronze lineage columns consistent on existing tables.
        """

        existing = self.existing_columns(
            table_name
        )

        with self.engine.begin() as conn:

            for column, column_type in self.metadata_columns().items():

                if column not in existing:

                    conn.execute(
                        text(
                            f'''
                            ALTER TABLE bronze."{table_name}"
                            ADD COLUMN "{column}" {column_type};
                            '''
                        )
                    )

                    logger.info(
                        f"{table_name} -> Added metadata column {column}"
                    )

    ############################################################

    def add_missing_columns(
        self,
        table_name,
        dataframe
    ):
        """
        Add new columns if schema evolves.
        """

        existing = self.existing_columns(
            table_name
        )

        with self.engine.begin() as conn:

            for column in dataframe.columns:

                if column not in existing:

                    conn.execute(

                        text(

                            f'''
                            ALTER TABLE bronze."{table_name}"
                            ADD COLUMN "{column}" TEXT;
                            '''
                        )

                    )

                    logger.info(
                        f"{table_name} -> Added column {column}"
                    )

    ############################################################

    def prepare(
        self,
        table_name,
        dataframe
    ):
        """
        Prepare Bronze table for loading.
        """

        if not self.table_exists(
            table_name
        ):

            self.create_table(
                table_name,
                dataframe
            )

        self.add_missing_metadata_columns(
            table_name
        )

        self.add_missing_columns(
            table_name,
            dataframe
        )

        logger.info(
            f"bronze.{table_name} ready."
        )


schema_manager = SchemaManager()
