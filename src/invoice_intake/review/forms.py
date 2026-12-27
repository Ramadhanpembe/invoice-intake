TEXT_FIELDS = ("supplier_name", "customer_name", "invoice_number", "invoice_date", "currency")
NUMBER_FIELDS = ("subtotal", "tax", "total")
ROW_NUMBER_FIELDS = ("quantity", "unit_price", "amount")


def text(value: str | None) -> str | None:
    value = (value or "").strip()
    return value or None


def number(value: str | None) -> int | float | None:
    value = (value or "").replace(",", "").strip()
    if not value:
        return None
    try:
        n = float(value)
    except ValueError:
        return None
    return int(n) if n.is_integer() else n


def form_to_data(form, old: dict) -> dict:
    data = dict(old)
    for f in TEXT_FIELDS:
        data[f] = text(form.get(f))
    for f in NUMBER_FIELDS:
        data[f] = number(form.get(f))

    rows = []
    for i, old_row in enumerate(old.get("rows") or [], start=1):
        row = dict(old_row)
        row["description"] = text(form.get(f"rows-{i}-description"))
        for f in ROW_NUMBER_FIELDS:
            row[f] = number(form.get(f"rows-{i}-{f}"))
        rows.append(row)
    data["rows"] = rows
    return data
