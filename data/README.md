# data

Synthetic invoices and receipts for testing the extractor, made by [scripts/invoice_generator.py](../scripts/invoice_generator.py) and [scripts/make_scans.py](../scripts/make_scans.py).

- `docs/` has the PDFs and scanned JPEGs
- `truth/` has the matching JSON with the real values, same file names

There are three sets.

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

## Scan set: `scan_001` to `scan_030`

30 JPEGs made from 10 single-page PDFs above (`inv_001`, `inv_002`, `inv_004`, `inv_011` and `hard_002` to `hard_007`), each at three levels:

| Files | Level | What's done to the page |
|---|---|---|
| `scan_001` to `scan_010` | `scan_light` | Tilt up to 1 degree, slight blur and grain, JPEG quality 60 |
| `scan_011` to `scan_020` | `scan_medium` | Tilt up to 2 degrees, resolution cut by 1.5x, more blur and grain, quality 35 |
| `scan_021` to `scan_030` | `scan_heavy` | Tilt up to 3.5 degrees, resolution cut by 2.2x, strong blur, low contrast, quality 20 |

The truth for each scan is copied from its source PDF, since only the image quality changes. Two-page invoices are left out because each scan is a single image. Make the PDFs first, then:

```bash
uv run python scripts/make_scans.py
```

## The `_meta` block

Each truth file has a `_meta` block that the scorer ignores. It records how the document was made:

- `variant`: which test it is (`clean` files made before this key existed are treated as clean)
- `source` and `source_variant`, on scans only: the PDF it was made from and that PDF's variant
- `total_is_wrong` and `correct_total`
- `expected_checks`: the problem codes the checks should raise for this document, for example `["missing_invoice_number"]`. `invoice-intake eval` compares these with what the checks actually raised.

Across all three sets (88 documents), 17 have a wrong total and 24 should raise at least one flag.

The same seed always gives the same documents, so the commands above rebuild each set exactly (the scans use seed 300 by default). Use `--out` to write somewhere other than `data/`.
