import copy

import pytest

from invoice_intake.score import fully_correct, score_document


@pytest.fixture
def truth():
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
        "_meta":            { "total_is_wrong": False }
    }


def changed(doc, **kwargs):
    doc = copy.deepcopy(doc)
    doc.update(kwargs)
    return doc


def failed(scores):
    return {key for key, ok in scores.items() if not ok}


def test_identical_scores_all_true(truth):
    scores = score_document(copy.deepcopy(truth), truth)
    assert failed(scores) == set()
    assert fully_correct(scores)


def test_meta_and_confidence_are_not_scored(truth):
    extracted = changed(truth, confidence="low")
    scores = score_document(extracted, truth)
    assert not any(key.startswith("_") or key == "confidence" for key in scores)


def test_changed_total_fails_only_total(truth):
    scores = score_document(changed(truth, total=31.00), truth)
    assert failed(scores) == {"total"}
    assert not fully_correct(scores)


def test_amount_within_one_cent_matches(truth):
    assert score_document(changed(truth, total=30.10), truth)["total"]
    assert not score_document(changed(truth, total=30.11), truth)["total"]


def test_text_is_normalized(truth):
    scores = score_document(changed(truth, invoice_number="inv-1001"), truth)
    assert scores["invoice_number"]


def test_supplier_typo_fails_but_passes_fuzzy(truth):
    scores = score_document(changed(truth, supplier_name="Nyota Tech Limted"), truth)
    assert not scores["supplier_name"]
    assert scores["supplier_name_fuzzy"]
    assert not fully_correct(scores)


def test_wrong_supplier_fails_both(truth):
    scores = score_document(changed(truth, supplier_name="A&D Logistics"), truth)
    assert not scores["supplier_name"]
    assert not scores["supplier_name_fuzzy"]


def test_null_supplier_does_not_crash(truth):
    scores = score_document(changed(truth, supplier_name=None), truth)
    assert not scores["supplier_name"]
    assert not scores["supplier_name_fuzzy"]


def test_both_null_counts_as_match(truth):
    doc = changed(truth, invoice_number=None)
    assert score_document(copy.deepcopy(doc), doc)["invoice_number"]


def test_null_when_truth_has_value_fails(truth):
    scores = score_document(changed(truth, tax=None), truth)
    assert failed(scores) == {"tax"}


def test_missing_row_fails_count_and_amounts(truth):
    extracted = copy.deepcopy(truth)
    extracted["rows"].pop()
    scores = score_document(extracted, truth)
    assert not scores["rows_count"]
    assert not scores["rows_amount"]


def test_wrong_amount_fails_only_rows_amount(truth):
    extracted = copy.deepcopy(truth)
    extracted["rows"][1]["amount"] = 6.00
    assert failed(score_document(extracted, truth)) == {"rows_amount"}


def test_wrong_date_fails(truth):
    scores = score_document(changed(truth, invoice_date="2026-04-03"), truth)
    assert failed(scores) == {"invoice_date"}
