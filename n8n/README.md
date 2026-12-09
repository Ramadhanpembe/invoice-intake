# n8n workflow

The same extraction as the Python package, run as an n8n workflow. It picks up invoices from email (or a test folder), sends each one to Claude with the same prompt and schema files, runs the checks, and logs every document to Postgres. Documents that need a person go to a review queue and post a message in Slack, and so do failures.

Posting clean invoices to QuickBooks comes next.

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

Then open http://localhost:5678, import [workflows/invoice-intake.json](workflows/invoice-intake.json) and add four credentials:

1. **Anthropic:** your API key.
2. **Postgres:** host `postgres`, database `intake`, and the user and password from `.env`.
3. **Gmail OAuth2:** needs a Google Cloud project with the Gmail API turned on and an OAuth client of type "Web application". Set its redirect URI to the one n8n shows in the credential dialog (`http://localhost:5678/rest/oauth2-credential/callback`). While the app is in Testing mode, add your own Gmail address as a test user, and expect to reconnect the credential every 7 days.
4. **Slack API:** a Slack app with the `chat:write` bot scope, installed to the workspace. Paste its bot token (`xoxb-...`) as the access token; the signature secret isn't needed. Invite the bot to the channel with `/invite @invoice-intake`.

In the Gmail trigger, change the search filter to your own address. Invoices are sent to a plus address like `you+invoices@gmail.com`, so the trigger only reads those emails and not the whole inbox. In the two Slack nodes, pick your channel.

## The workflow

```
Gmail trigger (every minute) → Split attachments ─┐
Manual trigger → Read files from disk ────────────┤
                                                  ↓
Loop over items (1 file at a time) → Build request → Find duplicate → duplicate?
     yes → Mark duplicate ─────────┐
     no  → Claude → Run checks ────┤→ Log document → Route status
                └ error → Mark failed┘
                                     review    → Add to review queue → Slack message
                                     failed    → Slack alert
                                     clean     → (QuickBooks, next)
                                     duplicate → (nothing)
                                     every route → next file
```

- **Gmail trigger** checks every minute for new emails to the plus address that have attachments, and downloads the attachments. It only picks up emails that arrive after the workflow is activated.
- **Split attachments** turns one email into one item per attachment and keeps the sender's address, which ends up in the `sender` column.
- **Manual trigger** and **Read files from disk** feed files from `data/docs/` for testing, through the same loop.
- **Build request** reads the prompt and schema files, hashes the file (SHA-256) and builds the Claude request: a document block for PDFs, an image block for JPEG and PNG. Other file types are skipped.
- **Find duplicate** looks up the hash. Only `clean` and `review` rows count, so a file that failed can be sent again. A forwarded or renamed file has the same bytes, so it's caught. A new scan of the same paper invoice isn't, since its bytes differ.
- **Claude** retries 3 times, and errors go down a separate branch instead of stopping the run.
- **Run checks** is `checks.py` written in JavaScript, plus the cost and the routing rule: `clean` when confidence is high and no check fired, otherwise `review`. When confidence isn't high, the reasons include `confidence_low` or `confidence_medium`, so a reviewer can see why the document is there.
- **Slack messages** show the file, the sender, the supplier, the total and the reasons for a review, or the file and Claude's error message for a failure. Clean documents and duplicates don't post anything. If Slack is down, the document is still logged and the loop goes on.
- **Loop over items** sends one file at a time through the whole chain, so the time logged for each document is its own.

The Code nodes and SQL queries are also saved as files, so they're easy to read and review without opening n8n:

| Node | File |
|---|---|
| Split attachments | [code/split_attachments.js](code/split_attachments.js) |
| Build request | [code/build_request.js](code/build_request.js) |
| Find duplicate | [sql/find_duplicate.sql](sql/find_duplicate.sql) |
| Mark duplicate | [code/mark_duplicate.js](code/mark_duplicate.js) |
| Run checks | [code/checks.js](code/checks.js) |
| Mark failed | [code/mark_failed.js](code/mark_failed.js) |
| Log document | [sql/log_document.sql](sql/log_document.sql) |
| Add to review queue | [sql/add_to_review_queue.sql](sql/add_to_review_queue.sql) |

The tables are created by [sql/init.sql](sql/init.sql).

## Tables

**`documents`** gets one row for every file processed: hash, file name, sender (empty for files from the test folder), status (`clean`, `review`, `failed`, `duplicate`), reasons, the extracted data, model, tokens, cost, seconds, and later the QuickBooks bill ID.

**`review_queue`** gets one row for each document that needs a person, with the data and reasons. Its state is `open`, `approved` or `rejected`.

To clear both tables and reset the IDs:

```sql
TRUNCATE documents, review_queue RESTART IDENTITY;
```

## Results (claude-haiku-5-5)

### Test folder, 88 documents (2026-12-05)

The workflow routed 46 documents to `clean` and 42 to `review`. It put every document on the same route as the Python eval.

To check the JavaScript checks against the Python ones, I ran `check_invoice` from `checks.py` on the data the workflow stored. The flags matched on all 88 documents, in the same order. The flags themselves differed from the eval run on 5 heavy scans, because n8n made new Claude calls and Haiku read those blurry digits differently this time.

Other things tested:

- Running the same files twice logs them as `duplicate` the second time, with no Claude call.
- With a required header removed from the Claude request, all 3 files were logged as `failed` and the loop still finished. After the header was put back, the same files went through normally.
- Each clean invoice took about 3 seconds and $0.0007.

### Email and Slack (2026-12-09)

- An email with three attachments (`hard_028.pdf`, `inv_030.pdf`, `scan_030.jpg`) was picked up within a minute and logged as three documents with the sender's address. The two that needed review each posted a Slack message, and the clean one posted nothing.
- Forwarding an email that had already been processed logged its attachments as `duplicate`, with no Claude call.
- A broken Claude request posted a failure alert with Claude's own error message ("anthropic-version: header is required").
- `scan_030.jpg` is a heavy scan of an invoice whose printed total is 2,396.21. Haiku returned 2,396.11, the total calculated from the other fields, but marked it low confidence. So it went to review instead of being posted, and the Slack message showed the number a reviewer needs to check.

## Export

After changing the workflow in n8n, export it again so `workflows/` matches:

```bash
./n8n/export.sh
```

The script runs `n8n export:workflow` with the workflow's ID and a fixed file name, so each export overwrites `workflows/invoice-intake.json`. Exporting with `--separate` instead names the file after the workflow ID and leaves a second copy.

Exports contain credential names and IDs, not the keys themselves.
