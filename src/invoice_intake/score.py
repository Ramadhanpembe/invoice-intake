import re
from decimal import Decimal

from rapidfuzz import fuzz


CENT = Decimal("0.01")
TEXT_FIELDS = [
    "invoice_number", "supplier_name", "customer_name", "currency", "document_type"
]

NUMBER_FIELDS = ["subtotal", "tax", "total"]


def normalize(s) -> str | None:
    return None if s is None else re.sub(r"[^a-z0-9]", "", str(s).lower())


def same_number(a, b) -> bool:
    if a is None or b is None:
        return a is None and b is None
    return abs(Decimal(str(a)) - Decimal(str(b))) <= CENT


def score_document(extracted: dict, truth: dict) -> dict[str, bool]:
    scores = {}

    for field in TEXT_FIELDS:
        scores[field] = normalize(extracted[field]) == normalize(truth[field])

    e, t = extracted.get("supplier_name") or "", truth.get("supplier_name") or ""
    # Do not lower the threshold here, you can rise it though😅
    scores["supplier_name_fuzzy"] = fuzz.ratio(e.lower(), t.lower()) >= 90

    for field in NUMBER_FIELDS:
        scores[field] = same_number(extracted[field], truth[field])

    scores["invoice_date"] = extracted["invoice_date"] == truth["invoice_date"]

    ex, tr = extracted.get("rows") or [], truth.get("rows") or []
    scores["rows_count"] = len(ex) == len(tr)
    scores["rows_amount"] = scores["rows_count"] and all(
        same_number(e["amount"], t["amount"]) for e, t in zip(ex, tr)
    )
    return scores


def fully_correct(scores: dict[str, bool]) -> bool:
    return all(val for key, val in scores.items() if not key.endswith("_fuzzy"))
