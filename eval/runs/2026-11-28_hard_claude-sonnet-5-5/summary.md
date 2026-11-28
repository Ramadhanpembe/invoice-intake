# 2026-11-28_hard_claude-sonnet-5-5

| Field | Accuracy |
|---|---|
| invoice_number | 100% |
| supplier_name | 100% |
| customer_name | 100% |
| currency | 100% |
| document_type | 100% |
| supplier_name_fuzzy | 100% |
| subtotal | 100% |
| tax | 100% |
| total | 100% |
| invoice_date | 100% |
| rows_count | 100% |
| rows_amount | 100% |

| Variant | Fully correct |
|---|---|
| ambiguous_date | 4/4 |
| clean | 30/30 |
| discount | 4/4 |
| eu_format | 4/4 |
| long | 4/4 |
| missing_number | 4/4 |
| receipt | 4/4 |
| small_wrong_total | 4/4 |

- Documents: 58
- Fully correct: 58/58
- Expected flags raised: 12/12
- False alarms: 0/58
- Average cost per document: $0.0156
- Average seconds per document: 4.4