---
name: lavoro
description: "Work session on one point: cycle of the point, format of the ACCEPTANCE list, proofs, states, revisions."
---
<!-- GENERATED from _docs/metodo/lavoro/SKILL.md with `sh _infra/metodo/lancia.sh _infra/metodo/gen_skill.py` — DO NOT EDIT: change the module and regenerate. -->
> Copy of a module of the Metodo Yaoki. The paths `_docs/…` and `_infra/…` are in the root of the Metodo.

# ACCEPTANCE — When a work is done

> Module of the Metodo Yaoki. Defined: 27/09/2026. Author: Amar Amoretti.
> Born from a real case (27/09/2026): points declared "done" by an AI and never seen working
> (email images always 404, contact edit that deleted fields, sync always "OK").

---

## Rule 1 — States of every point

| State | Who assigns it | What is needed |
|---|---|---|
| `in lavorazione` | AI | Code in progress or written. **It does not count as closed.** |
| `provato` | AI | Test that failed before (`test:`), a flow test if the point is seen from the interface, plus the whole suite green on the work: `suite:`, `ci:` or `giro:` (G.34). Quick round (G.38, `giro_veloce`): before that, the e2e suite locally. If no test is possible: screenshot or output |
| `verificato` | Pilot (`AGENTS.md` §2) | The pilot has seen the behaviour (local or production) and confirms |
| `passato al progetto` | Direction, with the pilot's ok | A point of the Metodo that is done inside a project: it closes here with the reason and the Direction of the project puts it in its list (N.29). It is not a «NON approvato» |

- Checkpoints, handoffs and session summaries show **only `verificato` as closed**.
- `in lavorazione` and `provato` are listed separately, with the proof (test name, screenshot path).
- No AI writes "completed", "resolved", "100%" for a point that is not `verificato`.

## Rule 2 — Acceptance criterion before the code

Every point has **one line** of observable criterion, written **before** touching code:

> "I open email X of a client in the timeline and I see the logo."
> "I change only the phone of a contact: all the other fields stay the same."

- The pilot writes it, or the AI proposes it and the pilot approves it.
- The criterion describes a behaviour, not an implementation.
- If the criterion is not clear → the AI asks, it does not interpret.

## Rule 3 — Every fixed bug has a test that before failed

- Backend: automatic test that reproduces the bug (it fails without the fix, it passes with the fix).
- Frontend: few end-to-end tests on the key flows of the product (not on every component).
- **Mandatory flow tests (R02, 06/10/2026)**: every key path of the product (e.g. login, list with filters and ordering, contact edit, mail opening, sync, public pages) has a test that walks it **like a user**, from the interface to the database. Lesson of a real case: 10 green backend tests, feature broken by the interface.
- The test is named like the point (e.g. `test_contact_update_b1_b2.py`) → attributable.
- Existing tests (N.38): they are changed only with the Direction's ok, with the list file:line:why before and the line «Test cambiato: <file:riga> — <perché>, criterio <ID> approvato» in the commit; never to make the code pass, and the test stays at least as strong as before.
- A lot of data, real fields, blind checks: `DICHIARATI.md`.

## Rule 4 — Stable local preview

- Every project with an interface has a **preview script versioned in the repo** with realistic data
  (seed like a real client, anonymised). No temporary files in the scratchpad.
- It is the place where the state `provato` is produced and where the pilot can do `verificato` before the deploy.

## Rule 5 — The interface is decided once

- No unrequested redesigns: `AGENTS.md` §4.
- Bugs and interface requests stay in **separate lists**: the bugs are closed, the interface is decided.

## Rule 6 — A single AI at a time per module

See `regia` Rules 1 and 2.

---

## Rule 7 — Revisions of the list (R03)

- A new point is added **at the bottom of its section in the current revision**, with the date and "approved by the pilot dd/mm" (or state `da approvare`).
- A **new revision** (`R<nn+1>`) is opened only at every **change of phase**; the old one stays intact (ALCOA: original).
- The rows are **short**: the account goes in the session summary, not in the cell.

---

## Standard format of a points list

```markdown
| ID | Titolo | Criterio di accettazione (1 riga) | Tipo | Stato | Data | Prove | Note |
|----|--------|-----------------------------------|------|-------|------|-------|------|
| E.3 | Inline images in emails | I open an email with an inline image and I see it | bug | verificato | 28/09 | criterio · rosso-prima · test:tests/test_email_inline_e3.py · ci:37765162224 · commit:a297e53 · prod:27/09 · pilota:28/09 | |
| A.1 | Filter with several tags | I filter by several tags at the same time | ui | da approvare | 27/09 | — | |
```

Title (N.10, **optional** column): ≤ 6 words; the point is cited as «ID — Title» in the messages to the pilot, in the briefs, in the PRs and in the Plan. The scripts find the columns by name; without the column the Plan shows the code alone.
Type (single list for all the lists): `bug` | `ux` | `feature` | `dati` | `sicurezza` | `privacy` | `operazioni` | `processo` | `guardrail` | `documentazione` | `test` | `decisione`. The types are written like this in every language (like the states) and are translated only where they are shown; `ux` stays UX also in Italian. Old types: i18n, UX, SEO, ui → `ux`; prodotto → `feature`; migrazione → `dati`; legale → `privacy`; configurazione → `operazioni`; regola → `processo`; comunicazione → `documentazione`; qualità, verifica → `test`; architettura, studio → `decisione`.
State: as in the core (`AGENTS.md` §2) and in the table above.
Date: of the last change of state. Notes: at most ~300 characters.

**Proofs** (separated by ` · `), read by the Plan for the reliability index:

| Label | It means | Weight |
|---|---|---|
| `criterio` | criterion approved by the pilot before the code | 10 |
| `rosso-prima` | the test was red before the correction | 15 |
| `test:<percorso>` | automatic tests that cover the point | 15 |
| `ci:<run>` | green CI on that commit | 10 |
| `anteprima` | proven in the local preview | 5 |
| `prod:<gg/mm>` / `commit:<hash>` | in production / reference commit | 15 |
| `<pilota>:<gg/mm>` | verified by the pilot | 30 |
