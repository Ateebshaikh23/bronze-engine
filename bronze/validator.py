"""
Bronze Validator

Performs basic validation on DataFrames before loading.
"""

from common.logger import logger


class Validator:

    def validate(self, dataframe):
        """
        Validate the DataFrame.

        Returns True if valid.
        Raises an exception if invalid.
        """

        if dataframe is None:
            raise ValueError("DataFrame is None.")

        if dataframe.empty:
            raise ValueError("DataFrame is empty.")

        if len(dataframe.columns) == 0:
            raise ValueError("DataFrame has no columns.")

        logger.info(
            f"Validation passed ({len(dataframe)} rows, {len(dataframe.columns)} columns)"
        )

        return True


validator = Validator()