"""N.28 (lista METODO): nessun comando muto.

`_infra/metodo/avanzamento.py` porta il nome del comando e, a ogni fase, una riga **solo su stderr** —
`[pagella] prove a secco degli hook… (12 s)` — e alla fine `[pagella] fatto (54 s)`. I quattro comandi lunghi del Metodo
(`myaoki.py --applica`, `gen_piano.py --lista`, `gen_piani.py`, `misura_aree.py`), lanciati su dati finti in `tmp_path`,
dicono su stderr almeno una fase e la riga finale, e lasciano identici stdout, `--json` e file scritti.
"""
import io
import json
import re
import subprocess
import sys
from pathlib import Path

METODO = Path(__file__).resolve().parents[1]
ROOT = METODO.parents[1]
sys.path.insert(0, str(METODO))
sys.path.insert(0, str(ROOT / "_infra" / "piano"))
import gen_piano  # noqa: E402
import gen_piani  # noqa: E402
import impostazioni  # noqa: E402
import misura_aree  # noqa: E402
import myaoki  # noqa: E402

LIST = """# ACCETTAZIONE PROVA R01 — 11/10/2026

## Fase T

| ID | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|
| T.1 | un punto | processo | da fare | 11/10 | criterio | |
"""


def modulo():
    """Il modulo dell'avanzamento: importato qui e non in cima, perché prima del codice non c'è."""
    import avanzamento
    return avanzamento


def make_repo(tmp_path: Path, nome: str = "Prova") -> Path:
    """Un progetto finto con impostazioni valide (niente di vero viene toccato)."""
    repo = tmp_path / "prog"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    (repo / ".metodo").mkdir()
    valori = dict(impostazioni.defaults(), progetto=nome)
    (repo / ".metodo" / "impostazioni.json").write_text(
        json.dumps(valori, ensure_ascii=False), encoding="utf-8", newline="\n")
    return repo


def make_root(tmp_path: Path) -> Path:
    """Una radice finta del Metodo con la lista del Metodo e un progetto."""
    (tmp_path / "_docs").mkdir()
    (tmp_path / "_docs" / "ACCETTAZIONE-METODO-R01-11_10_2026.md").write_text(LIST, encoding="utf-8")
    internal = tmp_path / "PJ-esempio.app" / "docs" / "internal"
    internal.mkdir(parents=True)
    (internal / "ACCETTAZIONE-ALFA-R01-15_10_2026.md").write_text(LIST, encoding="utf-8")
    return tmp_path


def esegui(capsys, funzione, argv):
    """Esegue un comando in-process e torna (codice, stdout, stderr)."""
    code = funzione(list(argv))
    preso = capsys.readouterr()
    return code, preso.out, preso.err


def spento(monkeypatch) -> None:
    """Spegne l'avanzamento: è il «prima», cioè lo stdout senza le righe."""
    mod = modulo()
    monkeypatch.setattr(mod.Avanzamento, "fase", lambda *a, **k: None)
    monkeypatch.setattr(mod.Avanzamento, "fatto", lambda *a, **k: None)


def fase_vera(err: str, nome: str) -> None:
    """Su stderr c'è almeno una fase con i secondi, e l'ultima riga è «fatto»."""
    assert re.search(rf"^\[{re.escape(nome)}\] .+… \(\d+ s\)$", err, re.M), err
    assert err.splitlines()[-1].startswith(f"[{nome}] fatto ("), err


def senza_righe(out: str, nome: str) -> None:
    """Niente righe di avanzamento su stdout: quello che si legge è solo il risultato."""
    assert f"[{nome}]" not in out


def senza_secondi(testo: str) -> str:
    """Il testo senza data e ora di generazione (cambierebbero fra due lanci a cavallo del minuto)."""
    return re.sub(r"\d\d/\d\d/\d{4} \d\d:\d\d", "QUANDO", testo)


def test_fase_e_fatto_dicono_nome_fase_e_secondi_su_stderr():
    av = modulo().Avanzamento("pagella", stream=io.StringIO())
    av.fase("prove a secco degli hook")
    av.fatto()
    righe = av.stream.getvalue().splitlines()
    assert len(righe) == 2
    assert re.fullmatch(r"\[pagella\] prove a secco degli hook… \(\d+ s\)", righe[0])
    assert re.fullmatch(r"\[pagella\] fatto \(\d+ s\)", righe[1])


def test_l_avanzamento_non_scrive_mai_su_stdout(capsys):
    av = modulo().Avanzamento("prova")
    av.fase("una fase")
    av.fatto()
    preso = capsys.readouterr()
    assert preso.out == ""
    assert preso.err.count("…") == 1 and "fatto" in preso.err


def test_myaoki_applica_parla_su_stderr_e_lascia_stdout_e_json(capsys, monkeypatch, tmp_path):
    repo = make_repo(tmp_path)
    code, out, err = esegui(capsys, myaoki.main, [str(repo), "--applica"])
    assert code in (0, 1)
    fase_vera(err, "pagella")
    senza_righe(out, "pagella")
    code_json, out_json, err_json = esegui(capsys, myaoki.main, [str(repo), "--applica", "--json"])
    assert code_json == code
    assert json.loads(out_json)["nome"] == "Prova"
    fase_vera(err_json, "pagella")
    spento(monkeypatch)
    code2, out2, err2 = esegui(capsys, myaoki.main, [str(repo), "--applica"])
    assert (code2, out2, err2) == (code, out, "")
    code3, out3, err3 = esegui(capsys, myaoki.main, [str(repo), "--applica", "--json"])
    assert (code3, out3, err3) == (code_json, out_json, "")


def test_gen_piano_parla_su_stderr_e_lascia_stdout_e_file(capsys, monkeypatch, tmp_path):
    # N.60: i riassunti di sessione veri li scrivono anche altre sessioni; gli avvisi M.5/M.6 cambierebbero fra le due
    # chiamate. La cartella dei riassunti e' una cartella vuota nostra: il confronto resta intero, senza dipendere dagli altri.
    (tmp_path / "sessioni").mkdir()
    monkeypatch.setattr(gen_piano, "SESSIONI", tmp_path / "sessioni")
    monkeypatch.setattr(gen_piano, "git_head", lambda path: "0000000")  # N.60: un commit di altri fra le due chiamate cambia la pagina
    lista = tmp_path / "ACCETTAZIONE-PROVA-R01-11_10_2026.md"
    lista.write_text(LIST, encoding="utf-8")
    code, out, err = esegui(capsys, gen_piano.main, ["--lista", str(lista)])
    assert code == 0
    fase_vera(err, "piano")
    senza_righe(out, "piano")
    piano = tmp_path / "piano"
    dati = senza_secondi((piano / "PIANO-PROVA.json").read_text(encoding="utf-8"))
    pagina = senza_secondi((piano / "PIANO-PROVA.html").read_text(encoding="utf-8"))
    spento(monkeypatch)
    code2, out2, err2 = esegui(capsys, gen_piano.main, ["--lista", str(lista)])
    assert (code2, out2, err2) == (0, out, "")
    assert senza_secondi((piano / "PIANO-PROVA.json").read_text(encoding="utf-8")) == dati
    assert senza_secondi((piano / "PIANO-PROVA.html").read_text(encoding="utf-8")) == pagina


def test_gen_piani_parla_su_stderr_e_lascia_stdout_e_pagina(capsys, monkeypatch, tmp_path):
    root = make_root(tmp_path)
    monkeypatch.setattr(gen_piani, "ROOT", root)
    code, out, err = esegui(capsys, gen_piani.main, [])
    assert code == 0
    fase_vera(err, "piano dei piani")
    senza_righe(out, "piano dei piani")
    pagina = senza_secondi((root / gen_piani.OUT).read_text(encoding="utf-8"))
    spento(monkeypatch)
    code2, out2, err2 = esegui(capsys, gen_piani.main, [])
    assert (code2, out2, err2) == (0, out, "")
    assert senza_secondi((root / gen_piani.OUT).read_text(encoding="utf-8")) == pagina


def test_misura_aree_parla_su_stderr_e_lascia_lo_stdout(capsys, monkeypatch, tmp_path):
    root = tmp_path / "progetto"
    root.mkdir()
    (root / "a.py").write_text("try:\n    pass\nexcept Exception:\n    pass\n", encoding="utf-8")
    code, out, err = esegui(capsys, misura_aree.main, ["misura_aree.py", str(root)])
    assert code == 0
    fase_vera(err, "misura_aree")
    senza_righe(out, "misura_aree")
    assert "| except Exception | 1 |" in out
    spento(monkeypatch)
    code2, out2, err2 = esegui(capsys, misura_aree.main, ["misura_aree.py", str(root)])
    assert (code2, out2, err2) == (0, out, "")
