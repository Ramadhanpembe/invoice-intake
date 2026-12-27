from invoice_intake.review.forms import form_to_data, number

OLD = {
    "document_type": "invoice",
    "confidence": "low",
    "rows": [{
        "description": "Paper",
        "quantity": 6,
        "unit_price": 22.49,
        "amount": 179.84,
        "confidence": "low",
    }],
}


def test_number_parsing():
    assert number("1,899.64") == 1899.64
    assert number("6") == 6
    assert number("") is None
    assert number("12,5o") is None


def test_form_keeps_hidden_fields_and_row_count():
    form = {
        "total": "2241.58",
        "rows-1-quantity": "8",
        "rows-1-amount": "179.84",
        "rows-1-unit-price": "22.48",
        "rows-1-description": " Paper ",
    }
    data = form_to_data(form, OLD)
    assert data["document_type"] == "invoice"
    assert data["confidence"] == "low"
    assert data["rows"][0]["quantity"] == 8
    assert data["rows"][0]["description"] == "Paper"
    assert data["rows"][0]["confidence"] == "low"
    assert data["supplier_name"] is None


def test_original_data_is_not_changed():
    form_to_data({"rows-1-quantity": "99"}, OLD)
    assert OLD["rows"][0]["quantity"] == 6
    