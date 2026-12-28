"""N.22 (lista METODO): lista corta come vista generata.

`vista_corta.py` stampa la lista ACCETTAZIONE senza le righe `verificato`: restano intestazione, Obiettivo 8+, Rotta,
urgenze e punti aperti; per ogni tabella una riga dice quanti punti verificati non sono mostrati. La lista resta una sola.
La Regia legge la vista all'avvio: `misura_contesto.py` conta la vista nel profilo regia.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import misura_contesto as mc  # noqa: E402
import vista_corta as vc  # noqa: E402

LISTA = """# ACCETTAZIONE PROVA R01 — 22/10/2026

> Unica fonte di stato.

## Obiettivo 8+ — voto per area

| Area | Oggi | Obiettivo | Punti che portano a 8 | Come si misura |
|---|---|---|---|---|
| Fonte di verità | 6 | 8 | A.2 | misura |

## Rotta

- 1. Prima A.2, poi B.1.

## Urgenze

| ID | Titolo | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|---|
| U.1 | Chiusa | c | bug | verificato | 11/10 | criterio · pilota:11/10 | vecchia |
| U.2 | Aperta | c | bug | da fare | 12/10 | criterio | nuova |

## Fase A

| ID | Titolo | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|---|
| A.1 | Fatto da tempo | c | processo | verificato | 11/10 | criterio · pilota:11/10 | NOTA LUNGA DEL PUNTO CHIUSO |
| A.2 | In corso | c | processo | provato | 21/10 | criterio · test:x | aspetta il pilota |
| A.3 | Rinviato | c | processo | da fare (rinviato dal pilota) | 12/10 | criterio | dopo |

## Fase B

| ID | Titolo | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|---|
| B.9 | Tutto chiuso | c | processo | verificato | 11/10 | criterio · pilota:11/10 | chiusa |
"""


def test_verified_rows_are_left_out():
    out = vc.vista(LISTA)
    assert "| A.1 |" not in out and "NOTA LUNGA DEL PUNTO CHIUSO" not in out
    assert "| U.1 |" not in out and "| B.9 |" not in out


def test_open_rows_rotta_and_scorecard_stay():
    out = vc.vista(LISTA)
    for kept in ("# ACCETTAZIONE PROVA R01", "| U.2 |", "| A.2 |", "| A.3 |", "- 1. Prima A.2, poi B.1.",
                 "| Fonte di verità | 6 |", "## Fase B", "| ID | Titolo | Criterio |"):
        assert kept in out


def test_hidden_verified_points_are_counted():
    out = vc.vista(LISTA)
    assert "1 punto verificato non mostrato: A.1" in out
    assert "1 punto verificato non mostrato: B.9" in out


def test_main_prints_the_view(tmp_path, capsys):
    f = tmp_path / "ACCETTAZIONE-PROVA-R01-22_10_2026.md"
    f.write_text(LISTA, encoding="utf-8")
    assert vc.main([str(f)]) == 0
    assert "| A.2 |" in capsys.readouterr().out
    assert vc.main([str(tmp_path / "manca.md")]) == 2


def test_regia_profile_counts_the_view(tmp_path):
    (tmp_path / "CLAUDE.md").write_text("x\n", encoding="utf-8")
    (tmp_path / "lista.md").write_text(LISTA, encoding="utf-8")
    config = {"car_per_token": 3.5, "finestra_token": 200000, "soglia_percento": 50, "lista": "lista.md",
              "profili": {"sempre": {"ingressi": ["CLAUDE.md"]},
                          "regia": {"base": "sempre", "lista": "vista"}}}
    files = mc.profile_files("regia", config, tmp_path, [], None, [])
    sizes = {v["percorso"]: v["caratteri"] for v in files.values()}
    assert sizes["lista.md (vista corta)"] == len(vc.vista(LISTA)) < len(LISTA)


def test_metodo_regia_reads_the_view():
    config = json.loads((HERE / "misura_contesto.json").read_text(encoding="utf-8"))
    assert config["profili"]["regia"]["lista"] == "vista"
