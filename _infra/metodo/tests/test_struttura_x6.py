"""N.3 + X.6 + X.1 (lista METODO): modulo `struttura` entro 150 righe, senza tipi ritirati tra gli attivi.

- CHECKPOINT e BRIEFING non sono tipi attivi (ritirati in R03): stanno solo nella riga «Ritirati».
- Niente `git add -A`: altre sessioni mettono in stage file loro (12/10/2026), si aggiungono i file per nome.
- Il modulo vale per qualsiasi progetto: niente cartelle di un solo framework, sigle in PROGETTI.md.
"""
import re
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import originali  # noqa: E402  R.5: nella copia pubblica l'italiano è `.it.md`

ROOT = Path(__file__).resolve().parents[3]
MODULE = originali.percorso(ROOT, "_docs/metodo/struttura/SKILL.md", "it")


def text() -> str:
    return MODULE.read_text(encoding="utf-8")


def test_module_exists_and_fits():
    assert text().startswith("---\nname: struttura\n")
    assert len(text().splitlines()) <= 150


def test_retired_types_are_not_active():
    t = text()
    active_rows = [l for l in t.splitlines() if re.match(r"\| `[A-Z-]+` \|", l)]
    assert active_rows, "tabella dei tipi mancante"
    assert not any("`CHECKPOINT`" in l or "`BRIEFING`" in l for l in active_rows)
    assert "Ritirati" in t
    assert "CHECKPOINT-SH" not in t and "c'e il checkpoint" not in t


def test_no_add_all_and_generic():
    t = text()
    assert "git add -A" not in t
    assert "per nome" in t
    assert "controllers, services, models" not in t
    assert "PROGETTI.md" in t
