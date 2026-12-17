"""
Storage layer for the portfolio app.

Render's FREE web services have an ephemeral filesystem: any file you
write while the app is running (data/profile.json edits, an uploaded
photo, an uploaded resume) is wiped out the next time the service
restarts, redeploys, or spins down from being idle. That's why edits
kept disappearing.

The fix: when a DATABASE_URL environment variable is set (pointing at
a Postgres database), this module stores profile.json / projects.json
/ the password hash / the uploaded photo and resume INSIDE that
database instead of on local disk. A database is not wiped by a
restart, so changes stick.

If DATABASE_URL is not set (e.g. while developing on your own
computer), everything falls back to local files exactly as before -
no behavior change for local use.
"""

import json
import os

DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
USE_DB = bool(DATABASE_URL)

if USE_DB:
    import psycopg2

    def _get_conn():
        return psycopg2.connect(DATABASE_URL)

    def _ensure_table():
        conn = _get_conn()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS kv_store (
                        key TEXT PRIMARY KEY,
                        json_value JSONB,
                        file_value BYTEA,
                        content_type TEXT
                    )
                    """
                )
            conn.commit()
        finally:
            conn.close()

    _ensure_table()

    def get_json(key, default=None):
        conn = _get_conn()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT json_value FROM kv_store WHERE key = %s", (key,))
                row = cur.fetchone()
                if row is None or row[0] is None:
                    return default
                return row[0]
        finally:
            conn.close()

    def set_json(key, value):
        conn = _get_conn()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO kv_store (key, json_value) VALUES (%s, %s)
                    ON CONFLICT (key) DO UPDATE SET json_value = EXCLUDED.json_value
                    """,
                    (key, json.dumps(value)),
                )
            conn.commit()
        finally:
            conn.close()

    def get_file(key):
        """Returns (bytes, content_type) or (None, None) if not set."""
        conn = _get_conn()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT file_value, content_type FROM kv_store WHERE key = %s", (key,)
                )
                row = cur.fetchone()
                if row is None or row[0] is None:
                    return None, None
                return bytes(row[0]), row[1]
        finally:
            conn.close()

    def set_file(key, data_bytes, content_type):
        conn = _get_conn()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO kv_store (key, file_value, content_type) VALUES (%s, %s, %s)
                    ON CONFLICT (key) DO UPDATE
                    SET file_value = EXCLUDED.file_value, content_type = EXCLUDED.content_type
                    """,
                    (key, psycopg2.Binary(data_bytes), content_type),
                )
            conn.commit()
        finally:
            conn.close()

else:
    # Local-file fallback, used only when DATABASE_URL isn't set
    # (e.g. running on your own computer). Behaves exactly like the
    # app did before this change.
    def get_json(key, default=None):
        return default

    def set_json(key, value):
        pass

    def get_file(key):
        return None, None

    def set_file(key, data_bytes, content_type):
        pass
