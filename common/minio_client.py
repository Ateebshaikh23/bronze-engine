"""
MinIO client.
"""

from minio import Minio

from config.config import Config
from common.logger import logger


class MinIOClient:

    def __init__(self):

        self.client = Minio(
            Config.MINIO_ENDPOINT,
            access_key=Config.MINIO_ACCESS_KEY,
            secret_key=Config.MINIO_SECRET_KEY,
            secure=Config.MINIO_SECURE
        )

        logger.info("Connected to MinIO.")

    def list_objects(self, prefix="", recursive=True):

        return self.client.list_objects(
            Config.MINIO_BUCKET,
            prefix=prefix,
            recursive=recursive
        )

    def stat_object(self, object_name):

        return self.client.stat_object(
            Config.MINIO_BUCKET,
            object_name
        )

    def download(self, object_name, destination):

        self.client.fget_object(
            Config.MINIO_BUCKET,
            object_name,
            destination
        )


minio_client = MinIOClient()