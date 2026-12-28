# KERNEL — Metodo Yaoki (documentary repository of the Metodo)

> The stable primitives of the Metodo: everything else (modules, proofs, pages) is a replaceable shell.
> Rule and model: `_docs/metodo/kernel-fla/SKILL.md` (K.1). Check: `sh _infra/metodo/lancia.sh _infra/metodo/controlla_kernel.py --range`.

## Invariants
1. Stable point IDs: letter, dot, number (e.g. `K.1`). An ID is not renumbered and not reused.
2. ACCEPTANCE list format: columns ID · what · type · state · date · proofs · notes; states as in the core §2.
3. Contracts: the Plan and the guard read the list only through the parser of `gen_piano.py` and the rules of `guardia.py`; nobody writes the list except the sessions (by hand) and the guard protects it.
4. The core (`AGENTS.md`) is the source of the rules always loaded; the copies in the projects are generated.

## Modules and boundaries
| Module | Owns | Talks with (contract) |
|---|---|---|
| ACCEPTANCE list | the state of the points | nobody: it is the source |
| Plan (`_infra/piano/`) | the generated pages | reads the list (parser) and Git |
| Guard (`_infra/metodo/guardia*.py`) | permission to change the list | commit-msg hook |
| Modules (`_docs/metodo/`) | the detail rules | references from the core |
| Proofs (`_infra/metodo/prova_*.py`) | the outcomes for the pilot | Proofs page |

## Kernel files
- `AGENTS.md`
- `_infra/metodo/guardia.py`
- `_infra/piano/gen_piano.py`

## Tests
- `_infra/metodo/tests/*.py`
- `_infra/piano/tests/*.py`

## Check
- Blocking from: 2026-10-20
