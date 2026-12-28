"""R.8 (lista METODO): ogni sigla del Metodo che un estraneo legge ha la sua spiegazione in `_docs/SIGLE.md`.

Si guardano i documenti pubblici e i messaggi degli script, in italiano e in inglese. Una sigla nuova senza spiegazione è
rossa: si spiega, oppure si toglie dal testo. Le sigle di ESEMPI non sono regole: sono lavori finti citati come esempio.
"""
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "_infra" / "metodo"))
import controlla_traduzione  # noqa: E402
import esporta_metodo  # noqa: E402
import originali  # noqa: E402

FILE = "_docs/" + "SIGLE.md"
SIGLA = re.compile(r"(?<![\w./-])((?:IA|KN|[A-Z])\.\d{1,3})\b(?!\.\d)")
SEZIONE = re.compile(r"^## ((?:IA|[A-Z])\.\d+) — (.+?)\n(.*?)(?=^## |\Z)", re.M | re.S)
ESEMPI = {"C.3", "C.9", "C.10", "C.13", "C.20", "E.3", "H.3", "Q.1", "S.1", "Z.1"}
RADICE = ("AGENTS.md", "README.md", "_docs/ALCOA.md", "_docs/FLA.md", ".claude/commands/myaoki.md")


def leggi(rel: str, lingua: str) -> str:
    return originali.percorso(ROOT, rel, lingua).read_text(encoding="utf-8")


def pubblici(lingua: str) -> dict[str, str]:
    """{name: text} of what an outsider reads: the documents and the messages of the scripts, in the language."""
    moduli = [p.relative_to(ROOT).as_posix() for p in sorted((ROOT / "_docs" / "metodo").rglob("*.md")) if not re.search(r"\.(it|en)\.md$", p.name)]
    out = {rel: leggi(rel, lingua) for rel in (*RADICE, *moduli)}
    testi = json.loads((ROOT / "_infra" / "metodo" / "stile" / "testi.json").read_text(encoding="utf-8"))
    out["testi.json"] = "\n".join(json.dumps(v.get(lingua, ""), ensure_ascii=False) for v in testi.values() if isinstance(v, dict))
    return out


def spiegate(lingua: str) -> dict[str, str]:
    return {m[1]: m[3].split("\n---")[0].strip() for m in SEZIONE.finditer(leggi(FILE, lingua))}


def scoperte(testi: dict[str, str], note: set[str]) -> dict[str, list[str]]:
    """{code: files} for the codes read in the texts that are neither explained nor examples."""
    out: dict[str, list[str]] = {}
    for nome, testo in testi.items():
        for s in set(SIGLA.findall(testo)) - note - ESEMPI:
            out.setdefault(s, []).append(nome)
    return out


@pytest.mark.parametrize("lingua", ["it", "en"])
def test_ogni_sigla_pubblica_e_spiegata(lingua):
    testi = pubblici(lingua)
    assert len(testi) > 20 and "G.43" in testi["testi.json"], "il controllo non legge i testi pubblici"
    assert scoperte(testi, set(spiegate(lingua))) == {}


def test_una_sigla_senza_spiegazione_e_rossa():
    assert scoperte({"x.md": "come dice G.999, non C.3"}, set(spiegate("it"))) == {"G.999": ["x.md"]}


def test_le_due_lingue_spiegano_le_stesse_sigle():
    it, en = spiegate("it"), spiegate("en")
    assert list(it) == list(en) and len(it) > 50
    assert [s for t in (it, en) for s, corpo in t.items() if len(corpo) < 150] == [], "spiegazione vuota o troppo corta"
    assert controlla_traduzione.confronta(leggi(FILE, "it"), leggi(FILE, "en")) == []


@pytest.mark.parametrize("lingua", ["it", "en"])
def test_readme_e_nucleo_dicono_dove_sono(lingua):
    readme = esporta_metodo.readme(ROOT)
    for rel in ("README.md", "AGENTS.md"):
        citati = re.findall(r"_docs/SIGLE(?:\.\w\w)?\.md", readme[lingua].read_text(encoding="utf-8") if rel == "README.md" else leggi(rel, lingua))
        assert citati and all((ROOT / c).is_file() for c in citati), (rel, lingua, citati)
    assert originali.percorso(ROOT, FILE, lingua).as_posix().endswith(re.search(r"\((_docs/SIGLE[^)]*)\)", readme[lingua].read_text(encoding="utf-8"))[1])
