"""Regola «non peggiorare» (Metodo Yaoki R04, punto G.15).

Misura il progetto com'è ora (solo i file che git conosce: tracciati e nuovi, mai gli ignorati come .venv) e il ramo base (estratto con `git archive` in una cartella temporanea) con le
funzioni di `misura_aree.py`, e confronta ogni misura numerica. Peggiora se il valore è maggiore della base;
uguale o in calo non blocca. Un tetto in `<progetto>/.metodo/soglie.json` (`{"except_exception": {"tetto": 56}}`)
non può essere superato anche se la base è più alta. «Non misurato» su un lato non blocca e non conta.
G.56: se il progetto ha codice e il programma che lo misura manca, blocca e dice come installarlo; senza quel codice passa.

Uso (dalla radice del Metodo, o dal pre-commit/CI del progetto):
    sh _infra/metodo/lancia.sh _infra/metodo/non_peggiorare.py <percorso-progetto> [--base <ramo>]
Il ramo base di default è origin/main, altrimenti origin/master (il primo che esiste).
Codice di uscita: 0 nessuna misura peggiora, 3 almeno una peggiora o manca un programma (blocco), 2 percorso o ramo base inesistente.
"""
import json
import re
import subprocess
import sys
import tempfile
import tarfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import misura_aree  # noqa: E402
from misura_aree import _msg, label  # noqa: E402


def git(root: Path, *args: str) -> subprocess.CompletedProcess:
    """Runs git in root with the given arguments and returns the completed process (bytes output)."""
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True)


def find_base(root: Path, wanted: str | None) -> str | None:
    """The base branch to compare with: the requested one or the first of origin/main, origin/master."""
    for name in ([wanted] if wanted else ["origin/main", "origin/master"]):
        if git(root, "rev-parse", "--verify", "--quiet", name + "^{commit}").returncode == 0:
            return name
    return None


def extract(root: Path, base: str, dest: Path) -> bool:
    """Extract the project folder as it is on the base branch into dest with `git archive`."""
    top = Path(git(root, "rev-parse", "--show-toplevel").stdout.decode().strip())
    prefix = root.resolve().relative_to(top.resolve()).as_posix()
    spec = base if prefix == "." else f"{base}:{prefix}"
    r = git(top if prefix == "." else root, "archive", "--format=tar", spec)
    if r.returncode != 0:
        return False
    tmp_tar = dest / ".base.tar"
    tmp_tar.write_bytes(r.stdout)
    with tarfile.open(tmp_tar) as t:
        t.extractall(dest, filter="data")
    tmp_tar.unlink()
    return True


def snapshot(root: Path, dest: Path) -> bool:
    """Copy into dest the files git knows in root (tracked + new, never ignored ones like .venv); False if not a repo."""
    r = git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    if r.returncode != 0:
        return False
    for rel in filter(None, r.stdout.decode("utf-8", "replace").split("\0")):
        src = root / rel
        if src.is_file():
            (dest / rel).parent.mkdir(parents=True, exist_ok=True)
            (dest / rel).write_bytes(src.read_bytes())
    return True


def measures(root: Path, tokens: tuple[str, ...] = ()) -> dict[str, str]:
    """The measures of A.8 as {name: value}; `tokens` are left out of the fixed colours (G.39)."""
    return {name: val for name, val, _ in misura_aree.rows(root, tokens=tokens)}


def slug(name: str) -> str:
    """Key of a measure in soglie.json: `except Exception` -> `except_exception`."""
    return re.sub(r"\W+", "_", name.lower()).strip("_")


def confronta(base: dict[str, str], ora: dict[str, str], soglie: dict) -> tuple[list[str], list[str]]:
    """Table rows `| Misura | Base | Ora | Esito |` and the list of blocking messages."""
    lines, bad = [], []
    for name, now in ora.items():
        before = base.get(name, misura_aree.missing())
        if not (before.isdigit() and now.isdigit()):
            lines.append(_msg("script.non_peggiorare.row_not_measured", name=label(name), before=before, now=now))
            continue
        b, n = int(before), int(now)
        tetto = soglie.get(slug(name), {}).get("tetto")
        if n > b:
            bad.append(_msg("script.non_peggiorare.worse", name=label(name), before=b, now=n, more=n - b))
            esito = _msg("script.non_peggiorare.outcome_worse", more=n - b)
        elif tetto is not None and n > tetto:
            bad.append(_msg("script.non_peggiorare.over", name=label(name), now=n, ceiling=tetto, more=n - tetto))
            esito = _msg("script.non_peggiorare.outcome_over", ceiling=tetto)
        else:
            esito = "ok"
        if n > b and tetto is not None and n > tetto:
            bad[-1] += _msg("script.non_peggiorare.also_over", ceiling=tetto)
        lines.append(f"| {label(name)} | {b} | {n} | {esito} |")
    return lines, bad


def main(argv: list[str]) -> int:
    """Compares the project with the base branch and prints the table; exit 3 if a measure gets worse or a program is missing, 2 on bad input."""
    args = argv[1:]
    wanted = None
    if "--base" in args:
        i = args.index("--base")
        wanted = args[i + 1] if i + 1 < len(args) else ""
        args = args[:i] + args[i + 2:]
    if len(args) != 1 or not Path(args[0]).is_dir() or wanted == "":
        print(_msg("script.non_peggiorare.usage"),
              file=sys.stderr)
        return 2
    root = Path(args[0]).resolve()
    base = find_base(root, wanted)
    if base is None:
        print(_msg("script.non_peggiorare.no_base", base=wanted or "origin/main, origin/master", folder=root), file=sys.stderr)
        return 2
    path = root / ".metodo" / "soglie.json"
    soglie = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    tokens = misura_aree.tokens_files(root)  # G.39: same exclusion for the base and for now
    with tempfile.TemporaryDirectory() as tmp:
        if not extract(root, base, Path(tmp)):
            print(_msg("script.non_peggiorare.base_not_extracted", base=base, folder=root), file=sys.stderr)
            return 2
        before = measures(Path(tmp), tokens)
    with tempfile.TemporaryDirectory() as tmp:
        if not snapshot(root, Path(tmp)):
            print(_msg("script.non_peggiorare.not_a_repo", folder=root), file=sys.stderr)
            return 2
        now = measures(Path(tmp), tokens)
        absent = misura_aree.programs_missing(Path(tmp))
    lines, bad = confronta(before, now, soglie)
    print(_msg("script.non_peggiorare.project", name=root.name, base=base))
    print(_msg("script.non_peggiorare.header"))
    print("\n".join(lines))
    if bad:
        print(_msg("script.non_peggiorare.block", problems="\n- ".join(bad)), file=sys.stderr)
    if absent:
        packages = " ".join(misura_aree.PACKAGES.get(name, name) for name in absent)
        print(_msg("script.non_peggiorare.no_program", programs="\n".join(f"- {n} ({', '.join(ls)})" for n, ls in absent.items()),
                   command=f'"{sys.executable}" -m pip install {packages}'), file=sys.stderr)
    return 3 if bad or absent else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv))
