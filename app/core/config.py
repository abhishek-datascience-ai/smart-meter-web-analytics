import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = os.getenv("DB_PORT", "5432")
    DB_NAME = os.getenv("DB_NAME", "smart_meter_db")
    DB_USER = os.getenv("DB_USER", "postgres")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    SOURCE_TABLE = os.getenv("SOURCE_TABLE", "smart_meter_readings")
    OUTPUT_RAW_FILE = os.getenv("OUTPUT_RAW_FILE", "data/raw/meter_interval_data_30d.csv")
    EXPORT_LAST_N_DAYS = int(os.getenv("EXPORT_LAST_N_DAYS", "30"))

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+psycopg2://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
        )


settings = Settings()