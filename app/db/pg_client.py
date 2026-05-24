import os
from typing import Any, Optional

try:
    import psycopg
    from psycopg import sql
    from psycopg.types.json import Json
except Exception:  # pragma: no cover
    psycopg = None
    sql = None
    Json = None

from app.core.config import settings


def get_connection():
    dsn = os.getenv("POSTGRES_DSN") or getattr(settings, "postgres_dsn", None)
    if not dsn:
        raise RuntimeError("POSTGRES_DSN not set; required for transactional job fetching")
    if not psycopg:
        raise RuntimeError("psycopg is not installed; install psycopg[binary]")
    return psycopg.connect(dsn)


def insert_row(table_name: str, payload: dict[str, Any], json_columns: set[str] | None = None) -> dict[str, Any]:
    """Insert a row directly through PostgreSQL and return the inserted record."""
    conn = get_connection()
    try:
        cleaned_payload = {key: value for key, value in payload.items() if value is not None}
        column_names = list(cleaned_payload.keys())
        values = []

        for column_name in column_names:
            value = cleaned_payload[column_name]
            if json_columns and column_name in json_columns and Json is not None:
                values.append(Json(value))
            else:
                values.append(value)

        if not column_names:
            raise ValueError(f"Cannot insert empty payload into {table_name}")

        query = sql.SQL("INSERT INTO {} ({}) VALUES ({}) RETURNING *").format(
            sql.Identifier(table_name),
            sql.SQL(", ").join(sql.Identifier(name) for name in column_names),
            sql.SQL(", ").join(sql.Placeholder() for _ in column_names),
        )

        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute(query, values)
                row = cur.fetchone()
                if row is None:
                    raise RuntimeError(f"Insert into {table_name} returned no row")
                columns = [desc.name for desc in cur.description]
                return {columns[index]: row[index] for index in range(len(columns))}
    finally:
        conn.close()


def fetch_one(query: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(query, params)
            row = cur.fetchone()
            if row is None:
                return None
            columns = [desc.name for desc in cur.description]
            return {columns[index]: row[index] for index in range(len(columns))}
    finally:
        conn.close()


def fetch_all(query: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(query, params)
            rows = cur.fetchall()
            columns = [desc.name for desc in cur.description]
            return [{columns[index]: row[index] for index in range(len(columns))} for row in rows]
    finally:
        conn.close()


def execute(query: str, params: tuple[Any, ...] = ()) -> None:
    conn = get_connection()
    try:
        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute(query, params)
    finally:
        conn.close()
