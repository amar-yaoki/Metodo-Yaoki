"""R.1, presentazione (pilota, 29/12): la pagina pubblica dice «beta», mostra il disegno della v2 come progetto e si legge in due lingue.

Vale nel banco di lavoro e nella copia; i rimandi si guardano anche nella copia esportata, dove i README cambiano nome.
"""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "_infra" / "metodo"))
import esporta_metodo  # noqa: E402
import gen_strati  # noqa: E402

DISEGNO = {"en": ("_docs/metodo-v2-star.svg", "v2 · planned"), "it": ("_docs/metodo-v2-stella.svg", "v2 · in progetto")}


def ancora(titolo: str) -> str:
    """The anchor GitHub gives to a title."""
    return re.sub(r"[^\w\- ]", "", titolo.lower()).strip().replace(" ", "-")


def controlla(pagina: Path, lingua: str) -> None:
    testo = pagina.read_text(encoding="utf-8")
    assert "v1.0 beta" in testo.split("\n## ", 1)[0], "beta is said before the first section"
    disegno, etichetta = DISEGNO[lingua]
    assert f'<img src="{disegno}"' in testo
    assert etichetta in (pagina.parent / disegno).read_text(encoding="utf-8"), "the drawing says that it is not today's version"
    titoli = {ancora(t) for t in re.findall(r"^##+ (.+)$", testo, re.M)}
    rimandi = re.findall(r'<a href="([^"]+)"', testo)
    assert rimandi and [r for r in rimandi if r.startswith("#") and r[1:] not in titoli] == []
    altra = [r for r in rimandi if r.startswith("README")]
    assert len(altra) == 1 and (pagina.parent / altra[0]).is_file() and altra[0] != pagina.name


@pytest.mark.parametrize("lingua", ["en", "it"])
def test_la_pagina_di_presentazione(lingua):
    controlla(gen_strati.readme()[lingua], lingua)


def test_la_pagina_nella_copia_esportata(tmp_path):
    copia = tmp_path / "copia"
    esporta_metodo.export(copia)
    controlla(copia / "README.md", "en")
    controlla(copia / "README.it.md", "it")
