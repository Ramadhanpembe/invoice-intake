# invoice-intake

Reads invoice PDFs with Claude and turns them into JSON that matches `schema/invoice.schema.json`. Each run also reports token usage, cost in USD and how long the call took.

## Setup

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
