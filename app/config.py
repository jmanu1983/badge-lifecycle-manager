"""Application configuration loaded from environment variables."""

import os

from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Central configuration object."""

    DB_DRIVER: str = os.getenv("DB_DRIVER", "{ODBC Driver 17 for SQL Server}")
    DB_SERVER: str = os.getenv("DB_SERVER", "localhost")
    DB_NAME: str = os.getenv("DB_NAME", "badge_manager")
    DB_USER: str = os.getenv("DB_USER", "")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "")
    DB_TRUSTED: bool = os.getenv("DB_TRUSTED_CONNECTION", "no").lower() in ("yes", "true", "1")

    # Badge defaults
    DEFAULT_VALIDITY_DAYS: int = int(os.getenv("DEFAULT_VALIDITY_DAYS", "365"))
    MAX_BADGES_PER_PERSON: int = int(os.getenv("MAX_BADGES_PER_PERSON", "3"))

    @property
    def database_url(self) -> str:
        """Build a pyodbc-compatible connection string for SQLAlchemy."""
        if self.DB_TRUSTED:
            params = (
                f"DRIVER={self.DB_DRIVER};"
                f"SERVER={self.DB_SERVER};"
                f"DATABASE={self.DB_NAME};"
                f"Trusted_Connection=yes;"
                f"TrustServerCertificate=yes;"
            )
        else:
            params = (
                f"DRIVER={self.DB_DRIVER};"
                f"SERVER={self.DB_SERVER};"
                f"DATABASE={self.DB_NAME};"
                f"UID={self.DB_USER};"
                f"PWD={self.DB_PASSWORD};"
                f"TrustServerCertificate=yes;"
            )
        from urllib.parse import quote_plus
        return f"mssql+pyodbc:///?odbc_connect={quote_plus(params)}"


settings = Settings()
