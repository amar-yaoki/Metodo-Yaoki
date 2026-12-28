"""R.1 (lista METODO): i difetti trovati installando la copia pubblica come un estraneo (Regia 37, 28/12).

1. una riga di lista fuori da una sezione `## ` si legge come le altre: Piano e guardia delle prove non la saltano in silenzio;
3. il controllo dei segreti non apre programmi per ogni file, e un segreto si trova e si nomina come prima;
4. README e modulo mettono la lista nello stesso posto, e `myaoki.py` non nega una lista che c'è;
5. la lista vuota della copia parla del progetto di chi la riceve.
Il 2 (lingua dei messaggi) sta in `test_copie_originali_r5.py`, il 6 (nomi privati) in `test_cartella_sola_n35.py`.
"""
import os
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
for d in ("metodo", "piano"):
    sys.path.insert(0, str(ROOT / "_infra" / d))
import ci_metodo  # noqa: E402
import esporta_metodo  # noqa: E402
import gen_piano  # noqa: E402
import guardia_prove  # noqa: E402
import myaoki  # noqa: E402

TABELLA = "| ID | Titolo | Criterio | Tipo | Stato | Data | Prove | Note |\n|---|---|---|---|---|---|---|---|\n"
FALSA = "| G.1 | Uno | c | codice | in lavorazione | 28/12 | test:tests/inesistente.py | |\n"
SEGRETO = "chiave = '" + "ghp_" + "a1B2" * 8 + "'\n"


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True, encoding="utf-8",
                          stdin=subprocess.DEVNULL).stdout.strip()


def progetto(tmp_path: Path, lista: str, dove: str = "docs/internal") -> Path:
    """A repository of an outsider, away from the Metodo, with its list committed without points."""
    repo = tmp_path / "negozio"
    (repo / dove).mkdir(parents=True)
    git(repo.parent, "init", "-q", "-b", "main", str(repo))
    (repo / dove / "ACCETTAZIONE-NEGOZIO-R01.md").write_text(lista, encoding="utf-8", newline="\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "primo")
    return repo


# ---- 1: righe fuori da una sezione

def test_una_riga_fuori_sezione_si_legge():
    dati = gen_piano.parse("# LISTA\n\n> nota\n\n" + TABELLA + FALSA + "\n## Fase B\n\n" + TABELLA + FALSA.replace("G.1", "G.2"))
    assert [[i["id"] for i in s["items"]] for s in dati["sections"]] == [["G.1"], ["G.2"]]
    assert dati["sections"][0]["title"].strip() and dati["intro"] == ["nota"]


def test_una_tabella_che_non_e_una_lista_non_diventa_un_punto():
    assert gen_piano.parse("# LISTA\n\n| Parola | Vuol dire |\n|---|---|\n| a | b |\n\n## Fase A\n")["sections"][0]["title"] == "Fase A"


def test_una_prova_falsa_fuori_sezione_ferma_il_commit(tmp_path):
    vuota = esporta_metodo.empty_list()
    repo = progetto(tmp_path, vuota)
    f = repo / "docs" / "internal" / "ACCETTAZIONE-NEGOZIO-R01.md"
    for testo in (vuota + FALSA, "# LISTA\n\n" + TABELLA + FALSA):
        f.write_text(testo, encoding="utf-8", newline="\n")
        git(repo, "add", "-A")
        blocchi, _ = guardia_prove.check_staged(repo, today=date(2026, 12, 28))
        assert any("inesistente.py" in b for b in blocchi), blocchi


# ---- 3: segreti, tutti i file insieme

@pytest.fixture(params=["banco", "modello"])
def gancio(request, tmp_path):
    """(repository, hook) for the hook of the Metodo and for the model hook of the projects."""
    repo = tmp_path / "r"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    if request.param == "banco":
        shutil.copytree(ROOT / ".githooks", repo / ".githooks")
        (repo / "_infra" / "metodo").mkdir(parents=True)
        return repo, ".githooks/pre-commit"
    (repo / ".metodo").mkdir()
    shutil.copy(ROOT / ".githooks" / "secret-patterns.txt", repo / ".metodo")
    (repo / "pre-commit").write_text(myaoki.hook_models("it")["pre-commit"], encoding="utf-8", newline="\n")
    return repo, "pre-commit"


def lancia(repo: Path, hook: str) -> tuple[subprocess.CompletedProcess, int]:
    """The hook, and how many git programs it started (GIT_TRACE)."""
    traccia = repo.parent / "traccia.txt"
    traccia.unlink(missing_ok=True)
    r = subprocess.run([ci_metodo.bash(), hook], cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       stdin=subprocess.DEVNULL, env={**os.environ, "GIT_TRACE": traccia.as_posix()})
    return r, len(re.findall(r"built-in: git", traccia.read_text(encoding="utf-8", errors="replace")))


def test_il_controllo_dei_segreti_non_dipende_dal_numero_di_file(gancio):
    repo, hook = gancio
    conti = []
    for quanti in (2, 25):
        for n in range(quanti):
            (repo / f"file {n}.txt").write_text(f"testo {n}\n", encoding="utf-8")
        git(repo, "add", *[f"file {n}.txt" for n in range(quanti)])
        r, programmi = lancia(repo, hook)
        assert r.returncode == 0, r.stdout + r.stderr
        conti.append(programmi)
    assert conti[0] == conti[1], f"programmi git con 2 e con 25 file: {conti}"


@pytest.mark.parametrize("nome", ["segreto.txt", "con spazio.txt", "città.txt"])
def test_un_segreto_in_mezzo_a_tanti_file_si_trova_e_si_nomina(gancio, nome):
    repo, hook = gancio
    (repo / "a.bin").write_bytes(b"\0\1\2\xff" * 50)
    (repo / "b.txt").write_text("niente\n", encoding="utf-8")
    (repo / nome).write_text("prima\n" + SEGRETO, encoding="utf-8")
    git(repo, "add", "a.bin", "b.txt", nome)
    r, _ = lancia(repo, hook)
    assert r.returncode == 1 and nome in r.stdout + r.stderr, r.stdout + r.stderr
    assert "b.txt" not in r.stdout + r.stderr


# ---- 4: dove sta la lista, e il Piano di un progetto fuori dalla radice

@pytest.mark.parametrize("lingua", ["it", "en"])
def test_il_readme_mette_la_lista_dove_dice_il_modulo(lingua):
    testo = esporta_metodo.readme(ROOT)[lingua].read_text(encoding="utf-8")
    assert re.findall(r"PJ-<nome>/docs/(?!internal/)\S+", testo) == []
    assert "PJ-<nome>/docs/internal/ACCETTAZIONE-" in testo


@pytest.mark.parametrize("dove", ["docs/internal", "docs"])
def test_myaoki_non_nega_una_lista_che_c_e(tmp_path, capsys, dove):
    repo = progetto(tmp_path, "# L\n\n## Fase A\n\n" + TABELLA + FALSA, dove)
    prima = git(repo, "status", "--short")
    assert myaoki.main([str(repo)]) == 0
    riga = capsys.readouterr().out.strip().splitlines()[-1]
    assert "gen_piano.py --lista" in riga and "ACCETTAZIONE-NEGOZIO-R01.md" in riga, riga
    assert git(repo, "status", "--short") == prima, "myaoki guarda soltanto"


def test_il_piano_di_una_lista_esterna_cerca_i_test_nel_suo_repository(tmp_path):
    repo = progetto(tmp_path, "# L\n\n## Fase A\n\n" + TABELLA + FALSA.replace("inesistente", "vero"))
    (repo / "tests").mkdir()
    (repo / "tests" / "vero.py").write_text("x = 1\n", encoding="utf-8")
    lista = repo / "docs" / "internal" / "ACCETTAZIONE-NEGOZIO-R01.md"
    assert gen_piano.main(["--lista", str(lista)]) == 0
    dati = (lista.parent / "piano" / "PIANO-NEGOZIO.json").read_text(encoding="utf-8")
    import json
    verifiche = [v for s in json.loads(dati)["sections"] for i in s["items"] for v in i["verifiche"]]
    assert [v["ok"] for v in verifiche if v["tag"].startswith("test:")] == [True], verifiche


# ---- 5: la lista vuota

def test_la_lista_vuota_parla_del_progetto_di_chi_la_riceve():
    righe = esporta_metodo.empty_list().splitlines()
    assert righe[0] == "# ACCETTAZIONE PROGETTO R01"
    assert any(r.startswith("## ") for r in righe) and not re.search(r"\d\d/\d\d/\d{4}", righe[0])
