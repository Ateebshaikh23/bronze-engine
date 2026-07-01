"""
CSV Reader

Downloads a CSV file from MinIO and returns
datasets in the Bronze Engine standard format.
"""

import os
import tempfile

import pandas as pd

from common.logger import logger
from common.minio_client import minio_client


class CSVReader:

    def __init__(self):
        pass

    ############################################################

    def read(self, file_info):

        try:

            with tempfile.TemporaryDirectory() as temp_dir:

                local_file = os.path.join(
                    temp_dir,
                    file_info["filename"]
                )

                minio_client.download(
                    file_info["path"],
                    local_file
                )

                logger.info(
                    f"Downloaded : {file_info['filename']}"
                )

                encodings = [

                    "utf-8",

                    "utf-8-sig",

                    "cp1252",

                    "latin1"

                ]

                dataframe = None

                for encoding in encodings:

                    try:

                        dataframe = pd.read_csv(

                            local_file,

                            encoding=encoding,

                            low_memory=False

                        )

                        logger.info(
                            f"{file_info['filename']} -> "
                            f"{len(dataframe)} rows "
                            f"({encoding})"
                        )

                        break

                    except UnicodeDecodeError:

                        continue

                if dataframe is None:

                    raise ValueError(
                        "Unable to decode CSV."
                    )

                return [

                    {

                        "sheet_name": "default",

                        "dataframe": dataframe

                    }

                ]

        except Exception as e:

            logger.exception(

                f"CSV Read Error : {file_info['filename']}"

            )

            return []


csv_reader = CSVReader()