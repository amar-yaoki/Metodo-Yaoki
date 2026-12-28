# ALCOA — Principle 0: Data Integrity of the Codebase

> Founding principle (Rule 0) of the Metodo Yaoki (with FLA for the code).
> Origin: GxP/FDA standard for data integrity in chemical and pharmaceutical laboratories.
> Adaptation to software: Amar Amoretti, July 2026.

---

## Why ALCOA is Principle 0

The pyramid of our paradigm:

```
    ┌─────────────────────────────────┐
    │          FLA (how you write)     │   5 architectural principles
    ├─────────────────────────────────┤
    │ Metodo Yaoki (how you preserve) │   Persistent context
    ├─────────────────────────────────┤
    │   ALCOA (why — integrity)       │   Philosophical foundation
    └─────────────────────────────────┘
```

ALCOA answers the question: **why** are docblocks, checkpoints, atomic commits and uniform standards needed?
Because without data integrity, the work is unreproducible, unverifiable and unreliable.

---

## The 5 ALCOA principles applied to software

### A — Attributable

> Every change can be traced to who made it, when, and why.

| Chemical lab | Codebase |
|---|---|
| Operator signature in the register | Git commit with real author |
| Instrument ID | `Co-Authored-By: Claude Opus 4.6` / `DeepSeek V3` |
| Operation date/time | Commit timestamp + session logs |

**Implementation:**
- Commit message describes the *why*, not the *what*
- `Co-Authored-By` mandatory when an AI is involved
- Session logs in `_backup-claude-memory/sessioni/` with author + model
- Checkpoints contain *who did what* in every session

---

### L — Legible

> The code is understandable today and in 1 year, by anyone (human or AI).

| Chemical lab | Codebase |
|---|---|
| Clear writing in the lab notebook | Explicit naming, complete docblocks |
| No ambiguous abbreviations | No magic numbers, no cryptic shortcuts |
| Legible even after 10 years | Uniform standards that survive turnover |

**Implementation:**
- Mandatory docblocks with `@param`, `@return`, `@throws`
- `/**` comments at the top of Vue components with purpose/state/permissions
- Naming: self-documenting variables and methods
- Code standards in the `standard-codice` module — uniform across all projects

---

### C — Contemporaneous

> Documentation is born with the code, not afterwards. Never.

| Chemical lab | Codebase |
|---|---|
| Immediate recording of the datum | Docblock written at the time of the function |
| Never post-date | Never "we will document in the next session" |
| A datum not recorded at once does not exist | Code without a docblock does not pass the pre-commit hook |

**Implementation:**
- Pre-commit hook that **blocks** the commit without a docblock
- Checkpoint written **in the same session** in which the work is done
- Session summary written **before** the context compaction
- Architectural decisions documented **when** they are taken, not afterwards

**This is the most powerful rule**: it removes documentation debt at the root.

---

### O — Original

> History is preserved in its original, immutable form.

| Chemical lab | Codebase |
|---|---|
| Keep the original record | Git history not rewritten |
| No overwriting | Checkpoints not deleted, only archived |
| Complete audit trail | Every correction is a new commit |

**Implementation:**
- **NEVER** `git push --force` on shared branches
- **NEVER** `git commit --amend` on pushed commits
- Old checkpoints are not deleted: naming with progressive `R<nn>`
- Corrections via a **new commit**, not amend
- Interchange files archived, not overwritten
- Old documents moved to `_archive/`, never deleted

---

### A — Accurate

> Every datum in the repo is correct, verifiable, and corrections are tracked.

| Chemical lab | Codebase |
|---|---|
| Datum free of errors | Test suite that verifies the behaviour |
| Corrections with audit trail | Git blame + commit message explain the why |
| No undocumented change | Pre-commit hook + code review |

**Implementation:**
- Test suite with coverage on critical functions
- `AuditLog::record()` for sensitive operations in the code
- Code review (audit) before every non-trivial commit
- If a fix corrects a previous error, the commit message says so

---

## ALCOA+ — Extensions for completeness

| Principle | Software meaning | Implementation |
|---|---|---|
| **Complete** | No gap in documentation or code | No TODO without a ticket, no method without a docblock |
| **Consistent** | Uniform standards across files, sessions, actors | code standards applied everywhere, pre-commit hook |
| **Enduring** | The work survives crashes, PC changes, turnover | Session backup, checkpoints, `_backup-claude-memory/` |
| **Available** | Information is findable when needed | CLAUDE.md auto-read, modular `_docs/`, indexed MEMORY.md |

---

## ALCOA checklist for every session

Before closing a session, check:

- [ ] **A (Attributable)**: does the commit have an author + AI Co-Authored-By?
- [ ] **L (Legible)**: does all new code have compliant docblocks/comments?
- [ ] **C (Contemporaneous)**: are checkpoint and session summary written now, not "later"?
- [ ] **O (Original)**: no force-push, no amend on pushed commits, old files archived?
- [ ] **A (Accurate)**: do tests pass? Code checked with `php -l` / lint?

---

## Relationship with the Metodo Yaoki and FLA

```
ALCOA (Principle 0)
  │
  ├── the Metodo Yaoki applies ALCOA to context management:
  │     - Attributable → session log with author + AI
  │     - Legible → CLAUDE.md readable by any agent
  │     - Contemporaneous → checkpoint in the same session
  │     - Original → immutable checkpoints, archive
  │     - Accurate → check before compaction
  │
  └── FLA applies ALCOA to the code:
        - Attributable → docblock + commit message
        - Legible → naming, uniform standards, docblock
        - Contemporaneous → docblock written with the code (hook)
        - Original → clean git history, no amend
        - Accurate → test suite, pre-commit hook
```

---

## Origin and credits

ALCOA was born as an FDA standard (21 CFR Part 11) to guarantee data integrity in GxP laboratories.
The adaptation to software development in a multi-agent context (humans + AI) is the work of Amar Amoretti (July 2026),
within the Metodo Yaoki and FLA for structured collaborative development.

---

*Version 1.0 — 10 July 2026*
