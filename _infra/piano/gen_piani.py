"""Genera il «Piano dei Piani» dalle liste ACCETTAZIONE di tutti i progetti (N.8, lista METODO).

Per ogni progetto: urgenze, punti che attendono la verifica del pilota, punti in corso e prossimo
punto della Rotta. Nessuno stato scritto a mano: tutto si ricava dalle liste (ALCOA).

Liste lette:
    _docs/ACCETTAZIONE-METODO-R<nn>-*.md             (R più alto)
    PJ-*/docs/internal/ACCETTAZIONE-*-R<nn>-*.md     (R più alto per progetto)
Un progetto nuovo compare da solo, senza toccare il codice.

Uso (dalla radice del Metodo):
    python _infra/piano/gen_piani.py
Scrive:
    _docs/piano/PIANO-DEI-PIANI.html
"""
import html
import os
import re
import sys
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gen_piano import ROOT, git_head, parse  # noqa: E402  (parse classifies each state with classify)
import gen_piano  # noqa: E402  (N.32: lingua delle impostazioni)
import servizi  # noqa: E402  (A.7: registro dei costi dei servizi)
sys.path.insert(0, str(ROOT / "_infra" / "metodo"))
import dora  # noqa: E402  (N.42: le 4 misure DORA leggere)
import lista_radice  # noqa: E402  (R.4: un solo risolutore della lista della radice)
import testi as dizionario  # noqa: E402  (R.5: i messaggi nella lingua scelta)

TEMPLATE = Path(__file__).with_name("piani.template.html")
STILE = ROOT / "_infra" / "metodo" / "stile" / "yaoki.css"  # N.26: lo stile del Metodo, uno solo per le pagine
OUT = Path("_docs") / "piano" / "PIANO-DEI-PIANI.html"
SHORT = 110  # characters of the criterion shown in the tree

# Strong colours (white text on them ≥ 4.5:1, WCAG AA). Index 0 = Metodo, then projects in folder order.
PALETTE = ["#1d4ed8", "#9d174d", "#047857", "#9a3412", "#6d28d9", "#0e7490",
           "#b91c1c", "#3f6212", "#374151", "#a21caf", "#1e3a8a", "#854d0e"]

GROUPS = [  # key, dictionary key of the label, icon (the colour is never the only signal)
    ("urgenze", "plans.group_urgenze", "⚠"),
    ("verificare", "plans.group_verificare", "👁"),
    ("in_corso", "plans.group_in_corso", "⚙"),
]
ROTTA_KEY, ROTTA_ICON = "plans.rotta", "➜"


def testi(lingua: str = "it") -> dict[str, str]:
    """N.32: le voci `common.` e `plans.` del dizionario unico, nella lingua chiesta."""
    sys.path.insert(0, str(ROOT / "_infra" / "metodo"))
    import testi as dizionario
    return {**dizionario.gruppo("common", lingua), **dizionario.gruppo("plans", lingua)}

ITEM_ID = re.compile(r"(?<![A-Za-z0-9.\-])([A-Z]{1,4}\.\d+[a-z]?)(?![0-9A-Za-z])")
NUMBERED = re.compile(r"^\d+\.\s")


def rev(path: Path) -> int:
    """Revision number R<nn> of a list file name."""
    m = re.search(r"-R(\d+)-", path.name)
    return int(m.group(1)) if m else -1


def latest(paths) -> Path | None:
    """The list with the highest revision, or None."""
    paths = [p for p in paths if rev(p) >= 0]
    return max(paths, key=rev) if paths else None


def find_lists(root: Path) -> list[dict]:
    """Every project list (Metodo first, then PJ-* folders in name order) and the path of its Piano."""
    found = []
    metodo = lista_radice.trova(root)  # R.4: nella copia esportata è la lista vuota del progetto
    if metodo:
        found.append({"nome": "Metodo Yaoki" if "METODO" in metodo.name else root.name, "lista": metodo,
                      "piano": metodo.parent / "piano"})
    for project in sorted(p for p in root.glob("PJ-*") if p.is_dir()):
        lista = latest((project / "docs" / "internal").glob("ACCETTAZIONE-*-R*.md"))
        if lista:
            found.append({"nome": project.name[3:], "lista": lista, "piano": project / "docs" / "progettuali"})
    for f in found:
        f["sigla"] = f["lista"].name.split("-")[1]
        f["piano"] = f["piano"] / f"PIANO-{f['sigla']}.html"
    return found


def closed(item: dict) -> bool:
    """Verified, not approved or postponed: not a candidate for the next step of the Rotta."""
    return item["stato"] in ("verificato", "non_approvato", "passato_progetto") or "rinviat" in item["stato_testo"].lower()


def next_on_rotta(data: dict) -> tuple[dict | None, str]:
    """First item ID in the numbered lines of the «Rotta» section that exists and is still open."""
    rotta = next((s for s in data["sections"] if s["title"].lower().startswith("rotta")), None)
    if rotta is None:
        return None, dizionario.messaggio("script.gen_piani.rotta_missing", ROOT)
    lines = [t for t in rotta["bullets"] + rotta["notes"] if NUMBERED.match(t)]
    items = {}
    for sec in data["sections"]:
        for it in sec["items"]:
            items.setdefault(it["id"], it)
    known = [i for line in lines for i in ITEM_ID.findall(line) if i in items]
    if not known:
        return None, dizionario.messaggio("script.gen_piani.rotta_empty", ROOT)
    for item_id in known:
        if not closed(items[item_id]):
            return items[item_id], ""
    return None, dizionario.messaggio("script.gen_piani.rotta_done", ROOT)


def summarize(data: dict) -> tuple[dict, dict | None, str]:
    """The three groups of a list and its next step on the Rotta."""
    all_items = [it for sec in data["sections"] for it in sec["items"]]
    urgent = [it for sec in data["sections"] if sec["title"].lower().startswith("urgenze")
              for it in sec["items"] if it["stato"] != "verificato"]
    groups = {
        "urgenze": urgent,
        "verificare": [it for it in all_items if it["stato"] == "provato"],
        "in_corso": [it for it in all_items if it["stato"] == "in_lavorazione"],
    }
    nxt, why = next_on_rotta(data)
    return groups, nxt, why


def hex_rgb(h: str) -> tuple[int, int, int]:
    return int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)


def tint(h: str, keep: float = 0.10) -> str:
    """Light version of a colour (mixed with white), for the group level of the tree."""
    return "#" + "".join(f"{round(c * keep + 255 * (1 - keep)):02x}" for c in hex_rgb(h))


def colour(n: int) -> dict:
    """Colours of the n-th project: palette first, then darker shades of it (always distinct, AA)."""
    base = PALETTE[n % len(PALETTE)]
    shade = 1 - 0.18 * (n // len(PALETTE))
    strong = "#" + "".join(f"{max(0, round(c * shade)):02x}" for c in hex_rgb(base))
    return {"forte": strong, "tenue": tint(strong)}


def collect(root: Path = ROOT, today: date | None = None, avanzamento=None) -> list[dict]:
    """All projects with their groups (from their lists) and their costs (from the services registry, A.7).

    `avanzamento(testo)` (N.28) says which list is being read while it runs.
    """
    costs = servizi.by_project(servizi.read(root / "_docs" / "SERVIZI.md"), today or date.today())
    projects = []
    for n, f in enumerate(find_lists(root)):
        if avanzamento:
            avanzamento(dizionario.messaggio("script.gen_piani.step_read", ROOT, name=f["nome"]))
        data = parse(f["lista"].read_text(encoding="utf-8"))
        groups, nxt, why = summarize(data)
        projects.append({
            "nome": f["nome"], "sigla": f["sigla"], "fonte": f["lista"].relative_to(root).as_posix(),
            "piano": f["piano"], "gruppi": groups, "prossimo": nxt, "rotta_msg": why, "colore": colour(n),
            "costi": costs.get(f["sigla"].upper()),
            "dora": dora.misure(root / f"PJ-{f['nome']}", today or date.today()),
        })
    return projects


def short(text: str) -> str:
    return text if len(text) <= SHORT else text[: SHORT - 1].rstrip() + "…"


def render_item(it: dict, link: str, show_state: bool) -> str:
    state = f' <span class="st">({html.escape(it["stato_testo"])})</span>' if show_state else ""
    data = f'<span class="dt">{html.escape(it["data"])}</span>' if it["data"] else ""
    return (f'<li class="item"><a href="{link}"><span class="id">{html.escape(it.get("etichetta") or it["id"])}</span> '
            f'<span class="cr">{html.escape(short(it["criterio"]))}</span>{state}</a> {data}</li>')


def render_group(label: str, icon: str, body: str, count: int | None) -> str:
    n = f' <span class="n">({count})</span>' if count is not None else ""
    return (f'<section class="group"><h3><span class="ic" aria-hidden="true">{icon}</span> '
            f'{html.escape(label)}{n}</h3>{body}</section>')


def render_costs(c: dict | None, v: dict[str, str]) -> str:
    """A.7: one line with the project's services in the registry and their warnings (N.32: dictionary texts)."""
    if not c:
        return f'<p class="costs warn">💶 {v["plans.costs_none"]}</p>'
    n = v["plans.service" if c["servizi"] == 1 else "plans.services"].format(n=c["servizi"])
    if not c["con_avvisi"]:
        return f'<p class="costs">💶 {v["plans.costs_ok"].format(n=n)}</p>'
    kinds = ", ".join(f"{k} {quanti}" for k, quanti in c["motivi"].items())
    return f'<p class="costs warn">💶 {v["plans.costs_warn"].format(n=n, m=c["con_avvisi"], kinds=html.escape(kinds))}</p>'


def render_dora(m: dict | None, v: dict[str, str]) -> str:
    """N.42: one line with the four DORA measures; nothing for a project not in production (N.32: dictionary texts)."""
    if m is None:
        return ""
    if not m["deploy"]:
        return f'<p class="dora">🚀 {v["plans.dora_none"]}</p>'
    s = m["stima"]
    text = v["plans.dora_line" if m["fonte"] == "push" else "plans.dora_line_merge"].format(n=m["deploy"], freq=f"{m['frequenza_settimana']:.1f}",
                                       lead=dora.ore(m["tempo_al_deploy_ore"]), broken=f"{s['quota_rotti']:.0%}",
                                       fix=dora.ore(s["tempo_riparare_ore"]))
    return f'<p class="dora">🚀 {text}</p>'


def style_html() -> str:
    """N.26: the text of the Metodo style, without the provenance comment (the page names no other project)."""
    text = STILE.read_text(encoding="utf-8")
    head, sep, body = text.partition("*/")
    return (body if sep and head.lstrip().startswith("/*") else text).strip()


def render(projects: list[dict], out_dir: Path, generated: str, lingua: str = "it") -> str:
    """The whole page: one tree per project (project → groups → items), in the language of the settings (N.32)."""
    v = testi(lingua)
    blocks = []
    for p in projects:
        link = html.escape(Path(os.path.relpath(p["piano"], out_dir)).as_posix())
        missing = "" if p["piano"].is_file() else f' <span class="miss">{v["plans.piano_missing"]}</span>'
        parts = []
        for key, chiave, icon in GROUPS:
            items = p["gruppi"][key]
            body = (f'<ul>{"".join(render_item(it, link, key == "urgenze") for it in items)}</ul>'
                    if items else f'<p class="none">{v["plans.none"]}</p>')
            parts.append(render_group(v[chiave], icon, body, len(items)))
        nxt = p["prossimo"]
        body = (f'<ul>{render_item(nxt, link, True)}</ul>' if nxt
                else f'<p class="none warn">{html.escape(p["rotta_msg"])}</p>')
        parts.append(render_group(v[ROTTA_KEY], ROTTA_ICON, body, None))
        c = p["colore"]
        blocks.append(
            f'<article class="project" style="--forte:{c["forte"]};--tenue:{c["tenue"]}">'
            f'<h2><a href="{link}">{html.escape(p["nome"])} <span class="sig">· {html.escape(p["sigla"])}</span></a>{missing}</h2>'
            f'{render_costs(p.get("costi"), v)}'
            f'{render_dora(p.get("dora"), v)}'
            f'<div class="groups">{"".join(parts)}</div>'
            f'<p class="src">{v["common.source"]}{html.escape(p["fonte"])}</p></article>')
    if not blocks:
        blocks.append(f'<p class="none warn">{v["plans.no_lists"]}</p>')
    page = TEMPLATE.read_text(encoding="utf-8")
    page = page.replace("__STILE__", style_html())
    page = page.replace("__LANG__", lingua)
    page = page.replace("__TITLE__", html.escape(v["plans.title"]))
    page = page.replace("__LEAD__", v["plans.lead"])
    page = page.replace("__GENERATO__", html.escape(generated))
    page = page.replace("__FOOTER__", v["plans.footer"].format(generato=html.escape(generated)))
    return page.replace("<!--__CORPO__-->", "\n".join(blocks))


def main(argv: list[str]) -> int:
    """Write _docs/piano/PIANO-DEI-PIANI.html from every list found under the docs root."""
    if argv:
        print(dizionario.messaggio("script.gen_piani.usage", ROOT))
        return 1
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_infra" / "metodo"))
    import avanzamento  # N.28: le righe di avanzamento, solo su stderr
    av = avanzamento.Avanzamento(dizionario.messaggio("script.gen_piani.step_title", ROOT))
    av.fase(dizionario.messaggio("script.gen_piani.step_search", ROOT))
    projects = collect(ROOT, avanzamento=av.fase)
    out = ROOT / OUT
    out.parent.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%d/%m/%Y %H:%M")
    commit = git_head(ROOT)
    av.fase(dizionario.messaggio("script.gen_piani.step_write", ROOT))
    lingua = gen_piano.lingua_di(ROOT)  # N.32: la lingua delle impostazioni del Metodo
    out.write_text(render(projects, out.parent, stamp + (f" · commit docs {commit}" if commit else ""), lingua),
                   encoding="utf-8")
    print(dizionario.messaggio("script.gen_piani.done", ROOT, path=OUT.as_posix(), n=len(projects), ids=", ".join(p["sigla"] for p in projects)))
    av.fatto()
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
