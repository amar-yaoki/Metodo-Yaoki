"""Coerenza tra registro, controlli, nucleo, moduli e manuale (Metodo Yaoki R04, punto N.19 parte 4).

Un ✗ per ogni problema:
  1. ogni voce di REGOLE (`regole_progetti.py`) è citata da una voce `regola_progetto` del registro;
  2. il collegamento regola→controllo sta SOLO nel registro (nessun `PROGETTO_CHECKS` negli script);
  3. i rimandi «`_docs/metodo/<modulo>/SKILL.md` Regola N» (e «<modulo> Regola N») del nucleo e dei moduli puntano a una «Regola N» che esiste;
  4. ogni regola `pilota` del registro ha una voce in `.metodo/checklist.json`, e ogni voce punta a una regola `pilota`;
  5. il manuale `_docs/manuale/METODO-YAOKI.tex` è fresco (come per `controlla_generati.py`).

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/controlla_coerenza.py     elenco dei problemi; codice 1 se ce n'è uno
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import controlla_generati  # noqa: E402
import lista_radice  # noqa: E402
import testi  # noqa: E402

REGISTRO = Path("_infra") / "metodo" / "registro_regole.json"
LINK_WORDS = ("PROGETTO_CHECKS", "COPY_CHECKS")
OLD_DOC = re.compile(r"_docs/(?P<name>[A-Z]+)\.md`?\s+(?:Regola|Rule)\s+(?P<n>\d+)")
NEW_DOC = re.compile(r"_docs/metodo/(?P<name>[a-z-]+)/SKILL\.md`?\s+(?:Regola|Rule)\s+(?P<n>\d+)")


def _read(f: Path) -> str:
    return f.read_text(encoding="utf-8").replace("\r\n", "\n")


def _entries(root: Path) -> list[dict]:
    return json.loads(_read(root / REGISTRO))["regole"]


def _listed(value) -> list[str]:
    return [value] if isinstance(value, str) else list(value or [])


def regole_non_citate(root: Path) -> list[str]:
    """REGOLE of regole_progetti.py that no registry entry names in `regola_progetto`."""
    text = _read(root / "_infra" / "metodo" / "regole_progetti.py")
    ids = re.findall(r'"id":\s*"([^"]+)"', text[text.index("REGOLE = ["):])
    cited = {r for e in _entries(root) for r in _listed(e.get("regola_progetto"))}
    return [testi.messaggio("script.controlla_coerenza.rule_not_cited", root, id=i)
            for i in ids if i not in cited]


def collegamenti_fuori_registro(root: Path) -> list[str]:
    """Scripts that keep a rule→check link of their own (`PROGETTO_CHECKS`, `COPY_CHECKS`) instead of reading the registry."""
    out = []
    for f in sorted((root / "_infra" / "metodo").glob("*.py")):
        if f.name == Path(__file__).name:
            continue
        text = _read(f)
        out += [testi.messaggio("script.controlla_coerenza.link_outside_registry", root,
                                file=f.name, parola=w) for w in LINK_WORDS if w in text]
    return out


def _headings(root: Path) -> dict[str, set[str]]:
    """Module name -> numbers of its «Regola N» headings."""
    out = {}
    for f in sorted((root / "_docs" / "metodo").glob("*/SKILL.md")):
        out[f.parent.name] = set(re.findall(r"^#+\s*(?:Regola|Rule)\s+(\d+)\b", _read(f), re.MULTILINE))
    return out


def rimandi_rotti(root: Path) -> list[str]:
    """References «<module> Regola N» in the nucleus and in the modules whose heading does not exist."""
    heads = _headings(root)
    files = [root / "AGENTS.md", *sorted((root / "_docs" / "metodo").glob("*/SKILL.md"))]
    plain = re.compile(r"\b(?P<name>" + "|".join(map(re.escape, heads)) + r")\s+(?:Regola|Rule)\s+(?P<n>\d+)") if heads else None
    out = []
    for f in files:
        if not f.is_file():
            continue
        text = _read(f)
        where = f.relative_to(root).as_posix()
        for pattern in (NEW_DOC, OLD_DOC, plain):
            for m in pattern.finditer(text) if pattern else []:
                name = m["name"].lower()
                if name not in heads:
                    out.append(testi.messaggio("script.controlla_coerenza.broken_ref_module", root,
                                               dove=where, modulo=name, n=m["n"]))
                elif m["n"] not in heads[name]:
                    out.append(testi.messaggio("script.controlla_coerenza.broken_ref_heading", root,
                                               dove=where, modulo=name, n=m["n"]))
    return sorted(set(out))


def checklist_saltata(root: Path) -> str | None:
    """R.3: why the checklist is not checked (the copy has none until its owner makes one with /myaoki), or None."""
    if lista_radice.e_copia(root) and not (root / ".metodo" / "checklist.json").is_file():
        return testi.messaggio("script.controlla_coerenza.checklist_skipped", root)
    return None


def checklist_incoerente(root: Path) -> list[str]:
    """Pilota rules without a checklist entry, and entries that point to a rule that is not `pilota`."""
    if checklist_saltata(root):
        return []
    kinds = {e["id"]: e.get("riscontro") for e in _entries(root)}
    f = root / ".metodo" / "checklist.json"
    have = [v.get("regola") for v in json.loads(_read(f)).get("voci", [])] if f.is_file() else []
    out = [testi.messaggio("script.controlla_coerenza.pilot_without_entry", root, id=i)
           for i, k in kinds.items() if k == "pilota" and i not in have]
    out += [testi.messaggio("script.controlla_coerenza.entry_not_pilot", root, id=i,
                            riscontro=(kinds[i] if i in kinds
                                       else testi.messaggio("script.controlla_coerenza.unknown_kind", root)))
            for i in have if kinds.get(i) != "pilota"]
    return out


def problemi(root: Path = ROOT, manuale_vecchio=controlla_generati.manuale_vecchio) -> list[str]:
    """One line per incoherence."""
    out = regole_non_citate(root) + collegamenti_fuori_registro(root) + rimandi_rotti(root) + checklist_incoerente(root)
    if manuale_vecchio(root):
        out.append(testi.messaggio("script.controlla_coerenza.manual_old", root))
    return out


def main(argv: list[str], root: Path = ROOT, manuale_vecchio=controlla_generati.manuale_vecchio) -> int:
    """Print the incoherences; exit 1 if there are any."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    bad = problemi(root, manuale_vecchio)
    for p in bad:
        print(testi.messaggio("script.controlla_coerenza.problem_line", root, problema=p))
    for motivo in (checklist_saltata(root), controlla_generati.manuale_saltato(root)):
        if motivo:
            print(testi.messaggio("script.controlla_coerenza.skipped_line", root, motivo=motivo))
    print(testi.messaggio("script.controlla_coerenza.esito_problems", root, n=len(bad)) if bad
          else testi.messaggio("script.controlla_coerenza.esito_ok", root))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
