import os

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb


load_dotenv()
DATABASE_URL = os.environ["REVIEW_DATABASE_URL"]
TIMEZONE = os.environ.get("TIMEZONE", "UTC")


def connect():
    return psycopg.connect(DATABASE_URL, row_factory=dict_row, options=f"-c timezone={TIMEZONE}")


def open_items() -> list[dict]:
    with connect() as conn:
        return conn.execute(
            """
                SELECT 
                    r.id, 
                    r.reasons, 
                    r.created_at, 
                    d.file_name, 
                    d.sender,
                    r.data->>'supplier_name'    AS supplier,
                    r.data->>'total'            AS total,
                    r.data->>'currency'         AS currency
                FROM review_queue r
                JOIN documents d ON d.id = r.document_id
                WHERE r.state = 'open'
                ORDER BY r.created_at   
            """
        ).fetchall()


def get_item(item_id: int) -> dict | None:
    with connect() as conn:
        return conn.execute(
            """
                SELECT
                    r.id,
                    r.data,
                    r.reasons,
                    r.state,
                    r.note,
                    r.resolved_at,
                    r.created_at,
                    d.id            AS document_id,
                    d.file_name,
                    d.file_path,
                    d.sender
                FROM review_queue r
                JOIN documents d ON d.id = r.document_id
                WHERE r.id = %s
            """, 
            (item_id,),
        ).fetchone()


def close_item(item_id: int, state: str, note: str | None = None,
                data: dict | None = None) -> bool:
    with connect() as conn:
        row = conn.execute(
            """
                UPDATE review_queue
                SET state = %s,
                    note = %s,
                    data = COALESCE(%s, data),
                    resolved_at = now()
                WHERE id = %s AND state = 'open'
                RETURNING document_id
            """,
            (state, note, Jsonb(data) if data is not None else None, item_id),
        ).fetchone()
        if row is None:
            return False
        conn.execute(
            "UPDATE documents SET status = %s WHERE id = %s",
            (state, row["document_id"]),
        )
        return True
    