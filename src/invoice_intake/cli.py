import json
from pathlib import Path

import click

from .extractor import extract, MODEL


@click.group()
def main():
    """Invoice intake pipeline."""


@main.command("extract")
@click.argument("pdf", type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.option("--model", type=str, default=MODEL, show_default=True, help="The model to use.")
def extract_cmd(pdf: Path, model: str):
    """Extract one or the whole directory of invoices to json"""
    result = extract(pdf, model)
    click.echo(json.dumps(result, indent=4))
