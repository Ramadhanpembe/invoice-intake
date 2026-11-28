# data

Synthetic invoices for testing the extractor, made by [scripts/invoice_generator.py](../scripts/invoice_generator.py).

- `docs/` has the invoice PDFs (`inv_001.pdf`, `inv_002.pdf`, ...)
- `truth/` has the matching JSON with the real values, same file names

4 of the 30 have a wrong total on purpose. The extractor should copy the printed total as it is, and the checks should flag it as `total_mismatch`. You can tell which ones from `_meta.total_is_wrong` in the truth file. `invoice-intake eval` uses this flag to count how many wrong totals the checks caught.

The current set was made from the project root with:

```bash
uv run python scripts/invoice_generator.py --count 30 --seed 100
```

The same seed always gives the same invoices, so this command rebuilds the set exactly. Use `--out` to write somewhere other than `data/`.
