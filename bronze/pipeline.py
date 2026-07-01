"""
Bronze Pipeline

Main orchestration engine.
"""

import time

from common.logger import logger
from common.utils import bronze_table_name

from bronze.scanner import scanner
from bronze.classifier import classifier

from bronze.csv_reader import csv_reader
from bronze.excel_reader import excel_reader
from bronze.json_reader import json_reader
from bronze.zip_handler import zip_handler

from bronze.normalizer import normalizer
from bronze.validator import validator

from bronze.checksum import checksum
from bronze.file_catalog import file_catalog

from bronze.schema_registry import schema_registry
from bronze.schema_manager import schema_manager

from bronze.metadata_builder import metadata_builder
from bronze.loader import loader


class BronzePipeline:

    PIPELINE_VERSION = "2.0"

    def __init__(self):

        self.processed = 0
        self.skipped = 0
        self.failed = 0

    ############################################################

    def get_reader(self, reader_name):

        readers = {

            "csv_reader": csv_reader,

            "excel_reader": excel_reader,

            "json_reader": json_reader,

            "zip_handler": zip_handler

        }

        return readers.get(reader_name)

    ############################################################

    def process_dataframe(
        self,
        dataframe,
        file_info,
        sheet_name
    ):

        dataframe = normalizer.normalize(dataframe)

        validator.validate(dataframe)

        schema_hash = schema_registry.generate_schema_hash(
            dataframe
        )

        table_name = file_info["bronze_table"]

        logger.info(
            f"Folder mapped to table -> {file_info['dataset']} -> {table_name}"
        )

        schema_manager.prepare(
            table_name,
            dataframe
        )

        dataframe = metadata_builder.build(

            dataframe,

            file_info,

            schema_hash,

            sheet_name

        )

        rows_loaded = loader.load(

            table_name,

            dataframe

        )

        return schema_hash, rows_loaded

    ############################################################

    def process_file(self, file_info):

        start = time.time()

        logger.info("-" * 60)
        logger.info(f"Processing : {file_info['filename']}")

        file_info = classifier.classify(file_info)

        if file_info["action"] in ("SKIP", "METADATA"):

            self.skipped += 1
            return

        ############################################################

        file_info["bronze_table"] = bronze_table_name(
            file_info["dataset"]
        )

        file_info["checksum"] = checksum.generate(file_info)

        existing_file = file_catalog.get_file(
            file_info["checksum"]
        )

        existing_file_data = (
            existing_file._mapping
            if existing_file
            else None
        )

        if (
            existing_file_data
            and existing_file_data["bronze_table"] == file_info["bronze_table"]
            and existing_file_data["status"] == "SUCCESS"
            and (existing_file_data["rows_loaded"] or 0) > 0
            and existing_file_data["pipeline_version"] == self.PIPELINE_VERSION
        ):

            logger.info(
                f"Skipped (Already Loaded): {file_info['filename']}"
            )

            self.skipped += 1
            return

        if existing_file_data:

            logger.info(
                f"Reprocessing into folder table: "
                f"{file_info['filename']} -> {file_info['bronze_table']}"
            )

        if schema_manager.table_exists(file_info["bronze_table"]):

            loader.delete_source_path(
                file_info["bronze_table"],
                file_info["path"]
            )

        ############################################################

        reader = self.get_reader(file_info["reader"])

        if reader is None:

            logger.error(
                f"No reader found for {file_info['reader']}"
            )

            self.failed += 1
            return

        ############################################################

        datasets = reader.read(file_info)

        if not datasets:

            logger.error(
                f"No datasets loaded from {file_info['filename']}"
            )

            self.failed += 1
            return

        total_rows_loaded = 0
        schema_hashes = []
        skipped_sheets = 0

        for dataset in datasets:

            sheet_name = dataset["sheet_name"]

            try:

                schema_hash, rows_loaded = self.process_dataframe(

                    dataset["dataframe"],

                    file_info,

                    sheet_name

                )

                total_rows_loaded += rows_loaded
                schema_hashes.append(schema_hash)

            except ValueError as e:

                if "DataFrame is empty" not in str(e):

                    raise

                skipped_sheets += 1

                logger.warning(
                    f"Skipped empty sheet: {file_info['filename']} | {sheet_name}"
                )

        if total_rows_loaded == 0:

            logger.error(
                f"No rows loaded from {file_info['filename']}"
            )

            self.failed += 1
            return

        file_catalog.register(

            checksum=file_info["checksum"],

            file_info=file_info,

            schema_hash=schema_hashes[0],

            bronze_table=file_info["bronze_table"],

            rows_loaded=total_rows_loaded,

            pipeline_version=self.PIPELINE_VERSION

        )

        if skipped_sheets:

            logger.info(
                f"{file_info['filename']} -> skipped {skipped_sheets} empty sheet(s)"
            )

        self.processed += 1

        elapsed = round(time.time() - start, 2)

        logger.info(

            f"Completed : {file_info['filename']} ({elapsed} sec)"

        )

    ############################################################

    def run(self):

        logger.info("=" * 60)
        logger.info("NZ SPORTS BRONZE ENGINE")
        logger.info("=" * 60)

        files = scanner.scan()

        logger.info(f"{len(files)} files discovered.")

        for file_info in files:

            try:

                self.process_file(file_info)

            except Exception as e:

                logger.exception(e)

                self.failed += 1

        logger.info("=" * 60)
        logger.info("BRONZE SUMMARY")
        logger.info("=" * 60)
        logger.info(f"Processed : {self.processed}")
        logger.info(f"Skipped   : {self.skipped}")
        logger.info(f"Failed    : {self.failed}")
        logger.info("=" * 60)


pipeline = BronzePipeline()

