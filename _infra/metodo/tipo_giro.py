"""Tipo di giro e blocchi del sistema (Metodo Yaoki R04, punti G.26 e G.27): valido per qualsiasi progetto.

G.26 — lo script (mai la IA) guarda i file cambiati rispetto al ramo principale (commit, modifiche non
committate e file nuovi). Se sono TUTTI dentro l'elenco in positivo di `.metodo/giro.json`
    {"documenti": ["docs/", ".claude/skills/"]}      (voce con «/» finale = cartella, altrimenti file esatto)
il giro è «leggero»; ogni altro caso è «completo»: nessun file cambiato, nessun elenco, elenco illeggibile,
elenco modificato nello stesso cambio, un file fuori elenco (anche cancellato). Nel dubbio, completo.
Il rapporto del giro è un file di testo con righe `chiave: valore`; il giro del progetto scrive
    tipo: leggero|completo      (senza questa riga vale «completo»: i rapporti di prima di G.26 lo sono)
    commit: <sha>
    esito: VERDE|ROSSO
Il deploy accetta solo un rapporto `tipo: completo`, `esito: VERDE`, sul commit esatto che sta per pubblicare.

G.47 — un giro rosso solo per test e2e si chiude rilanciando 10 volte i soli test falliti (stesso commit, stessa copia,
stesso database di prova). Il rapporto `esito: ROSSO` vale solo con le righe `rilancio_commit`, `rilancio_giri: 10`,
`rilancio_verdi: 10`, `instabili` (test separati da «;») e `diagnosi` (riga aperta nella lista): 10/10 = giro verde.
Un solo rosso, meno di 10 rilanci o un altro commit = rifiutato. `counts_as_red_round` dice che il rilancio non conta
come giro nuovo nel tetto di 2 giri rossi.

G.27 — un passo del giro che fallisce per un blocco del sistema operativo (Smart App Control di Windows)
non è un errore del codice: lo script lo dice e indica dove controllare. Non cambia nessuna impostazione.

G.28 — con --repo il rapporto vale anche per un commit diverso se ha lo stesso tree di git (file identici):
un merge che crea un commit nuovo con gli stessi file non fa rifare il giro. Un solo file diverso = rifiutato.

G.42 (da un allineamento di progetto, G.40) — il rapporto può essere anche il JSON di `rapporto_ci.py`: vale se è una prova,
del workflow e del passo scritti nel blocco `ci` di `.metodo/giro.json` del progetto
    {"ci": {"workflow": "<nome>", "job_obbligatori": ["test"], "passo": "<passo della suite>"}}
con tutti i job «success», i job obbligatori presenti, e lo stesso sha o (con --repo) lo stesso tree.
Senza blocco `ci` un rapporto JSON è rifiutato: nessun nome di progetto sta in questo file.

Uso:
    py tipo_giro.py <repository> [--base <ramo>] [--json]
        stampa «leggero: <motivo>» o «completo: <motivo>» e i file guardati; codice 0, 2 se percorso o ramo mancano
        (ramo base di default: origin/main, altrimenti origin/master)
    py tipo_giro.py --verifica-rapporto <file> --commit <sha> [--repo <percorso>]
        codice 0 = vale per il deploy, 3 = no (con il motivo); il file può essere il JSON di rapporto_ci.py (G.42)
    py tipo_giro.py --prova-deploy <impostazioni.json>             stampa «ci» o «locale» (G.40)
    py tipo_giro.py --ambiente <file di log>                       stampa il messaggio di G.27 se c'è un blocco; codice 0
    sh _infra/metodo/lancia.sh _infra/metodo/tipo_giro.py --copie [--scrivi]
        (solo dalla radice del Metodo) copie generate in <repo>/.metodo/: fresca / vecchia / mancante
"""
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # R.5: testi.py, when it is next to the script
# Radice del Metodo (_infra/metodo/ → radice). Una copia lanciata da un file di /tmp (deploy) non ha genitori:
# lì ROOT serve solo a --copie, quindi si ripiega sulla cartella del file invece di cadere.
ROOT = HERE.parents[1] if len(HERE.parents) > 1 else HERE
REFUSED_CODE = 3
COPY = Path(".metodo") / "tipo_giro.py"
CONFIG = Path(".metodo") / "giro.json"
HEADER = ("# GENERATO da _infra/metodo/tipo_giro.py con --copie --scrivi — NON MODIFICARE:\n"
          "# si cambia l'originale e si rigenera (Metodo Yaoki, G.26).\n")
BLOCK_MARKERS = ("un criterio di controllo dell'applicazione ha bloccato il file",
                 "an application control policy has blocked this file")


def _msg(key: str, **fields) -> str:
    """R.5: a line of the single dictionary; a copy alone (no testi.py next to it) says the key with its data."""
    try:
        import testi
        return testi.messaggio(key, **fields)
    except ALONE:
        return f"{key}: {fields}"


TYPE_NAMES = {"completo": "script.tipo_giro.type_completo", "leggero": "script.tipo_giro.type_leggero"}


def shown_type(tipo: str) -> str:
    """R.5: the type of the round in the language of the root; a copy without the dictionary prints the value itself."""
    try:
        import testi
        return testi.messaggio(TYPE_NAMES[tipo])
    except ALONE:
        return tipo


def git(repo: Path, *args: str) -> str | None:
    """Output of a git command in the repository, or None when it fails."""
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8")
    return r.stdout if r.returncode == 0 else None


def commit_tree(repo: Path, sha: str) -> str | None:
    """The git tree of the commit in the repository, or None when the commit does not exist."""
    out = git(repo, "rev-parse", "--verify", "--quiet", sha + "^{tree}")
    return out.strip() if out else None


def find_base(repo: Path, wanted: str | None) -> str | None:
    """The base branch: the requested one or the first of origin/main, origin/master that exists."""
    for name in ([wanted] if wanted else ["origin/main", "origin/master"]):
        if git(repo, "rev-parse", "--verify", "--quiet", name + "^{commit}"):
            return name
    return None


def changed_files(repo: Path, base: str) -> list[str]:
    """Files changed against the merge-base with `base`: commits, uncommitted changes and new files."""
    mb = (git(repo, "merge-base", base, "HEAD") or base).strip()
    names = (git(repo, "diff", "--name-only", "--no-renames", mb) or "").split("\n")
    names += (git(repo, "ls-files", "--others", "--exclude-standard") or "").split("\n")
    return sorted({n.strip() for n in names if n.strip()})


def read_documents(repo: Path) -> list[str] | None:
    """The list of document paths in .metodo/giro.json, or None when missing, unreadable or empty."""
    try:
        data = json.loads((repo / CONFIG).read_text(encoding="utf-8"))
        items = [p for p in data["documenti"] if isinstance(p, str) and p.strip("/ .")]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return items or None


def in_list(path: str, documents: list[str]) -> bool:
    """True when the file is one of the listed files or inside a listed folder (entry ending with «/»)."""
    return any(path.startswith(d) if d.endswith("/") else path == d for d in documents)


def decide(repo: Path, base: str) -> dict:
    """Light or full round: {tipo, motivo, file, base}. Light only when every changed file is in the list."""
    files = changed_files(repo, base)
    out = {"tipo": "completo", "motivo": "", "file": files, "base": base}
    documents = read_documents(repo)
    if documents is None:
        out["motivo"] = _msg("script.tipo_giro.no_documents", file=CONFIG.as_posix())
    elif not files:
        out["motivo"] = _msg("script.tipo_giro.no_changes")
    elif CONFIG.as_posix() in files:
        out["motivo"] = _msg("script.tipo_giro.config_changes", file=CONFIG.as_posix())
    elif outside := [f for f in files if not in_list(f, documents)]:
        out["motivo"] = _msg("script.tipo_giro.outside", n=len(outside), example=outside[0])
    else:
        out.update(tipo="leggero", motivo=_msg("script.tipo_giro.all_documents", n=len(files)))
    return out


def parse_report(text: str) -> dict:
    """Rows `chiave: valore` of a round report (keys in lowercase)."""
    rows = {}
    for line in text.splitlines():
        if m := re.match(r"^\s*([\w-]+)\s*:\s*(.*?)\s*$", line):
            rows.setdefault(m.group(1).lower(), m.group(2))
    return rows


def prova_deploy(settings: Path) -> str:
    """G.40: «ci» or «locale» from the settings file; missing key = «ci», any other value or unreadable file = «locale»."""
    try:
        value = json.loads(Path(settings).read_text(encoding="utf-8")).get("prova_deploy", "ci")
    except (OSError, ValueError, AttributeError):
        return "locale"
    return value if value in ("ci", "locale") else "locale"


def read_ci(repo: Path | None) -> dict | None:
    """G.42: the `ci` block of .metodo/giro.json (of `repo`, or of the current folder), or None when missing or wrong."""
    try:
        ci = json.loads(((repo or Path.cwd()) / CONFIG).read_text(encoding="utf-8"))["ci"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    if not isinstance(ci, dict) or not isinstance(ci.get("workflow"), str) or not ci["workflow"]:
        return None
    jobs = ci.get("job_obbligatori", [])
    return ci if isinstance(jobs, list) and all(isinstance(j, str) for j in jobs) else None


def check_ci_report(text: str, commit: str, repo: Path | None) -> tuple[int, str]:
    """G.42: (0, reason) when the text is a CI report of rapporto_ci.py good for the deploy of `commit`, otherwise (3, reason).

    Needs the project's `ci` block, prova true, its workflow and step, every job «success» with the required ones present,
    and the same sha or, with `repo`, the same git tree as the commit (identical files, G.28).
    """
    ci = read_ci(repo)
    if ci is None:
        return REFUSED_CODE, _msg("script.tipo_giro.ci_no_block", file=CONFIG.as_posix())
    try:
        rep = json.loads(text)
    except ValueError:
        return REFUSED_CODE, _msg("script.tipo_giro.ci_bad_json")
    if not isinstance(rep, dict) or rep.get("prova") is not True or rep.get("workflow") != ci["workflow"]:
        return REFUSED_CODE, _msg("script.tipo_giro.ci_not_proof", workflow=ci["workflow"])
    if ci.get("passo") and rep.get("passo") != ci["passo"]:
        return REFUSED_CODE, _msg("script.tipo_giro.ci_wrong_step", got=rep.get("passo"), wanted=ci["passo"])
    jobs = rep.get("jobs")
    if not isinstance(jobs, list) or not jobs or not all(isinstance(j, dict) and j.get("esito") == "success" for j in jobs):
        return REFUSED_CODE, _msg("script.tipo_giro.ci_jobs_not_green")
    missing = [n for n in ci.get("job_obbligatori", []) if n not in {j.get("nome") for j in jobs}]
    if missing:
        return REFUSED_CODE, _msg("script.tipo_giro.ci_jobs_missing", jobs=", ".join(missing))
    sha, tree = rep.get("sha"), rep.get("tree")
    if isinstance(sha, str) and len(sha) >= 7 and len(commit) >= 7 and (sha.startswith(commit) or commit.startswith(sha)):
        return 0, _msg("script.tipo_giro.ci_ok_commit", run=rep.get("run_id"))
    if repo is not None and isinstance(tree, str) and tree and tree == commit_tree(Path(repo), commit):
        return 0, _msg("script.tipo_giro.ci_ok_tree", run=rep.get("run_id"), sha=sha, tree=tree[:12])
    return REFUSED_CODE, _msg("script.tipo_giro.ci_other_commit", sha=sha, commit=commit)


RERUNS = 10
ALONE = (ImportError, OSError, AttributeError, KeyError, ValueError)  # R.5: no dictionary next to the copy, or an older one


def valid_rerun(rows: dict) -> str | None:
    """G.47: None when the report rows are a good rerun of the failed e2e tests, otherwise the reason it is not.

    A red round that failed only for e2e tests is closed by rerunning only those tests RERUNS times on the same commit
    (the `commit` row), same copy and same test database: all green = green round, with the unstable tests named in
    `instabili` and the open diagnosis row of the project list in `diagnosi`. One red = red round.
    """
    got, rerun = rows.get("commit", ""), rows.get("rilancio_commit", "")
    if not rerun:
        return _msg("script.tipo_giro.no_rerun")
    if len(rerun) < 7 or len(got) < 7 or not (got.startswith(rerun) or rerun.startswith(got)):
        return _msg("script.tipo_giro.rerun_other_commit", rerun=rerun, got=got)
    if rows.get("rilancio_giri") != str(RERUNS) or rows.get("rilancio_verdi") != str(RERUNS):
        return _msg("script.tipo_giro.rerun_not_green", green=rows.get("rilancio_verdi", "?"), rounds=rows.get("rilancio_giri", "?"), wanted=RERUNS)
    if not rows.get("instabili") or not rows.get("diagnosi"):
        return _msg("script.tipo_giro.rerun_no_diagnosis")
    return None


def counts_as_red_round(report: Path) -> bool:
    """G.47: True when the report is a red round that counts in the cap of 2 red rounds; a valid rerun or a green round does not."""
    try:
        rows = parse_report(Path(report).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return rows.get("esito", "").upper() == "ROSSO" and valid_rerun(rows) is not None


def check_report(report: Path, commit: str, repo: Path | None = None) -> tuple[int, str]:
    """(0, 'ok') when the report is good for the deploy of `commit`, otherwise (3, reason).

    With `repo`, a report for a different commit is accepted when both commits have the same git tree
    (identical files, G.28). A JSON report is a CI report of rapporto_ci.py (G.42).
    """
    try:
        text = Path(report).read_text(encoding="utf-8")
    except (OSError, ValueError) as exc:
        return REFUSED_CODE, _msg("script.tipo_giro.unreadable", error=exc)
    if text.lstrip().startswith(("{", "[")):
        return check_ci_report(text, commit, repo)
    rows = parse_report(text)
    got = rows.get("commit", "")
    reason = "ok"
    if len(commit) < 7 or len(got) < 7 or not (got.startswith(commit) or commit.startswith(got)):
        if repo is None:
            return REFUSED_CODE, _msg("script.tipo_giro.other_commit", got=got or _msg("script.tipo_giro.none"), commit=commit)
        tree = commit_tree(Path(repo), got)
        if tree is None:
            return REFUSED_CODE, _msg("script.tipo_giro.commit_not_found", commit=got or _msg("script.tipo_giro.none"), repo=repo)
        other = commit_tree(Path(repo), commit)
        if other is None:
            return REFUSED_CODE, _msg("script.tipo_giro.commit_not_found", commit=commit, repo=repo)
        if tree != other:
            return REFUSED_CODE, _msg("script.tipo_giro.other_files", got=got, commit=commit)
        reason = _msg("script.tipo_giro.ok_tree", got=got, tree=tree[:12])
    if rows.get("esito", "").upper() == "ROSSO" and "rilancio_commit" in rows and rows.get("tipo", "completo").lower() == "completo":
        bad = valid_rerun(rows)
        if bad:
            return REFUSED_CODE, _msg("script.tipo_giro.red_bad_rerun", reason=bad)
        return 0, _msg("script.tipo_giro.ok_rerun", n=RERUNS, tests=rows["instabili"], diagnosis=rows["diagnosi"])
    if rows.get("esito", "").upper() != "VERDE":
        return REFUSED_CODE, _msg("script.tipo_giro.not_green", esito=rows.get("esito") if "esito" in rows else _msg("script.tipo_giro.missing"))
    if rows.get("tipo", "completo").lower() != "completo":
        return REFUSED_CODE, _msg("script.tipo_giro.light_round")
    return 0, reason


def system_block(text: str) -> str | None:
    """The G.27 message when the text shows an operating system block (Smart App Control), otherwise None."""
    low = text.lower()
    return _msg("script.tipo_giro.system_block") if any(marker in low for marker in BLOCK_MARKERS) else None


def copies_status(root: Path = ROOT) -> list[dict]:
    """Generated copies in the project repositories (same discovery as AGENTS.md, N.2)."""
    sys.path.insert(0, str(HERE))
    import gen_agents
    source = HEADER + Path(__file__).read_text(encoding="utf-8")
    out = []
    for repo in gen_agents.repositories(root):
        copy = repo / COPY
        state = "mancante" if not copy.is_file() else "fresca" if copy.read_text(encoding="utf-8") == source else "vecchia"
        out.append({"repo": repo.relative_to(root).as_posix(), "stato": state})
    return out


def write_copies(root: Path = ROOT, source: str | None = None) -> list[str]:
    """Write the copies (only .metodo/tipo_giro.py). G.24: a source that fails the code standard is not written."""
    sys.path.insert(0, str(HERE))
    import copie_pulite
    text = Path(__file__).read_text(encoding="utf-8") if source is None else source
    bad = copie_pulite.problems(COPY.name, text)
    if bad:
        print(_msg("script.controlla_kernel.copy_not_written", file=COPY.as_posix()))
        for p in bad:
            print(f"  · {p}")
        return []
    written = []
    for s in copies_status(root):
        if s["stato"] != "fresca":
            copy = root / s["repo"] / COPY
            copy.parent.mkdir(exist_ok=True)
            copy.write_text(HEADER + text, encoding="utf-8", newline="\n")
            written.append(s["repo"])
    return written


def option(argv: list[str], name: str) -> str | None:
    """The value after `name` in the arguments, or None."""
    return argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else None


def main(argv: list[str]) -> int:
    """Command line: see the module docstring."""
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    if argv[:1] == ["--copie"]:
        if argv[1:] == ["--scrivi"]:
            for repo in write_copies():
                print(_msg("script.controlla_kernel.copy_written", file=f"{repo}/{COPY.as_posix()}"))
        states = copies_status()
        for s in states:
            print(f"{'✓' if s['stato'] == 'fresca' else '✗'} {s['repo']}/{COPY.as_posix()}: {_msg('script.controlla_kernel.copy_' + s['stato'])}")
        fresh = sum(s["stato"] == "fresca" for s in states)
        print(_msg("script.controlla_kernel.copy_esito", fresh=fresh, total=len(states)))
        return 0 if fresh == len(states) else 1
    if argv[:1] == ["--verifica-rapporto"]:
        report, commit = option(argv, "--verifica-rapporto"), option(argv, "--commit")
        if not report or not commit:
            print(_msg("script.tipo_giro.usage"))
            return 1
        repo = option(argv, "--repo")
        code, why = check_report(Path(report), commit, Path(repo) if repo else None)
        if code:
            print(why, file=sys.stderr)
        else:
            print(_msg("script.tipo_giro.valid", commit=commit) + ("" if why == "ok" else f" — {why}"))
        return code
    if argv[:1] == ["--prova-deploy"]:
        print(prova_deploy(Path(option(argv, "--prova-deploy") or "")))
        return 0
    if argv[:1] == ["--ambiente"]:
        path = option(argv, "--ambiente")
        message = system_block(Path(path).read_text(encoding="utf-8", errors="replace")) if path and Path(path).is_file() else None
        if message:
            print(message)
        return 0
    if argv and not argv[0].startswith("--"):
        repo = Path(argv[0])
        base = find_base(repo, option(argv, "--base")) if repo.is_dir() else None
        if base is None:
            print(_msg("script.tipo_giro.no_base", path=argv[0], base=option(argv, "--base") or "origin/main, origin/master"), file=sys.stderr)
            return 2
        result = decide(repo, base)
        if "--json" in argv:
            print(json.dumps(result, ensure_ascii=False))
        else:
            print(f"{shown_type(result['tipo'])}: {result['motivo']}")
            print(_msg("script.tipo_giro.files_seen", base=base, n=len(result["file"])))
            for f in result["file"]:
                print(f"  {f}")
        return 0
    print(_msg("script.tipo_giro.usage"))
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
