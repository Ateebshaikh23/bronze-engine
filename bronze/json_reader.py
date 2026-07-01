"""
JSON Reader

Downloads a JSON file from MinIO and returns
datasets in the Bronze Engine standard format.
"""

import os
import tempfile

import pandas as pd

from common.logger import logger
from common.minio_client import minio_client


class JsonReader:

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

                dataframe = pd.read_json(local_file)

                logger.info(
                    f"{file_info['filename']} -> {len(dataframe)} rows"
                )

                return [
                    {
                        "sheet_name": "default",
                        "dataframe": dataframe
                    }
                ]

        except Exception:

            logger.exception(
                f"JSON Read Error : {file_info['filename']}"
            )

            return []


json_reader = JsonReader()