---
name: documentazione
description: Manual, generated documents, level 4 .claude/, decisions (ADR) and their register.
---
<!-- GENERATED from _docs/metodo/documentazione/SKILL.md with `sh _infra/metodo/lancia.sh _infra/metodo/gen_skill.py` — DO NOT EDIT: change the module and regenerate. -->
> Copy of a module of the Metodo Yaoki. The paths `_docs/…` and `_infra/…` are in the root of the Metodo.

# DOCUMENTATION — Technical manual, generated documents, freshness

> Module of the Metodo Yaoki. Defined: 06/10/2026 (R02). Author: Amar Amoretti.
> Principle: **a wrong document is worse than no document** (ALCOA: Accurate).
> Lesson of a project: a memory that described a non-existent "deploy wrapper" led to launching the wrong script;
> `CLAUDE.md` reported numbers (migration head, test count) weeks old.

---

## Rule 1 — Two types of content, two ways to keep them

| Type | Content | How it is kept |
|---|---|---|
| **Generated** | API routes, DB schema (tables, columns, relations), map of files and lines, versions (migrations, dependencies), test count | **Script in the repo** that regenerates it from the code; never written by hand |
| **Hand-written** | The **why**: decisions (ADR), architecture, flows with diagrams, domain rules, operating guide | Updated when a decision or a flow changes |

## Rule 2 — The technical Manual (LaTeX/PDF)

Every large project (Level 4 of the Metodo) has a **technical Manual** for humans and AIs:

```
app/docs/manuale/                 ← in the repo: versioned with the code
├── MANUALE-TECNICO-<SIGLA>.tex   ← main document (\input of the chapters)
├── capitoli/                     ← written by hand (the why)
│   ├── 00-registro.tex           ← update log + reminders for each phase
│   ├── 01-visione.tex            ← what the product does, its scope
│   ├── 02-architettura.tex       ← components, request flow, diagrams
│   ├── 03-flussi.tex             ← key flows (e.g. mail sync, OAuth, AI)
│   ├── 04-decisioni.tex          ← ADR index
│   ├── 05-operazioni.tex         ← deploy, smoke check, monitoring
│   └── 06-sicurezza.tex          ← isolation, secrets, backup
└── generati/                     ← produced by the script, NEVER edited by hand
    ├── rotte.tex  database.tex  file.tex  versioni.tex
```

- It stays **in the repo** (not only on the PC): versioned, attributable, recoverable.
- The PDF is compiled with `pdflatex`; long tables use `longtable`/`adjustbox` (the tables must not go outside the page).
- `ai-context/` stays **short** (< 200 lines per file): it is the index for the AIs and points to the manual.

## Rule 3 — Automatic freshness check

- The CI regenerates the `generati/` part and **fails if it differs** from the one in the repo: whoever changes routes, models or files must regenerate the manual in the same commit.
- The register (`00-registro.tex`) reports date, version and what changed at every update of the hand-written chapters.

## Rule 4 — Phase reminders (when to update what)

| Event | Update |
|---|---|
| Every commit that touches routes/models/files | `generati/` (script) — checked by the CI |
| Every change of the ACCEPTANCE list | Plan (`_infra/piano/gen_piano.py`) and appendix "State of the work" of the manual — generated, never by hand (REGIA, R03) |
| New architectural decision | ADR + chapter 04 |
| New flow or changed flow | chapter 03 (diagram included) |
| Change of deploy/monitoring | chapter 05 + OPERATIONS of the project |
| Change of isolation/secrets/backup | chapter 06 |
| End of every phase of the ACCEPTANCE list | register 00 + check that the chapters touched are aligned |
| Every month | re-reading of the hand-written chapters (MANUTENZIONE-PERIODICA) |

## Rule 5 — Memory of the AIs

No numbers that change in memory: `AGENTS.md` §1.

## Rule 6 — Intra-project context for the AIs (level 4)

> Moved verbatim from the old global `CLAUDE.md`, rule 7 (Metodo Yaoki R04, 12/10/2026).

For large or complex projects, create a folder `app/.claude/` (or `.claude/` in the code root) with modular docs on architecture, routes, deploy, domain logic.

**Purpose**: make any AI understand the project without exploring the code from scratch at every session.

**Standard structure:**
```
.claude/
├── CLAUDE.md          ← entry point: stack, commands, local rules, links to the formal docs
├── architecture.md    ← folder structure, models, services, request flow
├── api-routes.md      ← API routes grouped by domain/role
├── frontend.md        ← pages, stores, components, CSS/themes
├── deploy.md          ← VPS/server, build, cron, env vars, checklist
└── [dominio].md       ← one for each complex area (games, i18n, payments...)
```

**Principles:**
- Every file < 200 lines, focused on one domain
- Revisions tracked with header `<!-- Rev: R01 YYYY-MM-DD -->`
- Do not duplicate info derivable from the code — map relations and architectural decisions
- Cross-reference to the formal LaTeX/PDF docs (those are for humans, these for AIs)
- Entry point `.claude/CLAUDE.md` linked from the project CLAUDE.md (Level 3)
- Update when the code changes significantly
- `.claude/skills/` (root of the Metodo and project repositories): GENERATED copies of the modules, never by hand; they are regenerated with `sh _infra/metodo/lancia.sh _infra/metodo/gen_skill.py --scrivi` (without `--scrivi` it checks: fresh/old/missing) and committed in the repository that contains them

**When to create it:** when the project exceeds ~20 logic files or has 3+ distinct domains.
First project applied: an online game (July 2026).

---

# DECISIONS — Architecture Decision Records (ADR)

> Module of the Metodo Yaoki. Defined: 06/10/2026 (R02). Author: Amar Amoretti.
> Principle: **every architectural decision has a short sheet with the why**, so that no AI or person
> puts it back into discussion by mistake, and nobody changes it without knowing.

---

## When to write an ADR

When a choice is **expensive to change**: where the data are, isolation, stack, external integrations,
cost model, structure of the modules, format of the data, deploy strategy.
Not for interface details (they are in the UI dictionary and in ACCETTAZIONE).

## Where and how it is named

- File: `app/docs/decisioni/ADR-<SIGLA>-<nnn>-<titolo-breve>.md` (in the repo, next to the manual).
- Progressive numbering, never reused. An ADR **is not deleted**: if the mind changes, a new ADR is written that **replaces** it and the old one passes to state «replaced by» `ADR-…`.

## Format (at most one page)

```markdown
# ADR-ALFA-001 — A separate installation for each customer

- State: approved | proposed | replaced by ADR-ALFA-0xx
- Date: 06/10/2026 — Decided by: Amar Amoretti — Written by: Claude (Opus 5.5)
- Source: VISIONE-CRITICA-ALFA-R02 §9.1

## Context
Why a decision was needed (facts, constraints, problems observed).

## Decision
What is done, in 3–6 checkable points.

## Rejected alternatives
Each one with its reason in one line.

## Consequences
What becomes easier, what it costs, what must be done (with the references to the ACCETTAZIONE points).
```

## Rules

- An approved ADR binds all the AIs: to change it a new ADR approved by the pilot is needed.
- The decisions taken in chat or in the vision documents are **transcribed into ADR** within the session.
- The chapter "Decisions" of the technical Manual is the index of the ADRs (number, title, state, date).
