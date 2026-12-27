from invoice_intake.review.labels import explain, problem_fields


def test_row_code_is_not_read_as_header_field():
    assert explain("missing_unit_price_row_2") == "Row 2 has no unit price."
    assert problem_fields(["missing_unit_price_row_2"]) == {"rows-2-unit_price"}


def test_missing_header_field():
    assert explain("missing_invoice_number") == "The invoice number is missing."
    assert problem_fields(["missing_invoice_number"]) == {"invoice_number"}


def test_row_mismatch_flags_three_cells():
    assert problem_fields(["row_4_amount_mismatch"]) == {
        "rows-4-quantity", "rows-4-unit_price", "rows-4-amount"
    }


def test_confidence_flags_no_fields():
    assert problem_fields(["confidence_low"]) == set()


def test_unknown_is_shown_as_is():
    assert explain("something_new") == "something_new"
