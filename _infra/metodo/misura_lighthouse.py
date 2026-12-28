"""Lighthouse measure on request (Metodo Yaoki R04, punto A.9): SEO and accessibility of an address.

Model: PJ-<nome>/app/deploy/misura_lighthouse.py (Q.25). Used for the scores of the areas, not at every commit:
it needs Chrome, Node (npx lighthouse) and the Internet.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/misura_lighthouse.py <url> --soglie <progetto>/.metodo/soglie-lighthouse.json
    sh _infra/metodo/lancia.sh _infra/metodo/misura_lighthouse.py <url> --soglie <file> --lanci 5
    sh _infra/metodo/lancia.sh _infra/metodo/misura_lighthouse.py --rapporti a.json b.json c.json --soglie <file>   (rapporti già salvati, niente Internet)
La soglia sta nel file del progetto (es. {"seo": 90, "accessibility": 90}), mai nel codice.
Codice di uscita: 0 tutto sopra soglia · 1 una categoria sotto soglia · 2 file soglie, indirizzo o rapporti mancanti.
"""
import argparse
import json
import shutil
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

import testi  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
CATEGORIES = ("seo", "accessibility")
DEFAULT_RUNS = 3


def median_scores(reports: list[dict]) -> dict[str, int]:
    """Median of each category on a 0-100 scale (ValueError if a category is missing in a report)."""
    result = {}
    for cat in CATEGORIES:
        values = []
        for report in reports:
            try:
                values.append(report["categories"][cat]["score"] * 100)
            except (KeyError, TypeError) as exc:
                raise ValueError(testi.messaggio("script.misura_lighthouse.category_missing", ROOT, cat=cat)) from exc
        result[cat] = round(statistics.median(values))
    return result


def check(scores: dict[str, int], thresholds: dict[str, int]) -> list[str]:
    """Categories below their threshold, as «seo 80 < 90» (empty list = ok)."""
    return [f"{cat} {scores[cat]} < {limit}" for cat, limit in thresholds.items() if cat in scores and scores[cat] < limit]


def run_lighthouse(url: str, runs: int) -> list[dict]:
    """Run Lighthouse `runs` times and return the reports (needs Chrome, Node and the Internet)."""
    npx = shutil.which("npx")
    if not npx:
        raise RuntimeError(testi.messaggio("script.misura_lighthouse.npx_missing", ROOT))
    reports = []
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(runs):
            out = Path(tmp) / f"r{i}.json"
            cmd = [npx, "--yes", "lighthouse", url, "--only-categories=" + ",".join(CATEGORIES),
                   "--chrome-flags=--headless=new", "--output=json", f"--output-path={out}", "--quiet"]
            subprocess.run(cmd, check=True, capture_output=True)
            reports.append(json.loads(out.read_text(encoding="utf-8")))
    return reports


def main(argv: list[str] | None = None) -> int:
    """Print the medians and exit 1 if a category is below its threshold, 2 on missing inputs."""
    parser = argparse.ArgumentParser(description=testi.messaggio("script.misura_lighthouse.usage", ROOT))
    parser.add_argument("url", nargs="?")
    parser.add_argument("--lanci", type=int, default=DEFAULT_RUNS)
    parser.add_argument("--rapporti", nargs="+")
    parser.add_argument("--soglie", required=True,
                        help=testi.messaggio("script.misura_lighthouse.thresholds_help", ROOT))
    args = parser.parse_args(argv)
    soglie = Path(args.soglie)
    if not soglie.is_file():
        print(testi.messaggio("script.misura_lighthouse.thresholds_missing", ROOT, path=soglie),
              file=sys.stderr)
        return 2
    if args.rapporti:
        reports = [json.loads(Path(p).read_text(encoding="utf-8")) for p in args.rapporti]
    elif args.url:
        reports = run_lighthouse(args.url, args.lanci)
    else:
        print(testi.messaggio("script.misura_lighthouse.address_or_reports", ROOT), file=sys.stderr)
        return 2
    scores = median_scores(reports)
    problems = check(scores, json.loads(soglie.read_text(encoding="utf-8")))
    print(testi.messaggio("script.misura_lighthouse.medians", ROOT, runs=len(reports),
                          scores=", ".join(f"{k} {v}" for k, v in scores.items())))
    for p in problems:
        print(testi.messaggio("script.misura_lighthouse.below_threshold", ROOT, problem=p))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
