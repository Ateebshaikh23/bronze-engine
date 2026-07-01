import hashlib
import re

import pandas as pd


def snake_case(name: str):

    name = name.strip().lower()

    name = re.sub(r"[ /()-]+", "_", name)

    name = re.sub(r"[^a-z0-9_]", "", name)

    name = re.sub(r"_+", "_", name)

    return name.strip("_")


def bronze_table_name(folder_name: str):

    table_name = folder_name.strip().lower()

    table_name = re.sub(r"[^a-z0-9]+", "_", table_name)

    table_name = re.sub(r"_+", "_", table_name)

    table_name = table_name.strip("_")

    if not table_name:

        table_name = "root"

    table_name = f"bronze_{table_name}"

    if len(table_name) <= 63:

        return table_name

    suffix = hashlib.sha1(
        folder_name.encode("utf-8")
    ).hexdigest()[:8]

    return f"{table_name[:54]}_{suffix}"


def normalize_columns(df):

    df.columns = [snake_case(col) for col in df.columns]

    return df


def postgres_type(dtype):

    if pd.api.types.is_integer_dtype(dtype):
        return "BIGINT"

    elif pd.api.types.is_float_dtype(dtype):
        return "DOUBLE PRECISION"

    elif pd.api.types.is_bool_dtype(dtype):
        return "BOOLEAN"

    elif pd.api.types.is_datetime64_any_dtype(dtype):
        return "TIMESTAMP"

    return "TEXT"


def file_checksum(file_path):

    sha = hashlib.sha256()

    with open(file_path, "rb") as f:

        while True:

            data = f.read(8192)

            if not data:
                break

            sha.update(data)

    return sha.hexdigest()
