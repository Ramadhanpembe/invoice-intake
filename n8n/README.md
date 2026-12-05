# n8n workflow

The same extraction as the Python package, run as an n8n workflow. It sends each document to Claude with the same prompt and schema files, runs the checks, routes the result and logs everything to Postgres.

For now the input is a folder of files. Email intake (Gmail), Slack messages and QuickBooks come next.

## What runs

| Service | Port | What it's for |
|---|---|---|
| n8n 3.4.4 | 5678 | The workflow editor and runner |
| Postgres 18 | 5432 | n8n's own data in the `n8n` database, the pipeline's tables in `intake` |
| pgAdmin | 8085 | Browsing the tables |

The n8n container gets `prompts/`, `schema/` and `data/docs/` mounted read-only under `/files`. Nothing else from the repo is mounted, so the API key in the root `.env` stays out of the container.

## Setup

Create `n8n/.env` (git ignores it):

```bash
POSTGRES_USER=n8n
POSTGRES_PASSWORD=...
PGADMIN_EMAIL=...
PGADMIN_PASSWORD=...
N8N_ENCRYPTION_KEY=...   # openssl rand -hex 32, and keep a copy
```

n8n encrypts saved credentials with `N8N_ENCRYPTION_KEY`. If you lose it, the credentials can't be read anymore.

```bash
cd n8n
docker compose up -d
```

`sql/init.sql` creates the `intake` database and its tables the first time Postgres starts with an empty volume. To start over, run `docker compose down -v`.

Then open http://localhost:5678 and:

1. Add an Anthropic credential with your API key, and a Postgres credential (host `postgres`, database `intake`).
2. Import the workflow from `workflows/` and select those two credentials in its nodes.

## The workflow

```
Manual trigger → Read files → Loop over items (1 at a time)
  → Build request → Find duplicate → duplicate?
       yes → Mark duplicate ──────────┐
       no  → Claude → Run checks ─────┤→ Log document → Route status
                  └ error → Mark failed┘        review → Add to review queue
                                                every route → next document
```

- **Build request** reads the prompt and schema files, hashes the file (SHA-256) and builds the Claude request: a document block for PDFs, an image block for JPEG and PNG.
- **Find duplicate** looks up the hash. Only `clean` and `review` rows count, so a file that failed can be sent again.
- **Claude** retries 3 times, and errors go down a separate branch instead of stopping the run.
- **Run checks** is `checks.py` written in JavaScript, plus the cost and the routing rule: `clean` when confidence is high and no check fired, otherwise `review`. When confidence isn't high, the reasons include `confidence_low` or `confidence_medium`, so a reviewer can see why the document is there.
- **Loop over items** sends one file at a time through the whole chain, so the time logged for each document is its own.

The Code nodes and SQL queries are also saved as files, so they're easy to read and review without opening n8n:

| Node | File |
|---|---|
| Build request | [code/build_request.js](code/build_request.js) |
| Find duplicate | [sql/find_duplicate.sql](sql/find_duplicate.sql) |
| Mark duplicate | [code/mark_duplicate.js](code/mark_duplicate.js) |
| Run checks | [code/checks.js](code/checks.js) |
| Mark failed | [code/mark_failed.js](code/mark_failed.js) |
| Log document | [sql/log_document.sql](sql/log_document.sql) |
| Add to review queue | [sql/add_to_review_queue.sql](sql/add_to_review_queue.sql) |

The workflow itself is [workflows/invoice-intake.json](workflows/invoice-intake.json), and the tables are created by [sql/init.sql](sql/init.sql).

## Tables

**`documents`** gets one row for every file processed: hash, file name, sender, status (`clean`, `review`, `failed`, `duplicate`), reasons, the extracted data, model, tokens, cost, seconds, and later the QuickBooks bill ID.

**`review_queue`** gets one row for each document that needs a person, with the data and reasons. Its state is `open`, `approved` or `rejected`.

To clear both tables and reset the IDs:

```sql
TRUNCATE documents, review_queue RESTART IDENTITY;
```

## Results (2026-12-05, claude-haiku-5-5)

On all 88 test documents the workflow routed 46 to `clean` and 42 to `review`. It put every document on the same route as the Python eval.

To check the JavaScript checks against the Python ones, I ran `check_invoice` from `checks.py` on the data the workflow stored. The flags matched on all 88 documents, in the same order. The flags themselves differed from the eval run on 5 heavy scans, because n8n made new Claude calls and Haiku read those blurry digits differently this time.

Other things tested:

- Running the same files twice logs them as `duplicate` the second time, with no Claude call.
- With a required header removed from the Claude request, all 3 files were logged as `failed` and the loop still finished. After the header was put back, the same files went through normally.
- Each clean invoice took about 3 seconds and $0.0007.

## Export

After changing the workflow in n8n, export it again so `workflows/` matches:

```bash
docker compose exec n8n n8n export:workflow --id=rDi0DbDAWsgTYgJV --pretty --output=/home/node/workflows/invoice-intake.json
```

`--id` with a file name keeps the export at `workflows/invoice-intake.json`. Without it, n8n names the file after the workflow ID.

Exports contain credential names and IDs, not the keys themselves.
