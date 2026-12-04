import json
from pathlib import Path
from collections import defaultdict

import click

from .checks import check_invoice
from .extractor import ROOT, extract
from .score import fully_correct, score_document
from .documents import MEDIA_TYPES

DOCS = ROOT / "data/docs"
TRUTH = ROOT / "data/truth"


def run(model: str, run_dir: Path, limit: int | None) -> list[Path]:
    run_dir.mkdir(parents=True, exist_ok=True)
    docs = sorted(p for p in DOCS.iterdir() if p.suffix.lower() in MEDIA_TYPES)[:limit]

    for doc in docs:
        out = run_dir / f"{doc.stem}.json"
        if out.exists():
            click.echo(f"skip {doc.name} (already done)")
            continue
        try:
            result = extract(doc, model)
        # keep going with other files
        except Exception as e:
            # write to stderr instead of stdout
            click.echo(f"FAIL {doc.name} {e}", err=True)
            continue
        result["checks"] = check_invoice(result["data"])
        out.write_text(json.dumps(result, indent=4))
        click.echo(
            f"done   {doc.name}  ${result['usage']['cost_usd']:.4f}  {result['checks'] or 'ok'}"
        )

    return docs


def summarize(run_dir: Path, docs: list[Path]) -> str:
    field_hits = defaultdict(list)
    by_variant = defaultdict(lambda: [0, 0])
    n = fully = should_flag = caught = 0
    false_alarms = misreads_caught = 0
    auto_posted = auto_posted_wrong = 0
    cost = seconds = 0.0

    for doc in docs:
        out = run_dir / f"{doc.stem}.json"
        if not out.exists():
            continue
        result = json.loads(out.read_text())
        truth = json.loads((TRUTH / f"{doc.stem}.json").read_text())
        meta = truth["_meta"]

        scores = score_document(result["data"], truth)
        for field, ok in scores.items():
            field_hits[field].append(ok)
        correct = fully_correct(scores)
        fully += correct

        variant = meta.get("variant", "clean")
        by_variant[variant][0] += correct
        by_variant[variant][1] += 1
        
        expected = set(meta.get(
            "expected_checks", 
            ["total_mismatch"] if meta["total_is_wrong"] else [],
        ))
        got = set(result["checks"])

        if expected:
            should_flag += 1
            caught += expected <= got


        unexpected = got - expected
        if unexpected and correct:
            false_alarms += 1
        elif unexpected:
            misreads_caught += 1

        confidence = result["data"].get("confidence")
        if confidence == "high" and not got:
            auto_posted += 1
            auto_posted_wrong += not correct
        
        cost += result["usage"]["cost_usd"]
        seconds += result["usage"]["seconds"]
        n += 1

    if n == 0:
        return "No results yet."

    lines = [f"# {run_dir.name}", "", "| Field | Accuracy |", "|---|---|"]
    for field, hits in field_hits.items():
        lines.append(f"| {field} | {sum(hits) / len(hits):.0%} |")

    lines += ["", "| Variant | Fully correct |", "|---|---|"]
    for variant, (ok, total) in sorted(by_variant.items()):
        lines.append(f"| {variant} | {ok}/{total} |")
    
    lines += [
        "",
        f"- Documents: {n}",
        f"- Fully correct: {fully}/{n}",
        f"- Expected flags raised: {caught}/{should_flag}",
        f"- Misreads caught by checks: {misreads_caught}",
        f"- False alarms (correct document flagged): {false_alarms}/{n}",
        f"- Auto-post (high confidence, no flags): {auto_posted}/{n}, wrong: {auto_posted_wrong}",
        f"- Sent to review: {n - auto_posted}/{n}",
        f"- Average cost per document: ${cost / n:.4f}",
        f"- Average seconds per document: {seconds / n:.1f}",
    ]
    report = "\n".join(lines)
    (run_dir / "summary.md").write_text(report)
    return report
