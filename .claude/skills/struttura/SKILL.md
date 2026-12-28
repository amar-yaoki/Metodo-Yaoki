---
name: struttura
description: Folders of the workspace and of the projects, documentary repository, names and revisions of the documents, archive, interchange between AIs.
---
<!-- GENERATED from _docs/metodo/struttura/SKILL.md with `sh _infra/metodo/lancia.sh _infra/metodo/gen_skill.py` — DO NOT EDIT: change the module and regenerate. -->
> Copy of a module of the Metodo Yaoki. The paths `_docs/…` and `_infra/…` are in the root of the Metodo.

# Folder structure — Universal

> Every project MUST follow this structure. No exception.
> When you create a new project, replicate this scheme.

---

## Root workspace

```
radice-del-metodo/
  AGENTS.md                          <- core of the Metodo Yaoki (read by any AI)
  CLAUDE.md                          <- imports AGENTS.md for Claude Code (≤ 5 lines)
  _docs/                             <- global documents (FLA, standards, structures)
  _backup-claude-memory/             <- backup of the Claude memory (sync between PCs)
  _interchange/                      <- active exchange files between AIs
  _interchange-archive/              <- historical archive of the interchange with INDEX.md
    INDEX.md                         <- one-line index of all the archived files
  PJ-<nome>/                         <- projects (prefix PJ-)
  REF-<nome>/                        <- reference/study projects (prefix REF-)
```

---

## Single project structure

```
PJ-<nome>/
  CLAUDE.md                          <- rules specific to the project (calls the global one)
  app/                               <- source code: Git repository of the project, folders of its framework
  docs/
    internal/                        <- working documents (ACCETTAZIONE list, audits, roadmap)
    progettuali/                     <- formal documents (LaTeX, specifications, NDA)
      IT/                            <- Italian version
      EN/                            <- English version (if needed)
    standards/                       <- rules specific to the project (if different from the global ones)
    simulation/                      <- mathematical simulations (if needed)
    design/                          <- design briefs, mockups, wireframes
  assets/                            <- graphic assets, logos, icons
  deploy/                            <- deploy scripts, docker-compose, CI/CD
```

---

## Rules

1. **Prefixes**: `PJ-` for projects, `REF-` for references, `_` for global service folders
2. **CLAUDE.md**: every project has one, it recalls the global one as the first line
3. **docs/internal/**: naming with versioning (see the table of types below)
4. **Do not create ad hoc folders**: if something does not fit the scheme, discuss it first
5. **node_modules/, vendor/**: always in .gitignore, never versioned

## Documentary repository (decision 07/10/2026)

> Moved verbatim from the old global `CLAUDE.md`, rule 13 (Metodo Yaoki R04, 12/10/2026). From 12/10 the allowed list also includes `AGENTS.md` and `.claude/settings.json` (G.4).

The root of the Metodo is **a single Git repository for the documents only** (private on GitHub).
- **Allowed list** (`.gitignore`): `CLAUDE.md`, `_docs/`, `_interchange*/`, `_backup-claude-memory/`, `_infra/`, and for every project `PJ-*/CLAUDE.md`, `PJ-*/docs/`, `PJ-*/assets/`. Everything else is ignored.
- **The paths do not change**: the files stay where they are, Git watches them there. No reference to update.
- The **code** stays in the repositories of the projects (`PJ-*/app`). Excluded on purpose: `_notes/` (personal notes), scripts inside `docs/`, zip, `tmp/`.
- **Never secrets**: the pre-commit blocks them; rules in the module `_docs/metodo/sicurezza/SKILL.md`.
- **At the end of the session**: commit and push of this repository, together with the backup of the memory. **Only one's own files are added, by name**: other sessions may have files in stage (12/10/2026).
- Broken PC: documents (this repository) and code (repositories of the projects) are recovered; the secrets from the password manager; the tools with `_docs/SETUP-NUOVO-PC.md`.

---

# Document structure and versioning

> Naming, versioning and archiving conventions for all project documents.

---

## Naming convention

Scheme: `<TIPO>-<PROGETTO>-R<nn>-<dd_mm_yyyy>.md`

### Types

| Type | Use |
|---|---|
| `AUDIT` | Analysis of compliance, modularity, i18n, etc. |
| `ROADMAP` | Development plan with phases and priorities |
| `ACCETTAZIONE` | Work list with criterion and state (see the `lavoro` module) — R02; single source of state (R03) |
| `PIANO` | Generated view of the list: `docs/progettuali/PIANO-<SIGLA>.html` + published artifact, never by hand (`regia` module) — R03 |
| `VISIONE-CRITICA` | Vision, perimeter, strategic decisions — R02 |
| `ADR` | Sheet of an architectural decision: `ADR-<SIGLA>-<nnn>-<titolo>.md`, in the repo in `app/docs/decisioni/` (see the `documentazione` module) — R02 |
| `MANUALE-TECNICO` | LaTeX/PDF manual of the project, in the repo in `app/docs/manuale/` (see the `documentazione` module) — R02 |

**Retired** (no longer created): `CHECKPOINT` (R03: the state is only in the ACCEPTANCE list, read in the Plan), `BRIEFING` (replaced by the interchange between AIs).

Codes of the projects: in `_docs/PROGETTI.md`.

### Examples

```
ACCETTAZIONE-PROGETTO-R03-09_10_2026.md  <- third revision of the work list of the project
AUDIT-SH-MODULARE-R01-30_06_2026.md <- modular audit
ROADMAP-SH-R01-01_07_2026.md        <- roadmap
```

---

## Versioning and archiving

1. **Old files are not deleted** — they are renamed with the revision and moved to the archive
2. **The active file** stays in `docs/internal/` with the current name
3. **The archive** is in the same folder or in a subfolder `archive/`
4. **Every archive folder has an INDEX.md** with a one-liner summary for every file

### INDEX.md — format

```markdown
# Docs archive — <Project>

- ACCETTAZIONE-ALFA-R02-06_10_2026.md — work list before the Regia (R03)
- AUDIT-SH-MODULARE-R01-30_06_2026.md — 16 modules audited, 53 fixes applied, 6 issues open
```

---

## Data interchange between AIs

See `collaborazione-ia` Rules 3, 4, 8.
