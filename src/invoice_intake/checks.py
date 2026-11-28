"""
Take the extracted dict and pass through the validation rules. 
Returns a list of problems. An empty list means the check passed.
"""
from datetime import date
from decimal import Decimal

CENT = Decimal("0.01")
CURRENCIES = {"USD", "EUR", "TZS", "KES"}

REQUIRED_BY_TYPE = {
    "invoice": ["invoice_number", "invoice_date", "supplier_name",
                "customer_name", "currency", "subtotal", "total"],
    "receipt": ["invoice_date", "supplier_name", "currency", "total"],
}

REQUIRED_ROW_ITEMS = ["quantity", "unit_price", "amount"]


def d(val) -> Decimal:
    return Decimal(str(val))


def close(a, b) -> bool:
    return abs(d(a) - d(b)) <= CENT


def missing(fields: list, data: dict, idx: int | None = None) -> list[str]:
    problems = []
    for field in fields:
        if data.get(field) is None:
            problems.append(f"missing_{field}_row_{idx}" if idx else f"missing_{field}")
    return problems

            
def check_invoice(data: dict, today: date | None = None) -> list[str]:
    "Return problem codes. An empty list means the invoice passed."
    problems = []
    today = today or date.today()

    # Check for the missing fields
    required = REQUIRED_BY_TYPE.get(data.get("document_type"), REQUIRED_BY_TYPE["invoice"])
    problems += missing(required, data)

    rows = data.get("rows") or []
    for idx, row in enumerate(rows, start=1):
        qty, price, amount = row.get("quantity"), row.get("unit_price"), row.get("amount")
        # Check for a missing field on each line, exclude description
        if None in (qty, price, amount):
            problems += missing(REQUIRED_ROW_ITEMS, row, idx)
            # Necessary to allow the below calculation to run without errors
            continue    
    
        if not close(d(qty) * d(price), amount):
            problems.append(f"row_{idx}_amount_mismatch")

    subtotal, tax, total = data.get("subtotal"), data.get("tax"), data.get("total")
    # Check if subtotal + tax equals total
    if subtotal is not None and total is not None:
        if not close(d(subtotal) + d(tax or 0), total):
            problems.append("total_mismatch")
    # Check if sum of row amounts equal to subtotal
    rows_complete = all(r.get("amount") is not None for r in rows)
    if rows and subtotal is not None and rows_complete:
        if not close(sum(d(r.get("amount")) for r in rows), subtotal):
            problems.append("subtotal_mismatch")

    # Check for the date validity
    invoice_date = data.get("invoice_date")
    if invoice_date:
        try:
            parsed = date.fromisoformat(invoice_date)
            if parsed > today or parsed < date(2000, 1, 1):
                problems.append("bad_date")
        except ValueError:
            problems.append("bad_date")

    # Check for currency
    currency = data.get("currency")
    if currency and currency not in CURRENCIES:
        problems.append("unknown_currency")

    return problems
