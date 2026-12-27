import os

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row


load_dotenv()
DATABASE_URL = os.environ["REVIEW_DATABASE_URL"]


def connect():
    return psycopg.connect(DATABASE_URL, row_factory=dict_row)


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
    