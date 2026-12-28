# ALCOA — Principio 0: Data Integrity del Codebase

> Principio fondante (Regola 0) del Metodo Yaoki (con FLA per il codice).
> Origine: standard GxP/FDA per integrità dati in laboratori chimici e farmaceutici.
> Adattamento al software: Amar Amoretti, luglio 2026.

---

## Perché ALCOA è il Principio 0

La piramide del nostro paradigma:

```
    ┌─────────────────────────────────┐
    │          FLA (come scrivi)       │   5 principi architetturali
    ├─────────────────────────────────┤
    │ Metodo Yaoki (come preservi)    │   Contesto persistente
    ├─────────────────────────────────┤
    │   ALCOA (perché — integrità)    │   Fondamento filosofico
    └─────────────────────────────────┘
```

ALCOA risponde alla domanda: **perché** servono docblock, checkpoint, commit atomici, standard uniformi?
Perché senza integrità dei dati, il lavoro è irriproducibile, inverificabile, e inaffidabile.

---

## I 5 principi ALCOA applicati al software

### A — Attributable (Attribuibile)

> Ogni modifica è riconducibile a chi l'ha fatta, quando, e perché.

| Lab chimico | Codebase |
|---|---|
| Firma dell'operatore sul registro | Git commit con autore reale |
| ID strumento | `Co-Authored-By: Claude Opus 4.6` / `DeepSeek V3` |
| Data/ora operazione | Timestamp commit + log sessioni |

**Implementazione:**
- Commit message descrive il *perché*, non il *cosa*
- `Co-Authored-By` obbligatorio quando AI coinvolta
- Log sessioni in `_backup-claude-memory/sessioni/` con autore + modello
- Checkpoint contengono *chi ha fatto cosa* in ogni sessione

---

### L — Legible (Leggibile)

> Il codice è comprensibile oggi e tra 1 anno, da chiunque (umano o AI).

| Lab chimico | Codebase |
|---|---|
| Scrittura chiara sul quaderno di laboratorio | Naming esplicito, docblock completi |
| Nessuna abbreviazione ambigua | Niente magic numbers, niente shortcut criptici |
| Leggibile anche dopo 10 anni | Standard uniformi che sopravvivono al turnover |

**Implementazione:**
- Docblock obbligatori con `@param`, `@return`, `@throws`
- Commenti `/**` in cima ai componenti Vue con purpose/state/permissions
- Naming: variabili e metodi auto-documentanti
- Standard codice nel modulo `standard-codice` — uniformi su tutti i progetti

---

### C — Contemporaneous (Contemporaneo)

> La documentazione nasce con il codice, non dopo. Mai.

| Lab chimico | Codebase |
|---|---|
| Registrazione immediata del dato | Docblock scritto al momento della funzione |
| Mai post-datare | Mai "documentiamo nella prossima sessione" |
| Il dato non registrato subito non esiste | Il codice senza docblock non passa il pre-commit hook |

**Implementazione:**
- Pre-commit hook che **blocca** il commit senza docblock
- Checkpoint scritto **nella stessa sessione** in cui si lavora
- Riassunto sessione scritto **prima** della compattazione del contesto
- Decisioni architetturali documentate **quando** vengono prese, non dopo

**Questa è la regola più potente**: elimina il debito documentale alla radice.

---

### O — Original (Originale)

> La storia è preservata nella forma originale, immutabile.

| Lab chimico | Codebase |
|---|---|
| Conservare il tracciato originale | Git history non riscritta |
| Nessuna sovrascrittura | Checkpoint non cancellati, solo archiviati |
| Audit trail completo | Ogni correzione è un nuovo commit |

**Implementazione:**
- **MAI** `git push --force` su branch condivisi
- **MAI** `git commit --amend` su commit pushati
- Checkpoint vecchi non si cancellano: naming con `R<nn>` progressivo
- Correzioni via **nuovo commit**, non amend
- File interchange archiviati, non sovrascritti
- Documenti vecchi spostati in `_archive/`, mai eliminati

---

### A — Accurate (Accurato)

> Ogni dato nel repo è corretto, verificabile, e le correzioni sono tracciate.

| Lab chimico | Codebase |
|---|---|
| Dato privo di errori | Test suite che verifica il comportamento |
| Correzioni con audit trail | Git blame + commit message spiegano il perché |
| Nessuna modifica non documentata | Pre-commit hook + code review |

**Implementazione:**
- Test suite con coverage sulle funzioni critiche
- `AuditLog::record()` per operazioni sensibili nel codice
- Code review (audit) prima di ogni commit non banale
- Se un fix corregge un errore precedente, il commit message lo dice

---

## ALCOA+ — Estensioni per la completezza

| Principio | Significato software | Implementazione |
|---|---|---|
| **Complete** | Nessun gap nella documentazione o nel codice | Niente TODO senza ticket, niente metodi senza docblock |
| **Consistent** | Standard uniformi tra file, sessioni, attori | standard di codice applicati ovunque, pre-commit hook |
| **Enduring** | Il lavoro sopravvive a crash, cambi di PC, turnover | Backup sessioni, checkpoint, `_backup-claude-memory/` |
| **Available** | L'informazione è trovabile quando serve | CLAUDE.md auto-read, `_docs/` modulare, MEMORY.md indicizzato |

---

## Checklist ALCOA per ogni sessione

Prima di chiudere una sessione, verifica:

- [ ] **A (Attributable)**: commit ha autore + Co-Authored-By AI?
- [ ] **L (Legible)**: tutto il nuovo codice ha docblock/commenti conformi?
- [ ] **C (Contemporaneous)**: checkpoint e riassunto sessione scritti ora, non "dopo"?
- [ ] **O (Original)**: nessun force-push, nessun amend su pushato, vecchi file archiviati?
- [ ] **A (Accurate)**: test passano? Codice verificato con `php -l` / lint?

---

## Relazione con il Metodo Yaoki e FLA

```
ALCOA (Principio 0)
  │
  ├── il Metodo Yaoki applica ALCOA alla gestione del contesto:
  │     - Attributable → log sessioni con autore + AI
  │     - Legible → CLAUDE.md leggibile da qualsiasi agente
  │     - Contemporaneous → checkpoint nella stessa sessione
  │     - Original → checkpoint immutabili, archivio
  │     - Accurate → verifica pre-compattazione
  │
  └── FLA applica ALCOA al codice:
        - Attributable → docblock + commit message
        - Legible → naming, standard uniformi, docblock
        - Contemporaneous → docblock scritto col codice (hook)
        - Original → git history pulita, no amend
        - Accurate → test suite, pre-commit hook
```

---

## Origine e crediti

ALCOA nasce come standard FDA (21 CFR Part 11) per garantire l'integrità dei dati nei laboratori GxP.
L'adattamento al software development in contesto multi-agente (umani + AI) è opera di Amar Amoretti (luglio 2026),
nell'ambito del Metodo Yaoki e di FLA per lo sviluppo collaborativo strutturato.

---

*Versione 1.0 — 10 Luglio 2026*
