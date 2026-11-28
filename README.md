# invoice-intake

Reads invoice and receipt PDFs with Claude and turns them into JSON that matches `schema/invoice.schema.json`. Each run also reports token usage, cost in USD and how long the call took.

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

After extraction, [checks.py](src/invoice_intake/checks.py) runs the result through some basic rules and returns a list of problem codes. An empty list means the document passed.

- `missing_<field>` when a required field is empty, or `missing_<field>_row_<n>` for a line item
- `row_<n>_amount_mismatch` when quantity times unit price doesn't match the row amount
- `subtotal_mismatch` when the rows don't add up to the subtotal
- `total_mismatch` when subtotal plus tax doesn't equal the total
- `bad_date` when the date can't be parsed, is in the future or is before 2000
- `unknown_currency` for anything other than USD, EUR, TZS or KES

Required fields depend on the document type. An invoice needs a number, date, supplier, customer, currency, subtotal and total. A receipt only needs a date, supplier, currency and total, since receipts usually have no invoice number or customer. Unknown types get the invoice rules.

Amounts are compared to the cent.

## Evaluation

Run every document in `data/docs/` through the extractor and score it against `data/truth/`:

```bash
uv run invoice-intake eval --model claude-sonnet-5-5
```

Each run writes one JSON file per document and a `summary.md` to `eval/runs/<date>_<model>/`. The summary has:

- accuracy per field
- how many documents were fully correct, overall and per test variant
- expected flags raised: each truth file lists the checks that should fire (a wrong total, a missing invoice number), and this counts how many documents got all of theirs
- false alarms: documents where a check fired that shouldn't have
- average cost and time per document

Use `--limit 5` to try only the first few documents. If a run stops partway, pass the same folder name to `--run-name` and it will skip the documents it already did.

## Results

### Clean set (30 invoices, 2026-11-28)

All three models got every field right, caught all 4 wrong totals and raised no false alarms. They differ on cost and speed:

| Model | Cost per invoice | Seconds per invoice |
|---|---|---|
| claude-haiku-5-5 | $0.0007 | 3.3 |
| claude-sonnet-5-5 | $0.0138 | 3.8 |
| claude-opus-5-5 | $0.0255 | 4.2 |

### Clean and hard sets together (58 documents, 2026-11-28)

The hard set adds 28 documents in 7 variants: two-page invoices, missing invoice numbers, receipts, European number format, ambiguous day/month dates, discount lines and totals that are off by only 0.10 or 1.00 (see [data/README.md](data/README.md)).

| Model | Fully correct | Expected flags raised | False alarms | Cost per document | Seconds per document |
|---|---|---|---|---|---|
| claude-haiku-5-5 | 58/58 | 12/12 | 0 | $0.0009 | 4.0 |
| claude-sonnet-5-5 | 58/58 | 12/12 | 0 | $0.0156 | 4.4 |

A few things from reading the raw outputs:

- Neither model invented an invoice number when none was printed. Both returned `null`, and the checks flagged it.
- On ambiguous dates like `01/07/2026`, Haiku read them as day/month as the prompt asks, and set its confidence to medium instead of high.
- Wrong totals were copied as printed, not corrected, so the checks could catch them.
- A two-page invoice with 38 rows cost about $0.0024 on Haiku.

On these documents Haiku is about 17 times cheaper than Sonnet for the same accuracy. All of them are digital PDFs from one template, though, so the model reads real text rather than pixels. Scanned images and real-world layouts are the next tests, and the models may separate there.

## Tests

```bash
uv run pytest
```
