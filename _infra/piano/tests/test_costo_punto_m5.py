"""M.5 (lista METODO): il Piano mostra il costo di ogni punto e il totale per fase, dalle righe «Costo:» dei riassunti.

Convenzione: `Costo: <numero> <USD|EUR> · Punto: <ID>[, <ID>]`. USD ed EUR non si sommano mai.
Più punti in una riga: costo diviso in parti uguali. Riga senza punto o malformata: avviso, mai un errore.
"""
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
| A.2 | secondo punto | processo | provato | 15/10 | criterio | |
| A.3 | terzo punto | processo | provato | 15/10 | criterio | |

## Fase B

| ID | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|
| B.1 | quarto punto | processo | provato | 15/10 | criterio | |
"""


def piano(tmp_path, *riassunti):
    for n, testo in enumerate(riassunti):
        (tmp_path / f"SESSIONE-2026-10-16-x{n}.md").write_text(testo, encoding="utf-8")
    data = gen_piano.parse(LISTA)
    gen_piano.add_session_costs(data, tmp_path)
    item = {i["id"]: i for s in data["sections"] for i in s["items"]}
    return data, item


def test_costo_per_punto_e_per_fase(tmp_path):
    data, item = piano(tmp_path, "# s1\nCosto: 0,37 USD · Punto: A.1\n", "# s2\nCosto: 0.50 USD · Punto: B.1\nCosto: 0,13 USD · Punto: A.2\n")
    assert item["A.1"]["costo"] == {"USD": 0.37}
    assert item["B.1"]["costo"] == {"USD": 0.5}
    assert data["sections"][0]["costo"] == {"USD": 0.5}
    assert data["sections"][1]["costo"] == {"USD": 0.5}
    assert data["costo_avvisi"] == []


def test_usd_ed_eur_non_si_sommano(tmp_path):
    data, item = piano(tmp_path, "Costo: 1 USD · Punto: A.1\nCosto: 2 EUR · Punto: A.1\n")
    assert item["A.1"]["costo"] == {"USD": 1.0, "EUR": 2.0}
    assert data["sections"][0]["costo"] == {"USD": 1.0, "EUR": 2.0}


def test_due_punti_in_una_riga_costo_diviso(tmp_path):
    data, item = piano(tmp_path, "Costo: 0,40 USD · Punto: A.1, A.2\n")
    assert item["A.1"]["costo"] == {"USD": 0.2}
    assert item["A.2"]["costo"] == {"USD": 0.2}
    assert data["sections"][0]["costo"] == {"USD": 0.4}


def test_riga_malformata_avviso_senza_errore(tmp_path):
    data, item = piano(tmp_path, "Costo: tanto · Punto: A.1\nCosto: 1 USD\nCosto: 1 USD · Punto: Z.9\nCosto: 2 USD · Punto: A.3\n")
    assert len(data["costo_avvisi"]) == 3
    assert all("costo non attribuito" in w for w in data["costo_avvisi"])
    assert "costo" not in item["A.1"]
    assert item["A.3"]["costo"] == {"USD": 2.0}


def test_senza_cartella_nessun_costo(tmp_path):
    data = gen_piano.parse(LISTA)
    gen_piano.add_session_costs(data, tmp_path / "non-esiste")
    assert data["costo_avvisi"] == []
