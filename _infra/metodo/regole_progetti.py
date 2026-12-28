"""Regole del Metodo che chiedono qualcosa ai progetti (Metodo Yaoki R04, punto G.23).

REGOLE è il registro: una voce per regola (ID, titolo breve, cosa deve esserci, funzione di controllo).
Il controllo parte da qui, dalla radice del Metodo, non dalla copia nel progetto. Avvisa solo per le regole
che nella lista ACCETTAZIONE del Metodo sono `verificato` o `provato`. È solo un avviso: non blocca niente.
Quando una regola nuova chiede qualcosa ai progetti, la Regia del Metodo la aggiunge a REGOLE nello stesso punto.
"punto" (facoltativo): il punto della lista che decide da quando la regola si controlla, se l'ID della regola non è un punto (N.19).

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/regole_progetti.py [<PJ-cartella>]    ✓/✗ per regola, per ogni progetto; codice 1 se ne manca una
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "_infra" / "piano"))
import controlla_dichiarati  # noqa: E402
import controlla_kernel  # noqa: E402
import gen_agents  # noqa: E402
import gen_skill  # noqa: E402
import originali  # noqa: E402
import testi  # noqa: E402

HOOK_DIRS = (".githooks", "deploy/hooks", ".github/workflows")


def _read(f: Path) -> str:
    return f.read_text(encoding="utf-8").replace("\r\n", "\n")


def is_metodo_root(folder: Path) -> bool:
    """True for the root of a checkout of the Metodo (it has the scripts of the Metodo)."""
    return (folder / "_infra" / "metodo" / "gen_agents.py").is_file()


def _copia_fresca(copy: Path, want: str, rel: Path, lingua: str = "it") -> str | None:
    """None when the copy is there and equal to the model; else the problem."""
    if not copy.is_file():
        return testi.t("cli.reason_file_missing", lingua).format(file=rel.as_posix())
    if copy.read_text(encoding="utf-8") != want:
        return testi.t("cli.reason_copy_stale", lingua).format(file=rel.as_posix())
    return None


def _copia_o_originale(repo: Path, rel: Path, want: str, lingua: str = "it") -> str | None:
    """N.58: at the root of the Metodo the script is the original in _infra/metodo/ (it must be there); elsewhere the fresh copy `rel`."""
    if is_metodo_root(repo):
        original = Path("_infra") / "metodo" / rel.name
        return None if (repo / original).is_file() else testi.t("cli.reason_file_missing", lingua).format(file=original.as_posix())
    return _copia_fresca(repo / rel, want, rel, lingua)


def _lingua_copie(root: Path, lingua: str) -> str | None:
    """R.5: nella copia pubblica le copie di un progetto sono nella sua lingua; nel banco di lavoro nell'originale."""
    return lingua if originali.scambiata(root) else None


def check_k1(repo: Path, root: Path = ROOT, lingua: str = "it") -> str | None:
    """K.1: KERNEL.md with the machine-read sections, and a fresh copy of controlla_kernel.py in .metodo/."""
    kernel = repo / "KERNEL.md"
    if not kernel.is_file():
        return testi.t("cli.reason_kernel_missing", lingua)
    parsed = controlla_kernel.parse_kernel(_read(kernel))
    if not parsed["invarianti"].strip() or not parsed["file"] or not parsed["test"]:
        return testi.t("cli.reason_kernel_sections", lingua)
    want = controlla_kernel.HEADER + (root / "_infra" / "metodo" / "controlla_kernel.py").read_text(encoding="utf-8")
    if problem := _copia_o_originale(repo, controlla_kernel.COPY, want, lingua):
        return problem
    return None


def check_n2(repo: Path, root: Path = ROOT, lingua: str = "it") -> str | None:
    """N.2: AGENTS.md equal to the generated one; at the root of the Metodo AGENTS.md is the original (N.58): it must be there."""
    f = repo / "AGENTS.md"
    if not f.is_file():
        return testi.t("cli.reason_file_missing", lingua).format(file="AGENTS.md")
    if is_metodo_root(repo):
        return None
    return None if _read(f) == gen_agents.render(root, _lingua_copie(root, lingua)) else testi.t("cli.reason_agents_stale", lingua)


def check_n4(repo: Path, root: Path = ROOT, lingua: str = "it") -> str | None:
    """N.4: every skill of the Metodo fresh in .claude/skills/."""
    bad = []
    for m in gen_skill.modules(root):
        f = repo / gen_skill.SKILLS / m / "SKILL.md"
        if not f.is_file() or _read(f) != gen_skill.render(m, root, _lingua_copie(root, lingua)):
            bad.append(m)
    return testi.t("cli.reason_skills", lingua).format(elenco=", ".join(bad)) if bad else None


def _chiamato(repo: Path, script: str, lingua: str = "it") -> str | None:
    """None when a hook or a CI workflow of the repository names the script; else the problem."""
    for d in HOOK_DIRS:
        for f in (repo / d).rglob("*") if (repo / d).is_dir() else []:
            if f.is_file() and script in f.read_text(encoding="utf-8", errors="replace"):
                return None
    return testi.t("cli.reason_not_called", lingua).format(script=script, cartelle=", ".join(HOOK_DIRS))


def check_g15(repo: Path, root: Path = ROOT, lingua: str = "it") -> str | None:
    """G.15: .metodo/soglie.json present and `non_peggiorare` called by a hook or a CI workflow."""
    if not (repo / ".metodo" / "soglie.json").is_file():
        return testi.t("cli.reason_file_missing", lingua).format(file=".metodo/soglie.json")
    return _chiamato(repo, "non_peggiorare", lingua)


def check_g26(repo: Path, root: Path = ROOT, lingua: str = "it") -> str | None:
    """G.26: fresh copy of tipo_giro.py in .metodo/ and .metodo/giro.json present."""
    import tipo_giro
    want = tipo_giro.HEADER + (root / "_infra" / "metodo" / "tipo_giro.py").read_text(encoding="utf-8")
    if problem := _copia_o_originale(repo, tipo_giro.COPY, want, lingua):
        return problem
    if not (repo / tipo_giro.CONFIG).is_file():
        return testi.t("cli.reason_file_missing", lingua).format(file=tipo_giro.CONFIG.as_posix())
    return None


def check_g43(repo: Path, root: Path = ROOT, lingua: str = "it") -> str | None:
    """G.43: fresh copy of non_copiare.py in .metodo/, .metodo/copie.json present and the copy called by a hook or CI."""
    import non_copiare
    want = non_copiare.HEADER + _read(root / "_infra" / "metodo" / "non_copiare.py")
    if problem := _copia_o_originale(repo, non_copiare.COPY, want, lingua):
        return problem
    if not (repo / non_copiare.CONFIG).is_file():
        return testi.t("cli.reason_file_missing", lingua).format(file=non_copiare.CONFIG.as_posix())
    return _chiamato(repo, "non_copiare", lingua)


def _both(repo: Path) -> list[Path]:
    """The repository (<progetto>/app) and its project folder: a file may live in either."""
    return [repo, repo.parent]


def check_giro_pulito(repo: Path, root: Path = ROOT, lingua: str = "it") -> str | None:
    """N.19: a fixed rule in the Claude permissions (allow) that launches the project's clean run (giro_pulito.py)."""
    for base in _both(repo):
        for name in ("settings.json", "settings.local.json"):
            f = base / ".claude" / name
            if f.is_file():
                allow = json.loads(f.read_text(encoding="utf-8")).get("permissions", {}).get("allow", [])
                if any("giro_pulito" in r for r in allow):
                    return None
    return testi.t("cli.reason_clean_round", lingua)


def check_cartelle(repo: Path, root: Path = ROOT, lingua: str = "it") -> str | None:
    """nuovo-progetto:2: CLAUDE.md that imports an AGENTS.md that exists, a list ACCETTAZIONE and a Piano."""
    claude = [b / "CLAUDE.md" for b in _both(repo) if (b / "CLAUDE.md").is_file()]
    if not claude:
        return testi.t("cli.reason_file_missing", lingua).format(file="CLAUDE.md")
    imports = [(f, m.group(1)) for f in claude for m in re.finditer(r"^@(\S*AGENTS\.md)\s*$", _read(f), re.MULTILINE)]
    if not imports:
        return testi.t("cli.reason_claude_imports", lingua)
    if not any((f.parent / target).is_file() for f, target in imports):
        f, target = imports[0]
        return testi.t("cli.reason_claude_target", lingua).format(target=target, cartella=f.parent.as_posix())
    project = repo.parent
    if not list((project / "docs" / "internal").glob("ACCETTAZIONE-*-R*.md")):
        return testi.t("cli.reason_acceptance_missing", lingua)
    if not list((project / "docs" / "progettuali").glob("PIANO-*.html")):
        return testi.t("cli.reason_plan_missing", lingua)
    return None


def check_manuale(repo: Path, root: Path = ROOT, lingua: str = "it") -> str | None:
    """documentazione:2: a «grande» project (.metodo/impostazioni.json: "grande": true) has the Manuale tecnico."""
    f = repo / ".metodo" / "impostazioni.json"
    if not f.is_file() or not json.loads(f.read_text(encoding="utf-8")).get("grande"):
        return None
    if not list((repo / "docs" / "manuale").glob("MANUALE-TECNICO-*.tex")):
        return testi.t("cli.reason_manual_missing", lingua)
    return None


def check_anteprima(repo: Path, root: Path = ROOT, lingua: str = "it") -> str | None:
    """lavoro:4: .claude/launch.json with at least one preview configuration."""
    for base in _both(repo):
        f = base / ".claude" / "launch.json"
        if f.is_file() and json.loads(f.read_text(encoding="utf-8")).get("configurations"):
            return None
    return testi.t("cli.reason_preview_missing", lingua)


def check_smoke(repo: Path, root: Path = ROOT, lingua: str = "it") -> str | None:
    """operazioni:2: a smoke script in the repo, called by the deploy script."""
    scripts = [f for d in ("deploy", "scripts") if (repo / d).is_dir() for f in (repo / d).rglob("smoke*") if f.is_file()]
    if not scripts:
        return testi.t("cli.reason_smoke_missing", lingua)
    deploys = [f for f in (repo / "deploy").glob("deploy*") if f.is_file()] if (repo / "deploy").is_dir() else []
    if not any("smoke" in f.read_text(encoding="utf-8", errors="replace") for f in deploys):
        return testi.t("cli.reason_smoke_not_called", lingua)
    return None


COMPOSE_NAMES = ("docker-compose*.y*ml", "compose*.y*ml")
LIMIT = re.compile(r"mem_limit|memswap_limit|cpus:|memory:", re.IGNORECASE)


def _services(text: str) -> dict[str, list[str]]:
    """Service name -> lines of its block in a compose file (indentation based, no YAML parser)."""
    out: dict[str, list[str]] = {}
    inside, cur = False, None
    for line in text.replace("\r\n", "\n").split("\n"):
        if re.match(r"^services:\s*$", line):
            inside = True
        elif inside and re.match(r"^\S", line) and line.strip():
            inside = False
        elif inside and (m := re.match(r"^  ([\w.-]+):\s*$", line)):
            cur = out.setdefault(m.group(1), [])
        elif inside and cur is not None:
            cur.append(line)
    return out


def check_limiti(repo: Path, root: Path = ROOT, lingua: str = "it") -> str | None:
    """operazioni:4: every compose service has memory/CPU limits with a comment that says why."""
    files = [f for d in (repo, repo / "deploy") if d.is_dir() for pat in COMPOSE_NAMES for f in d.glob(pat)]
    for f in files:
        for name, block in _services(_read(f)).items():
            if not any(LIMIT.search(l) for l in block):
                return testi.t("cli.reason_limits_missing", lingua).format(file=f.name, servizio=name)
            if not any(l.strip().startswith("#") for l in block):
                return testi.t("cli.reason_limits_no_comment", lingua).format(file=f.name, servizio=name)
    return None


def check_axe(repo: Path, root: Path = ROOT, lingua: str = "it") -> str | None:
    """ux:6: axe-core in the flow tests (a test file that mentions axe)."""
    skip = {"node_modules", ".git", "vendor"}
    for f in repo.rglob("*"):
        if (f.is_file() and f.suffix in (".js", ".mjs", ".cjs", ".ts", ".tsx", ".py", ".php") and not skip & set(f.parts)
                and any(w in f.as_posix().lower() for w in ("test", "e2e", "spec"))
                and re.search(r"axe-core|axebuilder|axe-playwright", f.read_text(encoding="utf-8", errors="replace"), re.IGNORECASE)):
            return None
    return testi.t("cli.reason_axe_missing", lingua)


def _dichiarato(section: str):
    """A.11, A.12, A.15: the check that the project declares the section in .metodo/dichiarati.json (or says why it has none)."""
    def check(repo: Path, root: Path = ROOT, lingua: str = "it") -> str | None:
        """None when the section is there; else the problem."""
        return controlla_dichiarati.section_problem(controlla_dichiarati.load(repo), section, lingua)
    return check


REGOLE = [
    {"id": "K.1", "titolo": "Kernel per ogni progetto", "chiede": "KERNEL.md e copia fresca di controlla_kernel.py", "controllo": check_k1},
    {"id": "N.2", "titolo": "AGENTS.md generato", "chiede": "AGENTS.md fresco", "controllo": check_n2},
    {"id": "N.4", "titolo": "Skill visibili nei progetti", "chiede": "skill fresche in .claude/skills/", "controllo": check_n4},
    {"id": "G.15", "titolo": "Regola «non peggiorare»", "chiede": "soglie.json e non_peggiorare in hook o CI", "controllo": check_g15},
    {"id": "G.26", "titolo": "Giro leggero per soli documenti", "chiede": "copia fresca di .metodo/tipo_giro.py e .metodo/giro.json", "controllo": check_g26},
    {"id": "G.43", "titolo": "Il codice non si copia", "chiede": "copia fresca di .metodo/non_copiare.py, .metodo/copie.json e la chiamata in hook o CI", "controllo": check_g43},
    {"id": "A.11", "titolo": "Chi vede cosa, per ogni ruolo", "chiede": "`ruoli` in .metodo/dichiarati.json", "controllo": _dichiarato("ruoli")},
    {"id": "A.12", "titolo": "Prova con molti dati", "chiede": "`crescita` in .metodo/dichiarati.json", "controllo": _dichiarato("crescita")},
    {"id": "A.15", "titolo": "Numeri confrontati con i dati veri", "chiede": "`campi` in .metodo/dichiarati.json", "controllo": _dichiarato("campi")},
    # N.19 parte 2: regole dei moduli che chiedono qualcosa ai progetti; lo stato è quello del punto N.19 della lista
    {"id": "N19.giro-pulito", "punto": "N.19", "titolo": "Permesso del giro pulito", "chiede": "regola fissa nei permessi di Claude che lancia il giro pulito", "controllo": check_giro_pulito},
    {"id": "N19.cartelle", "punto": "N.19", "titolo": "Cartelle e CLAUDE.md", "chiede": "CLAUDE.md che importa AGENTS.md, lista ACCETTAZIONE e Piano", "controllo": check_cartelle},
    {"id": "N19.manuale", "punto": "N.19", "titolo": "Manuale tecnico", "chiede": "Manuale tecnico nei progetti grandi", "controllo": check_manuale},
    {"id": "N19.anteprima", "punto": "N.19", "titolo": "Anteprima locale", "chiede": ".claude/launch.json con l'anteprima", "controllo": check_anteprima},
    {"id": "N19.smoke", "punto": "N.19", "titolo": "Smoke check dopo il deploy", "chiede": "script smoke chiamato dal deploy", "controllo": check_smoke},
    {"id": "N19.limiti", "punto": "N.19", "titolo": "Limiti di risorse", "chiede": "limiti con commento per ogni servizio del compose", "controllo": check_limiti},
    {"id": "N19.axe", "punto": "N.19", "titolo": "Accessibilità nei test", "chiede": "axe-core nei test di flusso", "controllo": check_axe},
]

# N.34: the titles of the rules shown by its lines and by `myaoki.py`, in the single dictionary (`cli.rule_*`).
RULE_TITLES = {
    "K.1": "cli.rule_k1", "N.2": "cli.rule_n2", "N.4": "cli.rule_n4",
    "G.15": "cli.rule_g15", "G.26": "cli.rule_g26", "G.43": "cli.rule_g43",
    "A.11": "cli.rule_a11", "A.12": "cli.rule_a12", "A.15": "cli.rule_a15",
    "N19.giro-pulito": "cli.rule_n19_giro_pulito", "N19.cartelle": "cli.rule_n19_cartelle",
    "N19.manuale": "cli.rule_n19_manuale", "N19.anteprima": "cli.rule_n19_anteprima",
    "N19.smoke": "cli.rule_n19_smoke", "N19.limiti": "cli.rule_n19_limiti", "N19.axe": "cli.rule_n19_axe",
}


def titolo(rule: dict, lingua: str) -> str:
    """The title of a rule in the language (a rule without a key keeps its title as it is)."""
    chiave = RULE_TITLES.get(rule["id"])
    return testi.t(chiave, lingua) if chiave else rule["titolo"]


def stati_regole(root: Path = ROOT) -> dict[str, str]:
    """ID -> state of every point of the Metodo list (the one with the highest revision)."""
    import gen_piano
    lists = sorted((root / "_docs").glob("ACCETTAZIONE-METODO-R*.md"),
                   key=lambda p: int(re.search(r"-R(\d+)-", p.name).group(1)))
    if not lists:
        return {}
    data = gen_piano.parse(lists[-1].read_text(encoding="utf-8"))
    return {it["id"]: it["stato"] for sec in data["sections"] for it in sec["items"]}


def mancanti(repo: Path, root: Path = ROOT, lingua: str = "it") -> list[dict]:
    """The approved rules (verificato/provato) the repository does not apply: each rule with the problem found."""
    stati = stati_regole(root)
    out = []
    for r in REGOLE:
        if stati.get(r.get("punto", r["id"])) not in ("verificato", "provato"):
            continue
        problema = r["controllo"](repo, root, lingua)
        if problema:
            out.append(dict(r, problema=problema))
    return out


def avvisi(repo: Path, root: Path = ROOT) -> list[str]:
    """Lines for the Piano of a project, in the language of the root like its other warnings (R.5)."""
    lingua = originali.lingua_scelta(root)
    return [testi.t("script.regole_progetti.warning", lingua).format(rule=r["id"], title=titolo(r, lingua), problem=r["problema"])
            for r in mancanti(repo, root, lingua)]


def main(argv: list[str]) -> int:
    """Print ✓/✗ per rule for one project folder or for all repositories; exit 1 if any rule is missing."""
    sys.stdout.reconfigure(encoding="utf-8")
    repos = [ROOT / argv[0] / "app"] if argv else gen_agents.repositories(ROOT)
    stati, missing, lingua = stati_regole(), 0, originali.lingua_scelta(ROOT)
    for repo in repos:
        print(repo.relative_to(ROOT).as_posix() if repo.is_relative_to(ROOT) else repo)
        for r in REGOLE:
            if stati.get(r.get("punto", r["id"])) not in ("verificato", "provato"):
                continue
            problema = r["controllo"](repo, ROOT, lingua)
            missing += bool(problema)
            print(f"  {'✗' if problema else '✓'} {r['id']} — {titolo(r, lingua)}" + (f": {problema}" if problema else ""))
    print(testi.messaggio("script.regole_progetti.esito", ROOT, missing=missing))
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
