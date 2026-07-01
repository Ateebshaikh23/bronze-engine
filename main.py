"""
NZ Sports Bronze Engine
"""

from common.postgres import db
from common.logger import logger

from bronze.pipeline import pipeline


def main():

    print("=" * 60)
    print("NZ SPORTS BRONZE ENGINE")
    print("=" * 60)

    logger.info("Starting Bronze Engine...")

    db.connect()

    pipeline.run()

    logger.info("Bronze Engine Finished.")


if __name__ == "__main__":
    main()