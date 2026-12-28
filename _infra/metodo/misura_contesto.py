"""Misura del contesto (Metodo Yaoki R04, punto M.1): caratteri di regole caricati per profilo e permessi.

I profili (sempre / lavoro / regia) stanno in misura_contesto.json, non nel codice. Per ogni profilo:
file letti, caratteri, stima token (caratteri / car_per_token) e confronto con l'obiettivo.
«sempre» parte dai CLAUDE.md e segue gli @import come Claude Code (fuori da codice e blocchi di codice,
al massimo 5 livelli); un import mancante è un avviso. La lista conta per intero dove il profilo la legge
per intero, la vista corta (N.22, vista_corta.py) dove legge la vista; dove legge una riga conta l'intestazione della tabella e la riga del punto (--punto), o la riga
più lunga (caso peggiore) se il punto non è dato.
Permessi: «consenti», «nega», «chiedi», jolly pericolosi e possibili segreti (regole di controlla_permessi.py)
di .claude/settings.json e di ogni file dato con --settings. È una misura: esce sempre con 0.
N.19 (nucleo:5.4 «Consumo»): con --controlla esce con 1 se la stima di un profilo, o i token --usato di una sessione, superano
`soglia_percento` (50) della `finestra_token` di misura_contesto.json.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/misura_contesto.py
    sh _infra/metodo/lancia.sh _infra/metodo/misura_contesto.py --punto M.1 --settings .claude/settings.local.json --json
    sh _infra/metodo/lancia.sh _infra/metodo/misura_contesto.py --radice <cartella> --progetto PJ-<nome> --aggiungi <MEMORY.md>
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import controlla_permessi as cp  # noqa: E402
import testi  # noqa: E402
import vista_corta  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OPZIONE_PROGETTO = "--progetto"
CONFIG = Path(__file__).resolve().with_suffix(".json")
MAX_DEPTH = 5  # Claude Code follows @imports up to 5 levels
IMPORT = re.compile(r"(?:(?<=\s)|^)@([^\s`]+)")
CODE_SPAN = re.compile(r"`[^`]*`")
ROW_ID = re.compile(r"^\|\s*([A-Z]+\.\d+[a-z]?)\s*\|")


def load_config(path: Path) -> dict:
    """Profiles and parameters from the versioned configuration file."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def read(path: Path) -> str:
    """Text of a file, UTF-8, newlines normalized (characters, not bytes, are counted)."""
    return path.read_text(encoding="utf-8", errors="replace")


def imports(text: str) -> list[str]:
    """@import targets outside code spans and fenced code blocks; plain words and e-mails are not imports."""
    out, fenced = [], False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        for m in IMPORT.finditer(CODE_SPAN.sub("", line)):
            target = m.group(1).rstrip(".,;:)")
            if "." in target or "/" in target:
                out.append(target)
    return out


def rel(path: Path, root: Path) -> str:
    """Path relative to the root when possible, with forward slashes."""
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def follow(path: Path, root: Path, seen: dict, warnings: list[str], depth: int = 0) -> None:
    """Add a CLAUDE.md-like file and, recursively, what it imports."""
    key = path.resolve()
    if key in seen:
        return
    text = read(path)
    seen[key] = {"percorso": rel(path, root), "caratteri": len(text)}
    if depth >= MAX_DEPTH:
        return
    for target in imports(text):
        child = Path(target).expanduser()
        child = child if child.is_absolute() else path.parent / child
        if child.is_file():
            follow(child, root, seen, warnings, depth + 1)
        else:
            warnings.append(testi.messaggio("script.misura_contesto.missing_import", root,
                                            path=rel(path, root), target=target))


def list_row(text: str, point: str | None) -> tuple[str, str]:
    """Table header plus the row of the point (or the longest row): what a work session reads of the list."""
    lines = text.splitlines(keepends=True)
    rows = [i for i, ln in enumerate(lines) if (m := ROW_ID.match(ln)) and (point is None or m.group(1) == point)]
    if not rows:
        return "", ""
    i = max(rows, key=lambda k: len(lines[k]))
    start = i
    while start > 0 and lines[start - 1].startswith("|"):
        start -= 1
    return "".join(lines[start:start + 2]) + lines[i], ROW_ID.match(lines[i]).group(1)


def profile_files(name: str, config: dict, root: Path, warnings: list[str], point: str | None,
                  extra: list[Path]) -> dict:
    """Files read by one profile, keyed by resolved path (a file read twice counts once)."""
    spec = config["profili"][name]
    seen = dict(profile_files(spec["base"], config, root, warnings, point, extra)) if spec.get("base") else {}
    for entry in spec.get("ingressi", []):
        f = root / entry
        if f.is_file():
            follow(f, root, seen, warnings)
        else:
            warnings.append(testi.messaggio("script.misura_contesto.missing_profile_input", root,
                                            name=name, entry=entry))
    if spec.get("ingressi"):
        for f in extra:
            if f.is_file():
                follow(f, root, seen, warnings)
            else:
                warnings.append(testi.messaggio("script.misura_contesto.missing_added_file", root,
                                                path=f.as_posix()))
    for entry in spec.get("file", []):
        f = root / entry
        if f.is_file():
            seen.setdefault(f.resolve(), {"percorso": entry, "caratteri": len(read(f))})
        else:
            warnings.append(testi.messaggio("script.misura_contesto.missing_profile_file", root,
                                            name=name, entry=entry))
    mode = spec.get("lista")
    if mode:
        f = root / config["lista"]
        if not f.is_file():
            warnings.append(testi.messaggio("script.misura_contesto.missing_list", root, lista=config["lista"]))
        elif mode == "intera":
            seen[f.resolve()] = {"percorso": config["lista"], "caratteri": len(read(f))}
        elif mode == "vista":
            # N.22: the Regia reads the short view (open rows, Rotta, scorecard), not the whole list
            seen[f.resolve()] = {"percorso": testi.messaggio("script.misura_contesto.short_view_path", root,
                                                             lista=config["lista"]),
                                 "caratteri": len(vista_corta.vista(read(f)))}
        else:
            part, rid = list_row(read(f), point)
            if not rid:
                warnings.append(testi.messaggio("script.misura_contesto.row_not_found", root,
                                                point=point, lista=config["lista"]))
            how = (testi.messaggio("script.misura_contesto.row", root, row=rid) if point
                   else testi.messaggio("script.misura_contesto.longest_row", root, row=rid))
            seen.setdefault(f.resolve(), {"percorso": f"{config['lista']} ({how})", "caratteri": len(part)})
    return seen


def permissions(path: Path) -> dict:
    """Allow / deny / ask rules, dangerous wildcards and possible secrets of one settings file."""
    out = {"file": path.as_posix(), "presente": path.is_file()}
    if not out["presente"]:
        return out
    perms = json.loads(path.read_text(encoding="utf-8")).get("permissions", {})
    allow = perms.get("allow", [])
    secrets = cp.secret_rules()
    out.update(consenti=len(allow), nega=len(perms.get("deny", [])), chiedi=len(perms.get("ask", [])),
               pericolosi=sum(1 for r in allow if any(re.search(rx, r) for rx, _ in cp.DANGEROUS)),
               segreti=sum(1 for r in allow if any(s.search(r) for s in secrets)))
    return out


def measure(root: Path, config: dict, punto: str | None = None, progetto: str | None = None,
            aggiungi: list[Path] | None = None, settings: list[Path] | None = None) -> dict:
    """The measure of every profile and of the permissions, as data."""
    root = Path(root)
    extra = []
    if progetto:  # Claude Code also loads the CLAUDE.md of every folder from the root down to the project
        parts = Path(progetto).parts
        extra = [root.joinpath(*parts[:i], "CLAUDE.md") for i in range(1, len(parts) + 1)]
        extra = [f for f in extra if f.is_file()]
    extra += list(aggiungi or [])
    ratio = config.get("car_per_token", 3.5)
    warnings: list[str] = []
    profiles = {}
    for name, spec in config["profili"].items():
        w: list[str] = []
        files = list(profile_files(name, config, root, w, punto, extra).values())
        warnings += [x for x in w if x not in warnings]
        total = sum(f["caratteri"] for f in files)
        goal = spec.get("obiettivo")
        profiles[name] = {"file": files, "caratteri": total, "stima_token": round(total / ratio),
                          "obiettivo": goal, "entro_obiettivo": None if goal is None else total <= goal}
    sets = [root / ".claude" / "settings.json"] + list(settings or [])
    return {"radice": root.as_posix(), "car_per_token": ratio, "profili": profiles, "avvisi": warnings,
            "permessi": [dict(permissions(Path(s)), file=rel(Path(s), root)) for s in sets]}


def sopra_soglia(result: dict, config: dict, usato: int | None = None) -> list[str]:
    """N.19 (nucleo:5.4): profiles, and the tokens a session has used (`usato`), above `soglia_percento` of `finestra_token`."""
    window, limit = config["finestra_token"], config["soglia_percento"]
    out = []
    for name, p in result["profili"].items():
        pct = p["stima_token"] * 100 / window
        if pct > limit:
            out.append(testi.messaggio("script.misura_contesto.profile_over_threshold", ROOT, name=shown(name),
                                       pct=f"{pct:.0f}", used=n(p["stima_token"]), window=n(window), limit=limit))
    if usato is not None and usato * 100 / window > limit:
        out.append(testi.messaggio("script.misura_contesto.session_over_threshold", ROOT,
                                   pct=f"{usato * 100 / window:.0f}", used=n(usato), window=n(window), limit=limit))
    return out


def n(x: int) -> str:
    """Thousands separator of the language of the root."""
    return testi.numero(x, ROOT)


PROFILE_NAMES = {"sempre": "script.misura_contesto.profile_sempre", "lavoro": "script.misura_contesto.profile_lavoro",
                 "regia": "script.misura_contesto.profile_regia"}


def shown(name: str) -> str:
    """R.5: the name of a profile in the language of the root (a profile that is not in the dictionary stays as it is)."""
    return testi.messaggio(PROFILE_NAMES[name], ROOT) if name in PROFILE_NAMES else name


def report(result: dict) -> str:
    """Readable report, in the language of the root."""
    out = [testi.messaggio("script.misura_contesto.report_header", ROOT,
                           radice=result["radice"], ratio=result["car_per_token"])]
    for name, p in result["profili"].items():
        goal = "" if p["obiettivo"] is None else testi.messaggio(
            "script.misura_contesto.goal_within" if p["entro_obiettivo"] else "script.misura_contesto.goal_over",
            ROOT, goal=n(p["obiettivo"]))
        out.append("\n" + testi.messaggio("script.misura_contesto.profile_line", ROOT, name=shown(name),
                                          chars=n(p["caratteri"]), tokens=n(p["stima_token"]), goal=goal))
        out += [testi.messaggio("script.misura_contesto.file_line", ROOT, path=f["percorso"],
                                chars=n(f["caratteri"])) for f in p["file"]]
    out.append("\n" + testi.messaggio("script.misura_contesto.permissions_header", ROOT))
    for p in result["permessi"]:
        if not p["presente"]:
            out.append(testi.messaggio("script.misura_contesto.file_absent", ROOT, path=p["file"]))
        else:
            out.append(testi.messaggio("script.misura_contesto.file_permissions", ROOT, path=p["file"],
                                       allow=p["consenti"], deny=p["nega"], ask=p["chiedi"],
                                       dangerous=p["pericolosi"], secrets=p["segreti"]))
    out += [testi.messaggio("script.misura_contesto.warning_line", ROOT, text=a) for a in result["avvisi"]]
    summary = ", ".join(f"{shown(k)} {n(p['caratteri'])}" for k, p in result["profili"].items())
    out.append(testi.messaggio("script.misura_contesto.esito", ROOT, summary=summary,
                               avvisi=len(result["avvisi"])))
    return "\n".join(out)


def main(argv: list[str]) -> int:
    """Print the measure (text or --json). Always exit 0: it is a measure, not a check."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=testi.messaggio("script.misura_contesto.description", ROOT))
    ap.add_argument("--radice", default=str(ROOT), help=testi.messaggio("script.misura_contesto.help_root", ROOT))
    ap.add_argument("--config", default=str(CONFIG), help=testi.messaggio("script.misura_contesto.help_config", ROOT))
    ap.add_argument("--punto", help=testi.messaggio("script.misura_contesto.help_point", ROOT))
    ap.add_argument(OPZIONE_PROGETTO, help=testi.messaggio("script.misura_contesto.help_project", ROOT))
    ap.add_argument("--aggiungi", action="append", default=[], help=testi.messaggio("script.misura_contesto.help_add", ROOT))
    ap.add_argument("--settings", action="append", default=[], help=testi.messaggio("script.misura_contesto.help_settings", ROOT))
    ap.add_argument("--json", action="store_true", help=testi.messaggio("script.misura_contesto.help_json", ROOT))
    ap.add_argument("--controlla", action="store_true", help=testi.messaggio("script.misura_contesto.help_check", ROOT))
    ap.add_argument("--usato", type=int, help=testi.messaggio("script.misura_contesto.help_used", ROOT))
    a = ap.parse_args(argv)
    config = load_config(Path(a.config))
    result = measure(Path(a.radice), config, a.punto, a.progetto,
                     [Path(x) for x in a.aggiungi], [Path(x) for x in a.settings])
    print(json.dumps(result, ensure_ascii=False, indent=2) if a.json else report(result))
    if a.controlla:
        over = sopra_soglia(result, config, a.usato)
        print("\n".join(testi.messaggio("script.misura_contesto.over_line", ROOT, text=o) for o in over)
              or testi.messaggio("script.misura_contesto.under_threshold", ROOT,
                                 limit=config["soglia_percento"]))
        return 1 if over else 0
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
