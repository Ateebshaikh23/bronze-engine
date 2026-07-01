"""
Recursive Scanner
"""

import os

from common.logger import logger
from common.minio_client import minio_client
from config.config import Config


class Scanner:

    def __init__(self):

        self.files = []

    def scan(self):

        logger.info("Scanning MinIO bucket recursively...")

        self.files.clear()

        objects = minio_client.list_objects(recursive=True)

        skipped = 0

        for obj in objects:

            if obj.is_dir:
                continue

            path = obj.object_name

            parts = path.split("/")

            dataset = parts[0]

            # Skip completed datasets
            if dataset in Config.SKIP_DATASETS:

                skipped += 1
                continue

            folder = "/".join(parts[1:-1])

            source_folder = dataset

            if folder:

                source_folder = f"{dataset}/{folder}"

            filename = os.path.basename(path)

            extension = (
                os.path.splitext(filename)[1]
                .lower()
                .replace(".", "")
            )

            self.files.append(
                {
                    "dataset": dataset,
                    "folder": folder,
                    "source_folder": source_folder,
                    "filename": filename,
                    "extension": extension,
                    "size": obj.size,
                    "path": path,
                }
            )

        logger.info(f"Skipped {skipped} files.")
        logger.info(f"Discovered {len(self.files)} files.")

        return self.files


scanner = Scanner()
