import io
import os
import pandas as pd
import psycopg2

DATABASE_URL = os.getenv("DATABASE_URL")


def get_conn():
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is not set.")
    return psycopg2.connect(DATABASE_URL)


def init_db():
    """Create the sessions table if it doesn't exist yet."""
    if not DATABASE_URL:
        return
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS anomai_sessions (
                    session_id TEXT PRIMARY KEY,
                    filename   TEXT NOT NULL,
                    csv_data   TEXT NOT NULL,
                    created_at TIMESTAMPTZ DEFAULT NOW()
                );
            """)
        conn.commit()


def save_session(session_id: str, filename: str, df: pd.DataFrame):
    """Persist an uploaded DataFrame to Neon PostgreSQL."""
    if not DATABASE_URL:
        return
    csv_text = df.to_csv(index=False)
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO anomai_sessions (session_id, filename, csv_data)
                VALUES (%s, %s, %s)
                ON CONFLICT (session_id)
                DO UPDATE SET filename = EXCLUDED.filename, csv_data = EXCLUDED.csv_data;
                """,
                (session_id, filename, csv_text),
            )
        conn.commit()


def load_session(session_id: str):
    """Reload a DataFrame from Neon PostgreSQL. Returns (df, filename) or (None, None)."""
    if not DATABASE_URL:
        return None, None
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT filename, csv_data FROM anomai_sessions WHERE session_id = %s;",
                (session_id,),
            )
            row = cur.fetchone()
    if not row:
        return None, None
    filename, csv_text = row
    df = pd.read_csv(io.StringIO(csv_text))
    return df, filename