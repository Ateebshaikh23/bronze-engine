"""
Bronze DataFrame Normalizer

Responsible for standardizing every DataFrame before
schema detection and loading.
"""

import re
import pandas as pd

from common.logger import logger


class Normalizer:

    RESERVED_COLUMNS = {
        "id",
        "schema_hash",
        "source_file",
        "source_path",
        "source_folder",
        "dataset",
        "sheet_name",
        "load_timestamp"
    }

    def normalize_columns(self, dataframe):
        """
        Normalize column names.
        """

        columns = []

        for column in dataframe.columns:

            column = str(column).strip().lower()

            column = re.sub(r"[^\w]+", "_", column)

            column = re.sub(r"_+", "_", column)

            column = column.strip("_")

            if column == "":
                column = "unknown_column"

            if column in self.RESERVED_COLUMNS:
                column = f"source_{column}"

            columns.append(column)

        dataframe.columns = columns

        return dataframe

    def remove_duplicate_columns(self, dataframe):
        """
        Remove duplicate columns.
        """

        dataframe = dataframe.loc[:, ~dataframe.columns.duplicated()]

        return dataframe

    def remove_empty_columns(self, dataframe):
        """
        Remove completely empty columns.
        """

        dataframe = dataframe.dropna(
            axis=1,
            how="all"
        )

        unnamed = []

        for column in dataframe.columns:

            if column.startswith("unnamed"):

                unnamed.append(column)

        dataframe = dataframe.drop(
            columns=unnamed,
            errors="ignore"
        )

        return dataframe

    def clean_strings(self, dataframe):
        """
        Trim whitespace from string values.
        """

        dataframe = dataframe.apply(

            lambda column:

            column.map(

                lambda value:

                value.strip()

                if isinstance(value, str)

                else value

            )

        )

        return dataframe

    def convert_nulls(self, dataframe):
        """
        Replace NaN with None.
        """

        dataframe = dataframe.where(
            pd.notnull(dataframe),
            None
        )

        return dataframe

    def convert_to_text(self, dataframe):
        """
        Bronze stores source columns as TEXT.
        """

        dataframe = dataframe.astype(str)

        dataframe = dataframe.replace(
            {
                "nan": None,
                "None": None,
                "<NA>": None
            }
        )

        return dataframe

    def normalize(self, dataframe):
        """
        Complete normalization pipeline.
        """

        logger.info(
            "Normalizing dataframe..."
        )

        dataframe = self.normalize_columns(
            dataframe
        )

        dataframe = self.remove_duplicate_columns(
            dataframe
        )

        dataframe = self.remove_empty_columns(
            dataframe
        )

        dataframe = self.clean_strings(
            dataframe
        )

        dataframe = self.convert_nulls(
            dataframe
        )

        dataframe = self.convert_to_text(
            dataframe
        )

        logger.info(
            f"Normalized dataframe -> {len(dataframe.columns)} columns"
        )

        return dataframe


normalizer = Normalizer()
