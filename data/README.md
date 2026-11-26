# data

Sythetic invoices for testing the extractor, made by [scripts/invoice_generator.py](../scripts/invoice_generator.py).

- `docs/` has the invoice PDFs (`inv_001.pdf`, `inv_002.pdf`, ...)
- `truth/` has the matching JSON with the real values, same file names

Some invoices, about 1 in 5 have a wrong total on purpose, to check whether the extractor notices. You can tell which ones from `_meta.total_is_wrong` in the truth file.

To make more, run the generator from the project root:

```bash
uv run python scripts/invoice_generator.py --count 10 --seed 100
```

The same seed always gives the same invoices. Use `--out` to write somewhere other than `data/`.
