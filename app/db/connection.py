from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from app.core.config import settings


def get_engine():
    """
    Create and return a SQLAlchemy engine for PostgreSQL.
    """
    engine = create_engine(settings.database_url, pool_pre_ping=True)
    return engine


def test_connection():
    """
    Test PostgreSQL connectivity.
    Returns True if successful, otherwise raises exception.
    """
    try:
        engine = get_engine()
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        print("Database connection successful.")
        return True
    except SQLAlchemyError as e:
        print(f"Database connection failed: {e}")
        raise