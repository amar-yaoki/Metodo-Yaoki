"""Pagina «Prove» del Metodo Yaoki (R04, punto P.13): l'esito delle prove del pilota in una pagina.

Esegue le prove del pilota dei punti del metodo (gli stessi comandi che il pilota lancerebbe a mano)
e scrive _docs/piano/PROVE.html: una riga per prova, con ✓ o ✗ e la frase di esito.
Non modifica nulla del repository a parte quella pagina.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/prove_pilota.py
"""
import html
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import testi

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "_docs" / "piano" / "PROVE.html"
# (point, pilot proof script): each prints lines in plain words and an «ESITO: …» line; exit 0 = ok.
PROOFS = [
    ("U.1, G.4", HERE / "controlla_permessi.py"),
    ("G.4", HERE / "prova_permessi.py"),
    ("G.1", HERE / "prova_guardia.py"),
    ("P.10", HERE / "prova_prove.py"),
    ("G.7", HERE / "prova_stati.py"),
    ("G.8", HERE / "prova_eol.py"),
    ("N.1", HERE / "controlla_mappa.py"),
    ("IA.5", HERE / "prova_chi.py"),
    ("N.5, N.6", HERE / "prova_consumo.py"),
    ("N.2", HERE / "prova_agents.py"),
    ("N.7", HERE / "prova_letto.py"),
    ("N.3", HERE / "prova_moduli.py"),
    ("A.1", HERE / "prova_seo.py"),
    ("A.2", HERE / "prova_ux.py"),
    ("X.1", HERE / "prova_doppioni.py"),
    ("K.1", HERE / "prova_kernel.py"),
]


def run(proofs: list[tuple[str, Path]]) -> list[dict]:
    """Run each proof; keep its point, outcome, «ESITO» line (or last line) and output."""
    results = []
    for point, script in proofs:
        r = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", cwd=str(ROOT))
        lines = [l for l in (r.stdout or "").splitlines() if l.strip()]
        esito = next((l.strip() for l in reversed(lines) if l.strip().startswith("ESITO")), lines[-1].strip() if lines else "")
        results.append({"punto": point, "prova": script.name, "ok": r.returncode == 0, "esito": esito,
                        "dettaglio": (r.stdout or "") + (r.stderr or "")})
    return results


def render(results: list[dict], when: str) -> str:
    """A small self-contained page: one row per proof, details folded."""
    rows = "".join(
        f'<details class="row {"ok" if r["ok"] else "ko"}"><summary><span class="mark">{"✓" if r["ok"] else "✗"}</span>'
        f'<span class="pt">{html.escape(r["punto"])}</span><span class="es">{html.escape(r["esito"])}</span>'
        f'<code>{html.escape(r["prova"])}</code></summary><pre>{html.escape(r["dettaglio"])}</pre></details>'
        for r in results)
    ok = sum(r["ok"] for r in results)
    return f"""<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{testi.messaggio("script.prove_pilota.title")}</title>
<style>
:root {{ --bg:#f6f7fb; --surface:#fff; --line:#dde1ec; --fg:#1b1e2b; --muted:#5d6478; --ok:#15803d; --ko:#b91c1c; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg:#11131b; --surface:#181b26; --line:#2b3042; --fg:#e7e9f2; --muted:#9aa1b6; --ok:#4ade80; --ko:#f87171; }} }}
:root[data-theme="dark"] {{ --bg:#11131b; --surface:#181b26; --line:#2b3042; --fg:#e7e9f2; --muted:#9aa1b6; --ok:#4ade80; --ko:#f87171; }}
body {{ background:var(--bg); color:var(--fg); font:15px/1.5 system-ui, "Segoe UI", sans-serif; margin:0; }}
.wrap {{ max-width:960px; margin:0 auto; padding:24px 16px 48px; display:grid; gap:16px; }}
h1 {{ margin:0; font-size:26px; }} .meta {{ color:var(--muted); font-size:13px; }}
.list {{ background:var(--surface); border:1px solid var(--line); border-radius:12px; overflow:hidden; }}
.row + .row {{ border-top:1px solid var(--line); }}
summary {{ cursor:pointer; display:flex; flex-wrap:wrap; gap:6px 14px; align-items:baseline; padding:12px 14px; list-style:none; }}
summary::-webkit-details-marker {{ display:none; }}
.mark {{ font-weight:700; width:1.2em; }} .ok .mark {{ color:var(--ok); }} .ko .mark {{ color:var(--ko); }}
.pt {{ font-family:ui-monospace, Consolas, monospace; min-width:7em; }} .es {{ flex:1 1 280px; min-width:0; }}
code {{ color:var(--muted); font-size:12.5px; }}
pre {{ margin:0; padding:12px 14px; border-top:1px dashed var(--line); font-size:12.5px; white-space:pre-wrap; overflow-wrap:anywhere; color:var(--muted); }}
</style>
<div class="wrap">
  <h1>{testi.messaggio("script.prove_pilota.title")}</h1>
  <div class="meta">{testi.messaggio("script.prove_pilota.summary", ok=ok, total=len(results), when=html.escape(when))}
    {testi.messaggio("script.prove_pilota.made_by")} <code>sh _infra/metodo/lancia.sh _infra/metodo/prove_pilota.py</code>.</div>
  <div class="list">{rows}</div>
</div>
"""


def main() -> int:
    """Run the method's pilot proofs and write the page."""
    sys.stdout.reconfigure(encoding="utf-8")
    results = run(PROOFS)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(render(results, datetime.now().strftime("%d/%m/%Y %H:%M")), encoding="utf-8")
    for r in results:
        print(f"  {'✓' if r['ok'] else '✗'} {r['punto']:<9} {r['esito']}")
    print(testi.messaggio("script.prove_pilota.page", path=OUT.relative_to(ROOT).as_posix()))
    return 0 if all(r["ok"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
