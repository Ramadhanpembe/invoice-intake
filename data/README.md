# data

Synthetic invoices and receipts for testing the extractor, made by [scripts/invoice_generator.py](../scripts/invoice_generator.py).

- `docs/` has the PDFs
- `truth/` has the matching JSON with the real values, same file names

There are two sets.

## Clean set: `inv_001` to `inv_030`

30 single-page invoices with random suppliers, items, currencies, tax rates and date formats. 4 of them have a wrong total on purpose. The extractor should copy the printed total as it is, and the checks should flag it as `total_mismatch`.

```bash
uv run python scripts/invoice_generator.py --count 30 --seed 100
```

## Hard set: `hard_001` to `hard_028`

28 documents, 4 of each variant, in this order:

| Variant | What it tests |
|---|---|
| `long` | 35 to 45 rows over two pages, header repeated on page 2 |
| `missing_number` | No invoice number printed. The model should return `null`, not make one up |
| `receipt` | Labelled RECEIPT, with no invoice number and no customer |
| `eu_format` | EUR amounts printed as `1.234,56` |
| `ambiguous_date` | Dates like `03/04/2026`, which should be read as day/month |
| `discount` | A negative "Discount 10%" row |
| `small_wrong_total` | Total off by only 0.10 or 1.00 |

Each hard document tests one thing, so only the `small_wrong_total` ones have a wrong total.

```bash
uv run python scripts/invoice_generator.py --hard --count 28 --seed 200
```

## The `_meta` block

Each truth file has a `_meta` block that the scorer ignores. It records how the document was made:

- `variant`: which test it is (`clean` files made before this key existed are treated as clean)
- `total_is_wrong` and `correct_total`
- `expected_checks`: the problem codes the checks should raise for this document, for example `["missing_invoice_number"]`. `invoice-intake eval` compares these with what the checks actually raised.

Across both sets, 8 documents have a wrong total and 12 should raise at least one flag.

The same seed always gives the same documents, so the commands above rebuild each set exactly. Use `--out` to write somewhere other than `data/`.
