"""
Bronze Metadata Builder

Adds Bronze lineage metadata to every DataFrame
before loading into PostgreSQL.
"""

from datetime import datetime

from common.logger import logger


class MetadataBuilder:

    def build(
        self,
        dataframe,
        file_info,
        schema_hash,
        sheet_name=None
    ):
        """
        Add Bronze metadata columns.

        Parameters
        ----------
        dataframe : pandas.DataFrame

        file_info : dict

        schema_hash : str

        sheet_name : str | None
        """

        dataframe = dataframe.copy()

        dataframe.insert(
            0,
            "schema_hash",
            schema_hash
        )

        dataframe.insert(
            1,
            "source_file",
            file_info["filename"]
        )

        dataframe.insert(
            2,
            "source_path",
            file_info["path"]
        )

        dataframe.insert(
            3,
            "source_folder",
            file_info.get("source_folder", file_info["dataset"])
        )

        dataframe.insert(
            4,
            "dataset",
            file_info["dataset"]
        )

        dataframe.insert(
            5,
            "sheet_name",
            sheet_name if sheet_name else "default"
        )

        dataframe.insert(
            6,
            "load_timestamp",
            datetime.utcnow()
        )

        logger.info(
            f"Metadata added -> {file_info['filename']}"
        )

        return dataframe


metadata_builder = MetadataBuilder()
