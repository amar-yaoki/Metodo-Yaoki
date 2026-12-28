"""Guardia delle prove (Metodo Yaoki R04, punto P.10): niente PROVA FALSA in una lista al commit.

Il pre-commit del repo documentale la chiama. Per ogni lista ACCETTAZIONE nel commit prende solo
le righe cambiate dal commit e ci applica gli stessi controlli del Piano:
    commit:<hash>        il commit esiste (P.1)
    ci:<run>             la CI è verde e girata sul commit della riga (P.2)
    test:/controllo:     il file esiste (P.3, P.7)
    verificato + test:   senza ci: o giro: avvisa (G.21)
    provato + test:      serve un run della suite (ci:, giro: o suite:); senza, avviso fino a suite_blocco_dal
                         (guardia.json), poi blocco; un suite: mancante, rosso o su un commit vecchio blocca (G.34)
Una prova falsa blocca il commit (codice 3). Una prova non verificabile (repo o CI non leggibili)
dà solo un avviso. Le righe non toccate dal commit non bloccano mai.
Una riga non può citare il commit in cui viene scritta: prima il lavoro, poi la riga.

Uso: .githooks/pre-commit chiama  sh _infra/metodo/lancia.sh _infra/metodo/guardia_prove.py
"""
import fnmatch
import json
from datetime import date
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "piano"))
import gen_piano  # noqa: E402
from guardia import LIST_NAME, _msg, changed, git, judgement_day, load  # noqa: E402

# Only this code blocks: any other failure (a broken guard) lets the commit through with a warning (pre-commit).
BLOCK_CODE = 3


def code_dir(repo: Path, path: str) -> Path:
    """Where test: paths and code commits of a list live: PJ-x/app for a project list, else the repo itself."""
    parts = Path(path).parts
    if len(parts) > 2 and parts[0].startswith("PJ-") and parts[1] == "docs":
        return repo / parts[0] / "app"
    return repo


def origin_lookup(code: Path, path: str) -> tuple[str, int] | None:
    """P.14: (origin branch, commits behind) when a test: path exists in origin/<main branch> of the code repo, else None."""
    def run(*a: str) -> str:
        """Output of a git command in the code repo (raises when it fails)."""
        return subprocess.run(["git", "-C", str(code), *a], check=True, capture_output=True, text=True,
                              env=gen_piano.git_env()).stdout
    try:
        try:
            ref = run("symbolic-ref", "--short", "refs/remotes/origin/HEAD").strip()
        except subprocess.CalledProcessError:
            ref = next(r for r in ("origin/main", "origin/master") if run("rev-parse", "--verify", "-q", r).strip())
        files = run("ls-tree", "-r", "--name-only", ref).splitlines()
        if not any(fnmatch.fnmatch(f, path) or fnmatch.fnmatch(f, "*/" + path) for f in files):
            return None
        return ref, int(run("rev-list", "--count", f"HEAD..{ref}").strip() or 0)
    except (subprocess.CalledProcessError, StopIteration, OSError, ValueError):
        return None


def suite_problem(repo: Path, code: Path, rel: str, row_commits: list[str]) -> str | None:
    """G.34: why a suite: report is not a proof for the row (missing, red, or run on a commit without the row's), or None."""
    f = repo / rel
    if not f.is_file():
        return _msg("script.guardia_prove.suite_missing")
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
    except ValueError:
        return _msg("script.guardia_prove.suite_unreadable")
    if data.get("falliti", 1) != 0:
        return _msg("script.guardia_prove.suite_red", n=data.get("falliti"))
    for tag in row_commits:
        ref = tag.split(":", 1)[1].strip()
        where = repo if ref.lower().startswith("docs@") else code
        ref = ref.split("@", 1)[-1]
        ok = subprocess.run(["git", "-C", str(where), "merge-base", "--is-ancestor", ref, str(data.get("commit", ""))],
                            capture_output=True).returncode == 0
        if not ok:
            return _msg("script.guardia_prove.suite_other_commit", commit=data.get("commit"), ref=ref)
    return None


def check_staged(repo: Path, fetch=None, today: date | None = None) -> tuple[list[str], list[str]]:
    """(blocks, warnings) for the rows changed by the staged lists of repo; fetch(run_id) reads a CI run."""
    blocks, warns = [], []
    today = today or judgement_day()
    suite_day = date.fromisoformat(load(HERE / "guardia.json", {}).get("suite_blocco_dal", "9999-12-31"))
    staged = git(repo, "diff", "--cached", "--name-only", "--diff-filter=ACMR").splitlines()
    for path in (p for p in staged if LIST_NAME.search(p)):
        after = git(repo, "show", f":{path}")
        ids, _ = changed(git(repo, "show", f"HEAD:{path}"), after)
        data = gen_piano.parse(after)
        for sec in data["sections"]:
            sec["items"] = [it for it in sec["items"] if it["id"] in ids]
        if not any(sec["items"] for sec in data["sections"]):
            continue
        code = code_dir(repo, path)
        gen_piano.verify_commits(data, {"app": code, "docs": repo})
        has_ci = any(t.lower().startswith("ci:") for s in data["sections"] for it in s["items"] for t in it.get("prove") or [])
        if has_ci:
            gen_piano.verify_ci(data, fetch or gen_piano.gh_fetcher(code))
        gen_piano.verify_tests(data, code)
        # G.21: «verificato» with a test: but no run (ci: or giro:) is only a warning for now.
        for sec in data["sections"]:
            for it in sec["items"]:
                tags = [t.strip().lower() for t in it.get("prove") or []]
                if it["stato"] == "verificato" and any(t.startswith("test:") for t in tags)                         and not any(t.startswith(("ci:", "giro:")) for t in tags):
                    warns.append(_msg("script.guardia_prove.verified_no_run", file=Path(path).name, item=it["id"]))
                # G.34: «provato» with a test: needs a run of the whole suite (ci:, giro: or suite:).
                if it["stato"] == "provato" and any(t.startswith("test:") for t in tags):
                    name = _msg("script.guardia_prove.row", file=Path(path).name, item=it["id"])
                    if not any(t.startswith(("ci:", "giro:", "suite:")) for t in tags):
                        (blocks if today >= suite_day else warns).append(
                            _msg("script.guardia_prove.tested_no_run_project", row=name, day=suite_day.strftime("%d/%m/%Y")) if HERE.name == ".metodo"
                            else _msg("script.guardia_prove.tested_no_run", row=name))
                    raw = [t.strip() for t in it.get("prove") or []]
                    for t in (x for x in raw if x.lower().startswith("suite:")):
                        why = suite_problem(repo, code, t.split(":", 1)[1].strip(),
                                            [x for x in raw if x.lower().startswith("commit:")])
                        if why:
                            blocks.append(f"{name}: {t}: {why} (G.34)")
        # P.14: a test: missing in the local copy but present in origin/<main branch> is a stale copy, not a false proof.
        for sec in data["sections"]:
            for it in sec["items"]:
                for v in it.get("verifiche", []):
                    if v["ok"] is False and v["dove"] == "test" and code.is_dir():
                        hit = origin_lookup(code, v["tag"].split(":", 1)[1].strip())
                        if hit:
                            v["ok"] = None
                            v["msg"] = _msg("script.guardia_prove.stale_copy", n=hit[1], branch=hit[0])
        # G.9: without the code folder (CI, or a PC without PJ-x/app) a code commit can't be checked:
        # not verifiable, never a false proof. 'commit:docs@' stays checked against this repository.
        missing = None if code.is_dir() else code.relative_to(repo).as_posix()
        for sec in data["sections"]:
            for it in sec["items"]:
                for v in it.get("verifiche", []):
                    if missing and v["ok"] is False and v["tag"].lower().startswith("commit:") \
                            and not v["tag"].split(":", 1)[1].strip().lower().startswith("docs@"):
                        v["ok"], v["msg"] = None, _msg("script.guardia_prove.no_code_folder", folder=missing)
                    line = _msg("script.guardia_prove.row", file=Path(path).name, item=it["id"]) + f": {v['tag']}: {v['msg']}"
                    if v["ok"] is False:
                        blocks.append(line)
                    elif v["ok"] is None:
                        warns.append(line)
    return blocks, warns


def main() -> int:
    """pre-commit entry point: exit BLOCK_CODE when a changed row carries a false proof."""
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    repo = Path(git(Path.cwd(), "rev-parse", "--show-toplevel").strip() or ".")
    blocks, warns = check_staged(repo)
    for w in warns:
        print(_msg("script.guardia_prove.warning", problem=w), file=sys.stderr)
    if blocks:
        for b in blocks:
            print(_msg("script.guardia_prove.false_proof", problem=b), file=sys.stderr)
        print(_msg("script.guardia_prove.blocked"), file=sys.stderr)
        return BLOCK_CODE
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
