# 2026-12-04_prompt2_claude-haiku-5-5

| Field | Accuracy |
|---|---|
| invoice_number | 97% |
| supplier_name | 100% |
| customer_name | 95% |
| currency | 100% |
| document_type | 100% |
| supplier_name_fuzzy | 100% |
| subtotal | 100% |
| tax | 99% |
| total | 99% |
| invoice_date | 99% |
| rows_count | 100% |
| rows_amount | 99% |

| Variant | Fully correct |
|---|---|
| ambiguous_date | 4/4 |
| clean | 30/30 |
| discount | 4/4 |
| eu_format | 4/4 |
| long | 4/4 |
| missing_number | 4/4 |
| receipt | 4/4 |
| scan_heavy | 2/10 |
| scan_light | 10/10 |
| scan_medium | 10/10 |
| small_wrong_total | 4/4 |

- Documents: 88
- Fully correct: 80/88
- Expected flags raised: 23/24
- Misreads caught by checks: 3
- False alarms (correct document flagged): 0/88
- Auto-post (high confidence, no flags): 46/88, wrong: 0
- Sent to review: 42/88
- Average cost per document: $0.0009
- Average seconds per document: 3.7