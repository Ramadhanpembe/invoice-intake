# invoice-intake

Reads invoice PDFs with Claude and turns them into JSON that matches `schema/invoice.schema.json`. Each run also reports token usage, cost in USD and how long the call took.

## Setup

Needs Python 3.14 and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
cp .env.example .env   # then add your ANTHROPIC_API_KEY
```

## Usage

Extract one invoice:

```bash
uv run invoice-intake extract data/docs/inv_001.pdf
```

Use `--model` to try a different Claude model. The prompts live in `prompts/` and the output schema in `schema/`.

To make test invoices, see [data/README.md](data/README.md).

## Checks

After extraction, [checks.py](src/invoice_intake/checks.py) runs the result through some basic rules and returns a list of problem codes. An empty list means the invoice passed.

- `missing_<field>` when a required field is empty, or `missing_<field>_row_<n>` for a line item
- `row_<n>_amount_mismatch` when quantity times unit price doesn't match the row amount
- `subtotal_mismatch` when the rows don't add up to the subtotal
- `total_mismatch` when subtotal plus tax doesn't equal the total
- `bad_date` when the date can't be parsed, is in the future or is before 2000
- `unknown_currency` for anything other than USD, EUR, TZS or KES

Amounts are compared to the cent.

## Evaluation

Run every invoice in `data/docs/` through the extractor and score it against `data/truth/`:

```bash
uv run invoice-intake eval --model claude-sonnet-5-5
```

Each run writes one JSON file per invoice and a `summary.md` to `eval/runs/<date>_<model>/`. The summary has per-field accuracy, how many invoices were fully correct, how many of the deliberately wrong totals were caught, false alarms on good invoices, and average cost and time per document.

Use `--limit 5` to try only the first few invoices. If a run stops partway, pass the same folder name to `--run-name` and it will skip the invoices it already did.

## Results

On the 30 test invoices (run on 2026-11-28), all three models got every field right, caught all 4 wrong totals and raised no false alarms on the other 26. They differ on cost and speed:

| Model | Cost per invoice | Seconds per invoice |
|---|---|---|
| claude-haiku-5-5 | $0.0007 | 3.3 |
| claude-sonnet-5-5 | $0.0138 | 3.8 |
| claude-opus-5-5 | $0.0255 | 4.2 |

The test invoices are synthetic and clean, so treat these as a baseline. Real scanned invoices will be harder.

## Tests

```bash
uv run pytest
```
