"""
Checksum Generator

Generates SHA256 checksum for every file.
"""

import hashlib
import os
import tempfile

from common.logger import logger
from common.minio_client import minio_client


class Checksum:

    def generate(self, file_info):
        """
        Generate SHA256 checksum for a MinIO object.
        """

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

                sha256 = hashlib.sha256()

                with open(local_file, "rb") as file:

                    while True:

                        chunk = file.read(1024 * 1024)

                        if not chunk:
                            break

                        sha256.update(chunk)

                checksum = sha256.hexdigest()

                logger.info(
                    f"Checksum generated : {file_info['filename']}"
                )

                return checksum

        except Exception as e:

            logger.error(e)

            raise


checksum = Checksum()