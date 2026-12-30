# n8n workflow

The same extraction as the Python package, run as an n8n workflow. It picks up invoices from email (or a test folder), sends each one to Claude with the same prompt and schema files, runs the checks, and logs every document to Postgres. Clean invoices are posted to QuickBooks Online as bills. Documents that need a person go to a review queue and post a message in Slack, and so do failures.

## What runs

| Service | Port | What it's for |
|---|---|---|
| n8n 3.4.4 | 5678 | The workflow editor and runner |
| Postgres 18 | 5432 | n8n's own data in the `n8n` database, the pipeline's tables in `intake` |
| pgAdmin | 8085 | Browsing the tables |

The n8n container gets `prompts/`, `schema/` and `data/docs/` mounted read-only under `/files`, and `storage/` mounted writable for the documents it receives. Nothing else from the repo is mounted, so the API key in the root `.env` stays out of the container. `storage/` is in `.gitignore`, since it holds real invoices once the workflow is in use.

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

Then open http://localhost:5678, import the three workflows in [workflows/](workflows/) (`invoice-intake`, `post-bill` and `invoice-intake-errors`) and add six credentials:

1. **Anthropic:** your API key.
2. **Postgres:** host `postgres`, database `intake`, and the user and password from `.env`.
3. **Gmail OAuth2:** needs a Google Cloud project with the Gmail API turned on and an OAuth client of type "Web application". Set its redirect URI to the one n8n shows in the credential dialog (`http://localhost:5678/rest/oauth2-credential/callback`). While the app is in Testing mode, add your own Gmail address as a test user, and expect to reconnect the credential every 7 days.
4. **Slack API:** a Slack app with the `chat:write` bot scope, installed to the workspace. Paste its bot token (`xoxb-...`) as the access token; the signature secret isn't needed. Invite the bot to the channel with `/invite @invoice-intake`.
5. **QuickBooks Online OAuth2:** an app on developer.intuit.com with the `com.intuit.quickbooks.accounting` scope. Use its development keys, add the same n8n redirect URI, and set the environment to Sandbox.
6. **Header Auth** for the `post-bill` webhook: name `X-Api-Key`, and a random value (`openssl rand -hex 24`). Whatever calls the webhook sends this key.

In the QuickBooks company, turn on multicurrency (Account and settings → Advanced → Currency) and add the currencies your invoices use. The workflow currently handles USD, EUR, TZS and KES.

In the QuickBooks nodes in `post-bill`, replace the company ID in the URLs with yours. In **Build bill**, set `EXPENSE_ACCOUNT_ID` to the Id of the expense account bills should go to, and `HOME_CURRENCY` to the company's home currency. To find the account Id, query `select Id, Name from Account where AccountType = 'Expense'`.

In the Gmail trigger, change the search filter to your own address. Invoices are sent to a plus address like `you+invoices@gmail.com`, so the trigger only reads those emails and not the whole inbox. In the Slack nodes, pick your channel.

Set `invoice-intake-errors` as the **Error Workflow** in the settings of both `invoice-intake` and `post-bill`, then activate both.

In this n8n version, saving a workflow only saves a draft. Triggers, the webhook and calls from other workflows run the **published** version, so click **Publish** after every change to an active workflow. Manual runs in the editor use the draft, which can make a change look finished when it isn't live yet.

## The workflow

```
Gmail trigger (every minute) → Split attachments ─┐
Manual trigger → Read files from disk ────────────┤
                                                  ↓
Loop over items (1 file at a time) → Build request → Save file → Find duplicate → duplicate?
     yes → Mark duplicate ─────────┐
     no  → Claude → Run checks ────┤→ Log document → Route status
                └ error → Mark failed┘
                                     review    → Add to review queue → Slack message
                                     failed    → Slack alert
                                     duplicate → (nothing)
                                     clean     → Post bill (runs post-bill) → failed? → Slack alert
                                     every route → next file
```

The QuickBooks steps live in their own workflow, `post-bill`, so the review page can use them too:

```
When called by invoice-intake ─┐
Webhook POST /webhook/post-bill ┴→ Input → foreign currency? → Get rate
   → Find vendor → found? → Find bill → already posted? → Mark QuickBooks duplicate
                 └ missing → Create vendor
   → Build bill → Create bill → Save bill ID
   any QuickBooks error → Mark post failed
```

- **Gmail trigger** checks every minute for new emails to the plus address that have attachments, and downloads the attachments. It only picks up emails that arrive after the workflow is activated.
- **Split attachments** turns one email into one item per attachment and keeps the sender's address, which ends up in the `sender` column.
- **Manual trigger** and **Read files from disk** feed files from `data/docs/` for testing, through the same loop.
- **Build request** reads the prompt and schema files, hashes the file (SHA-256) and builds the Claude request: a document block for PDFs, an image block for JPEG and PNG. Other file types are skipped.
- **Save file** writes the original file to `storage/documents/<sha256>.<ext>` before anything else can fail, so every document, failed ones included, can be shown on the review page. The path goes in the `file_path` column. A duplicate has the same name and bytes, so it never makes a second copy.
- **Find duplicate** looks up the hash. Only `clean`, `review`, `approved` and `rejected` rows count, so a file that failed can be sent again. A forwarded or renamed file has the same bytes, so it's caught. A new scan of the same paper invoice isn't, since its bytes differ.
- **Claude** retries 3 times, and errors go down a separate branch instead of stopping the run.
- **Run checks** is `checks.py` written in JavaScript, plus the cost and the routing rule: `clean` when confidence is high and no check fired, otherwise `review`. When confidence isn't high, the reasons include `confidence_low` or `confidence_medium`, so a reviewer can see why the document is there.
- **Post bill** calls the `post-bill` workflow for every clean document and waits for its answer. If the answer is `failed`, the main workflow posts the Slack alert.
- **`post-bill`** can be started two ways: by the main workflow, or by a POST to its webhook with `{ "document_id": …, "data": {…} }` and the `X-Api-Key` header. The review page uses the webhook to post a bill when someone approves a document. **Input** turns both kinds of call into the same `id` and `data`. Every run ends with one answer: `{"id", "status": "posted", "bill_id"}`, `{"id", "status": "duplicate", "bill_id"}` or the failed document with its reasons.
- **QuickBooks** gets every clean document as a bill. The vendor is looked up by supplier name and created in the invoice's currency if it doesn't exist. For a currency other than the company's home currency, the exchange rate for the invoice date comes from QuickBooks' own rates, because the API requires one on foreign-currency bills. Each row becomes a bill line, and the tax becomes one more line, so the bill total matches the invoice. All lines go to one expense account for now. The bill number is the invoice number, and the bill's memo holds the `documents` ID, so a bill can always be traced back. The bill ID is saved in `qbo_bill_id`.
- **Find bill** asks QuickBooks, before posting, whether that vendor already has a bill with this invoice number. For a receipt without a number, it compares that vendor's bills on the same date by total. If one exists, the document is marked `duplicate` with a reason like `duplicate_of_qbo_bill_153` and the existing bill's ID, and nothing is posted. If the bill found is the document's own bill (it was already posted, and someone approves it again), the status is left alone and the answer is `posted` with that bill. This catches what the hash check can't: the same invoice sent again as a different file (a new scan, a phone photo, a re-exported PDF), and invoices posted before the `documents` table was cleared.
- **Create bill** sends a `requestid` made from the document ID. If a timeout makes n8n retry, QuickBooks returns the bill it already created instead of making a second one.
- **Mark post failed** sets the document to `failed` with QuickBooks' error message as the reason (only the short text from QuickBooks' reply, not the whole JSON). Since failed documents don't count as duplicates, the file can be sent again after fixing the problem.
- **Slack messages** show the file, the sender, the supplier, the total and the reasons for a review, or the file and Claude's error message for a failure. Clean documents and duplicates don't post anything. If Slack is down, the document is still logged and the loop goes on.
- **Loop over items** sends one file at a time through the whole chain, so the time logged for each document is its own.
- **The error workflow** (`invoice-intake-errors`) runs when the main workflow stops on an error that none of its branches handle, like a database failure or a bug in a Code node. It posts the node that failed, the error and a link to that execution. n8n only calls it for runs started by a trigger, not for runs started by hand in the editor.

The Code nodes and SQL queries are also saved as files, so they're easy to read and review without opening n8n:

| Node | File |
|---|---|
| Split attachments | [code/split_attachments.js](code/split_attachments.js) |
| Input (`post-bill`) | [code/input.js](code/input.js) |
| Build request | [code/build_request.js](code/build_request.js) |
| Find duplicate | [sql/find_duplicate.sql](sql/find_duplicate.sql) |
| Mark duplicate | [code/mark_duplicate.js](code/mark_duplicate.js) |
| Run checks | [code/checks.js](code/checks.js) |
| Mark failed | [code/mark_failed.js](code/mark_failed.js) |
| Log document | [sql/log_document.sql](sql/log_document.sql) |
| Add to review queue | [sql/add_to_review_queue.sql](sql/add_to_review_queue.sql) |
| Build bill | [code/build_bill.js](code/build_bill.js) |
| Save bill ID | [sql/save_bill_id.sql](sql/save_bill_id.sql) |
| Mark post failed | [sql/mark_post_failed.sql](sql/mark_post_failed.sql) |
| Match bill | [code/match_bill.js](code/match_bill.js) |
| Mark QuickBooks duplicate | [sql/mark_qbo_duplicate.sql](sql/mark_qbo_duplicate.sql) |

The tables are created by [sql/init.sql](sql/init.sql).

## Tables

**`documents`** gets one row for every file processed: hash, file name, sender (empty for files from the test folder), status (`clean`, `review`, `approved`, `rejected`, `failed`, `duplicate`), reasons, the extracted data, model, tokens, cost, seconds, the QuickBooks bill ID and the path of the stored file.

If your `documents` table was created before `file_path` existed, add it with `ALTER TABLE documents ADD COLUMN file_path text;`.

**`review_queue`** gets one row for each document that needs a person, with the data and reasons. Its state is `open`, `approved` or `rejected`. Closing an item sets the state, a note and `resolved_at`, and sets the document's status to match. On approve, `data` is replaced by the values the reviewer corrected, while `documents.data` keeps what Claude read. The review page lists the open rows and shows each one next to its stored file; see [Review page](../README.md#review-page) in the main README.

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

### QuickBooks sandbox (2026-12-09)

- Clean invoices in USD and EUR became bills within a few seconds, with the rows, tax, bill number, date and exchange rate. A new supplier was created as a vendor in the invoice's currency, and a known supplier reused its existing vendor.
- An invoice with a negative "Discount 10%" row posted as a bill with that negative line, and the total matched the invoice (577.75 USD).
- An invoice emailed from Gmail became a bill about a minute later, with a new vendor created on the way.
- Sending the same Create bill request twice with the same `requestid` returned the same bill both times.
- A KES invoice from a supplier whose vendor was set up in EUR was refused by QuickBooks ("You can only use one foreign currency per transaction"). The document was marked `failed` with that reason and posted a Slack alert.

### Failure tests (2026-12-12)

- **Same invoice, different file.** A copy of an already posted invoice with one byte added had a new hash, so it went through Claude. QuickBooks already had a bill from that vendor with that invoice number, so the document was marked `duplicate_of_qbo_bill_153` and no second bill was made.
- **Crash outside the error branches.** With an error thrown on purpose in Split attachments, the error workflow posted the node name, the error and a link to the failed execution.
- **QuickBooks disconnected.** With the credential disconnected, the next clean invoice was marked `failed` with "Unable to sign without access token" and posted a Slack alert.
- **A PDF that isn't an invoice.** A saved web page went to review with every required field missing and low confidence. Nothing was posted.

### Stored files and the post-bill webhook (2026-12-25)

- A clean invoice from the test folder was posted through `post-bill`, with its file saved under `storage/documents/` and the path in `file_path`. A KES invoice for a vendor set up in EUR came back from `post-bill` as `failed`, and the main workflow posted the alert.
- Posting a review document through the webhook returned `posted` with the new bill ID. Posting it again returned `posted` with the same bill, without a second bill and without changing the document's status.
- A request with a wrong key was refused with 403 before the workflow ran.

### Approvals from the review page (2026-12-30)

- Two review documents were approved on the review page and became bills 157 and 158, with the reviewer's corrections in the bill.
- With n8n stopped, approving posted nothing and the item stayed open. After starting n8n, the same approve posted one bill.
- A EUR invoice from a supplier set up in QuickBooks as USD was refused ("You can only use one foreign currency per transaction"). `post-bill` marked the document `failed`, and its review item stayed open for a person to reject or fix.

### Known gaps

- **Documents that aren't invoices.** The schema only knows invoices and receipts, so anything else lands in the review queue with empty fields. Adding a "not an invoice" type would let the workflow reject those on its own.
- **A corrupt file** hasn't been tested yet. It should end as `failed` with Claude's error.
- **Supplier names read differently.** Vendors are matched on the exact name. If Claude reads a name slightly differently on a new scan ("Mining Furniture" instead of "Mning Furniture"), a second vendor is created, and the QuickBooks duplicate check looks under that new vendor and finds nothing. Matching against the vendor list with a fuzzy comparison would close this.
- **Possible duplicates with a misread number.** Find bill matches on vendor and invoice number. When a scan is misread (INV-0494 instead of INV_6494), the same invoice can be posted twice, which happened once in testing (bills 154 and 157). Looking for a bill from the same vendor with the same total in the last few weeks, and sending a match to review as a possible duplicate, would close this.
- **One currency per vendor.** QuickBooks ties each vendor to one currency, so a supplier who bills in two currencies needs a second vendor.
- **No categories yet.** Every line goes to the same expense account. Choosing the account per line is a separate step.

## Export

After changing the workflow in n8n, export it again so `workflows/` matches:

```bash
./n8n/export.sh
```

The script runs `n8n export:workflow` for all three workflows, each with its ID and a fixed file name, so each export overwrites its file in `workflows/`. Exporting with `--separate` instead names the file after the workflow ID and leaves a second copy.

Exports contain credential names and IDs, not the keys themselves.
