# invoice-intake

Invoices arrive by email as PDFs or phone photos. Claude reads each one into structured data, code checks that the numbers add up, and clean invoices become bills in QuickBooks Online with no one touching them. Anything that doesn't add up, or that Claude wasn't sure about, goes to a review page. There a person sees the original next to what was read, fixes what's wrong, and approves or rejects it.

Built with n8n, Claude Haiku 5.5, Python, Postgres, FastAPI and htmx, and tested against a QuickBooks Online sandbox.

![A blurry photo of an invoice on the review page, with the total flagged](docs/screenshots/review-item.png)

*A photo of an invoice whose printed total is 10.00 higher than its subtotal plus tax. The checks caught it, and the page highlights the three fields involved.*

## Results

On 88 test documents (clean PDFs, tricky layouts and photos with blur, tilt and noise):

- **46 were posted automatically, and none of those were wrong.** The other 42 went to review. Every document Claude misread was marked low confidence, so none of the misreads reached QuickBooks on their own.
- On the 58 PDFs, every field was read correctly and every deliberate mistake in the test set (wrong totals, missing invoice numbers) was flagged.
- **About $0.0009 per document** with Claude Haiku 5.5, and about 4 seconds.
- The same file sent twice is skipped without calling Claude, and an invoice QuickBooks already has is not posted again.

The numbers come from a Python eval that scores every run against hand-checked answers. Details are under [Eval results](#eval-results) below.

## How it works

```mermaid
flowchart LR
    intake["<b>n8n: invoice-intake</b><br>emailed PDF or photo<br>skip files already seen<br>Claude Haiku 5.5 reads it<br>check rows, totals, dates"] --> clean{"Clean and<br>high<br>confidence?"}
    clean -->|yes| post["<b>n8n: post-bill</b><br>find or create the vendor<br>skip bills QuickBooks has<br>create the QuickBooks bill"]
    clean -->|no| queue["Review queue<br>+ Slack<br>message"]
    queue --> page["<b>Review page</b><br>file next to<br>editable fields,<br>Re-check"]
    page -->|approve| post
    page -->|reject with<br>a note| closed["Closed,<br>nothing posted"]
```

Every document is logged in Postgres with its status, reasons, cost and time, and failures post a Slack alert. The node-by-node workflow is in [n8n/README.md](n8n/README.md), and the review page is described [below](#review-page).

![The invoice-intake workflow in n8n](docs/screenshots/n8n-invoice-intake.png)

![The post-bill workflow in n8n](docs/screenshots/n8n-post-bill.png)

## What the team sees

A Slack message for each document that needs a person, then the queue on the review page:

<img src="docs/screenshots/slack-review.png" alt="Slack review messages" width="420">

![The review queue](docs/screenshots/review-queue.png)

After approval, the item shows what happened, and the bill is in QuickBooks with the invoice's lines, currency and exchange rate. The memo holds the document's ID, so every bill can be traced back to its file:

![An approved item on the review page](docs/screenshots/approved-item.png)

![A bill in QuickBooks Online](docs/screenshots/quickbooks-bill.png)

## What it doesn't do yet

- Supplier names and invoice numbers are matched exactly, so a misread one can create a second vendor or let a duplicate bill through. This happened once in testing, as described under [Review page](#review-page).
- Every line goes to one expense account. Choosing the account per line is a separate step.
- QuickBooks ties each vendor to one currency, so a supplier who bills in two currencies needs a second vendor.
- It runs locally in Docker. Deploying it behind a login is the next step.

The full list is under [Known gaps](n8n/README.md#known-gaps).

## Setup

Needs Python 3.14 and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
cp .env.example .env   # then fill in the values
```

## Usage

Extract one document:

```bash
uv run invoice-intake extract data/docs/inv_001.pdf
uv run invoice-intake extract data/docs/scan_001.jpg
```

Use `--model` to try a different Claude model. The prompts live in `prompts/` and the output schema in `schema/`.

To make test invoices, see [data/README.md](data/README.md).

## n8n workflow

The same pipeline also runs as an n8n workflow, in Docker with Postgres. It reads invoices sent as email attachments to a Gmail address, uses the same prompt and schema files, runs the checks and skips files it has already processed. Clean invoices are posted to QuickBooks Online as bills, in the invoice's currency. Documents that need a person go to a review queue with a Slack message, failures post a Slack alert, and every document is logged with its status, cost and time. Setup and results are in [n8n/README.md](n8n/README.md).

## Review page

A small web page for the documents in the review queue, built with FastAPI, Jinja templates and htmx. The code is in [src/invoice_intake/review/](src/invoice_intake/review/), and it reads the same Postgres database as the n8n workflow.

It needs five more values in `.env` (see `.env.example`):

- `REVIEW_DATABASE_URL`: the `intake` database at `localhost:5432`, with the Postgres user and password from `n8n/.env`
- `STORAGE_DIR`: the folder where n8n stores the original files, `storage/documents`
- `POST_BILL_URL`: the `post-bill` webhook, `http://localhost:5678/webhook/post-bill`
- `POST_BILL_API_KEY`: the same key as `WEBHOOK_API_KEY` in `n8n/.env`
- `TIMEZONE`: the timezone for times on the page, like `Africa/Dar_es_Salaam` (UTC if not set)

Start it from the project root, so the storage path resolves:

```bash
uv run uvicorn invoice_intake.review.app:app --reload --port 8001
```

What it does:

- The queue page at http://localhost:8001 lists the open items with the file, supplier, total and reasons.
- Each item opens a page with the original PDF or photo on the left and what Claude read on the right, in fields you can edit. The reasons are written in plain English, and the fields they point at are highlighted. For a row whose quantity times unit price doesn't match its amount, that's the three cells of that row.
- **Re-check** sends the edited values to the server, runs them through `checks.py` (the same rules as the workflow) and swaps in the panel with the new reasons, without reloading the page. Claude's confidence isn't part of a re-check, since a person has now read the document.
- **Approve and post** appears once a re-check passes. The server runs the checks again before doing anything, then sends the corrected values to the `post-bill` webhook. When QuickBooks creates the bill, the item closes as `approved` with the note "Posted as QuickBooks bill N", and the corrected values are saved in `review_queue.data`. `documents.data` keeps what Claude read, so the two can be compared later.
- If QuickBooks already has that bill, the item closes as `rejected` with a note naming the existing bill. If QuickBooks refuses the bill or n8n can't be reached, the page shows the reason, nothing is posted, and the item stays open with the edited values still in the form.
- **Reject** needs a short note and closes the item without posting anything.
- Both buttons ask for confirmation first, and Approve is disabled while its request runs, so a double click can't post twice. A closed item's link (from the Slack message, say) shows what happened and when, instead of the form.

Files are served by queue item id, and only from `STORAGE_DIR`, so the page never shows a path on disk or serves anything outside that folder.

Tried on the six open items (2026-12-27 and 2026-12-30). On `scan_021.jpg`, the checks flagged row 4. Changing that row's amount to quantity times unit price cleared the row flag but made the subtotal check fire, because the original amount was the one that matched the subtotal. So the misread was in the quantity or the unit price, and the photo is what settles it. That kind of back and forth is what the page is for.

With row 4 set to 8 × 22.48 from the photo, all checks passed and approving it posted bill 157. For `hard_014.pdf` I stopped n8n before approving: the page said "Nothing was posted. Couldn't reach n8n", and after starting n8n again the same click posted bill 158, with no second bill. `hard_002.pdf` is a EUR invoice from a supplier QuickBooks already has as a USD vendor, so QuickBooks refused it ("You can only use one foreign currency per transaction"). The page showed that message and kept the item open. Rejecting `scan_022.jpg` without a note was refused, and with a note it closed the item.

Bill 157 turned out to be a mistake on my part. `scan_021.jpg` was a heavy scan of an invoice already posted as bill 154 from its PDF. Claude misread the year (2025 instead of 2026) and one digit of the number (INV-0494 instead of INV_6494). Neither breaks the arithmetic, so the page only flagged row 4, and `confidence_low` ("Check every value") was the only hint. I fixed the row, approved, and QuickBooks got a second copy of the bill, which I then deleted. The QuickBooks duplicate check matches on the invoice number, so a misread number gets past it (see [Known gaps](n8n/README.md#known-gaps)).

Known limits:

- A value that isn't a number, like `12,5o`, comes back as an empty field marked missing, instead of an error that says what's wrong.
- A supplier can only be posted in the currency QuickBooks already has for them (see [Known gaps](n8n/README.md#known-gaps)).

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
- misreads caught: documents the model got wrong where a check fired, so the error was stopped
- false alarms: documents the model got right where a check fired anyway
- auto-post and review: how many documents had high confidence and no flags (and how many of those were wrong), and how many would go to a person
- average cost and time per document

Use `--limit 5` to try only the first few documents. If a run stops partway, pass the same folder name to `--run-name` and it will skip the documents it already did.

## Eval results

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

On these documents Haiku is about 17 times cheaper than Sonnet for the same accuracy. All of them are digital PDFs from one template, though, so the model reads real text rather than pixels. The scans below are where the models start to differ.

### Degraded scans (88 documents, 2026-12-04)

The scan set adds 30 JPEGs made from 10 of the PDFs, each at three levels of damage: tilt, blur, lost resolution, low contrast, grain and heavy JPEG compression (see [data/README.md](data/README.md)). These numbers use the current prompt.

| Model | Fully correct | Light scans | Medium scans | Heavy scans | Auto-posted | Auto-posted and wrong | Sent to review | Cost per document |
|---|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 80/88 | 10/10 | 10/10 | 2/10 | 46 | 0 | 42 | $0.0009 |
| claude-sonnet-5-5 | 83/88 | 10/10 | 10/10 | 5/10 | 46 | 0 | 42 | $0.0151 |

What I found reading the failures:

- Light and medium scans caused no errors on either model. Every error was on the heavy scans.
- Haiku misreads more digits on heavy scans than Sonnet: 8 as 6, 2026 as 2025, INV_6494 as INV-0494. Heavy-scan results also move by a document or two between runs (one invoice number was read right in one run and wrong in the next), so treat the gap between the models as rough.
- When a printed total was too blurry to read, the models sometimes returned the total calculated from subtotal and tax instead. Sonnet did it on an invoice whose total was wrong on purpose, and Haiku on one that was off by 0.10. The answer adds up, so no check can catch it, and a supplier's billing mistake would pass through.
- One customer in the test data has an unusual spelling, "Mning Furniture". On heavy scans both models usually returned "Mining Furniture". Wrong names don't break any arithmetic, so the checks can't see them either. Matching names against the customer and vendor list in the accounting system is the planned fix.

What the prompt change did: I added two rules, "give your best reading and set confidence low, never a calculated value" and "copy names exactly, even if they look misspelled". Accuracy on heavy scans didn't improve, and both calculated totals still happened. But the models got more honest about it. Haiku marked all 8 of its wrong documents low confidence (5 of 7 before), and Sonnet marked 2 of its 5 low (0 of 4 before). Nothing on the clean or hard sets got worse.

Confidence is the safety net: across every run, no document marked high confidence was wrong. Posting only high-confidence documents with no flags, and sending the rest to a person, would have posted 46 of 88 with no errors. The cost is that the other 42 need a look, which is the next thing to bring down.

### n8n workflow (88 documents, 2026-12-05)

Run through the n8n workflow with Haiku, the same 88 documents were routed the same way as in the eval: 46 auto-posted and 42 sent to review. Running `checks.py` on the data the workflow stored gave the same flags as its JavaScript checks on all 88. Details in [n8n/README.md](n8n/README.md).

## Tests

```bash
uv run pytest
```
