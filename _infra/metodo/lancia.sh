#!/bin/sh
# Metodo Yaoki R04, N.17: un solo lanciatore degli script, uguale su Windows, Mac e Linux.
# Gli hook git e chi lancia uno script a mano passano di qui: uscita dello script = uscita del lanciatore.
# Python: «py» su Windows, «python3» o «python» su Linux e in CI (G.9). Nessuno trovato = controllo guasto, come prima.
PY="$(command -v py || command -v python3 || command -v python)"; PY="${PY:-py}"
# R.6: niente .pyc accanto agli script e niente cartella .pytest_cache: la copia resta pulita anche dopo l'uso.
PYTEST_ADDOPTS="${PYTEST_ADDOPTS:+$PYTEST_ADDOPTS }-p no:cacheprovider" PYTHONDONTWRITEBYTECODE=1 "$PY" "$@"
