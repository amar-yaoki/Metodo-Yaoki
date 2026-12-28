---
name: collaborazione-ia
description: "An AI other than Claude is involved (DeepSeek, Qwen, GPT, Nemotron, OpenCode…) or a product with several AIs: roles, brief, delivery, check, attribution."
---
<!-- GENERATED from _docs/metodo/collaborazione-ia/SKILL.md with `sh _infra/metodo/lancia.sh _infra/metodo/gen_skill.py` — DO NOT EDIT: change the module and regenerate. -->
> Copy of a module of the Metodo Yaoki. The paths `_docs/…` and `_infra/…` are in the root of the Metodo.

# COLLABORATION BETWEEN AIs — External mechanics with bounded brief and delivery

> Module of the Metodo Yaoki R04 (point IA.1, 15/10/2026). Author: Amar Amoretti.
> Source: R04 proposal, section (d). It replaces the OpenCode prompt
> (stuck at 14/07, in the archive of the pilot's repository).
> Image of the pilot: the mechanics clean the car, fix the tyres, polish. The pilot verifies and drives.

---

## Rule 1 — Roles

| Role | Who | May | May not |
|---|---|---|---|
| External mechanic | DeepSeek, Qwen, GPT, Nemotron, Cline, OpenCode… | Work on the brief, on a branch `ia/<modello>/<ID>` or a patch in `_interchange/` | Push to `main`, deploy, list, secrets, files outside the brief |

The external mechanic does not know the Metodo, has no memory, does not read the list: it knows only what is in its brief.

## Rule 2 — When an external AI is used

- The Direction decides, with the pilot's ok, point by point. Never an external AI on a point without an approved criterion.
- It is fine for **bounded and machine-checkable** work (a script, a function with tests, a translation, a file conversion): the criterion is proven with a test that runs without it.
- It is not fine for: Route or interface decisions, security and secrets, production, lists and Plans, modules of the Metodo,
  code that touches data of real clients.

## Rule 3 — Bounded brief

- Without a brief an external AI does not work. The brief is born **only** from the single template `_docs/metodo/collaborazione-ia/BRIEF.md`.
- Fixed sections: ID and criterion · minimum context · allowed files · forbidden files · allowed commands · what not to do ·
  expected delivery · required proofs · attribution. The fixed rules of the template stay in every copy.
- The brief is in `_interchange/BRIEF-<SIGLA>-<ID>-<modello>.md`.
- Before sending it the Direction runs `sh _infra/metodo/lancia.sh _infra/metodo/controlla_brief.py <brief>`: code 3 (missing section, empty
  or still «to fill in») = the brief does not leave.
- Allowed files: exact paths, as few as possible. Allowed commands: exact, copyable.

## Rule 4 — Bounded delivery (IA.2)

- The delivery arrives on a branch `ia/<modello>/<ID>` or as a patch in `_interchange/`, with the note `CONSEGNA-<SIGLA>-<ID>-<modello>.md` in a fixed format (sections Done · Not done · Files touched · Commands run · Questions, in the brief template).
- On arrival the Direction runs `sh _infra/metodo/lancia.sh _infra/metodo/controlla_consegna.py <nota CONSEGNA> [--ramo <ramo>]`: code 3 (name of the
  note out of shape, missing section, empty or repeated, branch `main`/`master` or with model or ID different from the note) = rejected.
- Never a push to `main`, deploy, changes to the list or to the secrets by an external mechanic.

## Rule 5 — Untrusted until it passes the tests

- The Direction (or the work session of the point) **re-runs** the tests and the CI on the delivery commit.
- A proof written by an external mechanic (pasted output, "all tests green") is worth nothing until the machine reproduces it.
- Before applying: red test on the starting code, green on the delivery commit.

## Rule 6 — Files touched checked (IA.3)

- The files touched by the delivery are compared with the allowed files of the brief. A file outside the list → delivery rejected, whole.
- The Direction runs `sh _infra/metodo/lancia.sh _infra/metodo/controlla_consegna.py <nota> --brief <brief> --base <rif> --ramo ia/<modello>/<ID>`
  (or `--brief <brief> --patch <file.patch>`): files outside the «Allowed files» (the note excluded) → code 3, all listed; renames and deletions count; without readable «Allowed files» → code 3.

## Rule 7 — Attribution

- Tag `ia:<modello>` in the Proofs column of the row (e.g. `ia:deepseek-v3.2`): it is written by whoever keeps the row, not by the external mechanic.
- On the delivery commits the trailer `Yaoki-IA: <modello>` (or `Co-Authored-By`). The Plan shows who produced what.

## Rule 8 — Clean `_interchange/` (IA.4)

- In `_interchange/` only open briefs and deliveries stay. Point closed, brief, patch and note CONSEGNA go to
  `_interchange-archive/` with the row of INDEX.

## Rule 9 — Product with several AIs

- A product with several AIs uses the same scheme: several "heads" produce, a verifier checks, the human approves;
  every answer records the model.
- The proposal for that product goes to its Direction: this method does not decide it.

---

## How the Direction checks a delivery

1. The note CONSEGNA is there, with the five sections (`controlla_consegna.py`, with `--ramo` if it arrives on a branch); the «Domande» have an answer before going on.
2. Files touched (Rule 6): `controlla_consegna.py` with `--brief` (and `--base`+`--ramo` or `--patch`). Code 3 → rejected, the mechanic is told which files.
6. Reading of the diff: nothing outside the criterion, no docblocks or `$t()` removed, no weakened checks.
7. Everything in order → the Direction applies the work (merge of the branch or `git am` of the patch) and brings the row to `provato`
   with `ia:<modello>`. "Verified" stays with the pilot.
8. Rejected → short note to the mechanic with the measured reason; a new round starts from a corrected brief.
