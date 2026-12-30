import os

import httpx2
from dotenv import load_dotenv

load_dotenv()
URL = os.environ["POST_BILL_URL"]
API_KEY = os.environ["POST_BILL_API_KEY"]


class PostBillError(Exception):
    pass


def post_bill(document_id: int, data: dict) -> dict:
    try:
        response = httpx2.post(
            URL,
            json={"document_id": document_id, "data": data},
            headers={"X-Api-Key": API_KEY},
            timeout=60,
        )
    except httpx2.RequestError as e:
        raise PostBillError(f"Couldn't reach n8n: {e}") from e

    if response.status_code != 200:
        raise PostBillError(f"n8n answered {response.status_code}:{response.text[:200]}")
    return response.json()
    