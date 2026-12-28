"""N.35 (lista METODO), seguito 27/11: la lettura della firma del pilota non nasconde ogni errore.
`gen_piano.py` si copia nei progetti, e un progetto con il controllo «non peggiorare» blocca un `except Exception` nuovo:
`firma_pilota` prende solo gli errori delle impostazioni e dei file."""
import ast
from pathlib import Path

GEN_PIANO = Path(__file__).resolve().parents[1] / "gen_piano.py"


def test_firma_pilota_non_prende_ogni_eccezione():
    albero = ast.parse(GEN_PIANO.read_text(encoding="utf-8"))
    funzione = next(n for n in ast.walk(albero) if isinstance(n, ast.FunctionDef) and n.name == "firma_pilota")
    larghe = [h.lineno for h in ast.walk(funzione) if isinstance(h, ast.ExceptHandler)
              and (h.type is None or (isinstance(h.type, ast.Name) and h.type.id in ("Exception", "BaseException")))]
    assert not larghe, f"except troppo largo in firma_pilota, righe {larghe}"
