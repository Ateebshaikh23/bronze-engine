"""
Central logging configuration for the Bronze Engine.
"""

import logging
import os
from datetime import datetime


class Logger:
    def __init__(self):

        os.makedirs("logs", exist_ok=True)

        log_file = os.path.join(
            "logs",
            f"bronze_engine_{datetime.now().strftime('%Y%m%d')}.log"
        )

        self.logger = logging.getLogger("BronzeEngine")

        if not self.logger.hasHandlers():

            self.logger.setLevel(logging.INFO)

            formatter = logging.Formatter(
                "%(asctime)s | %(levelname)s | %(message)s"
            )

            # File Handler
            file_handler = logging.FileHandler(
                log_file,
                encoding="utf-8"
            )
            file_handler.setLevel(logging.INFO)
            file_handler.setFormatter(formatter)

            # Console Handler
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.INFO)
            console_handler.setFormatter(formatter)

            self.logger.addHandler(file_handler)
            self.logger.addHandler(console_handler)

    def get_logger(self):
        return self.logger


logger = Logger().get_logger()