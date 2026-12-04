# 2026-12-04_scans_claude-sonnet-5-5

| Field | Accuracy |
|---|---|
| invoice_number | 100% |
| supplier_name | 100% |
| customer_name | 97% |
| currency | 100% |
| document_type | 100% |
| supplier_name_fuzzy | 100% |
| subtotal | 100% |
| tax | 100% |
| total | 99% |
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
| scan_heavy | 6/10 |
| scan_light | 10/10 |
| scan_medium | 10/10 |
| small_wrong_total | 4/4 |

- Documents: 88
- Fully correct: 84/88
- Expected flags raised: 23/24
- False alarms: 0/88
- Average cost per document: $0.0149
- Average seconds per document: 4.2