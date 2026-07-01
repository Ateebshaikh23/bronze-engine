"""
PostgreSQL connection manager.
"""

from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from config.config import Config
from common.logger import logger


class PostgreSQL:

    def __init__(self):

        self.connection_string = (
            f"postgresql+psycopg2://"
            f"{Config.POSTGRES_USER}:"
            f"{Config.POSTGRES_PASSWORD}@"
            f"{Config.POSTGRES_HOST}:"
            f"{Config.POSTGRES_PORT}/"
            f"{Config.POSTGRES_DATABASE}"
        )

        self.engine = None

    def connect(self):

        try:

            self.engine = create_engine(
                self.connection_string,
                pool_pre_ping=True
            )

            logger.info("Connected to PostgreSQL.")

        except SQLAlchemyError as e:

            logger.error(f"Connection failed : {e}")
            raise

    def execute(self, query):

        try:

            with self.engine.begin() as conn:

                conn.execute(text(query))

            logger.info("Query executed successfully.")

        except SQLAlchemyError as e:

            logger.error(e)
            raise

    def fetch(self, query):

        try:

            with self.engine.begin() as conn:

                result = conn.execute(text(query))

                return result.fetchall()

        except SQLAlchemyError as e:

            logger.error(e)
            raise

    def get_engine(self):

        return self.engine


db = PostgreSQL()