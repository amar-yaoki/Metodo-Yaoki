"""N.54 (lista METODO): README in inglese. Il contratto per chi scrive il codice:

- nel banco di lavoro `README.md` resta in italiano e c'è `README.en.md`, la sua versione inglese, con le stesse sezioni
  `## ` nello stesso ordine e gli stessi percorsi citati fra apici inversi o nei link (le skill nell'inglese sono
  `SKILL.en.md`, che esistono già);
- le porte di N.50 si generano in tutte e due: `gen_strati.blocco(root, lingua)` (predefinito `"it"`) usa `titolo` e
  `per_chi` della lingua e, per l'inglese, la `description:` di `SKILL.en.md`; `gen_strati.py --controlla` controlla
  tutti e due i README e `--scrivi` li scrive tutti e due;
- nella copia esportata (`esporta_metodo.export`) `README.md` è l'inglese e `README.it.md` l'italiano; `README.en.md`
  non c'è; le riscritture pubbliche di N.35 valgono anche per l'inglese.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = ROOT / "_infra" / "metodo"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import originali  # noqa: E402
from test_metodo_it_en_n34 import italiano  # noqa: E402

INIZIO, FINE = "<!-- strati:inizio -->", "<!-- strati:fine -->"


def readme(lingua: str) -> Path:
    """Il README della lingua nella radice: banco di lavoro o copia esportata (N.56)."""
    import gen_strati
    return gen_strati.readme()[lingua]


PERCORSO = re.compile(r"`((?:_infra|_docs|\.claude|\.githooks)/[^\s`<>*]+|AGENTS\.md|CLAUDE\.md|LICENSE)`|\]\(([^)\s]+)\)")


def sezioni(testo: str) -> list[str]:
    """Le righe `## ` del testo, in ordine."""
    return [r for r in testo.splitlines() if r.startswith("## ")]


def percorsi(testo: str) -> set[str]:
    """I percorsi citati fra apici inversi o nei link markdown (i segnaposto `<…>` esclusi)."""
    return {a or b for a, b in PERCORSO.findall(testo)}


def test_c_e_la_versione_inglese_ed_e_in_inglese():
    testo = readme("en").read_text(encoding="utf-8")
    assert not italiano(testo), f"{readme('en').name} legge come italiano"
    assert italiano(readme("it").read_text(encoding="utf-8")), f"{readme('it').name} resta in italiano"


def test_stesse_sezioni_nello_stesso_ordine():
    assert len(sezioni(readme("en").read_text(encoding="utf-8"))) == len(sezioni(readme("it").read_text(encoding="utf-8")))


def test_stessi_percorsi_citati():
    """Gli stessi percorsi; nell'inglese le skill e le sigle (R.8) sono le versioni `.en.md` (che esistono)."""
    en_testo = readme("en").read_text(encoding="utf-8")
    senza_lingua = lambda nomi: {re.sub(r"/(SKILL|SIGLE)\.(en|it)\.md$", r"/\1.md", p) for p in nomi}
    it, en = senza_lingua(percorsi(readme("it").read_text(encoding="utf-8"))), senza_lingua(percorsi(en_testo))
    assert it == en, sorted(it ^ en)
    # R.5: le porte di ogni README portano alle skill della sua lingua (nella copia l'inglese è `SKILL.md`)
    for lingua in ("it", "en"):
        skill = {p for p in percorsi(readme(lingua).read_text(encoding="utf-8")) if re.search(r"/SKILL(\.\w\w)?\.md$", p)}
        nome = originali.nome("_docs/metodo/regia/SKILL.md", lingua, ROOT).rsplit("/", 1)[1]
        assert skill and all(p.endswith("/" + nome) and (ROOT / p).exists() for p in skill), (lingua, sorted(skill))


def test_le_porte_inglesi_sono_generate():
    import gen_strati
    testo = readme("en").read_text(encoding="utf-8")
    dentro = testo.split(INIZIO, 1)[1].split(FINE, 1)[0]
    assert dentro.strip() == gen_strati.blocco(ROOT, "en").strip()
    assert [s.split()[1] for s in sezioni(gen_strati.blocco(ROOT, "en"))] == ["Start", "Team", "Advanced"]
    assert gen_strati.blocco(ROOT) == gen_strati.blocco(ROOT, "it")


def test_controlla_guarda_tutti_e_due():
    out = subprocess.run([sys.executable, str(HERE / "gen_strati.py"), "--controlla"], cwd=ROOT,
                         capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 0, out.stdout + out.stderr
    assert readme("en").name in out.stdout  # N.56: `README.en.md` nel banco, `README.md` nella copia


def test_la_copia_pubblica_parla_inglese(tmp_path):
    import esporta_metodo
    esporta_metodo.export(tmp_path / "copia")
    copia = tmp_path / "copia"
    principale = (copia / "README.md").read_text(encoding="utf-8")
    assert not italiano(principale) and "## Start" in principale
    assert "## Inizio" in (copia / "README.it.md").read_text(encoding="utf-8")
    assert not (copia / "README.en.md").exists()
    assert "personaggio-felice.svg" not in principale  # N.35: l'immagine resta nel banco di lavoro
