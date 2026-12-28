"""N.50 (lista METODO): il Metodo a strati. Il contratto per chi scrive il codice:

- `_docs/metodo/strati.json` è la sola fonte: `{"strati": [{"id", "titolo": {"it", "en"}, "per_chi": {"it", "en"},
  "skill": [nomi delle cartelle di _docs/metodo]}]}`, tre strati nell'ordine `inizio`, `squadra`, `avanzato`;
- ogni cartella di `_docs/metodo/` con un `SKILL.md` sta in uno strato e in uno solo, e ogni skill elencata esiste;
- la mappa è quella approvata dal pilota il 28/11 (`MAPPA` qui sotto);
- `_infra/metodo/gen_strati.py` ha `blocco(root) -> str` (il testo delle tre porte, in italiano, generato dalla mappa) e
  `main(argv)`: `--scrivi` mette il blocco nel README fra `<!-- strati:inizio -->` e `<!-- strati:fine -->`,
  `--controlla` esce con 1 se il README non è aggiornato e con 0 se lo è;
- nel blocco ogni strato è una sezione `## <titolo>` con il suo «per chi» e un link `_docs/metodo/<nome>/SKILL.md` per
  ogni sua skill; la porta Inizio dice come aprire il Piano (`gen_piano.py`), la porta Avanzato nomina il Piano dei Piani;
- nessuna regola tolta: il nucleo `AGENTS.md` rimanda ancora a ogni skill.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = ROOT / "_infra" / "metodo"
sys.path.insert(0, str(HERE))
import originali  # noqa: E402

STRATI = ROOT / "_docs" / "metodo" / "strati.json"
INIZIO, FINE = "<!-- strati:inizio -->", "<!-- strati:fine -->"

# La mappa approvata dal pilota il 28/11 (Regia 19).
MAPPA = {
    "inizio": {"lavoro", "sessione-memoria", "nuovo-progetto", "struttura"},
    "squadra": {"regia", "collaborazione-ia", "documentazione"},
    "avanzato": {"operazioni", "sicurezza", "seo", "ux", "kernel-fla", "standard-codice"},
}


def strati() -> list[dict]:
    """Gli strati letti dalla sola fonte."""
    return json.loads(STRATI.read_text(encoding="utf-8"))["strati"]


def skill_vere() -> set[str]:
    """Le cartelle di _docs/metodo che hanno un SKILL.md."""
    return {p.parent.name for p in (ROOT / "_docs" / "metodo").glob("*/SKILL.md")}


def test_tre_strati_in_ordine_con_titolo_e_per_chi_in_due_lingue():
    dati = strati()
    assert [s["id"] for s in dati] == ["inizio", "squadra", "avanzato"]
    for s in dati:
        for campo in ("titolo", "per_chi"):
            assert s[campo]["it"].strip() and s[campo]["en"].strip(), (s["id"], campo)


def test_ogni_skill_sta_in_uno_strato_e_in_uno_solo():
    elencate = [nome for s in strati() for nome in s["skill"]]
    assert len(elencate) == len(set(elencate)), "una skill in due strati"
    assert set(elencate) == skill_vere(), sorted(set(elencate) ^ skill_vere())


def test_la_mappa_e_quella_approvata():
    assert {s["id"]: set(s["skill"]) for s in strati()} == MAPPA


def test_il_readme_ha_le_tre_porte_generate():
    import gen_strati
    testo = gen_strati.readme()["it"].read_text(encoding="utf-8")  # N.56: nella copia l'italiano è `README.it.md`
    assert testo.count(INIZIO) == 1 and testo.count(FINE) == 1
    dentro = testo.split(INIZIO, 1)[1].split(FINE, 1)[0]
    assert dentro.strip() == gen_strati.blocco(ROOT).strip()


def test_ogni_porta_porta_alle_sue_skill():
    import gen_strati
    blocco = gen_strati.blocco(ROOT)
    dati = strati()
    sezioni = blocco.split("\n## ")[1:]
    assert len(sezioni) == 3, blocco
    for s, sezione in zip(dati, sezioni):
        assert sezione.startswith(s["titolo"]["it"]), (s["id"], sezione[:40])
        assert s["per_chi"]["it"] in sezione, s["id"]
        for nome in s["skill"]:
            assert originali.nome(f"_docs/metodo/{nome}/SKILL.md", "it", ROOT) in sezione, (s["id"], nome)
    assert "gen_piano.py" in sezioni[0], "la porta Inizio dice come aprire il Piano"
    assert "Piano dei Piani" in sezioni[2], "la porta Avanzato nomina il Piano dei Piani"


def test_controlla_dice_se_il_readme_e_vecchio(tmp_path):
    import gen_strati
    vecchio = tmp_path / "README.md"
    vecchio.write_text(f"# X\n\n{INIZIO}\nvecchio\n{FINE}\n", encoding="utf-8")
    assert gen_strati.main(["--controlla", "--readme", str(vecchio)]) == 1
    assert gen_strati.main(["--scrivi", "--readme", str(vecchio)]) == 0
    assert gen_strati.main(["--controlla", "--readme", str(vecchio)]) == 0
    assert vecchio.read_text(encoding="utf-8").startswith("# X\n")


def test_controlla_sul_readme_vero_esce_con_zero():
    out = subprocess.run([sys.executable, str(HERE / "gen_strati.py"), "--controlla"], cwd=ROOT,
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stdout + out.stderr


def test_nessuna_regola_tolta_il_nucleo_rimanda_a_ogni_skill():
    nucleo = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    mancano = sorted(n for n in skill_vere() if f"_docs/metodo/{n}/SKILL.md" not in nucleo)
    assert mancano == [], mancano
