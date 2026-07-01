"""
Bronze File Catalog

Maintains ingestion history, duplicate detection,
and audit information for all processed files.
"""

from sqlalchemy import text

from common.logger import logger
from common.postgres import db


class FileCatalog:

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

    ############################################################

    def exists(self, checksum):
        """
        Check whether a file has already been ingested.
        """

        sql = text("""
            SELECT 1
            FROM bronze.file_catalog
            WHERE checksum = :checksum
        """)

        with self.engine.begin() as conn:

            result = conn.execute(
                sql,
                {
                    "checksum": checksum
                }
            ).fetchone()

        return result is not None

    ############################################################

    def get_file(self, checksum):
        """
        Return the catalog record for a checksum.
        """

        sql = text("""
            SELECT *
            FROM bronze.file_catalog
            WHERE checksum = :checksum
        """)

        with self.engine.begin() as conn:

            return conn.execute(
                sql,
                {
                    "checksum": checksum
                }
            ).fetchone()

    ############################################################

    def register(
        self,
        checksum,
        file_info,
        schema_hash,
        bronze_table,
        rows_loaded,
        status="SUCCESS",
        error_message=None,
        pipeline_version="1.0"
    ):
        """
        Register a completed ingestion.
        """

        if self.exists(checksum):

            sql = text("""
                UPDATE bronze.file_catalog
                SET
                    filename = :filename,
                    source_path = :source_path,
                    dataset = :dataset,
                    extension = :extension,
                    file_size = :file_size,
                    schema_hash = :schema_hash,
                    bronze_table = :bronze_table,
                    rows_loaded = :rows_loaded,
                    status = :status,
                    pipeline_version = :pipeline_version,
                    error_message = :error_message
                WHERE checksum = :checksum
            """)

            with self.engine.begin() as conn:

                conn.execute(
                    sql,
                    {
                        "checksum": checksum,
                        "filename": file_info["filename"],
                        "source_path": file_info["path"],
                        "dataset": file_info["dataset"],
                        "extension": file_info["extension"],
                        "file_size": file_info["size"],
                        "schema_hash": schema_hash,
                        "bronze_table": bronze_table,
                        "rows_loaded": rows_loaded,
                        "status": status,
                        "pipeline_version": pipeline_version,
                        "error_message": error_message
                    }
                )

            logger.info(
                f"Updated registration -> {file_info['filename']} | "
                f"Table: {bronze_table} | Rows: {rows_loaded}"
            )

            return

        sql = text("""
            INSERT INTO bronze.file_catalog
            (
                checksum,
                filename,
                source_path,
                dataset,
                extension,
                file_size,
                schema_hash,
                bronze_table,
                rows_loaded,
                status,
                pipeline_version,
                error_message
            )
            VALUES
            (
                :checksum,
                :filename,
                :source_path,
                :dataset,
                :extension,
                :file_size,
                :schema_hash,
                :bronze_table,
                :rows_loaded,
                :status,
                :pipeline_version,
                :error_message
            )
        """)

        with self.engine.begin() as conn:

            conn.execute(
                sql,
                {
                    "checksum": checksum,
                    "filename": file_info["filename"],
                    "source_path": file_info["path"],
                    "dataset": file_info["dataset"],
                    "extension": file_info["extension"],
                    "file_size": file_info["size"],
                    "schema_hash": schema_hash,
                    "bronze_table": bronze_table,
                    "rows_loaded": rows_loaded,
                    "status": status,
                    "pipeline_version": pipeline_version,
                    "error_message": error_message
                }
            )

        logger.info(
            f"Registered -> {file_info['filename']} | "
            f"Table: {bronze_table} | Rows: {rows_loaded}"
        )

    ############################################################

    def update_status(
        self,
        checksum,
        status,
        error_message=None
    ):
        """
        Update the ingestion status for a file.
        """

        sql = text("""
            UPDATE bronze.file_catalog
            SET
                status = :status,
                error_message = :error_message
            WHERE checksum = :checksum
        """)

        with self.engine.begin() as conn:

            conn.execute(
                sql,
                {
                    "checksum": checksum,
                    "status": status,
                    "error_message": error_message
                }
            )

        logger.info(
            f"Updated status -> {checksum} : {status}"
        )


file_catalog = FileCatalog()
