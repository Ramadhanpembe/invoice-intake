import re

FIELD_LABELS = {
    "invoice_number": "invoice number",
    "invoice_date": "date",
    "supplier_name": "supplier",
    "customer_name": "customer",
    "unit_price": "unit price",
}

FIXED = {
    "total_mismatch": "Subtotal plus tax doesn't equal the total.",
    "subtotal_mismatch": "The row amounts don't add up to the subtotal.",
    "bad_date": "The date isn't valid, is in the future, or is before 2000.",
    "unknown_currency": "The currency isn't one we post (USD, EUR, TZS, KES).",
    "confidence_medium": "Claude was only fairly sure of what it read.",
    "confidence_low": "Claude was unsure of what it read. Check every value.",
}

FIXED_FIELDS = {
    "total_mismatch": {"subtotal", "tax", "total"},
    "subtotal_mismatch": {"subtotal"},
    "bad_date": {"invoice_date"},
    "unknown_currency": {"currency"}
}

ROW_MISSING = re.compile(r"missing_(\w+)_row_(\d+)")
MISSING = re.compile(r"missing_(\w+)")
ROW_MISMATCH = re.compile(r"row_(\d+)_amount_mismatch")


def label(field: str) -> str:
    return FIELD_LABELS.get(field, field.replace("_", " "))


def explain(code: str) -> str:
    if code in FIXED:
        return FIXED[code]
    if m := ROW_MISSING.fullmatch(code):
        return f"Row {m[2]} has no {label(m[1])}."
    if m := MISSING.fullmatch(code):
        return f"The {label(m[1])} is missing."
    if m := ROW_MISMATCH.fullmatch(code):
        return f"Row {m[1]}: quantity times unit price doesn't equal the amount."
    return code


def problem_fields(codes: list[str]) -> set[str]:
    names = set()
    for code in codes:
        if code in FIXED_FIELDS:
            names |= FIXED_FIELDS[code]
        elif m := ROW_MISSING.fullmatch(code):
            names.add(f"rows-{m[2]}-{m[1]}")
        elif m := MISSING.fullmatch(code):
            names.add(m[1])
        elif m := ROW_MISMATCH.fullmatch(code):
            names |= {f"rows-{m[1]}-{f}" for f in ("quantity", "unit_price", "amount")}
    return names
