import random
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

from data_vals import (CENT, ITEMS, SUPPLIERS, CUSTOMERS, TAX_RATES, CURRENCIES, DATE_FORMATS)


EXCHANGE_RATES = {
    "TZS": 2630,
    "KES": 129,
}


def money(val) -> Decimal:
    """Round to 2 decimal places"""
    val = Decimal(str(val))
    return val.quantize(Decimal(CENT), rounding=ROUND_HALF_UP)


def items_price_mapper(items, currency):
    rate = EXCHANGE_RATES.get(currency, 1)
    return [(desc, low * rate, high * rate) for desc, low, high in items]


def make_invoice_data(rng: random.Random, number: int) -> dict:
    rows = []
    len_items = len(ITEMS)
    currency = rng.choice(CURRENCIES)
    items = items_price_mapper(ITEMS, currency)

    for _ in range(rng.randint(1, len_items)):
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

    subtotal = money(sum(Decimal(str(row["amount"])) for row in rows))
    tax_rate = rng.choice(list(map(lambda x: Decimal(x), TAX_RATES)))
    tax = money(subtotal * tax_rate)
    total = subtotal + tax

    # Make calculation errors on some of the invoices sh that
    # the numbers do not add up, say about 1/5 of all generated invoices.
    total_is_wrong = rng.random() < 1 / 5
    printed_total = total + money(rng.choice([5, 10, 50])) if total_is_wrong else total

    invoice_date = date(year=2026, month=1, day=1) + timedelta(days=rng.randint(0, 310))

    return { 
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
