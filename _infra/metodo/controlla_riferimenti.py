"""Riferimenti a documenti del Metodo che non esistono più (Metodo Yaoki R04, punto N.3).

Cerca i percorsi scritti nei file vivi del Metodo (nucleo, CLAUDE.md, KERNEL.md, README, documenti, moduli, comandi,
skill, guardie, script, mappa, hook) e segnala quelli che puntano a un file inesistente: `_docs/….md`, `_infra/….<ext>`,
`.claude/commands/….md` (R.4); nei documenti anche i file di radice (`AGENTS.md`…) e i nomi senza cartella come
`STRUTTURA-DOCS.md`, che devono esistere da qualche parte nella cartella.
Non contano archivio, proposte, suite, Piano e test (che usano nomi finti apposta), né gli esempi di `BRIEF.md`.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/controlla_riferimenti.py
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import originali  # noqa: E402
import testi  # noqa: E402

ROOT = originali.ROOT
REF = re.compile(r"_docs/[A-Za-z0-9_./-]+?\.md"
                 r"|_infra/[A-Za-z0-9_./-]+?\.(?:py|json|sh|md|css|svg)(?![A-Za-z0-9_])"
                 r"|\.claude/commands/[A-Za-z0-9_.-]+?\.md")
DOC_ONLY = re.compile(r"`((?:AGENTS|AGENTS\.en|KERNEL|CLAUDE|README|README\.it|LICENSE)\.md)`"  # R.4: solo nei documenti
                      r"|(?<![\w/\\.<-])([A-Z][A-Z0-9]*(?:-[A-Za-z0-9]+)*\.md)\b")
LIVE = ["AGENTS.md", "AGENTS.*.md", "CLAUDE.md", "CLAUDE.*.md", "KERNEL.md", "KERNEL.*.md", "README*.md", "_docs/*.md", "_docs/metodo/**/*.md",
        ".claude/commands/*.md", ".claude/skills/**/*.md", "_infra/**/*.py", "_infra/**/*.json", "_infra/**/*.sh", ".githooks/*"]
SKIP = ("_docs/archive/", "_docs/proposte/", "/tests/", "_infra/piano/cache/")
# R.4: cose che stanno fuori dalla copia per scelta (archivio, proposte, suite, Piano generato) o sono esempi.
FUORI_COPIA = ("_docs/archive/", "_docs/proposte/", "_docs/suite/", "_docs/piano/")
# L'esportazione elenca per nome ciò che nella copia non c'è (SKIP_FILES): non è un rimando.
_BRIEF = "_docs/metodo/collaborazione-ia/BRIEF.md"  # R.5: e le sue versioni nell'altra lingua, nel banco e nella copia
ESEMPI = (_BRIEF, originali.gemello(_BRIEF, "en"), originali.gemello(_BRIEF, "it"), "_infra/metodo/esporta_metodo.py")
# File che crea chi usa il Metodo, nelle sue cartelle (memoria, archivio): il Metodo li cita ma non li porta.
DEL_PILOTA = {"MEMORY.md", "INDEX.md"}
RACCONTI = ("_docs/ACCETTAZIONE-",)  # le liste raccontano la storia: citano anche file che non ci sono più


def live_files(root: Path) -> list[Path]:
    """The living files of the Metodo, without archive, proposals and tests."""
    out = set()
    for pattern in LIVE:
        for p in root.glob(pattern):
            rel = p.relative_to(root).as_posix()
            if p.is_file() and not any(s in "/" + rel for s in SKIP):
                out.add(p)
    return sorted(out)


def names(root: Path) -> set[str]:
    """Every file name of the root and of the Metodo folders (for the references written without a folder)."""
    found = {p.name for p in root.glob("*") if p.is_file()}
    for folder in ("_docs", "_infra", ".claude", ".githooks"):
        found |= {p.name for p in (root / folder).rglob("*") if p.is_file()}
    return found


def broken(root: Path = ROOT) -> list[tuple[str, str]]:
    """(file, reference) for every path written in a living file that does not exist under root."""
    out = []
    known = None
    for f in live_files(root):
        rel = f.relative_to(root).as_posix()
        if rel in ESEMPI or rel.startswith(RACCONTI):
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        refs = set(REF.findall(text))
        if f.suffix == ".md":
            for root_file, bare in DOC_ONLY.findall(text):
                if root_file:
                    refs.add(root_file)
                else:
                    known = names(root) if known is None else known
                    if bare not in known and bare not in DEL_PILOTA:
                        out.append((rel, bare))
        for ref in sorted(refs):
            if not ref.startswith(FUORI_COPIA) and not (root / ref).exists():
                out.append((rel, ref))
    return sorted(set(out))


def main() -> int:
    """Print the broken references in plain words."""
    sys.stdout.reconfigure(encoding="utf-8")
    bad = broken()
    n_vivi = len(live_files(ROOT))
    for f, ref in bad:
        print(testi.messaggio("script.controlla_riferimenti.broken_line", ROOT, file=f, riferimento=ref))
    if not bad:
        print(testi.messaggio("script.controlla_riferimenti.esito_ok", ROOT, n=n_vivi))
    else:
        print(testi.messaggio("script.controlla_riferimenti.esito_broken", ROOT, n=len(bad), tot=n_vivi))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
