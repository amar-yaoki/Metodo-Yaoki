"""N.32 (lista METODO): un solo dizionario IT/EN per il Metodo.

Il pannello e i due Piani (Piano di un progetto e Piano dei Piani) prendono i loro testi da
`_infra/metodo/stile/testi.json` (chiavi in inglese con un prefisso: `common.`, `panel.`, `plan.`,
`plans.`; le righe dei comandi di `myaoki.py` con `cli.`, N.34) e li mostrano nella lingua della voce `lingua` delle impostazioni. I dati della lista
(titoli, criteri, note) e gli stati (`provato`, `verificato`) restano parole italiane nei dati:
si traduce solo come si mostrano. `pannello_testi.json` non c'è più.
"""
import json
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
PIANO = HERE.parent / "piano"
DIZ = HERE / "stile" / "testi.json"
VECCHIO = HERE / "pannello_testi.json"
PREFISSI = ("common", "panel", "plan", "plans", "cli", "script")  # R.5 tappa 3b: `script.<modulo>.<nome>`, i messaggi degli script
MODELLO = PIANO / "piano.template.html"
MODELLO_PIANI = PIANO / "piani.template.html"

sys.path.insert(0, str(HERE))
sys.path.insert(0, str(PIANO))

LISTA = """# ACCETTAZIONE PROVA R01 — 20/10/2026

## Rotta — ordine di lavoro

- 1. Prima fase: A.1 → A.2

## Fase A — Prima fase

| ID | Titolo | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|---|
| A.1 | Primo punto | fatto e firmato | processo | verificato | 11/10 | criterio · pilota:12/10 | |
| A.2 | Secondo punto | attende la verifica | processo | provato | 12/10 | criterio | |
"""


def voci() -> dict:
    """Il dizionario unico, letto dal file."""
    return json.loads(DIZ.read_text(encoding="utf-8"))


def gruppo(prefisso: str) -> dict:
    """Le voci di un prefisso (`common`, `panel`, `plan`, `plans`)."""
    return {chiave: voce for chiave, voce in voci().items() if chiave.startswith(prefisso + ".")}


# ---------- 1. c'è un solo dizionario ----------

def test_un_solo_dizionario_per_tutto_il_metodo():
    """`stile/testi.json` c'è, `pannello_testi.json` no, e in `_infra/` non resta un altro dizionario di testi."""
    assert DIZ.is_file(), "manca _infra/metodo/stile/testi.json"
    assert not VECCHIO.exists(), "pannello_testi.json è ancora nel repository"
    altri = []
    for f in HERE.parent.rglob("*.json"):
        if f == DIZ or "tests" in f.parts or "worktrees" in f.parts:
            continue
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (ValueError, UnicodeDecodeError):
            continue
        if isinstance(d, dict) and any(isinstance(v, dict) and {"it", "en"} <= set(v) for v in d.values()):
            altri.append(f.relative_to(HERE.parent).as_posix())
    assert altri == [], f"altri dizionari di testi: {altri}"


def test_ogni_voce_ha_italiano_e_inglese_non_vuoti():
    """Ogni chiave ha un prefisso ammesso, un nome in inglese e le due lingue non vuote."""
    tutte = voci()
    assert isinstance(tutte, dict) and len(tutte) > 150, len(tutte)
    for chiave, voce in tutte.items():
        prefisso, _, nome = chiave.partition(".")
        assert prefisso in PREFISSI, chiave
        assert re.fullmatch(r"[a-z0-9_]+\.[a-z0-9_]+" if prefisso == "script" else r"[a-z0-9_]+", nome), chiave
        assert set(voce) == {"it", "en"}, chiave
        assert voce["it"].strip() and voce["en"].strip(), chiave


def chiavi_usate() -> set[str]:
    """Le chiavi lette dal pannello, dai due generatori, dai due modelli e dai comandi di `myaoki.py` e `regole_progetti.py` (N.34)."""
    usate: set[str] = set()
    codice = {"pannello": HERE / "pannello.py", "gen_piano": PIANO / "gen_piano.py",
              "gen_piani": PIANO / "gen_piani.py", "myaoki": HERE / "myaoki.py",
              "regole_progetti": HERE / "regole_progetti.py",
              "controlla_kernel": HERE / "controlla_kernel.py", "pezzi_comuni": HERE / "pezzi_comuni.py",
              "stato_ci": HERE / "stato_ci.py", "minuti_actions": HERE / "minuti_actions.py"}
    for nome, f in codice.items():
        testo = f.read_text(encoding="utf-8")
        usate |= set(re.findall(r'"((?:common|panel|plan|plans|cli)\.[a-z0-9_]+)"', testo))
        if nome == "pannello":
            # il pannello chiama t() con la chiave corta: il prefisso `panel.` lo mette il suo t()
            usate |= {f"panel.{m}" for m in re.findall(r'(?<![\w.])t\(["\'](\w+)["\']', testo)}
            blocco = re.search(r"LABELS = \{(.*?)\}", testo, re.S)
            assert blocco, "manca LABELS in pannello.py"
            usate |= {f"panel.{m}" for m in re.findall(r':\s*"(\w+)"', blocco.group(1))}
            aiuti = re.search(r"HELP = \{(.*?)\}", testo, re.S)  # N.47: le spiegazioni delle (i), valori tra parentesi
            assert aiuti, "manca HELP in pannello.py"
            usate |= {f"panel.{m}" for tupla in re.findall(r"\(([^)]*)\)", aiuti.group(1)) for m in re.findall(r'"(\w+)"', tupla)}
    usate |= set(re.findall(r'"((?:common|plan)\.[a-z0-9_]+)"', MODELLO.read_text(encoding="utf-8")))
    usate |= set(re.findall(r'"(plans\.[a-z0-9_]+)"', MODELLO_PIANI.read_text(encoding="utf-8")))
    # il modello del pannello ha i segnaposto `{{nome}}`: le voci che sono nel dizionario contano come usate
    tutte = set(voci())
    modello = (HERE / "pannello.html").read_text(encoding="utf-8")
    usate |= {f"panel.{m}" for m in re.findall(r"\{\{(\w+)\}\}", modello) if f"panel.{m}" in tutte}
    # N.52: one entry per rule title, `cli.rule_title_<id>` (id lower case, every other character `_`), built from the registry
    registro = json.loads((HERE / "registro_regole.json").read_text(encoding="utf-8"))
    usate |= {"cli.rule_title_" + re.sub(r"[^a-z0-9]", "_", rid.lower()) for rid in (r["id"] for r in registro["regole"])}
    # R.5 tappa 3b: una voce `script.<modulo>.<nome>` conta come usata solo se il suo script <modulo>.py la nomina
    for f in (HERE.parent).rglob("*.py"):
        if "tests" not in f.parts:
            usate |= {k for k in re.findall(r'"(script\.[a-z0-9_]+\.[a-z0-9_]+)"', f.read_text(encoding="utf-8"))
                      if k.split(".")[1] == f.stem}
    # R.5: gli hook sono di shell: `frase <nome>`, `guasto <ID> <nome> …` e, in `frasi.sh`, le frasi che `guasto` compone
    ganci = [HERE.parents[1] / ".githooks" / nome for nome in ("pre-commit", "commit-msg", "pre-push")] + [HERE / "frasi.sh"]
    for testo in (f.read_text(encoding="utf-8") for f in ganci):
        codice_shell = "\n".join(r for r in testo.splitlines() if not r.lstrip().startswith("#"))
        nomi = re.findall(r"\$\(frase (\w+)|\bguasto [A-Z]\.\d+ (\w+)", codice_shell)
        usate |= {"script.hooks." + (a or b) for a, b in nomi}
        for giro in re.findall(r"^for check in (.+); do", codice_shell, re.M):
            usate |= {"script.hooks.check_" + s.removesuffix(".py") for s in giro.split()}
        if "broken_${4:-commit}" in codice_shell:
            usate |= {"script.hooks.broken_commit", "script.hooks.broken_push"}
    assert not (usate & {"panel."}), usate
    return usate


def test_ogni_chiave_usata_esiste_e_nessuna_e_inutile():
    """Le chiavi dei quattro file sono tutte nel dizionario, e nel dizionario non resta niente d'inutile."""
    usate = chiavi_usate()
    tutte = set(voci())
    assert usate <= tutte, sorted(usate - tutte)
    assert tutte <= usate, sorted(tutte - usate)


# ---------- 2. la lingua viene dalle impostazioni ----------

def repo_con(tmp_path: Path, testo: str) -> Path:
    """Un repository finto con `.metodo/impostazioni.json` scritto così com'è."""
    repo = tmp_path / "repo"
    (repo / ".metodo").mkdir(parents=True, exist_ok=True)
    (repo / ".metodo" / "impostazioni.json").write_text(testo, encoding="utf-8")
    return repo


def test_la_lingua_viene_dalle_impostazioni_del_repository(tmp_path):
    """`it` solo se le impostazioni la chiedono; mancanti, sconosciute o non valide → inglese (N.49, prima italiano)."""
    import gen_piano

    assert gen_piano.lingua_di(tmp_path / "senza") == "en"
    assert gen_piano.lingua_di(repo_con(tmp_path, '{"lingua": "en"}')) == "en"
    assert gen_piano.lingua_di(repo_con(tmp_path, '{"lingua": "it"}')) == "it"
    assert gen_piano.lingua_di(repo_con(tmp_path, '{"lingua": "de"}')) == "en"
    assert gen_piano.lingua_di(repo_con(tmp_path, "non json")) == "en"


# ---------- 3. il Piano di un progetto, nelle due lingue ----------

def genera(tmp_path: Path, monkeypatch, lingua: str) -> tuple[str, dict, str]:
    """Genera il Piano di una lista finta con la lingua data (impostazioni finte: niente di vero)."""
    import gen_piano
    import minuti_actions
    import stato_ci
    lista = tmp_path / "ACCETTAZIONE-PROVA-R01-20_10_2026.md"
    lista.write_text(LISTA, encoding="utf-8")
    monkeypatch.setattr(gen_piano, "lingua_di", lambda repo: lingua)
    monkeypatch.setattr(stato_ci, "riga", lambda *a, **k: None)  # G.44: niente letture vere da GitHub
    monkeypatch.setattr(minuti_actions, "stato", lambda *a, **k: None)  # G.45: idem
    assert gen_piano.main(["--lista", str(lista)]) == 0
    out = tmp_path / "piano"
    return ((out / "PIANO-PROVA.html").read_text(encoding="utf-8"),
            json.loads((out / "PIANO-PROVA.json").read_text(encoding="utf-8")),
            (out / "PIANO-PROVA.data.js").read_text(encoding="utf-8"))


def test_il_piano_in_inglese_ha_lang_e_i_testi_inglesi(tmp_path, monkeypatch):
    """Con `en`: `<html lang="en">`, i testi inglesi nel `data.js`, gli stati ancora italiani nei dati."""
    page, data, script = genera(tmp_path, monkeypatch, "en")
    inglese = {**gruppo("common"), **gruppo("plan")}
    assert '<html lang="en">' in page
    assert data["testi"] == {chiave: voce["en"] for chiave, voce in inglese.items()}
    assert '"testi"' in script and json.dumps(data["testi"]["plan.group_fatto"])[1:-1] in script
    assert [i["stato"] for s in data["sections"] for i in s["items"]] == ["verificato", "provato"]


# Le parole che il Piano mostrava in italiano prima di N.32 (lette da `main`, il ramo da cui parte questo punto):
# il dizionario le tiene uguali, una per una. Se una voce cambia, il Piano cambia parola: lo dice questo test.
PIANO_IT = {'common.cost': 'Costo',
 'common.source': 'Fonte: ',
 'plan.all_plan': 'Tutto il Piano',
 'plan.all_plan_note': 'riepilogo e filtri, tabella dei voti, cose da sistemare, rotta e urgenze, ogni punto con le '
                       'sue prove',
 'plan.also': 'Anche: ',
 'plan.area_codice': 'Codice',
 'plan.area_seo': 'SEO',
 'plan.area_sicurezza': 'Sicurezza',
 'plan.area_ux': 'UX',
 'plan.areas_note': 'voto oggi → obiettivo (dettagli in «Tutto il Piano»)',
 'plan.areas_title': 'Aree di qualità · obiettivo 8 o più',
 'plan.attention_title': 'Attendono la tua verifica ({n})',
 'plan.block_areas': 'Aree di qualità e obiettivo 8+',
 'plan.block_costs': 'Costi dei servizi',
 'plan.block_current': 'Fase in corso',
 'plan.block_phases': 'Fasi del lavoro',
 'plan.close': 'Chiudi ✕',
 'plan.commits': '{n} commit',
 'plan.cost_suffix': ' · costo ',
 'plan.costs_currency': '(USD e EUR non convertiti)',
 'plan.costs_none': 'Nessun avviso sui costi',
 'plan.costs_registry': 'Registro: ',
 'plan.costs_see': 'Vedi i servizi da guardare',
 'plan.costs_spent': 'Spesa registrata nelle sessioni: ',
 'plan.costs_title': 'Costi dei servizi ({n})',
 'plan.current_phase': 'Fase in corso',
 'plan.current_phase_note': 'punti avviati, in lavorazione o da verificare',
 'plan.dashboard_label': 'Cruscotto delle aree',
 'plan.dashboard_note': 'voto dalla tabella dei voti · punti per stato',
 'plan.dashboard_title': 'Aree di qualità',
 'plan.data_missing': 'Dati del Piano non caricati: manca <code>{file}</code> accanto a questa pagina (da Artifact va tra i '
                      '<code>files</code>).',
 'plan.decide_more': 'In tutto {n} punti da approvare o dettagliare.',
 'plan.decide_only': 'Mostra solo quelli',
 'plan.decide_see': 'Vedi i {n} punti',
 'plan.decide_title': 'Ti serve decidere',
 'plan.deduced_area': 'dedotta dal tipo',
 'plan.dialog_ai': 'IA: ',
 'plan.dialog_cost': 'Costo: ',
 'plan.dialog_dates': 'Date: ',
 'plan.dialog_files': 'File di riferimento: ',
 'plan.dialog_no_files': 'nessuno indicato nelle prove',
 'plan.dialog_not_recorded': 'non registrato',
 'plan.dialog_verified_by': 'Verificato da: ',
 'plan.distribution_label': 'Distribuzione dei punti per stato',
 'plan.docs_commit': 'Documenti al commit ',
 'plan.evidence': 'Prove (indice {n}/100)',
 'plan.evidence_anteprima': 'Anteprima locale',
 'plan.evidence_ci': 'CI verde',
 'plan.evidence_criterio': 'Criterio approvato',
 'plan.evidence_produzione': 'In produzione',
 'plan.evidence_test': 'Test automatici',
 'plan.evidence_test_rosso': 'Test che prima falliva',
 'plan.evidence_verificato': 'Verificato dal pilota',
 'plan.evidence_written': 'Prove scritte',
 'plan.external': 'esterna',
 'plan.filter_label': 'Filtra per stato',
 'plan.generated_on': 'Generata il ',
 'plan.group_corso': 'In corso',
 'plan.group_dafare': 'Da fare',
 'plan.group_decidere': 'Da decidere',
 'plan.group_fatto': 'Fatto',
 'plan.group_non': 'NON approvato',
 'plan.group_verificare': 'Da verificare',
 'plan.kpi_average': 'affidabilità media dei punti avviati',
            'plan.kpi_basket': 'ritocchi nel cestino',  # M.19 (28/10): parola nuova
 'plan.kpi_done': 'fatti (verificati da te)',
 'plan.kpi_in_progress': 'in corso',
 'plan.kpi_not_approved': 'NON approvati',
 'plan.kpi_to_decide': 'da decidere',
 'plan.kpi_to_do': 'da fare',
 'plan.kpi_to_verify': 'da verificare: tocca a te',
 'plan.no_current_phase': 'Nessuna fase ha punti avviati.',
 'plan.no_items_filter': 'Nessun punto con questi filtri.',
 'plan.no_items_search': 'Nessun punto corrisponde alla ricerca.',
 'plan.no_work_filter': 'Nessun lavoro con questo filtro.',
 'plan.not_registered': 'non registrata',
 'plan.notes': 'Note',
 'plan.page_note': 'Pagina generata da <code class="mono">_infra/piano/gen_piano.py</code>: non si modifica a mano. '
                   'Per cambiare uno stato si modifica la lista ACCETTAZIONE e si rigenera.',
 'plan.phase_chiusa': 'chiusa',
 'plan.phase_corso': 'in corso',
 'plan.phase_ferma': 'ferma',
 'plan.phase_futura': 'futura',
 'plan.phases_note': 'un clic apre i punti, le date e i file',
 'plan.phases_title': 'Fasi',
 'plan.pilot': 'Pilota ',
 'plan.power_not_registered': 'potenza non registrata',
 'plan.reliability': '<b>Indice di affidabilità</b> (0–100): somma delle prove scritte nella lista per quel punto — '
                     'criterio approvato 10, test che prima falliva 15, test automatici 15, CI verde 10, anteprima '
                     'locale 5, in produzione 15, verificato dal pilota 30. Si calcola solo per i punti avviati '
                     '(rivendicato, provato, verificato, NON approvato). Una prova che non è scritta nella riga '
                     'conta come mancante.',
 'plan.reliability_title': 'Indice di affidabilità',
 'plan.review': 'revisione: ',
 'plan.score_area': 'Area',
 'plan.score_how': 'Come si misura',
 'plan.score_note': 'tutte le aree · obiettivo 8 o più in ogni area',
 'plan.score_points': 'Punti che portano a 8',
 'plan.score_today': 'Oggi',
 'plan.search_label': 'Cerca nei punti',
 'plan.search_placeholder': 'Cerca per ID o testo (es. S.1, Gmail, ordinamento)',
 'plan.section_states': 'Stati della sezione',
 'plan.settings_label': 'Impostazioni del Metodo',
 'plan.settings_missing': 'da impostare: manca .metodo/impostazioni.json (lancia /myaoki o myaoki.py --imposta)',
 'plan.settings_note': 'pilota, risposte, metafore, aree, lingua, spesa, IA economica',
 'plan.state': 'Stato',
 'plan.state_altro': 'Altro',
 'plan.state_approvato': 'Approvato, da fare',
 'plan.state_collegato': 'Collegato',
 'plan.state_da_approvare': 'Da approvare',
 'plan.state_da_dettagliare': 'Da dettagliare',
 'plan.state_da_fare': 'Da fare',
 'plan.state_dipende': 'Dipende da una decisione',
 'plan.state_in_lavorazione': 'In lavorazione',
 'plan.state_non_approvato': 'NON approvato',
 'plan.state_provato': 'Provato · attende te',
 'plan.state_rivendicato': 'Rivendicato',
 'plan.state_verificato': 'Verificato',
 'plan.summary_label': 'Riepilogo',
 'plan.tile_deduced': '{n} su {m} con area dedotta dal tipo (*)',
 'plan.tile_in_progress': 'in lavorazione',
 'plan.tile_none': 'nessun punto',
 'plan.tile_not_approved': 'NON approvati',
 'plan.tile_to_approve': 'da approvare',
 'plan.tile_to_do': 'da fare',
 'plan.tile_verified': 'verificati',
 'plan.tile_waiting': 'attendono te',
 'plan.title': 'Piano {sigla}',
 'plan.verified_count': '{n} / {m} verificati',
 'plan.waiting_pilot': 'attende il pilota',
 'plan.warn_note': 'per la Regia · prove false, note lunghe, stati vecchi',
 'plan.warn_title': '{n} cose da sistemare nella lista',
 'plan.work_all': 'Tutti',
 'plan.work_area': 'Area',
 'plan.work_by_model': 'Filtra per modello',
 'plan.work_date': 'Data',
 'plan.work_duration': 'Durata stimata',
 'plan.work_external': 'Solo IA esterne',
 'plan.work_model': 'IA / modello',
 'plan.work_model_any': 'Per modello…',
 'plan.work_note': '{n} punti · {m} con IA esterne · modello, potenza, data, durata, verifica',
 'plan.work_point': 'Punto',
 'plan.work_power': 'Potenza',
 'plan.work_source': 'Modello e durata dai commit del codice che citano il punto (pause oltre 2 ore e commit di sola '
                     'rigenerazione esclusi). Potenza dalla riga «IA: modello · potenza» del commit. Solo numeri e '
                     'nomi: mai il testo delle conversazioni.',
 'plan.work_title': 'Chi ha lavorato',
 'plan.work_verified_by': 'Verificato da'}


def test_il_piano_in_italiano_mostra_le_parole_di_oggi(tmp_path, monkeypatch):
    """Con `it`: gli stessi testi di oggi, le stesse parole che il Piano mostrava prima di N.32."""
    page, data, _ = genera(tmp_path, monkeypatch, "it")
    italiano = {**gruppo("common"), **gruppo("plan")}
    assert '<html lang="it">' in page
    assert data["testi"] == {chiave: voce["it"] for chiave, voce in italiano.items()}
    assert {chiave: voce["it"] for chiave, voce in italiano.items()} == PIANO_IT


# ---------- 4. il Piano dei Piani ----------

def test_il_piano_dei_piani_in_inglese(tmp_path):
    """`<html lang="en">` e le etichette inglesi del dizionario, non quelle italiane."""
    import gen_piani

    root = tmp_path / "metodo"
    (root / "_docs" / "piano").mkdir(parents=True)
    (root / "_docs" / "ACCETTAZIONE-METODO-R01-20_10_2026.md").write_text(LISTA, encoding="utf-8")
    page = gen_piani.render(gen_piani.collect(root), root / "_docs" / "piano", "20/10/2026 10:00", "en")
    assert '<html lang="en">' in page
    for chiave in ("plans.title", "plans.lead", "plans.group_urgenze", "plans.group_verificare",
                   "plans.group_in_corso", "plans.rotta"):
        assert gruppo("plans")[chiave]["en"] in page, chiave
    assert gruppo("plans")["plans.group_urgenze"]["it"] not in page


# Le parole che il Piano dei Piani mostrava in italiano prima di N.32: il dizionario le tiene uguali.
PIANI_IT = {
    "plans.title": "Piano dei Piani",
    "plans.lead": "Per ogni progetto: urgenze, punti che attendono la tua verifica, punti in corso, prossimo punto della "
                  "Rotta e costi dei servizi (registro <code>_docs/SERVIZI.md</code>). Ogni punto apre il Piano del suo progetto.",
    "plans.footer": "Generato da <code>_infra/piano/gen_piani.py</code> dalle liste ACCETTAZIONE il {generato}. "
                    "Non si modifica a mano: lo stato si cambia nelle liste.",
    "plans.group_urgenze": "Urgenze",
    "plans.group_verificare": "Da verificare",
    "plans.group_in_corso": "In corso",
    "plans.rotta": "Prossimo della Rotta",
    "plans.no_lists": "Nessuna lista ACCETTAZIONE trovata.",
    "plans.piano_missing": "(Piano non ancora generato)",
    "plans.costs_none": "Costi: nessun servizio registrato in _docs/SERVIZI.md.",
    "plans.costs_ok": "Costi: {n}, nessun avviso.",
    "plans.costs_warn": "Costi: {n}, {m} con avvisi ({kinds}) — dettaglio nel Piano del Metodo.",
    "plans.dora_none": "Deploy: nessun deploy negli ultimi 30 giorni.",
    "plans.dora_line": "Deploy (30 giorni, dai push su master registrati da git su questo PC): {n}, {freq} a settimana · dal commit alla produzione {lead} (mediana) · deploy che rompono {broken} (stima) · tempo per riparare {fix} (stima)",
    "plans.dora_line_merge": "Deploy (30 giorni, dai merge su master: nessun reflog dei push, tutto stima): {n}, {freq} a settimana (stima) · dal commit alla produzione {lead} (stima, mediana) · deploy che rompono {broken} (stima) · tempo per riparare {fix} (stima)",
    "plans.service": "{n} servizio",
    "plans.services": "{n} servizi",
    "plans.none": "Nessuno.",
}


def test_il_piano_dei_piani_in_italiano_mostra_le_parole_di_oggi(tmp_path):
    """Senza lingua (o con `it`) il Piano dei Piani ha le stesse parole di oggi, una per una."""
    import gen_piani

    root = tmp_path / "metodo"
    (root / "_docs" / "piano").mkdir(parents=True)
    (root / "_docs" / "ACCETTAZIONE-METODO-R01-20_10_2026.md").write_text(LISTA, encoding="utf-8")
    page = gen_piani.render(gen_piani.collect(root), root / "_docs" / "piano", "20/10/2026 10:00")
    assert '<html lang="it">' in page
    assert {chiave: voce["it"] for chiave, voce in gruppo("plans").items()} == PIANI_IT
    for chiave in ("plans.title", "plans.lead", "plans.group_urgenze", "plans.group_verificare",
                   "plans.group_in_corso", "plans.rotta"):
        assert PIANI_IT[chiave] in page, chiave


# N.32, regola: nessun testo italiano del dizionario scritto a mano nei due modelli. Restano queste voci perché un test
# che c'era già le cerca lì: P.13 vuole le cinque etichette dei gruppi (`label: "Fatto"`), P.15 le parole delle fasi
# (`parola: "in corso"`), il riepilogo (`aria-label="Riepilogo"`) e i ripieghi della logica pura (che gira con node senza
# `DATA.testi`), A.7 i testi dei costi. È un elenco chiuso: si toglie una voce quando il test che la cerca cambia.
# Alcune voci sono lo stesso testo di una che resta (per esempio «Da fare» dei gruppi e quello degli stati): il confronto
# è per testo, non per chiave, quindi il dizionario le elenca tutte. «pilota» (cli.check_name_pilota, N.52) nel modello
# non è un testo: è il nome del blocco (`data-blocco="pilota"`) e la firma di ripiego di N.35 (`|| "pilota"`).
RIMASTI = {
    "cli.check_name_pilota",
    "plan.block_costs",
    "plan.costs_none",
    "plan.group_corso",
    "plan.group_dafare",
    "plan.group_decidere",
    "plan.group_fatto",
    "plan.group_non",
    "plan.group_verificare",
    "plan.kpi_in_progress",
    "plan.not_registered",
    "plan.phase_chiusa",
    "plan.phase_corso",
    "plan.phase_ferma",
    "plan.phase_futura",
    "plan.pilot",
    "plan.power_not_registered",
    "plan.state_da_fare",
    "plan.state_non_approvato",
    "plan.summary_label",
    "plan.waiting_pilot",
    "plans.group_in_corso",
    "plans.group_verificare",
}


def restano_in(modello: Path) -> set[str]:
    """Le voci del dizionario il cui italiano è scritto per esteso nel modello: fra `>` e `<`, in un attributo o in una
    stringa JavaScript. Le voci con `{segnaposto}` non contano (il segnaposto non è un testo)."""
    testo = modello.read_text(encoding="utf-8")
    forme = (set(re.findall(r">([^<>]+)<", testo))
             | set(re.findall(r'="([^"]*)"', testo))
             | set(re.findall(r'"([^"]*)"', testo)))
    return {chiave for chiave, voce in voci().items() if "{" not in voce["it"] and voce["it"] in forme}


def test_il_modello_del_piano_dei_piani_non_ha_testi_italiani():
    """Il modello del Piano dei Piani non tiene nessun testo del dizionario: li mette tutti `render()`."""
    assert restano_in(MODELLO_PIANI) == set(), sorted(restano_in(MODELLO_PIANI))


def test_nei_modelli_non_resta_altro_italiano_del_dizionario():
    """Nel Piano resta solo l'elenco chiuso `RIMASTI`: ogni altra parola italiana arriva dal dizionario."""
    restano = restano_in(MODELLO) | restano_in(MODELLO_PIANI)
    assert restano == RIMASTI, sorted(restano ^ RIMASTI)


# ---------- 6. il modulo dei testi ----------

def test_testi_lingua_sconosciuta_vale_italiano_e_chiave_mancante_e_errore():
    """`t` torna l'italiano per una lingua che non c'è e solleva un'eccezione per una chiave che manca."""
    import testi

    assert testi.t("panel.tab_settings", "de") == "1. Impostazioni"
    assert testi.t("panel.tab_settings", "en") == "1. Settings"
    with pytest.raises(KeyError):
        testi.t("panel.non_esiste", "it")
    assert testi.gruppo("panel", "en")["panel.tab_settings"] == "1. Settings"
    assert all(chiave.startswith("panel.") for chiave in testi.gruppo("panel", "it"))
