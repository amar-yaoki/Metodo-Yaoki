---
name: struttura
description: Cartelle del workspace e dei progetti, repository documentale, nomi e revisioni dei documenti, archivio, interscambio tra IA.
---

# Struttura cartelle — Universale

> Ogni progetto DEVE seguire questa struttura. Nessuna eccezione.
> Quando crei un nuovo progetto, replica questo schema.

---

## Root workspace

```
radice-del-metodo/
  AGENTS.md                          <- nucleo del Metodo Yaoki (letto da qualsiasi IA)
  CLAUDE.md                          <- importa AGENTS.md per Claude Code (≤ 5 righe)
  _docs/                             <- documenti globali (FLA, standard, strutture)
  _backup-claude-memory/             <- backup memoria Claude (sync tra PC)
  _interchange/                      <- file attivi di scambio tra AI
  _interchange-archive/              <- archivio storico interchange con INDEX.md
    INDEX.md                         <- indice one-liner di tutti i file archiviati
  PJ-<nome>/                         <- progetti (prefisso PJ-)
  REF-<nome>/                        <- progetti di riferimento/studio (prefisso REF-)
```

---

## Struttura progetto singolo

```
PJ-<nome>/
  CLAUDE.md                          <- regole specifiche progetto (richiama il globale)
  app/                               <- codice sorgente: repository Git del progetto, cartelle del suo framework
  docs/
    internal/                        <- documenti operativi (lista ACCETTAZIONE, audit, roadmap)
    progettuali/                     <- documenti formali (LaTeX, specifiche, NDA)
      IT/                            <- versione italiana
      EN/                            <- versione inglese (se serve)
    standards/                       <- regole specifiche del progetto (se diverse dal globale)
    simulation/                      <- simulazioni matematiche (se servono)
    design/                          <- brief di design, mockup, wireframe
  assets/                            <- risorse grafiche, loghi, icone
  deploy/                            <- script di deploy, docker-compose, CI/CD
```

---

## Regole

1. **Prefissi**: `PJ-` per progetti, `REF-` per riferimenti, `_` per cartelle di servizio globali
2. **CLAUDE.md**: ogni progetto ne ha uno, richiama il globale come prima riga
3. **docs/internal/**: naming con versioning (tipi sotto)
4. **Non creare cartelle ad hoc**: se qualcosa non rientra nello schema, discutere prima
5. **node_modules/, vendor/**: sempre in .gitignore, mai versionati

## Repository documentale (decisione 07/10/2026)

> Spostata alla lettera dal vecchio `CLAUDE.md` globale, regola 13 (Metodo Yaoki R04, 12/10/2026). Dal 12/10 l'elenco ammesso comprende `AGENTS.md` e `.claude/settings.json` (G.4).

La radice del Metodo è **un repository Git solo per i documenti** (privato su GitHub).
- **Elenco ammesso** (`.gitignore`): `CLAUDE.md`, `_docs/`, `_interchange*/`, `_backup-claude-memory/`, `_infra/`, e per ogni progetto `PJ-*/CLAUDE.md`, `PJ-*/docs/`, `PJ-*/assets/`. Tutto il resto è ignorato.
- **I percorsi non cambiano**: i file restano dove sono, Git li osserva lì. Nessun riferimento da aggiornare.
- Il **codice** resta nei repository dei progetti (`PJ-*/app`). Esclusi apposta: `_notes/` (note personali), script dentro `docs/`, zip, `tmp/`.
- **Mai segreti**: il pre-commit li blocca; regole nel modulo `_docs/metodo/sicurezza/SKILL.md`.
- **A fine sessione**: commit e push di questo repository, insieme al backup della memoria. Si aggiungono **solo i propri file, per nome**: altre sessioni possono avere file in stage (12/10/2026).
- PC rotto: si recuperano documenti (questo repository) e codice (repository dei progetti); i segreti dal gestore di password; gli strumenti con `_docs/SETUP-NUOVO-PC.md`.

---

# Struttura documenti e versioning

> Convenzioni di naming, versioning e archiviazione per tutti i documenti di progetto.

---

## Naming convention

Schema: `<TIPO>-<PROGETTO>-R<nn>-<dd_mm_yyyy>.md`

### Tipi

| Tipo | Uso |
|---|---|
| `AUDIT` | Analisi di conformita, modularita, i18n, etc. |
| `ROADMAP` | Piano di sviluppo con fasi e priorita |
| `ACCETTAZIONE` | Lista lavori con criterio e stato (modulo `lavoro`) — R02; unica fonte di stato (R03) |
| `PIANO` | Vista generata della lista: `docs/progettuali/PIANO-<SIGLA>.html` + artifact pubblicato, mai a mano (modulo `regia`) — R03 |
| `VISIONE-CRITICA` | Visione, perimetro, decisioni strategiche — R02 |
| `ADR` | Scheda di una decisione architetturale: `ADR-<SIGLA>-<nnn>-<titolo>.md`, nel repo in `app/docs/decisioni/` (modulo `documentazione`) — R02 |
| `MANUALE-TECNICO` | Manuale LaTeX/PDF del progetto, nel repo in `app/docs/manuale/` (modulo `documentazione`) — R02 |

**Ritirati** (non si creano più): `CHECKPOINT` (R03: lo stato sta solo nella lista ACCETTAZIONE, letta nel Piano), `BRIEFING` (sostituito dall'interscambio tra IA).

Sigle dei progetti: in `_docs/PROGETTI.md`.

### Esempi

```
ACCETTAZIONE-PROGETTO-R03-09_10_2026.md  <- terza revisione della lista lavori del progetto
AUDIT-SH-MODULARE-R01-30_06_2026.md <- audit modulare
ROADMAP-SH-R01-01_07_2026.md        <- roadmap
```

---

## Versioning e archiviazione

1. **I file vecchi non si cancellano** — si rinominano con la revisione e si spostano in archivio
2. **Il file attivo** resta in `docs/internal/` con il nome corrente
3. **L'archivio** e nella stessa cartella o in una sottocartella `archive/`
4. **Ogni cartella archivio ha un INDEX.md** con riassunto one-liner per ogni file

### INDEX.md — formato

```markdown
# Archivio docs — <Progetto>

- ACCETTAZIONE-ALFA-R02-06_10_2026.md — lista lavori prima della Regia (R03)
- AUDIT-SH-MODULARE-R01-30_06_2026.md — 16 moduli auditati, 53 fix applicati, 6 issue aperte
```

---

## Interscambio dati tra AI

Vedi `collaborazione-ia` Regole 3, 4, 8.
