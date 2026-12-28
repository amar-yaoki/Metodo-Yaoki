"""A.9 (lista METODO): misura Lighthouse a richiesta, soglia dal file del progetto, mediana di 3 lanci, test senza Internet."""
import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "misura_lighthouse.py"
sys.path.insert(0, str(SCRIPT.parent))


def report(seo: float, acc: float) -> dict:
    return {"categories": {"seo": {"score": seo}, "accessibility": {"score": acc}}}


def write_reports(tmp: Path, values: list[tuple[float, float]]) -> list[str]:
    paths = []
    for i, (s, a) in enumerate(values):
        p = tmp / f"r{i}.json"
        p.write_text(json.dumps(report(s, a)), encoding="utf-8")
        paths.append(str(p))
    return paths


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)


def test_median_of_three_ignores_one_outlier(tmp_path):
    import misura_lighthouse as m
    scores = m.median_scores([report(0.50, 0.9), report(0.92, 0.9), report(0.93, 0.9)])
    assert scores == {"seo": 92, "accessibility": 90}


def test_below_threshold_exits_1_and_names_the_category(tmp_path):
    soglie = tmp_path / "soglie.json"
    soglie.write_text(json.dumps({"seo": 90, "accessibility": 90}), encoding="utf-8")
    r = run("--rapporti", *write_reports(tmp_path, [(0.8, 0.95)] * 3), "--soglie", str(soglie))
    assert r.returncode == 1 and "seo 80 < 90" in r.stdout and "accessibility" not in r.stdout.split("SOTTO")[1]


def test_all_above_threshold_exits_0(tmp_path):
    soglie = tmp_path / "soglie.json"
    soglie.write_text(json.dumps({"seo": 90, "accessibility": 90}), encoding="utf-8")
    r = run("--rapporti", *write_reports(tmp_path, [(0.95, 0.96)] * 3), "--soglie", str(soglie))
    assert r.returncode == 0 and "seo 95" in r.stdout


def test_threshold_is_never_in_the_code(tmp_path):
    """Without the project file there is no default 90: the script stops with exit 2 and says where the file goes."""
    r = run("--rapporti", *write_reports(tmp_path, [(0.95, 0.96)] * 3), "--soglie", str(tmp_path / "manca.json"))
    assert r.returncode == 2 and "soglie" in r.stderr
