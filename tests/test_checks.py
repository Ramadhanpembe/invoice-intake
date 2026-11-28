import copy
from datetime import date

import pytest

from invoice_intake.checks import check_invoice

TODAY = date(2026, 11, 27)


@pytest.fixture
def good():
    return {
        "invoice_number":   "INV_1001",
        "invoice_date":     "2026-03-04",
        "supplier_name":    "Nyota Tech Limited",
        "customer_name":    "A&D Logistics",
        "currency":         "USD",
        "rows": [
            { "description": "Toner", "quantity": 2, "unit_price": 10.00, "amount": 20.00, "confidence": "high", },
            { "description": "Paper", "quantity": 1, "unit_price": 5.50, "amount": 5.50, "confidence": "high", },
        ],
        "subtotal":         25.50,
        "tax":              4.59,
        "total":            30.09,
        "document_type":    "invoice",
        "confidence":       "high",
    }


def broken(inv, **kwargs):
    inv = copy.deepcopy(inv)
    inv.update(kwargs)
    return inv


def broken_row(inv, idx, **kwargs):
    inv = copy.deepcopy(inv)
    inv["rows"][idx - 1].update(kwargs)
    return inv


def test_clean_invoice_passes(good):
    assert check_invoice(good, TODAY) == []


def test_null_tax_counts_as_zero(good):
    assert check_invoice(broken(good, tax=None, total=25.50), TODAY) == []


def test_receipt_with_null_customer_and_number(good):
    receipt = broken(good, document_type="receipt", invoice_number=None, customer_name=None)
    assert check_invoice(receipt, TODAY) == []


def test_invoice_with_null_customer_and_number(good):
    problems = check_invoice(broken(good, invoice_number=None, customer_name=None), TODAY)
    assert "missing_invoice_number" in problems
    assert "missing_customer_name" in problems
    

def test_missing_amount(good):
    assert (
        "missing_amount_row_1" in 
        check_invoice(broken_row(good, 1, amount=None), TODAY)
    )


def test_missing_quantity(good):
    assert (
        "missing_quantity_row_1" in 
        check_invoice(broken_row(good, 1, quantity=None), TODAY)
    )


def test_missing_unit_price(good):
    assert (
        "missing_unit_price_row_1" in
        check_invoice(broken_row(good, 1, unit_price=None), TODAY)
    )


def test_amount_mismatch(good):
    assert (
        "row_1_amount_mismatch" in 
        check_invoice(broken_row(good, 1, amount=21), TODAY)
    )


def test_missing_invoice_number(good):
    assert (
        "missing_invoice_number" in 
        check_invoice(broken(good, invoice_number=None), TODAY)
    )

    
def test_missing_invoice_date(good):
    assert (
        "missing_invoice_date" in 
        check_invoice(broken(good, invoice_date=None), TODAY)
    )


def test_missing_supplier_name(good):
    assert (
        "missing_supplier_name" in 
        check_invoice(broken(good, supplier_name=None), TODAY)
    )


def test_missing_customer_name(good):
    assert (
        "missing_customer_name" in 
        check_invoice(broken(good, customer_name=None), TODAY)
    )


def test_missing_currency(good):
    assert (
        "missing_currency" in 
        check_invoice(broken(good, currency=None), TODAY)
    )


def test_missing_subtotal(good):
    assert (
        "missing_subtotal" in 
        check_invoice(broken(good, subtotal=None), TODAY)
    )


def test_missing_total(good):
    assert (
        "missing_total" in 
        check_invoice(broken(good, total=None), TODAY)
    )


def test_subtotal_mismatch(good):
    assert (
        "subtotal_mismatch" in 
        check_invoice(broken(good, subtotal=26.00), TODAY)
    )


def test_total_mismatch(good):
    assert (
        "total_mismatch" in 
        check_invoice(broken(good, total=31.00), TODAY)
    )


def test_future_date(good):
    assert (
        "bad_date" in 
        check_invoice(broken(good, invoice_date="2027-01-01"), TODAY)
    )


def test_unparseable_date(good):
    assert (
        "bad_date" in 
        check_invoice(broken(good, invoice_date="04/03/2026"), TODAY)
    )


def test_unknown_currency(good):
    assert (
        "unknown_currency" in 
        check_invoice(broken(good, currency="XYZ"), TODAY)
    )


def test_float_is_not_a_false_alarm(good):
    inv = copy.deepcopy(good)
    inv["rows"] = [{ "description": "x", "quantity": 3, "unit_price": 0.1, "amount": 0.3, "confidence": "high" }]
    inv.update(subtotal=0.3, tax=0, total=0.3)
    assert check_invoice(inv, TODAY) == []
