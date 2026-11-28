import json
from pathlib import Path
from collections import defaultdict

import click

from .checks import check_invoice
from .extractor import ROOT, extract
from .score import fully_correct, score_document

DOCS = ROOT / "data/docs"
TRUTH = ROOT / "data/truth"


def run(model: str, run_dir: Path, limit: int | None) -> list[Path]:
    run_dir.mkdir(parents=True, exist_ok=True)
    docs = sorted(DOCS.glob("*.pdf"))[:limit]

    for pdf in docs:
        out = run_dir / f"{pdf.stem}.json"
        if out.exists():
            click.echo(f"skip {pdf.name} (already done)")
            continue
        try:
            result = extract(pdf, model)
        # keep going with other files
        except Exception as e:
            # write to stderr instead of stdout
            click.echo(f"FAIL {pdf.name} {e}", err=True)
            continue
        result["checks"] = check_invoice(result["data"])
        out.write_text(json.dumps(result, indent=4))
        click.echo(
            f"done   {pdf.name}  ${result['usage']['cost_usd']:.4f}  {result['checks'] or 'ok'}"
        )

    return docs


def summarize(run_dir: Path, docs: list[Path]) -> str:
    field_hits = defaultdict(list)
    n = fully = wrong = caught = good = false_alarms = 0
    cost = seconds = 0.0

    for pdf in docs:
        out = run_dir / f"{pdf.stem}.json"
        if not out.exists():
            continue
        result = json.loads(out.read_text())
        truth = json.loads((TRUTH / f"{pdf.stem}.json").read_text())

        scores = score_document(result["data"], truth)
        for field, ok in scores.items():
            field_hits[field].append(ok)
        fully += fully_correct(scores)

        if truth["_meta"]["total_is_wrong"]:
            wrong += 1
            caught += "total_mismatch" in result["checks"]
        else:
            good += 1
            false_alarms += bool(result["checks"])

        cost += result["usage"]["cost_usd"]
        seconds += result["usage"]["seconds"]
        n += 1

    if n == 0:
        return "No results yet."

    lines = [f"# {run_dir.name}", "", "| Field | Accuracy |", "|---|---|"]
    for field, hits in field_hits.items():
        lines.append(f"| {field} | {sum(hits) / len(hits):.0%} |")
    lines += [
        "",
        f"- Documents: {n}",
        f"- Fully correct: {fully}/{n}",
        f"- Wrong totals caught: {caught}/{wrong}",
        f"- False alarms on good invoices: {false_alarms}/{good}",
        f"- Average cost per document: ${cost / n:.4f}",
        f"- Average seconds per document: {seconds / n:.1f}",
    ]
    report = "\n".join(lines)
    (run_dir / "summary.md").write_text(report)
    return report
