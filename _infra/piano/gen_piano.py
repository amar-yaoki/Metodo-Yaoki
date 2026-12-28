"""Genera il Piano di un progetto dalla sua lista ACCETTAZIONE (Metodo Yaoki, _docs/metodo/regia/SKILL.md).

La lista ACCETTAZIONE è l'unica fonte di stato (ALCOA): il Piano e l'appendice
"Stato dei lavori" del manuale sono viste generate, non si modificano a mano.

Uso (dalla radice del Metodo):
    python _infra/piano/gen_piano.py PJ-<nome>
    python _infra/piano/gen_piano.py --lista <lista ACCETTAZIONE>
Scrive:
    PJ-<progetto>/docs/progettuali/PIANO-<SIGLA>.html  (+ .json)
    PJ-<progetto>/app/docs/manuale/generati/stato-lavori.tex  (se il manuale esiste)
    con --lista: piano/PIANO-<SIGLA>.html (+ .json) accanto alla lista (P.5, lista del Metodo)
Quando: una volta per gruppo di cambi (fine giornata o prima di una verifica del pilota), non a ogni riga (M.10);
poi si ripubblica l'artifact del Piano (URL nel CLAUDE.md del progetto). La lista invece si committa sempre.
"""
import html
import json
import re
import os
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = Path(__file__).with_name("piano.template.html")
STILE = ROOT / "_infra" / "metodo" / "stile" / "yaoki.css"  # N.26: lo stile del Metodo, uno solo per le pagine
NOTE_MAX = 300

# Order matters: the first state found (as a whole word) wins.
STATES = [
    ("passato_progetto", r"\bpassato al progetto\b"),  # N.29: chiuso nel Metodo, lo fa un progetto
    ("non_approvato", r"\bnon approvato\b"),
    ("verificato", r"\bverificat[oi]\b"),
    ("provato", r"\bprovat[oi]\b"),
    ("rivendicato", r"\brivendicat[oi]\b"),
    ("in_lavorazione", r"\bin lavorazione\b"),
    ("da_fare", r"\bda fare\b"),
    ("da_approvare", r"\bda approvare\b"),
    ("approvato", r"\bapprovat[oi]\b"),
    ("da_dettagliare", r"\bda dettagliare\b"),
    ("dipende", r"\bdipende\b"),
    ("collegato", r"\bvedi\b"),
]
STATE_LABELS = {
    "verificato": "Verificato", "provato": "Provato, attende il pilota", "rivendicato": "Rivendicato",
    "non_approvato": "NON approvato", "passato_progetto": "Passato al progetto", "in_lavorazione": "In lavorazione", "approvato": "Approvato, da fare",
    "da_fare": "Da fare", "da_approvare": "Da approvare", "da_dettagliare": "Da dettagliare",
    "dipende": "Dipende da una decisione", "collegato": "Collegato", "altro": "Altro",
}


def firma_pilota(repo: Path | None = None) -> str:
    """N.35: la firma della verifica, `<firma>:gg/mm` = il nome in `pilota` di `.metodo/impostazioni.json`, in minuscolo (prima parola);
    con `pilota` vuoto o file illeggibile vale la parola generica `pilota`. Il repository è il primo, salendo da questo file,
    che ha `.metodo/impostazioni.json`, tra i due livelli sopra la cartella del file (vale anche per la copia di guardia in `.metodo/` di un progetto)."""
    qui = Path(__file__).resolve()
    sys.path[:0] = [str(qui.parent), str(qui.parents[1] / "metodo")]  # la copia di guardia ha impostazioni.py accanto
    try:
        import impostazioni
        repo = repo or next((d for d in qui.parents[1:3] if (d / impostazioni.FILE).is_file()), qui.parents[2])
        nome = impostazioni.load(repo).get("pilota", "")
    except (ImportError, OSError, ValueError):  # no impostazioni.py beside the copy, unreadable file, invalid settings (ImpostazioniError)
        nome = ""
    parole = re.sub(r"[^\w-]+", " ", nome.lower()).split()
    return parole[0] if parole and re.match(r"[a-z]", parole[0]) else "pilota"


FIRMA = firma_pilota()


def firma_del_progetto(code_dir: Path) -> str:
    """N.51: la firma della verifica di un progetto, `<firma>:gg/mm` = il nome in `pilota` del suo
    `.metodo/impostazioni.json`, con la regola di `firma_pilota`; senza file, senza `pilota` o con impostazioni
    non valide vale `FIRMA` (quella del Metodo)."""
    try:
        import impostazioni
        if impostazioni.load(Path(code_dir)).get("pilota"):
            return firma_pilota(Path(code_dir))
    except (ImportError, OSError, ValueError):  # no impostazioni.py, unreadable file, invalid settings (ImpostazioniError)
        pass
    return FIRMA


# Reliability index (0-100). Weights sum to 100.
# R03 lists: read from the "Prove" column tags. Older lists: keyword fallback on state + notes.
EVIDENCE = [
    ("criterio", "plan.evidence_criterio", 10, r"^criterio$", r"\bcriteri[oa]?\s*(approvat|propost|:)"),
    ("test_rosso", "plan.evidence_test_rosso", 15, r"^rosso-prima$", r"ross[oiae] prima|prima falliva|rossa rimettendo|rotto apposta|rotta apposta"),
    ("test", "plan.evidence_test", 15, r"^(test|controllo):", r"\b\d+ test\b|\btest\b[^.]*verd|pytest|e2e|\.spec\.mjs|tests/|test dedicat"),
    ("ci", "plan.evidence_ci", 10, r"^ci:", r"\bci\b[^.]*verd|ci run"),
    ("anteprima", "plan.evidence_anteprima", 5, r"^anteprima$", r"anteprima"),
    ("produzione", "plan.evidence_produzione", 15, r"^prod:", r"produzione|deploy|\bprod\b|health ok"),
    ("verificato", "plan.evidence_verificato", 30, None, None),  # N.35: la firma del pilota si legge dalle impostazioni (firma_pilota)
]
SCORED_STATES = {"verificato", "provato", "rivendicato", "non_approvato", "in_lavorazione"}


_TESTI = None
ALONE = (ImportError, OSError, AttributeError, KeyError, ValueError)  # R.5: no dictionary next to the copy, or an older one


def testi_modulo():
    """N.32: il modulo dei testi del Metodo (`_infra/metodo/testi.py`), caricato una volta sola.

    Nella copia di un progetto (`.metodo/`) `testi.py` sta accanto a questo file: si usa quello.
    """
    global _TESTI
    if _TESTI is None:
        here = Path(__file__).resolve().parent
        sys.path.insert(0, str(here if (here / "testi.py").is_file() else here.parent / "metodo"))
        import testi
        _TESTI = testi
    return _TESTI


def testo(chiave: str, lingua: str = "it") -> str:
    """N.32: un testo del dizionario unico del Metodo (`_infra/metodo/stile/testi.json`)."""
    try:
        return testi_modulo().t(chiave, lingua)
    except (ImportError, OSError):  # R.5: guardia_prove.py without the dictionary must still block; the page of the Piano still stops (testi_del_piano)
        return chiave


def _msg(key: str, **fields) -> str:
    """R.5: a message or warning of the script, in the language of the root; without the dictionary the key with its data (the guards load this file)."""
    try:
        return testi_modulo().messaggio(key, **fields)
    except ALONE:
        return f"{key}: {fields}"


def testi_del_piano(lingua: str = "it") -> dict[str, str]:
    """N.32: le voci `common.` e `plan.` del dizionario unico, per il `data.js` del Piano."""
    testi = testi_modulo()
    return {**testi.gruppo("common", lingua), **testi.gruppo("plan", lingua)}


def lingua_di(repo: Path) -> str:
    """N.32: la lingua delle impostazioni del repository del Piano; mancanti o non valide → inglese (N.49)."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "metodo"))
    import impostazioni
    try:
        valori = impostazioni.load(repo)
    except Exception:
        return "en"
    return "it" if valori.get("lingua") == "it" else "en"


def plain(md: str) -> str:
    """Markdown inline → plain text (bold, code, links kept as text)."""
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", md)
    s = re.sub(r"`([^`]+)`", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", s)
    return s.strip()


def classify(state_md: str) -> str:
    """Normalized state key of a 'Stato' cell."""
    low = plain(state_md).lower()
    for key, rx in STATES:
        if re.search(rx, low):
            return key
    return "altro"


def parse_tags(cell: str) -> list[str]:
    """Evidence tags of a 'Prove' cell, separated by ' · '."""
    cell = plain(cell)
    if cell in ("", "—", "-"):
        return []
    return [t.strip() for t in cell.split("·") if t.strip()]


def reliability(item: dict, lingua: str = "it", firma: str = FIRMA) -> dict | None:
    """Evidence found for an item and its 0-100 score; None for work not started. Labels: dictionary, N.32.

    N.51: `firma` is the verifier's signature of the project (its pilot), not only the Metodo one.
    """
    if item["stato"] not in SCORED_STATES:
        return None
    tags = item.get("prove")
    text = (item["stato_testo"] + " " + item["note"]).lower()
    found = []
    for key, chiave, weight, tag_rx, text_rx in EVIDENCE:
        if tags is not None:
            hits = [t for t in tags if re.search(tag_rx or rf"^{re.escape(firma)}:", t.lower())]
            ok, detail = bool(hits), ", ".join(hits)
        else:
            ok = item["stato"] == "verificato" if text_rx is None else bool(re.search(text_rx, text))
            detail = ""
        found.append({"key": key, "label": testo(chiave, lingua), "peso": weight, "ok": ok, "dettaglio": detail})
    return {"punteggio": sum(e["peso"] for e in found if e["ok"]), "prove": found}


def split_row(line: str, ncols: int) -> list[str]:
    """Split a markdown table row; extra pipes are joined into the last column."""
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    if len(cells) > ncols:
        cells = cells[: ncols - 1] + [" | ".join(cells[ncols - 1:])]
    return cells + [""] * (ncols - len(cells))


def label(item_id: str, titolo: str | None) -> str:
    """N.10: how a point is cited — «ID — Titolo», or the bare ID when it has no title."""
    return f"{item_id} — {titolo}" if titolo else item_id


def parse(md: str, lingua: str = "it", firma: str = FIRMA) -> dict:
    """Parse an ACCETTAZIONE markdown file into header, scorecard and sections with items (N.32: evidence labels).

    N.51: `firma` is the verifier's signature used by the evidence score (the project pilot, or the Metodo one).
    """
    lines = md.splitlines()
    title = next((l[2:].strip() for l in lines if l.startswith("# ")), "")
    intro, sections, cur, headers = [], [], None, None
    for raw in lines:
        line = raw.rstrip()
        if line.startswith("## "):
            cur = {"title": plain(line[3:].strip()), "notes": [], "items": [], "bullets": [], "scorecard": []}
            sections.append(cur)
            headers = None
            continue
        if cur is None:
            if line.startswith(">"):
                intro.append(plain(line.lstrip("> ").strip()))
            # R.1: a list whose rows come before any `## `: they are points too, never skipped in silence
            if not (line.startswith("|") and {"id", "stato"} <= {plain(c.strip()).lower() for c in line.strip("|").split("|")}):
                continue
            cur = {"title": testo("script.gen_piano.section_default", lingua), "notes": [], "items": [], "bullets": [], "scorecard": []}
            sections.append(cur)
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if headers is None:
                headers = [plain(c).lower() for c in cells]
                continue
            if all(set(c) <= set("-: ") for c in cells):
                continue
            row = dict(zip(headers, split_row(line, len(headers))))
            if "obiettivo" in headers and "oggi" in headers:
                cur["scorecard"].append({k: plain(v) for k, v in row.items()})
                continue
            raw_id = plain(row.get("id", ""))
            m = re.match(r"^(.+?)(?:\s*\((.+)\))?$", raw_id)
            item_id, alias = (m.group(1).strip(), m.group(2)) if m else (raw_id, None)
            state_md = row.get("stato", "")
            # N.10: optional «Titolo» column (≤ 6 words), found by header name; None when the list has no such column
            titolo = plain(row["titolo"]) if "titolo" in row else None
            cur["items"].append({
                "id": item_id,
                "titolo": titolo,
                "etichetta": label(item_id, titolo),
                "alias": alias,
                "criterio": plain(row.get("criterio", "")),
                "tipo": plain(row.get("tipo", "")),
                "stato": classify(state_md),
                "stato_testo": plain(state_md),
                "data": plain(row.get("data", "")),
                "prove": parse_tags(row["prove"]) if "prove" in row else None,
                "note": plain(row.get("note", "")),
            })
            continue
        headers = None
        text = line.strip()
        if not text or text == "---":
            continue
        if text.startswith(("- ", "* ")):
            cur["bullets"].append(plain(text[2:]))
        else:
            cur["notes"].append(plain(text.lstrip("> ").strip()))
    for sec in sections:
        ids = {it["id"] for it in sec["items"]}
        for it in sec["items"]:
            m = re.match(r"^([A-Z]+\.\d+)[a-z]$", it["id"])
            it["parent"] = m.group(1) if m and m.group(1) in ids else None
            it["affidabilita"] = reliability(it, lingua, firma)
    sections = [s for s in sections if s["title"].lower() != "regole"]
    return {"title": title, "intro": intro, "sections": sections}


def git_env() -> dict[str, str]:
    """G.19: environment for `git -C <repo>` calls without the variables a hook gets in a worktree (GIT_DIR wins over -C)."""
    skip = {"GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_PREFIX", "GIT_COMMON_DIR"}
    return {k: v for k, v in os.environ.items() if k not in skip}


def commit_exists(repo: Path, short: str) -> bool | None:
    """True/False if the commit is/isn't in the repo; None if the repo can't be read."""
    if not (repo / ".git").exists():
        return None
    r = subprocess.run(["git", "-C", str(repo), "cat-file", "-e", f"{short}^{{commit}}"], capture_output=True, env=git_env())
    return r.returncode == 0


def verify_commits(data: dict, repos: dict[str, Path], avanzamento=None) -> None:
    """P.1: check every 'commit:' tag against the code repo ('app') and the docs repo ('docs').

    'commit:<hash>' is searched in app, then docs; 'commit:docs@<hash>' only in docs.
    Adds item["verifiche"] = [{"tag", "ok": True|False|None, "dove", "msg"}]; None = not verifiable, never ok.
    `avanzamento(testo)` (N.28) says which point is being checked while it runs.
    """
    for sec in data["sections"]:
        for it in sec["items"]:
            if avanzamento and any(t.lower().startswith("commit:") for t in it.get("prove") or []):
                avanzamento(_msg("script.gen_piano.step_commit", item=it["id"]))
            checks = []
            for tag in it.get("prove") or []:
                if not tag.lower().startswith("commit:"):
                    continue
                ref = tag.split(":", 1)[1].strip()
                where = ["docs"] if ref.lower().startswith("docs@") else ["app", "docs"]
                short = ref.split("@", 1)[-1]
                ok, found, unreadable = False, None, []
                for name in where:
                    res = commit_exists(repos[name], short) if name in repos else None
                    if res is None:
                        unreadable.append(name)
                    elif res:
                        ok, found = True, name
                        break
                if not ok and unreadable and len(unreadable) == len(where):
                    ok = None
                msg = ((_msg("script.gen_piano.commit_in_code") if found == "app" else _msg("script.gen_piano.commit_in_docs")) if ok
                       else _msg("script.gen_piano.repo_unreadable") if ok is None
                       else _msg("script.gen_piano.commit_not_in_docs") if where == ["docs"] else _msg("script.gen_piano.commit_nowhere"))
                checks.append({"tag": tag, "ok": ok, "dove": found, "msg": msg})
            if checks:
                it["verifiche"] = checks


def verify_ci(data: dict, fetch, avanzamento=None) -> None:
    """P.2: check every 'ci:<run>' tag: green, and run on the code commit declared in the same row.

    fetch(run_id) returns {"conclusion", "headSha"} or None when the run can't be read.
    Results are appended to item["verifiche"]; None = not verifiable, never ok.
    `avanzamento(testo)` (N.28) says which CI run is being read while it waits for the answer.
    """
    for sec in data["sections"]:
        for it in sec["items"]:
            tags = it.get("prove") or []
            commits = [t.split(":", 1)[1].strip() for t in tags if t.lower().startswith("commit:")]
            code_commits = [c for c in commits if not c.lower().startswith("docs@")]
            for tag in tags:
                if not tag.lower().startswith("ci:"):
                    continue
                if avanzamento:
                    avanzamento(f"CI {tag.split(':', 1)[1].strip()}")
                run = fetch(tag.split(":", 1)[1].strip())
                if run is None:
                    ok, msg = None, _msg("script.gen_piano.ci_unreadable")
                elif run.get("conclusion") != "success":
                    ok, msg = False, (_msg("script.gen_piano.ci_not_green", outcome=run["conclusion"]) if run.get("conclusion")
                                      else _msg("script.gen_piano.ci_running"))
                elif not code_commits:
                    ok, msg = None, _msg("script.gen_piano.ci_no_commit")
                elif not any(run["headSha"].startswith(c) for c in code_commits):
                    ok, msg = False, _msg("script.gen_piano.ci_other_commit", commit=run["headSha"][:7], declared=", ".join(code_commits))
                else:
                    ok, msg = True, _msg("script.gen_piano.ci_green", commit=run["headSha"][:7])
                it.setdefault("verifiche", []).append({"tag": tag, "ok": ok, "dove": "ci", "msg": msg})


STALE_DAYS = {"in_lavorazione": 3, "provato": 7}


def check_staleness(data: dict, today: date) -> None:
    """P.4: mark items whose state is older than STALE_DAYS (in lavorazione > 3, provato > 7).

    The list writes dates as dd/mm: the year is today's, or the previous one if that date is in the future.
    Unreadable dates are skipped (no invented warning).
    """
    for sec in data["sections"]:
        for it in sec["items"]:
            limit = STALE_DAYS.get(it["stato"])
            m = re.fullmatch(r"(\d{1,2})/(\d{1,2})", it["data"].strip())
            if limit is None or not m:
                continue
            try:
                d = date(today.year, int(m.group(2)), int(m.group(1)))
            except ValueError:
                continue
            if d > today:
                d = d.replace(year=today.year - 1)
            age = (today - d).days
            if age > limit:
                it["vecchio"] = age


NO_TEST_TYPES = {"processo", "documentazione"}
# P.7: for these types an automatic check (controllo:<path>) is accepted instead of a test.
CHECK_TYPES = {"configurazione", "operazioni"}


def verify_tests(data: dict, app: Path) -> None:
    """P.3/P.7: every 'test:<path>' or 'controllo:<path>' must match a file in the project (glob allowed).

    The path is tried relative to app/ and to each first-level folder of app/ (backend, frontend…).
    Free text instead of a path is 'not verifiable' (None), never ok.
    'provato' items without any test: tag are reported by warnings(), except NO_TEST_TYPES.
    """
    roots = [app] + sorted(p for p in app.iterdir() if p.is_dir() and not p.name.startswith(".")) if app.is_dir() else []
    for sec in data["sections"]:
        for it in sec["items"]:
            for tag in it.get("prove") or []:
                if not tag.lower().startswith(("test:", "controllo:")):
                    continue
                path = tag.split(":", 1)[1].strip()
                if not roots:
                    ok, msg = None, _msg("script.gen_piano.no_code_folder")
                elif " " in path or not re.search(r"[/\\.]", path):
                    ok, msg = None, _msg("script.gen_piano.not_a_path")
                else:
                    hit = next((r for r in roots if any(r.glob(path))), None)
                    ok = hit is not None
                    msg = (_msg("script.gen_piano.test_found", folder=hit.relative_to(app.parent).as_posix()) if ok
                           else _msg("script.gen_piano.test_not_found"))
                it.setdefault("verifiche", []).append({"tag": tag, "ok": ok, "dove": "test", "msg": msg})


DECLARATION = re.compile(r"^(Punto|Regia):\s*\S", re.IGNORECASE | re.MULTILINE)
GUARD_CONF = ROOT / "_infra" / "metodo" / "guardia.json"
KERNEL_DAYS = 30  # K.1: kernel commits shown in the Piano


def clean_merge(repo: Path, path: str, parents: list[str], sha: str) -> bool:
    """G.13: a two-parent merge whose list is exactly git's automatic merge of the parents' lists.

    It brings only the commits of its parents (each one checked on its own): no change of its own.
    A conflict resolved by hand, a retouch in the merge or a git without merge-tree --write-tree: False.
    """
    if len(parents) != 2:
        return False
    git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, encoding="utf-8")
    auto = git("merge-tree", "--write-tree", *parents)
    tree = auto.stdout.split("\n", 1)[0].strip() if auto.returncode in (0, 1) else ""
    if not tree:
        return False
    merged, actual = git("rev-parse", f"{tree}:{path}"), git("rev-parse", f"{sha}:{path}")
    return merged.returncode == 0 and actual.returncode == 0 and merged.stdout == actual.stdout


def verify_declarations(data: dict, repo: Path, path: str, since: str) -> None:
    """G.3 level 2: commits of the list after the guard's arrival (since) without 'Punto:'/'Regia:'.

    Such a commit skipped the commit-msg guard (--no-verify) or was made while it only warned.
    G.13: a clean merge (e.g. a PR merged on GitHub) has no declaration of its own and is not reported.
    """
    out = subprocess.run(["git", "-C", str(repo), "log", "--format=%h%x1f%cs%x1f%H %P%x1f%B%x1e", f"{since}..HEAD",
                          "--", path], capture_output=True, text=True, encoding="utf-8")
    found = []
    for rec in out.stdout.split("\x1e") if out.returncode == 0 else []:
        parts = rec.strip("\n").split("\x1f")
        if len(parts) == 4 and not DECLARATION.search(parts[3]):
            sha, *parents = parts[2].split()
            if clean_merge(repo, path, parents, sha):
                continue
            found.append({"commit": parts[0], "data": parts[1], "titolo": parts[3].strip().splitlines()[0][:80]})
    data["senza_dichiarazione"] = found


def gh_fetcher(repo_dir: Path):
    """fetch(run_id) for verify_ci, via `gh run view` on the repo's GitHub origin.

    Finished runs never change: they are cached in _infra/piano/cache/ (ignored by Git).
    """
    try:
        url = subprocess.run(["git", "-C", str(repo_dir), "remote", "get-url", "origin"],
                             capture_output=True, text=True, check=True, env=git_env()).stdout.strip()
        slug = re.sub(r"\.git$", "", re.split(r"github\.com[:/]", url)[1])
    except Exception:
        return lambda run_id: None
    cache_file = Path(__file__).with_name("cache") / f"ci-{slug.replace('/', '_')}.json"
    cache = json.loads(cache_file.read_text(encoding="utf-8")) if cache_file.exists() else {}

    def fetch(run_id: str) -> dict | None:
        """The CI run read through gh (cached on disk), or None when it cannot be read."""
        if run_id in cache:
            return cache[run_id]
        try:
            r = subprocess.run(["gh", "run", "view", run_id, "-R", slug, "--json", "conclusion,headSha"],
                               capture_output=True, text=True, timeout=30)
            run = json.loads(r.stdout) if r.returncode == 0 else None
        except Exception:
            run = None
        if run and run.get("conclusion"):
            cache[run_id] = run
            cache_file.parent.mkdir(exist_ok=True)
            cache_file.write_text(json.dumps(cache, indent=1), encoding="utf-8")
        return run

    return fetch


# P.12: dashboard of the project Piani — the four quality areas and who did the work.
# Key, dictionary entry of the title, how its row of the scorecard begins (the two languages, R.5).
AREAS = [("codice", "script.gen_piano.area_codice", ("qualità del codice", "code quality")), ("ux", "plan.area_ux", ("ux",)),
         ("sicurezza", "plan.area_sicurezza", ("sicurezza", "security")), ("seo", "plan.area_seo", ("seo",))]
# Area deduced from the item type when the row has no 'area:' proof (shown as «dedotta»).
TYPE_AREA = {"sicurezza": "sicurezza", "privacy": "sicurezza", "legale": "sicurezza",
             "ui": "ux", "ux": "ux", "i18n": "ux", "seo": "seo",
             "feature": "codice", "bug": "codice", "test": "codice", "qualità": "codice",
             "architettura": "codice", "migrazione": "codice", "dati": "codice"}
PAUSE_MIN = 120  # gaps between commits longer than this are pauses, not work
REGEN = re.compile(r"^docs\(manual|stato dei lavori|^Merge ", re.IGNORECASE)  # list bookkeeping, not work
COAUTHOR = re.compile(r"^Co-Authored-By:\s*(.+?)\s*<", re.IGNORECASE | re.MULTILINE)
IA_LINE = re.compile(r"^IA:\s*([^·\n]+?)\s*(?:·\s*(.+?))?\s*$", re.IGNORECASE | re.MULTILINE)


def assign_areas(data: dict) -> None:
    """item['area'] from an 'area:' proof, else from the type (item['area_dedotta'] = True); None if neither."""
    keys = {k for k, _, _ in AREAS}
    for sec in data["sections"]:
        for it in sec["items"]:
            tag = next((t.split(":", 1)[1].strip().lower() for t in it.get("prove") or [] if t.lower().startswith("area:")), None)
            if tag in keys:
                it["area"], it["area_dedotta"] = tag, False
            else:
                it["area"] = TYPE_AREA.get(it["tipo"].lower())
                it["area_dedotta"] = it["area"] is not None


def area_tiles(data: dict, lingua: str = "it") -> list[dict]:
    """The four tiles: score and target from the project scorecard, items per state."""
    rows = [r for s in data["sections"] for r in s["scorecard"]]
    tiles = []
    for key, label, prefix in AREAS:
        row = next((r for r in rows if r.get("area", "").lower().startswith(prefix)), {})
        stati = {}
        for s in data["sections"]:
            for it in s["items"]:
                if it.get("area") == key:
                    stati[it["stato"]] = stati.get(it["stato"], 0) + 1
        tiles.append({"key": key, "label": testo(label, lingua), "voto": row.get("oggi", ""), "obiettivo": row.get("obiettivo", ""),
                      "stati": stati, "dedotte": sum(1 for s in data["sections"] for it in s["items"]
                                                     if it.get("area") == key and it.get("area_dedotta"))})
    return tiles


def read_commits(repo: Path, limit: int = 3000) -> list[dict]:
    """Recent commits of a repo: time, subject, full message ([] when the repo can't be read)."""
    if not (repo / ".git").exists():
        return []
    out = subprocess.run(["git", "-C", str(repo), "log", f"-{limit}", "--format=%H%x1f%cI%x1f%B%x1e"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace")
    commits = []
    for rec in out.stdout.split("\x1e") if out.returncode == 0 else []:
        parts = rec.strip("\n").split("\x1f")
        if len(parts) == 3:
            msg = parts[2].strip()
            commits.append({"sha": parts[0][:7], "when": datetime.fromisoformat(parts[1]),
                            "subject": msg.splitlines()[0] if msg else "", "msg": msg})
    return commits


def id_pattern(item_id: str) -> re.Pattern:
    """Matches C.10 or (C.10) anywhere, c10 only as a scope like fix(c10); never C.1 inside C.10 nor C.4 inside C.4b.

    The dotless form outside a scope is not accepted: older plans used «P1», «C1» for other things.
    """
    if re.fullmatch(r"[A-Za-z]+-\d+[a-z]?", item_id):
        # B-09, C-10: another series of items (backlog), never the same as B.9 or C.10.
        return re.compile(rf"(?<![A-Za-z0-9.-]){re.escape(item_id)}(?![0-9a-z])", re.IGNORECASE)
    m = re.fullmatch(r"([A-Za-z]+)\.?(\d+)([a-z]?)", item_id)
    if not m:
        return re.compile(r"(?!x)x")
    letters, num, suf = m.groups()
    return re.compile(rf"(?<![A-Za-z0-9.]){letters}\.{num}{suf}(?![0-9a-z])|\({letters}\.?{num}{suf}\)", re.IGNORECASE)


PUNTO_LINE = re.compile(r"^Punto:\s*(\S+)\s*$", re.IGNORECASE | re.MULTILINE)


def mentions(c: dict, rx: re.Pattern, item_id: str) -> bool:
    """The commit is work on the item: the ID is in its subject, or it declares «Punto: <ID>»."""
    return bool(rx.search(c["subject"])) or any(p.upper() == item_id.upper() for p in PUNTO_LINE.findall(c["msg"]))


def work_log(data: dict, commits: list[dict], lingua: str = "it") -> None:
    """item['lavoro']: models, power, estimated active minutes, last date, verifier, reviews (P.12).

    N.51: the verifier is `data["meta"]["firma"]` (the project pilot), or `FIRMA` when the meta has none.
    """
    firma_piano = (data.get("meta") or {}).get("firma") or FIRMA
    for sec in data["sections"]:
        for it in sec["items"]:
            tags = it.get("prove") or []
            ext = [t.split(":", 1)[1].strip() for t in tags if t.lower().startswith("ia:")]
            reviews = [t.split(":", 1)[1].strip() for t in tags if t.lower().startswith("review:")]
            firma = next((t.split(":", 1)[1].strip() for t in tags if t.lower().startswith(firma_piano + ":")), None)
            rx = id_pattern(it["id"])
            mine = sorted((c for c in commits if not REGEN.search(c["subject"]) and mentions(c, rx, it["id"])), key=lambda c: c["when"])
            if not mine and not ext:
                continue
            models, power = [], None
            for c in mine:
                for name in COAUTHOR.findall(c["msg"]):
                    if name not in models:
                        models.append(name)
                ia = IA_LINE.search(c["msg"])
                if ia and ia.group(2):
                    power = ia.group(2).strip()
            gaps = [(b["when"] - a["when"]).total_seconds() / 60 for a, b in zip(mine, mine[1:])]
            it["lavoro"] = {
                "modelli": ext or models, "esterna": bool(ext), "potenza": power,
                "durata_min": round(sum(g for g in gaps if g <= PAUSE_MIN)), "commit": len(mine),
                "data": mine[-1]["when"].strftime("%d/%m") if mine else it["data"],
                "verificato": testo("plan.pilot", lingua) + firma if firma else None, "review": reviews,
            }


IA5_SINCE = date(2026, 10, 13)  # IA.5: author required on items done from this date (older rows untouched)


def check_authorship(data: dict, today: date) -> None:
    """IA.5: item['senza_chi'] for items provato/verificato dated from IA5_SINCE with no model (ia: or commits)."""
    for sec in data["sections"]:
        for it in sec["items"]:
            m = re.fullmatch(r"(\d{1,2})/(\d{1,2})", it["data"].strip())
            if it["stato"] not in ("provato", "verificato") or not m:
                continue
            try:
                d = date(today.year, int(m.group(2)), int(m.group(1)))
            except ValueError:
                continue
            if d > today:
                d = d.replace(year=today.year - 1)
            if d >= IA5_SINCE and not (it.get("lavoro") or {}).get("modelli"):
                it["senza_chi"] = True


def decisions(data: dict) -> list[str]:
    """P.13: what the pilot has to decide — open items of type 'decisione' and items waiting on a decision."""
    out = []
    for sec in data["sections"]:
        for it in sec["items"]:
            open_decision = it["tipo"].lower() == "decisione" and it["stato"] in ("da_approvare", "da_dettagliare", "dipende")
            if open_decision or it["stato"] == "dipende":
                out.append(it["id"])
    return out


def add_checklist(data: dict, repo: Path, today: date) -> None:
    """N.19: put the entries of the pilot checklist of the repository (✓/✗) into the data."""
    sys.path.insert(0, str(ROOT / "_infra" / "metodo"))
    import controlla_checklist
    data["checklist"] = controlla_checklist.check(repo, today)


def obiettivo_modulo():
    """obiettivo.py (G.48–G.52): in _infra/metodo, or next to this file in a project's .metodo/."""
    sys.path.insert(0, str(ROOT / "_infra" / "metodo"))
    import obiettivo
    return obiettivo


def regia_sections(data: dict, today: date) -> list[str]:
    """N.19: the list has the sections Urgenze (regia:5) and Rotta (regia:8) and an Obiettivo table measured in the last 30 days
    (regia:7, G.48), whose points are valid (G.49) and whose lowest area is in the Rotta (G.50)."""
    titles = [s["title"].lower() for s in data["sections"]]
    out = [_msg("script.gen_piano.no_section", name=name, rule=rule)
           for name, rule in (("Urgenze", "regia:5"), ("Rotta", "regia:8")) if not any(t.startswith(name.lower()) for t in titles)]
    cards = [s for s in data["sections"] if s["scorecard"]]
    if not cards:
        return out + [_msg("script.gen_piano.no_goal_table")]
    obiettivo = obiettivo_modulo()
    old = obiettivo.eta_misure(data, today)
    if old:
        def said(day: date | None) -> str:
            """The date of a measure in words."""
            return _msg("script.gen_piano.goal_no_date") if day is None else _msg("script.gen_piano.goal_last", day=f"{day:%d/%m/%Y}")
        when = "; ".join(f"{area}: {said(day)}" if area else said(day) for area, day in old)
        out.append(_msg("script.gen_piano.goal_old", when=when, days=obiettivo.GIORNI))
    out += [_msg("script.gen_piano.goal_bad_point", area=area, item=p, state=state or _msg("script.gen_piano.goal_missing_point"))
            for area, p, state in obiettivo.punti_non_validi(data)]  # G.49
    out += [_msg("script.gen_piano.route_lowest", area=area, points=", ".join(points) or _msg("script.gen_piano.route_no_open"))
            for area, points in obiettivo.aree_fuori_rotta(data)]  # G.50
    return out


def warnings(data: dict, today: date | None = None) -> list[str]:
    """Rule checks of the list (R03): short notes, dates on progressed items.

    N.51: «verificato senza la prova» names `data["meta"]["firma"]` (the project pilot), or `FIRMA` when absent.
    """
    firma = (data.get("meta") or {}).get("firma") or FIRMA
    out = regia_sections(data, today or date.today())
    out += [_msg("script.gen_piano.undeclared", commit=c["commit"], day=c["data"], title=c["titolo"]) for c in data.get("senza_dichiarazione", [])]
    # K.1: every kernel commit of the last days, for the pilot to see; the broken ones with their problems
    out += [_msg("script.gen_piano.kernel", commit=c["commit"], day=c["data"], title=c["titolo"],
                 said="; ".join(c["problemi"]) if c["problemi"] else _msg("script.gen_piano.kernel_reason", reason=c["motivo"]))
            for c in data.get("kernel", [])]
    # N.19: the pilot checklist of the repository (.metodo/checklist.json): unsigned or expired entries
    out += [_msg("script.gen_piano.checklist", rule=c["regola"], reason=c["motivo"]) for c in data.get("checklist", []) if not c["ok"]]
    for sec in data["sections"]:
        for r in sec["scorecard"]:
            if not re.fullmatch(r"\d+([.,]\d+)?", r.get("oggi", "").strip()):
                out.append(_msg("script.gen_piano.no_mark", area=r.get("area", "")[:40]))
        for it in sec["items"]:
            lab = it.get("etichetta") or it["id"]  # N.10: «ID — Titolo» where the list has titles
            if it.get("titolo") == "":
                out.append(_msg("script.gen_piano.no_title", item=lab))
            if len(it["note"]) > NOTE_MAX:
                out.append(_msg("script.gen_piano.long_note", item=lab, n=len(it["note"]), most=NOTE_MAX))
            if it["prove"] is not None and it["stato"] not in ("da_approvare", "altro") and not it["data"]:
                out.append(_msg("script.gen_piano.no_date", item=lab, state=it["stato_testo"]))
            if it["stato"] == "verificato" and it["prove"] is not None and not any(t.lower().startswith(firma + ":") for t in it["prove"]):
                out.append(_msg("script.gen_piano.no_signature", item=lab, signature=firma))
            tipo = it["tipo"].lower()
            accepted = ("test:", "controllo:") if tipo in CHECK_TYPES else ("test:",)
            if (it["stato"] == "provato" and it["prove"] is not None and tipo not in NO_TEST_TYPES
                    and not any(t.lower().startswith(accepted) for t in it["prove"])):
                need = _msg("script.gen_piano.need_check") if tipo in CHECK_TYPES else _msg("script.gen_piano.need_test")
                out.append(_msg("script.gen_piano.no_test", item=lab, need=need, kind=it["tipo"] or "—"))
            if it.get("senza_chi"):
                out.append(_msg("script.gen_piano.no_author", item=lab, state=it["stato_testo"], number=it["id"]))
            if "vecchio" in it:
                what = _msg("script.gen_piano.old_working") if it["stato"] == "in_lavorazione" else _msg("script.gen_piano.old_tested")
                out.append(_msg("script.gen_piano.old_state", item=lab, what=what, days=it["vecchio"], limit=STALE_DAYS[it["stato"]]))
            for v in it.get("verifiche", []):
                if v["ok"] is False:
                    out.append(_msg("script.gen_piano.false_proof", item=lab, proof=v["tag"], reason=v["msg"]))
                elif v["ok"] is None:
                    out.append(f"{lab}: {v['tag']} {v['msg']}")
    return out


SESSIONI = ROOT / "_backup-claude-memory" / "sessioni"
COST_LINE = re.compile(r"^\s*Costo:", re.IGNORECASE | re.MULTILINE)
COST_FORMAT = re.compile(r"^\s*Costo:\s*(\d+(?:[.,]\d+)?)\s*(USD|EUR)\s*·\s*Punto:\s*(\S.*?)\s*$", re.IGNORECASE)


def add_session_costs(data: dict, folder: Path | None = None) -> None:
    """M.5: item['costo'] and section['costo'] ({'USD': x, 'EUR': y}, never converted) from the «Costo:» lines of the
    session summaries; a line with the wrong format or an unknown point goes in data['costo_avvisi'].

    Line: «Costo: <number> <USD|EUR> · Punto: <ID>[, <ID>]»; with more points the cost is split in equal parts.
    """
    folder = SESSIONI if folder is None else folder
    items = {it["id"].upper(): it for sec in data["sections"] for it in sec["items"]}
    data["costo_avvisi"] = []
    for f in sorted(folder.glob("SESSIONE-*.md")) if folder.is_dir() else []:
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            if not COST_LINE.match(line):
                continue
            m = COST_FORMAT.match(line)
            ids = [i.strip().upper() for i in m.group(3).split(",")] if m else []
            if not m or not all(i in items for i in ids):
                data["costo_avvisi"].append(_msg("script.gen_piano.cost_unassigned", file=f.name, line=line.strip()[:80]))
                continue
            part = float(m.group(1).replace(",", ".")) / len(ids)
            cur = m.group(2).upper()
            for i in ids:
                c = items[i].setdefault("costo", {})
                c[cur] = round(c.get(cur, 0) + part, 4)
    for sec in data["sections"]:
        tot: dict = {}
        for it in sec["items"]:
            for cur, v in it.get("costo", {}).items():
                tot[cur] = round(tot.get(cur, 0) + v, 4)
        if tot:
            sec["costo"] = tot


RISPARMIO_DAL = date(2026, 10, 20)
SAVING_LINE = re.compile(r"^\s*(?:[-*+]\s+)?(?:\*\*)?Risparmio:", re.IGNORECASE)
SAVING_MEASURE = re.compile(r"\d+\s*(?:%|€|EUR|USD|\$|min|minuti|ore|h|k|token)", re.IGNORECASE)
SESSION_DATE = re.compile(r"SESSIONE-(\d{4}-\d{2}-\d{2})-")


def basket(data: dict) -> list[str]:
    """M.19: open points marked `cestino` in their proofs (closed ones no longer wait)."""
    return [it["id"] for s in data["sections"] for it in s.get("items") or []
            if "cestino" in [t.lower() for t in it.get("prove") or []] and it.get("stato") not in ("verificato", "passato_progetto")]


def add_session_savings(data: dict, folder: Path | None = None) -> None:
    """M.6: summaries from RISPARMIO_DAL that lack a measured «Risparmio:» line go in data['risparmio_avvisi'].

    A summary with no «Risparmio:» line is reported as missing; a line without a number followed by a unit
    (%, €, EUR, USD, $, min, minuti, ore, h, k, token) is reported as unmeasured, with its first 80 characters.
    """
    folder = SESSIONI if folder is None else folder
    data["risparmio_avvisi"] = []
    for f in sorted(folder.glob("SESSIONE-*.md")) if folder.is_dir() else []:
        m = SESSION_DATE.match(f.name)
        if not m or date.fromisoformat(m.group(1)) < RISPARMIO_DAL:
            continue
        lines = [ln for ln in f.read_text(encoding="utf-8", errors="replace").splitlines() if SAVING_LINE.match(ln)]
        if not lines:
            data["risparmio_avvisi"].append(_msg("script.gen_piano.no_saving", file=f.name))
            continue
        for line in lines:
            if not SAVING_MEASURE.search(line):
                data["risparmio_avvisi"].append(_msg("script.gen_piano.saving_no_measure", file=f.name, line=line.strip()[:80]))


def add_costs(data: dict, reg: dict | None, today: date) -> None:
    """A.7 (giro 2): services needing attention go in their own box (data["costi"]), not among the list warnings.

    reg None = the registry of the repo. Imported here: the guards load gen_piano.py without servizi.py.
    """
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import servizi
    data["costi"] = servizi.entries(servizi.read() if reg is None else reg, today)


def state_key(stato: str) -> str:
    """R.5: the dictionary entry with the name of a state outside the page (the page talks to the pilot: «waiting for you»)."""
    own = {"provato": "script.gen_piano.tex_state_tested", "passato_progetto": "script.gen_piano.tex_state_passed"}
    return own.get(stato, f"plan.state_{stato}")


def latex_escape(s: str) -> str:
    """Escape text for LaTeX."""
    rep = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_",
           "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
           "≤": r"$\le$", "≥": r"$\ge$", "→": r"$\rightarrow$", "↑": r"$\uparrow$", "↓": r"$\downarrow$",
           "×": r"$\times$", "≈": r"$\approx$", "↻": "(reset)", "✓": "ok"}
    return "".join(rep.get(c, c) for c in s)


def latex_appendix(data: dict) -> str:
    """Appendix 'Stato dei lavori' for the technical manual (generated, never edited by hand)."""
    m = data["meta"]

    def msg(key: str, **fields) -> str:
        """R.5: a text of the appendix, in the language of the root and safe for LaTeX."""
        return latex_escape(_msg(key, **fields))

    title, source, view, verified = (msg(k) for k in ("script.gen_piano.tex_title", "script.gen_piano.tex_source",
                                                      "script.gen_piano.tex_view", "script.gen_piano.tex_verified"))
    goal_heads = (msg("script.gen_piano.tex_area"), msg("script.gen_piano.tex_today"), msg("script.gen_piano.tex_goal"), msg("script.gen_piano.tex_points"))
    item_heads = ("ID", msg("script.gen_piano.tex_criterion"), msg("script.gen_piano.tex_state"), msg("script.gen_piano.tex_reliability"))

    def head(names: tuple) -> str:
        """The first row of a table."""
        return r"\toprule " + " & ".join(f"\\textbf{{{name}}}" for name in names) + r" \\ \midrule"

    out = [
        "% " + _msg("script.gen_piano.tex_generated", script="_infra/piano/gen_piano.py"),
        f"\\section*{{{title}}}",
        # No timestamp or commit here: the appendix must change only when the list changes.
        f"{source} \\texttt{{{latex_escape(m['fonte'])}}}. {view}",
        "",
    ]
    for sec in data["sections"]:
        if sec["scorecard"]:
            out += [f"\\subsection*{{{latex_escape(sec['title'])}}}",
                    r"\begin{small}\begin{longtable}{@{}p{0.30\textwidth}p{0.08\textwidth}p{0.10\textwidth}p{0.42\textwidth}@{}}",
                    head(goal_heads)]
            for r in sec["scorecard"]:
                out.append(" & ".join(latex_escape(r.get(k, "")) for k in ("area", "oggi", "obiettivo", "punti che portano a 8")) + r" \\")
            out += [r"\bottomrule\end{longtable}\end{small}", ""]
        if not sec["items"]:
            continue
        ver = sum(1 for i in sec["items"] if i["stato"] == "verificato")
        out += [f"\\subsection*{{{latex_escape(sec['title'])}}} {ver}/{len(sec['items'])} {verified}",
                r"\begin{small}\begin{longtable}{@{}p{0.09\textwidth}p{0.55\textwidth}p{0.18\textwidth}p{0.10\textwidth}@{}}",
                head(item_heads)]
        for it in sec["items"]:
            score = str(it["affidabilita"]["punteggio"]) if it["affidabilita"] else "—"
            out.append(f"{latex_escape(it.get('etichetta') or it['id'])} & {latex_escape(it['criterio'])} & "
                       f"{msg(state_key(it['stato'])) if it['stato'] in STATE_LABELS else latex_escape(it['stato'])}"
                       f"{(' ' + latex_escape(it['data'])) if it['data'] else ''} & {score} \\\\")
        out += [r"\bottomrule\end{longtable}\end{small}", ""]
    return "\n".join(out) + "\n"


def git_head(path: Path) -> str:
    """Short commit of the docs repository (for attribution), or '' if unavailable."""
    try:
        return subprocess.run(["git", "-C", str(path), "rev-parse", "--short", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return ""


def show(path: Path) -> str:
    """Path relative to the docs repository root when possible (for messages and the 'fonte' field)."""
    try:
        return str(path.resolve().relative_to(ROOT)).replace("\\", "/")
    except ValueError:
        return str(path)


def impostazioni_block(repo: Path, lingua: str = "it") -> dict:
    """N.14: the box «Impostazioni del Metodo» of the Piano: closed when the file is there, open and «da impostare» when it is not.

    N.32: the rows and the «da impostare» note are in the language of the settings.
    """
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "metodo"))
    import impostazioni
    block = {"presenti": impostazioni.exists(repo), "righe": [], "confini": impostazioni.fixed_line(lingua), "errore": "", "nota": ""}
    try:
        block["righe"] = [list(r) for r in impostazioni.summary_easy(impostazioni.load(repo), lingua)]
    except impostazioni.ImpostazioniError as exc:
        block["errore"] = str(exc)
    block["aperto"] = not block["presenti"] or bool(block["errore"])
    if not block["presenti"]:
        block["nota"] = testo("plan.settings_missing", lingua)
    return block


def style_html() -> str:
    """N.26: the text of the Metodo style, without the provenance comment (the page names no other project)."""
    text = STILE.read_text(encoding="utf-8")
    head, sep, body = text.partition("*/")
    return (body if sep and head.lstrip().startswith("/*") else text).strip()


def repo_of(source: Path) -> Path:
    """R.1: the repository of a list given with --lista: ROOT for the lists under it, else the one of an outsider's project."""
    if source.is_relative_to(ROOT):
        return ROOT
    r = subprocess.run(["git", "-C", str(source.parent), "rev-parse", "--show-toplevel"], capture_output=True, text=True,
                       encoding="utf-8", env=git_env())
    return Path(r.stdout.strip()) if r.returncode == 0 and r.stdout.strip() else source.parent


def main(argv: list[str]) -> int:
    """Generate the plan page for a project folder, or for one list file with --lista (P.5)."""
    if len(argv) == 2 and argv[0] == "--lista":
        # P.5: a list outside PJ-*/docs/internal (e.g. the Metodo list in _docs/).
        # Code to verify test: paths and commits = the docs repository itself; output next to the list.
        source = Path(argv[1]).resolve()
        if not source.is_file():
            print(_msg("script.gen_piano.list_not_found", path=argv[1]))
            return 1
        label, code_dir, out_dir, manual = show(source), repo_of(source), source.parent / "piano", None
    elif len(argv) == 1 and not argv[0].startswith("-"):
        project = ROOT / argv[0]
        lists = sorted((project / "docs" / "internal").glob("ACCETTAZIONE-*-R*.md"),
                       key=lambda p: int(re.search(r"-R(\d+)-", p.name).group(1)))
        if not lists:
            print(_msg("script.gen_piano.no_list", folder=project / "docs" / "internal"))
            return 1
        source = lists[-1]
        label, code_dir, out_dir = argv[0], project / "app", project / "docs" / "progettuali"
        manual = project / "app" / "docs" / "manuale" / "generati"
    else:
        print(_msg("script.gen_piano.usage"))
        return 1
    sigla = source.name.split("-")[1]
    lingua = lingua_di(code_dir)  # N.32: la lingua dei testi, dalle impostazioni del repository del Piano
    firma = FIRMA if code_dir == ROOT else firma_del_progetto(code_dir)  # N.51: la firma del pilota del progetto
    sys.path.insert(0, str(ROOT / "_infra" / "metodo"))
    import avanzamento  # N.28: le righe di avanzamento, solo su stderr
    av = avanzamento.Avanzamento(_msg("script.gen_piano.label"))
    av.fase(_msg("script.gen_piano.step_list"))
    data = parse(source.read_text(encoding="utf-8"), lingua, firma)
    data["meta"] = {
        "progetto": label,
        "sigla": sigla,
        "fonte": show(source),
        "generato": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "commit_docs": git_head(ROOT),
        "stati": {k: testo(state_key(k), lingua) for k in STATE_LABELS},
        "firma": firma,  # N.35: il nome della firma di verifica, per la scheda del Piano; N.51: quella del progetto
    }
    av.fase(_msg("script.gen_piano.step_commits"))
    verify_commits(data, {"app": code_dir, "docs": code_dir if argv[0] == "--lista" else ROOT}, av.fase)
    av.fase(_msg("script.gen_piano.step_ci"))
    verify_ci(data, gh_fetcher(code_dir), av.fase)
    av.fase(_msg("script.gen_piano.step_tests"))
    verify_tests(data, code_dir)
    check_staleness(data, date.today())
    if not argv[0].startswith("-"):
        # P.12: dashboard only in the project Piani (pilota 12/10: the Metodo Piano stays manual)
        av.fase(_msg("script.gen_piano.step_areas"))
        assign_areas(data)
        work_log(data, read_commits(code_dir), lingua)
        check_authorship(data, date.today())
        data["cruscotto"] = {"aree": area_tiles(data, lingua)}
    since = json.loads(GUARD_CONF.read_text(encoding="utf-8")).get("dal_commit") if GUARD_CONF.exists() else None
    if since:
        verify_declarations(data, ROOT, show(source), since)
    if (code_dir / "KERNEL.md").is_file():
        sys.path.insert(0, str(ROOT / "_infra" / "metodo"))
        import controlla_kernel
        av.fase(_msg("script.gen_piano.step_kernel"))
        recent = date.fromordinal(date.today().toordinal() - KERNEL_DAYS).isoformat()
        data["kernel"] = [c for c in controlla_kernel.check_range(code_dir, avanzamento=av.passo) if c["data"] >= recent]
    data["impostazioni"] = impostazioni_block(code_dir, lingua)  # N.14: settings of the repository (the Metodo root for --lista)
    data["testi"] = testi_del_piano(lingua)  # N.32: le parole del Piano, dal dizionario unico
    add_checklist(data, code_dir, date.today())  # N.19: checklist del pilota
    data["decidere"] = decisions(data)
    data["cestino"] = basket(data)  # M.19: small fixes waiting to start together
    data["avvisi"] = warnings(data)
    sys.path.insert(0, str(ROOT / "_infra" / "metodo"))
    import stato_ci
    ci = stato_ci.riga(code_dir)
    if ci:
        data["avvisi"].append(ci)
    import minuti_actions
    actions = minuti_actions.stato(code_dir)
    if actions:
        data["avvisi"].append(actions["riga"])
    if argv[0] != "--lista":
        # G.23: approved rules of the Metodo that this project does not apply (starts from the Metodo root)
        sys.path.insert(0, str(ROOT / "_infra" / "metodo"))
        import regole_progetti
        data["avvisi"] += regole_progetti.avvisi(code_dir)
        obiettivo = obiettivo_modulo()
        title = obiettivo.misura_senza_comando(source.parent, sigla)  # G.51
        if title:
            data["avvisi"].append(_msg("script.gen_piano.measure_no_command", title=title))
        av.fase(_msg("script.gen_piano.step_still"))
        data["avvisi"] += [_msg("script.gen_piano.measure_still", name=name, before=before, now=now, days=obiettivo.GIORNI)
                           for name, before, now in obiettivo.misure_ferme(code_dir, date.today())]  # G.52: a warning, never a block
    if argv[0] == "--lista":
        # M.5: cost per point and per phase, only in the Metodo Piano
        av.fase(_msg("script.gen_piano.step_costs"))
        add_session_costs(data)
        data["avvisi"] += data["costo_avvisi"]
        # M.6: a «Risparmio:» line with a measure in every summary from 2026-10-20 (warning, never a block)
        add_session_savings(data)
        data["avvisi"] += data["risparmio_avvisi"]
        # A.7: the services registry belongs to the Metodo; its box is in the Metodo Piano
        add_costs(data, None, date.today())
    av.fase(_msg("script.gen_piano.step_write"))
    out_dir.mkdir(parents=True, exist_ok=True)
    # M.8: the page stays small: data in PIANO-<sigla>.data.js (plain script: works with a double click) and in the json, unchanged, which others read
    (out_dir / f"PIANO-{sigla}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    datajs_name = f"PIANO-{sigla}.data.js"
    compact = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    (out_dir / datajs_name).write_text("window.DATA = " + compact + ";\n", encoding="utf-8")
    page = TEMPLATE.read_text(encoding="utf-8")
    page = page.replace("__STILE__", style_html())
    page = page.replace("__TITLE__", html.escape(testo("plan.title", lingua).format(sigla=sigla.capitalize())))
    # R.5: senza il file dei dati manca anche `DATA.testi`: la frase che lo dice si scrive nella pagina, già nella lingua
    page = page.replace("__DATAMISSING__", json.dumps(testo("plan.data_missing", lingua).format(file=datajs_name), ensure_ascii=False))
    page = page.replace("__DATAJS__", datajs_name)
    page = page.replace("__LANG__", lingua)  # N.32: `<html lang>` segue la lingua dei testi
    out = out_dir / f"PIANO-{sigla}.html"
    out.write_text(page, encoding="utf-8")
    if manual and manual.is_dir():
        (manual / "stato-lavori.tex").write_text(latex_appendix(data), encoding="utf-8", newline="\n")
    n = sum(len(s["items"]) for s in data["sections"])
    print(_msg("script.gen_piano.written", file=show(out), sections=len(data["sections"]), n=n, source=source.name))
    if manual and manual.is_dir():
        print(_msg("script.gen_piano.appendix", file=show(manual / "stato-lavori.tex")))
    for w in data["avvisi"]:
        print(_msg("script.gen_piano.warning", text=w))
    av.fatto()
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
