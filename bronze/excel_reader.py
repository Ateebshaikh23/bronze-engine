"""
Excel Reader

Downloads an Excel workbook from MinIO and returns
all worksheets in the Bronze Engine standard format.
"""

import os
import tempfile

import pandas as pd

from common.logger import logger
from common.minio_client import minio_client


class ExcelReader:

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

                sheets = pd.read_excel(
                    local_file,
                    sheet_name=None
                )

                logger.info(
                    f"{file_info['filename']} -> "
                    f"{len(sheets)} sheet(s)"
                )

                datasets = []

                for sheet_name, dataframe in sheets.items():

                    datasets.append(

                        {

                            "sheet_name": str(sheet_name),

                            "dataframe": dataframe

                        }

                    )

                return datasets

        except Exception:

            logger.exception(
                f"Excel Read Error : {file_info['filename']}"
            )

            return []


excel_reader = ExcelReader()