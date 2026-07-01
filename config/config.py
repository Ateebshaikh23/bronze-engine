import os
import yaml
from dotenv import load_dotenv

load_dotenv()


class Config:

    # PostgreSQL
    POSTGRES_HOST = os.getenv("POSTGRES_HOST")
    POSTGRES_PORT = os.getenv("POSTGRES_PORT")
    POSTGRES_DATABASE = os.getenv("POSTGRES_DATABASE")
    POSTGRES_USER = os.getenv("POSTGRES_USER")
    POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD")

    # MinIO
    MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT")
    MINIO_ACCESS_KEY = os.getenv("MINIO_ACCESS_KEY")
    MINIO_SECRET_KEY = os.getenv("MINIO_SECRET_KEY")
    MINIO_BUCKET = os.getenv("MINIO_BUCKET")
    MINIO_SECURE = os.getenv("MINIO_SECURE") == "True"

    # Settings
    with open("config/settings.yaml", "r") as f:
        SETTINGS = yaml.safe_load(f)

    SKIP_DATASETS = SETTINGS["skip_datasets"]
    SUPPORTED_EXTENSIONS = SETTINGS["supported_extensions"]
    METADATA_ONLY = SETTINGS["metadata_only"]