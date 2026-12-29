import os
from pathlib import Path

import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


def get_connection():
    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        raise ValueError("DATABASE_URL is missing")

    return psycopg.connect(
        database_url,
        row_factory=dict_row,
        connect_timeout=10
    )


def initialize_database():
    schema_path = BASE_DIR / "database" / "schema.sql"

    schema = schema_path.read_text(encoding="utf-8")

    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(schema)

    print("PostgreSQL schema initialized successfully!")


if __name__ == "__main__":
    initialize_database()
