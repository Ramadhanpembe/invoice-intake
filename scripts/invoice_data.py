import random
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

from data_vals import (CENT, ITEMS, SUPPLIERS, CUSTOMERS, TAX_RATES, CURRENCIES, DATE_FORMATS)


EXCHANGE_RATES = {
    "TZS": 2630,
    "KES": 129,
}

VARIANTS = [
    "long", "missing_number", "receipt", "eu_format",
    "ambiguous_date", "discount", "small_wrong_total",
]


def money(val) -> Decimal:
    """Round to 2 decimal places"""
    val = Decimal(str(val))
    return val.quantize(Decimal(CENT), rounding=ROUND_HALF_UP)


def items_price_mapper(items, currency):
    rate = EXCHANGE_RATES.get(currency, 1)
    return [(desc, low * rate, high * rate) for desc, low, high in items]


def make_invoice_data(
        rng: random.Random, number: int, 
        variant: str = "clean", prefix: str = "inv"
    ) -> dict:
    rows = []
    currency = rng.choice(CURRENCIES)

    if variant == "eu_format":
        currency = "EUR"

    items = items_price_mapper(ITEMS, currency)

    n_rows = rng.randint(35, 45) if variant == "long" else rng.randint(1, len(ITEMS))

    for _ in range(n_rows):
        description, low, high = rng.choice(items)
        # Random generate the quantity
        quantity = rng.randint(1, 10)
        unit_price = money(rng.uniform(low, high))

        rows.append(
            { 
                "description": description,
                "quantity": quantity,
                "unit_price": float(unit_price),
                "amount": float(money(unit_price * quantity)),
            }
        )

    if variant == "discount":
        before = money(sum(Decimal(str(r["amount"])) for r in rows))
        discount = money(before * Decimal("0.10"))
        rows.append({"description": "Discount 10%", "quantity": 1, 
                     "unit_price": -float(discount), "amount": -float(discount)})

    subtotal = money(sum(Decimal(str(row["amount"])) for row in rows))
    tax_rate = rng.choice(list(map(lambda x: Decimal(x), TAX_RATES)))
    tax = money(subtotal * tax_rate)
    total = subtotal + tax

    # Make calculation errors on some of the invoices sh that
    # the numbers do not add up, say about 1/5 of all generated invoices.
    total_is_wrong = rng.random() < 1 / 5 and variant == "clean"
    printed_total = total + money(rng.choice([5, 10, 50])) if total_is_wrong else total

    if variant == "small_wrong_total":
        total_is_wrong = True
        printed_total = total + money(rng.choice(["0.10", "1.00"]))

    invoice_date = date(2026, 1, 1) + timedelta(days=rng.randint(0, 310))

    data = { 
        # required keys as per the schema
        "invoice_number": f"INV_{rng.randint(1000, 9999)}",
        "invoice_date": invoice_date.isoformat(),
        "supplier_name": rng.choice(SUPPLIERS),
        "customer_name": rng.choice(CUSTOMERS),
        "currency": currency,
        "rows": rows,
        "subtotal": float(subtotal),
        "tax": float(tax),
        "total": float(printed_total),
        "document_type": "invoice",
        # keys for checks purposes
        "_meta": {
            "file": f"inv_{number:03d}.pdf",
            "tax_rate": float(tax_rate),
            "total_is_wrong": total_is_wrong,
            "correct_total": float(total),
            "date_format": rng.choice(DATE_FORMATS),
        }
    }

    meta = data["_meta"]
    meta["file"] = f"{prefix}_{number:03d}.pdf"
    meta["variant"] = variant
    meta["expected_checks"] = ["total_mismatch"] if total_is_wrong else []

    if variant == "missing_number":
        data["invoice_number"] = None
        meta["expected_checks"].append("missing_invoice_number")
    if variant == "receipt":
        data.update(invoice_number=None, customer_name=None, document_type="receipt")
    if variant == "ambiguous_date":
        d = date.fromisoformat(data["invoice_date"])
        day = rng.randint(1, 12)
        if day == d.month:
            day = day % 12 + 1
        data["invoice_date"] = d.replace(day=day).isoformat()
        meta["date_format"] = "%d/%m/%Y"

    return data
