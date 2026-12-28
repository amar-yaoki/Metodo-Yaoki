"""Registro di tutte le regole del Metodo e loro riscontro (Metodo Yaoki R04, punto N.19, parte 1).

Una regola senza riscontro è solo un testo. Il registro `_infra/metodo/registro_regole.json` ha una voce per ogni regola:
  id, titolo, dove (file e intestazione), riscontro tra
    macchina      uno script/hook/test esistente la controlla: `come` (cosa controlla) e `file` (percorso o elenco)
    progetto      la controlla nei progetti `regole_progetti.py`: `come` e `regola_progetto` (ID, o elenco, in REGOLE)
    pilota        checklist del pilota: `come` dice quale (data e firma)
    revisione     la guarda una persona o la Regia: `come` dice chi e quando
    definizione   non è una regola ma una definizione o un rimando: resta scritta, `nota` dice perché;
                  non conta come «solo testo»
    solo-testo    nessun riscontro oggi (la misura non lo nasconde)
    da-decidere   riscontro incerto: lo decide la Regia (`nota` dice perché)
  `parziale: true` = il riscontro copre solo una parte della regola (`come` dice quale); `nota` = spiegazione libera.

Come si trovano le regole:
  • nucleo: ogni punto elenco (riga che comincia con «- ») sotto le sezioni «## 1.» … «## 6.» di AGENTS.md;
    id `nucleo:<sezione>.<numero d'ordine del punto>` (es. `nucleo:2.3`). La sezione 7 (Dettagli) è un elenco di
    puntatori, non di regole. Se si aggiunge o toglie un punto, i numeri dopo di lui scorrono: il controllo lo segnala.
  • moduli: ogni intestazione «Regola N — titolo» (qualsiasi livello di `#`) di `_docs/metodo/*/SKILL.md`;
    id `<modulo>:<N>` (es. `lavoro:4`).

Per ora è un avviso: non è collegato a hook né CI.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/controlla_regole.py        elenco dei problemi e conteggio per riscontro; codice 1 se ce ne sono
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import testi  # noqa: E402
REGISTRY = Path("_infra/metodo/registro_regole.json")
RISCONTRI = ("macchina", "progetto", "pilota", "revisione", "definizione", "solo-testo", "da-decidere")
NEEDS_COME = ("macchina", "progetto", "pilota", "revisione")
NEEDS_NOTA = ("definizione",)
SECTION = re.compile(r"^##\s+(\d+)\.\s+(.*)$")
RULE_HEADING = re.compile(r"^#+\s*(?:Regola|Rule)\s+(\d+)\s*[—–-]\s*(.+?)\s*$")


def _read(f: Path) -> str:
    return f.read_text(encoding="utf-8").replace("\r\n", "\n")


def _short(text: str) -> str:
    """First words of a rule: up to the first colon or dash, at most 8 words."""
    head = re.split(r"\s[—–-]\s|: ", text, maxsplit=1)[0]
    return " ".join(head.split()[:8])


def find_rules(root: Path = ROOT) -> dict[str, dict]:
    """id -> {titolo, dove} for every rule found: nucleo bullets of sections 1-6 and «Regola N» headings of the modules."""
    rules: dict[str, dict] = {}
    nucleo = root / "AGENTS.md"
    if nucleo.is_file():
        section, count, title = 0, 0, ""
        for line in _read(nucleo).split("\n"):
            m = SECTION.match(line)
            if m:
                section, count, title = int(m.group(1)), 0, m.group(2).strip()
                continue
            if line.startswith("## "):
                section = 0
            if 1 <= section <= 6 and line.startswith("- "):
                count += 1
                rules[f"nucleo:{section}.{count}"] = {"titolo": _short(line[2:]), "dove": f"AGENTS.md § {section}. {title}"}
    for skill in sorted((root / "_docs" / "metodo").glob("*/SKILL.md")):
        module = skill.parent.name
        for line in _read(skill).split("\n"):
            m = RULE_HEADING.match(line)
            if m:
                rules[f"{module}:{m.group(1)}"] = {"titolo": m.group(2), "dove": f"_docs/metodo/{module}/SKILL.md — {line.lstrip('# ')}"}
    return rules


def load_registry(root: Path = ROOT) -> list[dict]:
    """The entries of the registry file; an empty list when the file is missing."""
    f = root / REGISTRY
    if not f.is_file():
        return []
    return json.loads(f.read_text(encoding="utf-8")).get("regole", [])


def _files(entry: dict) -> list[str]:
    """The `file` field of a registry entry as a list."""
    f = entry.get("file", [])
    return [f] if isinstance(f, str) else list(f)


def check(root: Path = ROOT) -> dict:
    """Compare the rules found in the files with the registry; returns the problems and the count per riscontro."""
    rules = find_rules(root)
    entries = load_registry(root)
    ids = [e.get("id", "") for e in entries]
    known = set(ids)
    res: dict = {
        "regole": len(rules),
        "senza_voce": [r for r in rules if r not in known],
        "orfane": sorted(i for i in known if i not in rules),
        "duplicate": sorted({i for i in ids if ids.count(i) > 1}),
        "riscontro_non_valido": [],
        "macchina_senza_file": [],
        "senza_spiegazione": [],
        "progetto_sconosciuto": [],
        "conteggi": {},
        "parziali": 0,
    }
    progetti = root / "_infra" / "metodo" / "regole_progetti.py"
    progetti_ids = set(re.findall(r'"id":\s*"([^"]+)"', progetti.read_text(encoding="utf-8"))) if progetti.is_file() else None
    seen: set[str] = set()
    for e in entries:
        rid, kind = e.get("id", ""), e.get("riscontro")
        if rid in seen:
            continue
        seen.add(rid)
        if kind not in RISCONTRI:
            res["riscontro_non_valido"].append(rid)
            continue
        if rid in rules:
            res["conteggi"][kind] = res["conteggi"].get(kind, 0) + 1
        if (kind in NEEDS_COME and not str(e.get("come", "")).strip()) or (
                kind in NEEDS_NOTA and not str(e.get("nota", "")).strip()):
            res["senza_spiegazione"].append(rid)
        if kind == "macchina":
            files = _files(e)
            if not files or any(not (root / f).is_file() for f in files):
                res["macchina_senza_file"].append(rid)
        if rid in rules and e.get("parziale"):
            res["parziali"] += 1
        if kind == "progetto" and progetti_ids is not None:
            wanted = e.get("regola_progetto", [])
            wanted = [wanted] if isinstance(wanted, str) else list(wanted)
            if not wanted or any(w not in progetti_ids for w in wanted):
                res["progetto_sconosciuto"].append(rid)
    return res


def exit_code(res: dict) -> int:
    """0 when every rule has a valid entry, 1 otherwise."""
    problems = ("senza_voce", "orfane", "duplicate", "riscontro_non_valido", "macchina_senza_file",
                "senza_spiegazione", "progetto_sconosciuto")
    return 1 if any(res[k] for k in problems) else 0


LABELS = {
    "senza_voce": "script.controlla_regole.no_entry",
    "orfane": "script.controlla_regole.orphans",
    "duplicate": "script.controlla_regole.duplicates",
    "riscontro_non_valido": "script.controlla_regole.bad_check",
    "macchina_senza_file": "script.controlla_regole.machine_no_file",
    "senza_spiegazione": "script.controlla_regole.no_how",
    "progetto_sconosciuto": "script.controlla_regole.unknown_project",
}


def render(res: dict) -> str:
    """Human-readable report: problems first, then the count per riscontro."""
    from myaoki import CHECK_NAMES  # here: myaoki.py imports this file
    out = []
    for key, label in LABELS.items():
        if res[key]:
            out.append(f"✗ {testi.messaggio(label, ROOT)}: {len(res[key])}")
            out.extend(f"    {i}" for i in res[key])
    out.append(testi.messaggio("script.controlla_regole.found", ROOT, n=res["regole"]))
    for kind in RISCONTRI:
        out.append(f"  {testi.messaggio(CHECK_NAMES[kind], ROOT):12} {res['conteggi'].get(kind, 0)}")
    out.append("  (" + testi.messaggio("script.controlla_regole.partial", ROOT, n=res["parziali"]) + ")")
    out.append(testi.messaggio("script.controlla_regole.ok" if exit_code(res) == 0 else "script.controlla_regole.bad", ROOT))
    return "\n".join(out)


def main(argv: list[str]) -> int:
    """Print the report for the Metodo root and return the exit code."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    res = check(ROOT)
    print(render(res))
    return exit_code(res)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
