"""
ZIP Handler

Extracts supported tabular files from ZIP archives and returns them as
Bronze datasets. Nested ZIP folders are preserved in sheet names so lineage
remains visible in PostgreSQL.
"""

import os
import shutil
import tempfile
import zipfile

import pandas as pd

from common.logger import logger
from common.minio_client import minio_client


class ZipHandler:

    SUPPORTED_EXTENSIONS = {
        "csv",
        "xlsx",
        "xls",
        "json"
    }

    ############################################################

    def read_csv(self, path, member_name):

        encodings = [
            "utf-8",
            "utf-8-sig",
            "cp1252",
            "latin1"
        ]

        for encoding in encodings:

            try:

                dataframe = pd.read_csv(
                    path,
                    encoding=encoding,
                    low_memory=False
                )

                return [
                    {
                        "sheet_name": member_name,
                        "dataframe": dataframe
                    }
                ]

            except UnicodeDecodeError:

                continue

        raise ValueError(
            f"Unable to decode CSV in ZIP: {member_name}"
        )

    ############################################################

    def read_excel(self, path, member_name):

        sheets = pd.read_excel(
            path,
            sheet_name=None
        )

        datasets = []

        for sheet_name, dataframe in sheets.items():

            datasets.append(
                {
                    "sheet_name": f"{member_name}::{sheet_name}",
                    "dataframe": dataframe
                }
            )

        return datasets

    ############################################################

    def read_json(self, path, member_name):

        dataframe = pd.read_json(path)

        return [
            {
                "sheet_name": member_name,
                "dataframe": dataframe
            }
        ]

    ############################################################

    def read_member(self, path, member_name):

        extension = (
            os.path.splitext(member_name)[1]
            .lower()
            .replace(".", "")
        )

        if extension == "csv":

            return self.read_csv(path, member_name)

        if extension in ("xlsx", "xls"):

            return self.read_excel(path, member_name)

        if extension == "json":

            return self.read_json(path, member_name)

        return []

    ############################################################

    def read(self, file_info):

        datasets = []

        try:

            with tempfile.TemporaryDirectory() as temp_dir:

                local_zip = os.path.join(
                    temp_dir,
                    file_info["filename"]
                )

                extract_dir = os.path.join(
                    temp_dir,
                    "extracted"
                )

                os.makedirs(
                    extract_dir,
                    exist_ok=True
                )

                minio_client.download(
                    file_info["path"],
                    local_zip
                )

                logger.info(
                    f"Downloaded ZIP : {file_info['filename']}"
                )

                with zipfile.ZipFile(local_zip) as archive:

                    members = [
                        member
                        for member in archive.namelist()
                        if not member.endswith("/")
                    ]

                    for member in members:

                        extension = (
                            os.path.splitext(member)[1]
                            .lower()
                            .replace(".", "")
                        )

                        if extension not in self.SUPPORTED_EXTENSIONS:

                            continue

                        normalized_member = os.path.normpath(member)

                        extract_root = os.path.abspath(extract_dir)

                        extracted_path = os.path.abspath(
                            os.path.join(
                                extract_dir,
                                normalized_member
                            )
                        )

                        if (
                            normalized_member.startswith("..")
                            or os.path.isabs(normalized_member)
                            or os.path.commonpath(
                                [
                                    extract_root,
                                    extracted_path
                                ]
                            ) != extract_root
                        ):

                            logger.warning(
                                f"Skipping unsafe ZIP member: "
                                f"{file_info['filename']} -> {member}"
                            )

                            continue

                        os.makedirs(
                            os.path.dirname(extracted_path),
                            exist_ok=True
                        )

                        with archive.open(member) as source:

                            with open(extracted_path, "wb") as target:

                                shutil.copyfileobj(
                                    source,
                                    target
                                )

                        try:

                            datasets.extend(
                                self.read_member(
                                    extracted_path,
                                    member
                                )
                            )

                        except Exception:

                            logger.exception(
                                f"ZIP member read error: "
                                f"{file_info['filename']} -> {member}"
                            )

                logger.info(
                    f"{file_info['filename']} -> "
                    f"{len(datasets)} ZIP dataset(s)"
                )

                return datasets

        except Exception:

            logger.exception(
                f"ZIP Read Error : {file_info['filename']}"
            )

            return []


zip_handler = ZipHandler()
