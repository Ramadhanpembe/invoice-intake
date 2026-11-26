import json
import random
from pathlib import Path

import click

from invoice_data import make_invoice_data
from invoice_drawer import draw_invoice_pdf


parent = Path(__file__).resolve().parent.parent

@click.command()
@click.option("-s", "--seed", type=int, default=100, help="The seed for reproducibility")
@click.option("-c", "--count", type=int, default=1, help="The number of invoices to generate")
@click.option(
    "-o", "--out", type=Path, default=parent / "data",
    help="The main directory to store the invoices and their truth files"
)
def main(seed: int, count: int, out: Path) -> None:
    docs_dir = out / "docs"
    truth_dir = out / "truth"

    docs_dir.mkdir(parents=True, exist_ok=True)
    truth_dir.mkdir(parents=True, exist_ok=True)

    rng = random.Random(seed)
    for num in range(1, count + 1):
        data = make_invoice_data(rng, num)
        draw_invoice_pdf(data, docs_dir / f"inv_{num:03d}.pdf")

        with open(truth_dir / f"inv_{num:03d}.json", "w") as f:
            f.write(json.dumps(data, indent=4))

        flag = " <- total is wrong on purpose" if data["_meta"]["total_is_wrong"] else ""
        click.echo(f"inv_{num:03d}: {len(data['rows'])} rows, total {data['total']:,.2f} {data['currency']}{flag}")


if __name__ == "__main__":
    main()