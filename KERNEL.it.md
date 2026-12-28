# KERNEL — Metodo Yaoki (repository documentale del Metodo)

> Le primitive stabili del Metodo: tutto il resto (moduli, prove, pagine) è shell sostituibile.
> Regola e modello: `_docs/metodo/kernel-fla/SKILL.md` (K.1). Controllo: `sh _infra/metodo/lancia.sh _infra/metodo/controlla_kernel.py --range`.

## Invarianti
1. ID dei punti stabili: lettera, punto, numero (es. `K.1`). Un ID non si rinumera e non si riusa.
2. Formato della lista ACCETTAZIONE: colonne ID · cosa · tipo · stato · data · prove · note; stati come nel nucleo §2.
3. Contratti: il Piano e la guardia leggono la lista solo attraverso il parser di `gen_piano.py` e le regole di `guardia.py`; nessuno scrive la lista a parte le sessioni (a mano) e la guardia la protegge.
4. Il nucleo (`AGENTS.md`) è la fonte delle regole sempre caricate; le copie nei progetti sono generate.

## Moduli e confini
| Modulo | Possiede | Parla con (contratto) |
|---|---|---|
| Lista ACCETTAZIONE | lo stato dei punti | nessuno: è la fonte |
| Piano (`_infra/piano/`) | le pagine generate | legge la lista (parser) e Git |
| Guardia (`_infra/metodo/guardia*.py`) | il permesso di cambiare la lista | hook commit-msg |
| Moduli (`_docs/metodo/`) | le regole di dettaglio | rimandi dal nucleo |
| Prove (`_infra/metodo/prova_*.py`) | gli esiti per il pilota | pagina Prove |

## File del kernel
- `AGENTS.md`
- `_infra/metodo/guardia.py`
- `_infra/piano/gen_piano.py`

## Test
- `_infra/metodo/tests/*.py`
- `_infra/piano/tests/*.py`

## Controllo
- Blocco dal: 2026-10-20
