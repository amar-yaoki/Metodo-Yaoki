"""G.46 (lista METODO): strada per le correzioni urgenti.

Criterio (approvato dal pilota il 03/12): la skill `operazioni` (IT ed EN) ha una sezione «Correzione urgente senza
prova verde»: quando un commit piccolo e urgente non trova una prova verde per test instabili non legati al cambio,
dice le strade ammesse, per ognuna chi decide e quali prove servono (i test toccati dal cambio verdi e i soli rossi già
registrati come instabili in una riga della lista; oppure un rimedio sui dati con backup prima, comando scritto nella
riga e ok del pilota), e che lo sbarramento dello script di deploy non si aggira mai; un test controlla che la sezione
esista in tutte e due le lingue.
"""
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import gen_skill  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import originali  # noqa: E402  R.5: nella copia pubblica l'italiano è `.it.md`

SKILL = "_docs/metodo/operazioni/SKILL.md"
TITOLI = {"it": (originali.percorso(ROOT, SKILL, "it"), "Regola", "Correzione urgente senza prova verde"),
          "en": (originali.percorso(ROOT, SKILL, "en"), "Rule", "Urgent fix without a green proof")}
# Le parole che il criterio chiede, per lingua: instabili registrati, backup, comando nella riga, ok del pilota,
# sbarramento del deploy mai aggirato.
PAROLE = {"it": ["instabil", "backup", "comando", "pilota", "sbarramento", "mai"],
          "en": ["flaky", "backup", "command", "pilot", "gate", "never"]}


def sezione(lingua: str) -> str:
    """The text of the section, from its `##` title to the next `##` title (or the end)."""
    file, parola, titolo = TITOLI[lingua]
    testo = file.read_text(encoding="utf-8")
    m = re.search(rf"^## {parola} \d+ — {re.escape(titolo)}\n(.*?)(?=^## |\Z)", testo, re.M | re.S)
    assert m, f"{file.name}: manca la sezione «{titolo}»"
    return m.group(1)


@pytest.mark.parametrize("lingua", ["it", "en"])
def test_la_sezione_esiste_con_la_sigla(lingua):
    """La sezione c'è nella lingua e nomina il punto che l'ha voluta (G.46)."""
    assert "G.46" in sezione(lingua)


@pytest.mark.parametrize("lingua", ["it", "en"])
def test_la_sezione_dice_prove_decisione_e_sbarramento(lingua):
    """La sezione nomina gli instabili registrati, il backup, il comando, il pilota e lo sbarramento mai aggirato."""
    testo = sezione(lingua).lower()
    mancano = [p for p in PAROLE[lingua] if p not in testo]
    assert not mancano, f"{lingua}: mancano {mancano}"


def test_le_due_sezioni_hanno_lo_stesso_numero():
    """Regola N in italiano e Rule N in inglese: stesso numero, come vuole controlla_traduzione (N.34)."""
    numeri = {}
    for lingua, (file, parola, titolo) in TITOLI.items():
        m = re.search(rf"^## {parola} (\d+) — {re.escape(titolo)}$", file.read_text(encoding="utf-8"), re.M)
        assert m, f"{file.name}: manca il titolo «{titolo}»"
        numeri[lingua] = m.group(1)
    assert numeri["it"] == numeri["en"]


@pytest.mark.usefixtures("lingua_della_radice")
def test_la_copia_generata_nella_radice_e_fresca():
    """La copia in .claude/skills/operazioni della radice è rigenerata con gen_skill.py, non scritta a mano."""
    copia = ROOT / ".claude" / "skills" / "operazioni" / "SKILL.md"
    assert copia.read_text(encoding="utf-8").replace("\r\n", "\n") == gen_skill.render("operazioni")
