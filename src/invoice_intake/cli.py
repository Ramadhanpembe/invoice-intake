import json
from pathlib import Path
from datetime import date

import click

from .usage_tracker import PRICES
from .evaluate import run, summarize
from .extractor import extract, ROOT, MODEL


MODELS = list(PRICES)


@click.group()
def main():
    """Invoice intake pipeline."""


@main.command("extract")
@click.argument("path", type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.option("--model", default=MODEL, type=click.Choice(MODELS), show_default=True, help=f"Model to use from: {MODELS}")
def extract_cmd(path: Path, model: str):
    """Extract one invoice to json"""
    result = extract(path, model)
    click.echo(json.dumps(result, indent=4))


@main.command("eval")
@click.option("--model", default=MODEL, type=click.Choice(MODELS), show_default=True, help=f"Model to use from: {MODELS}")
@click.option("--limit", type=int, default=None, help="Only the first N documents")
@click.option("--run-name", default=None, help="Reuse a run folder to resume it")
def eval_cmd(model, limit, run_name):
    """Run every test document, score it and print the results"""
    run_dir = ROOT / "eval/runs" / (run_name or f"{date.today().isoformat()}_{model}")
    docs = run(model, run_dir, limit)
    click.echo("\n" + summarize(run_dir, docs))
