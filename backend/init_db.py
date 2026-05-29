"""Initialize MySQL database and create tables."""

import pymysql

from app.config import get_settings
from app.database import Base, engine

settings = get_settings()


def create_database_if_not_exists():
    """Create the MySQL database if it doesn't exist."""
    connection = pymysql.connect(
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
        charset="utf8mb4",
    )
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{settings.DB_NAME}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        connection.commit()
        print(f"Database '{settings.DB_NAME}' is ready.")
    finally:
        connection.close()


def create_tables():
    """Create all ORM tables."""
    Base.metadata.create_all(bind=engine)
    print("All tables created successfully.")


if __name__ == "__main__":
    create_database_if_not_exists()
    create_tables()
