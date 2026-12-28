"""M.6 (lista METODO): il Piano del Metodo avvisa per i riassunti senza «Risparmio:» misurato.

Ogni sessione scrive una riga «Risparmio:» con un consiglio concreto e la misura su cui si basa;
un consiglio senza misura non vale. Si guardano solo i riassunti con la data nel nome dal
2026-10-20 compreso. È un avviso, mai un blocco, e solo nel Piano del Metodo.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
import gen_piano  # noqa: E402

LISTA = """# ACCETTAZIONE PROVA R01

## Fase A

| ID | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|
| A.1 | primo punto | processo | provato | 15/10 | criterio | |
"""


def folder_with(tmp_path: Path, *files: tuple[str, str]) -> Path:
    """Una cartella di riassunti finti: (nome file, testo)."""
    folder = tmp_path / "sessioni"
    folder.mkdir(exist_ok=True)
    for name, text in files:
        (folder / name).write_text(text, encoding="utf-8")
    return folder


def avvisi(tmp_path: Path, *files: tuple[str, str]) -> list[str]:
    """Gli avvisi della funzione nuova, su una cartella di riassunti finti."""
    data = gen_piano.parse(LISTA)
    gen_piano.add_session_savings(data, folder_with(tmp_path, *files))
    return data["risparmio_avvisi"]


def test_missing_line_gives_one_warning(tmp_path):
    found = avvisi(tmp_path, ("SESSIONE-2026-10-21-x.md", "# sessione\nniente da dire\n"))
    assert len(found) == 1, found
    assert found[0] == "SESSIONE-2026-10-21-x.md: manca la riga «Risparmio:» con una misura (M.6)"


def test_line_without_measure_gives_one_warning(tmp_path):
    found = avvisi(tmp_path, ("SESSIONE-2026-10-21-y.md", "# sessione\n- Risparmio: usa Sonnet\n"))
    assert len(found) == 1, found
    assert found[0] == "SESSIONE-2026-10-21-y.md: «Risparmio:» senza misura («- Risparmio: usa Sonnet») (M.6)"


def test_line_with_measure_is_quiet(tmp_path):
    for text in ("Risparmio: finestra di 5 ore al 74%: niente Opus",
                 "Risparmio: 108 € su 200 €: niente Opus",
                 "**Risparmio:** 45% di contesto: chiudi e riparti",
                 "Risparmio: 30 min invece di 2 ore: Sonnet"):
        assert avvisi(tmp_path, ("SESSIONE-2026-10-21-z.md", f"# sessione\n{text}\n")) == [], text


def test_before_the_start_date_is_ignored(tmp_path):
    assert avvisi(tmp_path, ("SESSIONE-2026-10-19-vecchio.md", "# sessione\nniente\n")) == []


def test_one_measured_line_does_not_hide_another_unmeasured_one(tmp_path):
    found = avvisi(tmp_path, ("SESSIONE-2026-10-21-w.md",
                              "# sessione\nRisparmio: 45% di contesto: chiudi\nRisparmio: usa Sonnet\n"))
    assert len(found) == 1, found
    assert "senza misura" in found[0]


def test_warnings_go_in_the_metodo_piano_only(tmp_path, monkeypatch):
    """main() con --lista aggiunge gli avvisi a data['avvisi']; gli altri campi restano quelli di M.5."""
    lista = tmp_path / "ACCETTAZIONE-METODO-R01-11_10_2026.md"
    lista.write_text(LISTA, encoding="utf-8")
    monkeypatch.setattr(gen_piano, "ROOT", tmp_path)
    monkeypatch.setattr(gen_piano, "SESSIONI", folder_with(
        tmp_path, ("SESSIONE-2026-10-21-x.md", "# sessione\nniente\n")))
    monkeypatch.setattr(gen_piano, "verify_commits", lambda *a, **k: None)
    monkeypatch.setattr(gen_piano, "verify_ci", lambda *a, **k: None)
    monkeypatch.setattr(gen_piano, "verify_tests", lambda *a, **k: None)
    monkeypatch.setattr(gen_piano, "check_staleness", lambda *a, **k: None)
    monkeypatch.setattr(gen_piano, "verify_declarations", lambda *a, **k: None)
    monkeypatch.setattr(gen_piano, "add_costs", lambda *a, **k: None)
    monkeypatch.setattr(gen_piano, "decisions", lambda data: [])
    monkeypatch.setattr(gen_piano, "warnings", lambda data: [])
    monkeypatch.setattr(gen_piano, "git_head", lambda *a, **k: "0" * 7)

    def costs(data, folder=None):
        """La parte di M.5 che resta: nessun costo nei riassunti finti."""
        data["costo_avvisi"] = []

    monkeypatch.setattr(gen_piano, "add_session_costs", costs)
    assert gen_piano.main(["--lista", str(lista)]) == 0
    data = json.loads((tmp_path / "piano" / "PIANO-METODO.json").read_text(encoding="utf-8"))
    assert data["costo_avvisi"] == []
    assert any("manca la riga «Risparmio:»" in w for w in data["avvisi"]), data["avvisi"]
