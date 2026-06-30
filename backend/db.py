import json
import os
from contextlib import contextmanager
from typing import Any

import psycopg2
from psycopg2.extras import Json, RealDictCursor


class DatabaseError(Exception):
    def __init__(self, message: str, error_code: str = "DATABASE_ERROR"):
        super().__init__(message)
        self.error_code = error_code


def _database_url() -> str:
    url = os.getenv("DATABASE_URL")
    if not url:
        raise DatabaseError(
            "DATABASE_URL is not set. Copy backend/.env.example to .env and add your connection string.",
            "DATABASE_URL_MISSING",
        )
    return url


@contextmanager
def get_cursor():
    conn = psycopg2.connect(_database_url())
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            yield cur
            conn.commit()
    except DatabaseError:
        conn.rollback()
        raise
    except Exception as e:
        conn.rollback()
        raise DatabaseError(str(e)) from e
    finally:
        conn.close()


def init_db() -> None:
    with get_cursor() as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                email VARCHAR(255) UNIQUE NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS analyses (
                id UUID PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                project_id VARCHAR(255) NOT NULL,
                resources_scanned INTEGER NOT NULL DEFAULT 0,
                issues_found INTEGER NOT NULL DEFAULT 0,
                estimated_savings TEXT,
                analysis_result JSONB,
                status VARCHAR(50) NOT NULL DEFAULT 'pending',
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
            """
        )


def create_user(email: str, password_hash: str) -> dict[str, Any]:
    with get_cursor() as cur:
        cur.execute(
            """
            INSERT INTO users (email, password_hash)
            VALUES (%s, %s)
            RETURNING id, email, created_at
            """,
            (email, password_hash),
        )
        return dict(cur.fetchone())


def get_user_by_email(email: str) -> dict[str, Any] | None:
    with get_cursor() as cur:
        cur.execute(
            "SELECT id, email, password_hash, created_at FROM users WHERE email = %s",
            (email,),
        )
        row = cur.fetchone()
        return dict(row) if row else None


def save_analysis(
    analysis_id: str,
    user_id: int,
    project_id: str,
    resources_scanned: int,
    issues_found: int,
    estimated_savings: str,
    analysis_result: dict[str, Any],
    status: str = "complete",
) -> dict[str, Any]:
    with get_cursor() as cur:
        cur.execute(
            """
            INSERT INTO analyses (
                id, user_id, project_id, resources_scanned, issues_found,
                estimated_savings, analysis_result, status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id, user_id, project_id, resources_scanned, issues_found,
                      estimated_savings, analysis_result, status, created_at
            """,
            (
                analysis_id,
                user_id,
                project_id,
                resources_scanned,
                issues_found,
                estimated_savings,
                Json(analysis_result),
                status,
            ),
        )
        row = dict(cur.fetchone())
        if isinstance(row.get("analysis_result"), str):
            row["analysis_result"] = json.loads(row["analysis_result"])
        return row


def get_analyses_for_user(user_id: int) -> list[dict[str, Any]]:
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT id, user_id, project_id, resources_scanned, issues_found,
                   estimated_savings, analysis_result, status, created_at
            FROM analyses
            WHERE user_id = %s
            ORDER BY created_at DESC
            """,
            (user_id,),
        )
        rows = []
        for row in cur.fetchall():
            item = dict(row)
            item["id"] = str(item["id"])
            if isinstance(item.get("analysis_result"), str):
                item["analysis_result"] = json.loads(item["analysis_result"])
            rows.append(item)
        return rows
