"""N.16 (lista METODO): il pannello del Metodo, una pagina servita solo da 127.0.0.1.

Server su `127.0.0.1` porta 0 in un thread, richieste con `urllib`: pagina con segreto 200, senza segreto 403 (anche per
le scritture), impostazione valida scritta, impostazione non valida rifiutata, pagella mostrata, anteprima
dell'allineamento che non scrive, «Conferma» che scrive. Nei test il browser non si apre e non si usa la rete esterna.
"""
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import pannello  # noqa: E402

SETTINGS = Path(".metodo") / "impostazioni.json"
CUSTOM = {"pilota": "Pilota Uno", "progetto": "Prova", "metafore": False, "risposte": "easy", "aree": {"ui": True},
          "manuale": "", "lingua": "it", "tetto_spesa_eur_mese": 10, "consigli_risparmio": True, "ia_economica": True}
STILE = HERE / "stile" / "yaoki.css"


def snapshot(folder: Path) -> dict:
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file() and ".git" not in p.parts}


def make_metodo_repo(tmp_path: Path) -> Path:
    """A fake project repository with the Metodo present and old copies (nothing real is touched)."""
    repo = tmp_path / "prog"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    (repo / ".metodo").mkdir()
    (repo / ".metodo" / "tipo_giro.py").write_text("# vecchia\n", encoding="utf-8")
    (repo / "AGENTS.md").write_text("vecchio nucleo\n", encoding="utf-8")
    (repo / SETTINGS).write_text(json.dumps(CUSTOM, ensure_ascii=False), encoding="utf-8", newline="\n")
    return repo


@pytest.fixture()
def app(tmp_path, monkeypatch):
    """The panel on 127.0.0.1, port 0, in a thread; the browser is opened only by `pannello.main`."""
    repo = make_metodo_repo(tmp_path)
    monkeypatch.setattr(pannello, "CACHE_DIR", tmp_path / "cache")  # l'ultima pagella non finisce nel cache del pilota
    p = pannello.Pannello(repo, port=0)
    p.start()
    try:
        yield repo, p
    finally:
        p.stop()


def form(**over) -> dict:
    """The fields the page sends, as the browser would send them (sì/no for true/false, one field per area)."""
    out = {"azione": "imposta"}
    for key, value in CUSTOM.items():
        if isinstance(value, bool):
            out[key] = "sì" if value else "no"
        elif isinstance(value, dict):
            out.update({f"aree.{a}": ("sì" if b else "no") for a, b in value.items()})
        else:
            out[key] = str(value)
    out.update(over)
    return out


def get(url: str) -> tuple[int, str]:
    """GET with urllib; 403 and 404 come back as a code, not as an exception."""
    try:
        with urllib.request.urlopen(url, timeout=20) as r:
            return r.status, r.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", errors="replace")


def post(url: str, fields: dict) -> tuple[int, str]:
    """POST a form with urllib."""
    body = urllib.parse.urlencode(fields, doseq=True).encode("utf-8")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=body, method="POST"), timeout=120) as r:
            return r.status, r.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", errors="replace")


def test_myaoki_pannello_option_starts_the_panel(tmp_path, monkeypatch):
    """`--pannello` arriva a pannello.main senza aprire niente (nel test il pannello è sostituito)."""
    import myaoki
    repo = make_metodo_repo(tmp_path)
    seen = {}

    def fake_main(folder, port=0):
        seen["folder"], seen["port"] = folder, port
        return 0

    monkeypatch.setattr(pannello, "main", fake_main)
    assert myaoki.main([str(repo), "--pannello"]) == 0
    assert seen["folder"] == repo.resolve() and seen["port"] == 0


def test_page_with_secret_is_served_on_127_0_0_1(app):
    repo, p = app
    code, page = get(p.url())
    assert code == 200
    assert p.address == "127.0.0.1" and p.url().startswith("http://127.0.0.1:")
    for word in ("Impostazioni", "Pagella", "Allineamento", "Prova", "127.0.0.1"):
        assert word in page
    assert "{{" not in page  # ogni segnaposto della pagina è stato riempito
    assert "http://" not in page.replace("http://127.0.0.1", "")  # nessuna risorsa esterna


def test_page_without_the_secret_is_forbidden(app):
    repo, p = app
    assert get(p.base)[0] == 403
    assert get(f"{p.base}?t=sbagliato")[0] == 403
    assert get(p.url())[0] == 200


def test_a_write_without_the_secret_is_forbidden_and_writes_nothing(app):
    repo, p = app
    before = snapshot(repo)
    assert post(f"{p.base}/imposta", {"pilota": "Intruso", "azione": "imposta"})[0] == 403
    assert snapshot(repo) == before


def test_a_valid_setting_is_written(app):
    repo, p = app
    code, page = get(p.url())  # la pagina mostra i campi con i valori attuali
    assert 'name="pilota"' in page and 'value="Pilota Uno"' in page
    code, page = post(p.url().replace("/?", "/imposta?"), form(pilota="Pilota Due", risposte="dettagliate", metafore="sì"))
    assert code == 200 and "Impostazioni scritte" in page
    got = json.loads((repo / SETTINGS).read_text(encoding="utf-8"))
    assert got["pilota"] == "Pilota Due" and got["risposte"] == "dettagliate" and got["metafore"] is True


def test_an_invalid_setting_is_refused_and_nothing_is_written(app):
    repo, p = app
    before = (repo / SETTINGS).read_bytes()
    code, page = post(p.url().replace("/?", "/imposta?"), form(risposte="lunghe"))
    assert code == 400 and "risposte" in page
    assert (repo / SETTINGS).read_bytes() == before


def test_the_pagella_is_shown(app):
    """La pagella gira in un thread (N.27) e finisce nella scheda con il suo risultato."""
    repo, p = app
    code, page = post(p.url().replace("/?", "/pagella?"), {"azione": "pagella"})
    assert code == 200
    end = time.monotonic() + 120
    while time.monotonic() < end:
        code, page = get(f"{p.base}/stato?t={p.secret}")
        if "La pagella sta girando" not in page:
            break
        time.sleep(0.2)
    assert code == 200 and "Pagella di Prova" in page


def test_the_preview_of_allineamento_writes_nothing(app):
    repo, p = app
    before = snapshot(repo)
    code, page = post(p.url().replace("/?", "/allinea?"), {"azione": "anteprima"})
    assert code == 200 and "Non ho scritto niente" in page
    assert snapshot(repo) == before


def test_conferma_writes_the_copies(app):
    repo, p = app
    before = snapshot(repo)
    code, page = post(p.url().replace("/?", "/allinea?"), {"azione": "conferma"})
    assert code == 200 and "Allineato" in page
    assert (repo / "AGENTS.md").read_text(encoding="utf-8").startswith("<!-- GENERATO da AGENTS.md")
    assert snapshot(repo) != before and (repo / SETTINGS).read_bytes() == before[SETTINGS.as_posix()]


# --- giro 2: stile del Metodo e scheda «Il Metodo» ---
def raw(url: str) -> tuple[int, bytes, str]:
    """GET with urllib: status, body and content type (403 and 404 come back as codes, not exceptions)."""
    try:
        with urllib.request.urlopen(url, timeout=20) as r:
            return r.status, r.read(), r.headers.get_content_type()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(), exc.headers.get_content_type()


def make_metodo_root(base: Path, manual: str = "", commands: dict | None = None, skills: dict | None = None) -> Path:
    """A fake Metodo root: the settings (with the manual), .claude/commands and .claude/skills (no real file is read)."""
    root = base / "metodo"
    for d in (".metodo", ".claude/commands", ".claude/skills"):
        (root / d).mkdir(parents=True, exist_ok=True)
    (root / SETTINGS).write_text(json.dumps({"progetto": "Metodo Yaoki", "manuale": manual}), encoding="utf-8")
    for name, text in (commands or {}).items():
        (root / ".claude" / "commands" / f"{name}.md").write_text(text, encoding="utf-8")
    for name, text in (skills or {}).items():
        (root / ".claude" / "skills" / name).mkdir()
        (root / ".claude" / "skills" / name / "SKILL.md").write_text(text, encoding="utf-8")
    return root


@pytest.fixture()
def pannello_con_metodo(tmp_path, monkeypatch):
    """The panel on 127.0.0.1 with a fake Metodo root: commands, skills and manual are the ones of the test."""
    started = []

    def make(manual="", commands=None, skills=None):
        root = make_metodo_root(tmp_path, manual=manual, commands=commands, skills=skills)
        monkeypatch.setattr(pannello, "METODO", root)
        monkeypatch.setattr(pannello, "CACHE_DIR", tmp_path / "cache")
        app = pannello.Pannello(make_metodo_repo(tmp_path), port=0).start()
        started.append(app)
        return app, root

    yield make
    for app in started:
        app.stop()


def test_the_page_carries_the_style_of_the_metodo(pannello_con_metodo):
    """La pagina mette dentro il testo di stile/yaoki.css e non nomina né carica niente di fuori."""
    app, root = pannello_con_metodo()
    css = STILE.read_text(encoding="utf-8")
    body = css.split("*/", 1)[1].strip()  # il commento di provenienza resta nel file, non nella pagina
    code, page = get(app.url())
    assert code == 200
    assert body in page and "prefers-color-scheme: dark" in page
    assert "--y-radius-m: 12px" in page and "--y-ink:" in page and "Il Metodo" in page
    assert "http://" not in page.replace("http://127.0.0.1", "")
    for bad in ("Get" + "Y" + "ui", "get" + "y" + "ui", "PJ-", "<script src", "@import", "fonts.googleapis", "https://"):
        assert bad not in page
    # l'unico <link> ammesso è la favicon dentro l'indirizzo: nessun foglio o risorsa caricata da fuori
    for link in re.findall(r"<link[^>]*>", page):
        assert re.fullmatch(r'<link rel="icon" href="data:[^"]*">', link), link


def test_the_metodo_tab_reads_instructions_and_the_commands_of_claude(pannello_con_metodo):
    app, root = pannello_con_metodo(
        commands={"prova": "---\ndescription: Fa una prova\n---\n# Corpo del comando\n"},
        skills={"skill-prova": "---\nname: skill-prova\ndescription: Una skill di prova\n---\n# Corpo della skill\n"})
    code, page = get(app.url())
    assert code == 200 and "Il Metodo" in page
    assert "Avvio e allineamento di un progetto con il Metodo" in page  # prime righe della docstring di myaoki.py
    assert "--imposta chiave=valore" in page  # blocco «Uso»
    assert "/prova" in page and "Fa una prova" in page
    assert "skill-prova" in page and "Una skill di prova" in page
    assert "Corpo del comando" not in page and "Corpo della skill" not in page  # nome e descrizione, non il corpo


def test_the_manual_is_served_with_the_secret(pannello_con_metodo):
    app, root = pannello_con_metodo(manual="manuale.pdf")
    (root / "manuale.pdf").write_bytes(b"%PDF-1.4 prova")
    assert raw(f"{app.base}/manuale")[0] == 403
    code, body, ctype = raw(f"{app.base}/manuale?t={app.secret}")
    assert code == 200 and body == b"%PDF-1.4 prova" and ctype == "application/pdf"
    code, page = get(app.url())
    assert 'href="/manuale?t=' in page


def test_the_manual_outside_the_metodo_root_is_not_served(pannello_con_metodo, tmp_path):
    (tmp_path / "fuori.pdf").write_bytes(b"%PDF fuori")
    app, root = pannello_con_metodo(manual="../fuori.pdf")
    assert raw(f"{app.base}/manuale?t={app.secret}")[0] == 404
    (root / SETTINGS).write_text(json.dumps({"progetto": "Metodo", "manuale": str(tmp_path / "fuori.pdf")}), encoding="utf-8")
    assert raw(f"{app.base}/manuale?t={app.secret}")[0] == 404


def test_the_metodo_tab_says_when_the_manual_is_missing_or_external(pannello_con_metodo):
    app, root = pannello_con_metodo()
    code, page = get(app.url())
    assert code == 200 and "non è impostato" in page
    (root / SETTINGS).write_text(json.dumps({"progetto": "Metodo", "manuale": "https://esempio.it/manuale.pdf"}), encoding="utf-8")
    code, page = get(app.url())
    assert 'href="https://esempio.it/manuale.pdf"' in page and 'target="_blank"' in page


def test_the_metodo_tab_says_where_the_connectors_are(pannello_con_metodo):
    """M.7: la scheda «Il Metodo» dice dove si riaccendono i connettori spenti (nell'app di Claude, non nel pannello)."""
    app, _ = pannello_con_metodo()
    code, page = get(app.url())
    assert code == 200 and "Connettori di Claude" in page and "«+»" in page
