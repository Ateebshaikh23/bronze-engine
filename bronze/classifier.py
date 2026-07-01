"""
Classifies files for the Bronze pipeline.
"""

from common.logger import logger


class Classifier:

    SUPPORTED = {
        "csv": "csv_reader",
        "xlsx": "excel_reader",
        "xls": "excel_reader",
        "json": "json_reader",
        "zip": "zip_handler"
    }

    METADATA_ONLY = {
        "pdf",
        "doc",
        "docx",
        "txt",
        "ppt",
        "pptx"
    }

    def classify(self, file_info):

        ext = file_info["extension"].lower()

        # -------------------------
        # Ingest supported files
        # -------------------------
        if ext in self.SUPPORTED:

            file_info["action"] = "INGEST"
            file_info["reader"] = self.SUPPORTED[ext]

        # -------------------------
        # Metadata only
        # -------------------------
        elif ext in self.METADATA_ONLY:

            file_info["action"] = "METADATA"
            file_info["reader"] = None

        # -------------------------
        # Unsupported
        # -------------------------
        else:

            file_info["action"] = "SKIP"
            file_info["reader"] = None

            logger.warning(
                f"Unsupported file : {file_info['filename']}"
            )

        return file_info


classifier = Classifier()
