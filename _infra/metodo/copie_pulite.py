"""Le copie generate di codice nascono già pulite (Metodo Yaoki R04, punto G.24).

Prima di scrivere una copia generata di uno script del Metodo in un progetto, lo script la controlla
con lo standard del codice dei progetti (`_docs/metodo/standard-codice/SKILL.md`): docstring su ogni
funzione e classe pubblica. Se la copia non passa, non si scrive e si dice cosa manca.

Uso (dalla radice del Metodo): lo chiama `_infra/metodo/controlla_kernel.py --copie --scrivi`.
"""
import ast

import testi


def problems(name: str, text: str) -> list[str]:
    """Ogni `<nome file>:<riga> — <tipo> <nome> senza docstring`; errore di sintassi = un problema."""
    if not name.endswith(".py"):
        return []
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        return [testi.messaggio("script.copie_pulite.syntax", name=name, line=exc.lineno or 0)]
    parents = {}
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            parents[child] = node
    found = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        if node.name.startswith("_") or ast.get_docstring(node) is not None:
            continue
        kind, up = ("script.copie_pulite.kind_class" if isinstance(node, ast.ClassDef) else "script.copie_pulite.kind_function"), parents.get(node)
        while kind == "script.copie_pulite.kind_function" and up is not None:
            if isinstance(up, ast.ClassDef):
                kind = "script.copie_pulite.kind_method"
            up = parents.get(up)
        found.append((node.lineno, testi.messaggio("script.copie_pulite.no_docstring", name=name, line=node.lineno, kind=testi.messaggio(kind), what=node.name)))
    return [line for _, line in sorted(found)]
