---
name: kernel-fla
description: "Si progetta o si rivede l'architettura del codice: Kernel (nucleo stabile, moduli indipendenti) e i 5 principi FLA. Vale per qualsiasi progetto e linguaggio."
---

# KERNEL e FLA — architettura del codice

> Due idee, una sola direzione: **evitare le rotture**. Il Kernel dice cosa non deve mai cambiare;
> FLA dice come scrivere il codice attorno. Esempi completi e storia: `_docs/FLA.md` (diventerà capitolo del Manuale).

## Kernel — nucleo stabile, moduli indipendenti

- **Kernel**: poche primitive certe su cui tutto si appoggia. Tutto il resto è **shell sostituibile**.
- **Moduli il più possibile indipendenti e funzionali**: se uno si rompe, gli altri non se ne accorgono.
- Le due metà servono insieme: senza un nucleo stabile, moduli «indipendenti» si copiano i dati o si agganciano di nascosto.

Invarianti del Kernel (ogni progetto li scrive nel suo `KERNEL.md`, K.1):
1. **ID stabili e immutabili**: ogni oggetto ha un ID che non cambia mai. I dati si legano all'ID, **mai a un nome** che può cambiare.
2. **Schema dati versionato**: mai modificare lo schema sul posto; solo migrazioni esplicite.
3. **Contratti espliciti tra moduli**: un modulo usa un altro solo attraverso il suo contratto (API, servizio, evento). **Nessun modulo legge o scrive il database di un altro modulo.**
4. **Logica pura al centro**: le regole di calcolo sono funzioni pure, testate senza database (FLA 2).

Il kernel **non si tocca senza dichiarazione e test**: il commit ha la riga `Kernel: <motivo>` e almeno un file di test (K.1).
Se cambiano le **invarianti**, serve anche un ADR, citato nel messaggio (`ADR-012`). Decisione del pilota del 13/10/2026.

### KERNEL.md — modello (nella radice del repository del progetto)
Le sezioni con `##` hanno questi nomi esatti: la macchina le legge. I percorsi vanno tra apici inversi e accettano `*` e `**`, quindi valgono per qualsiasi linguaggio.

```
# KERNEL — <progetto>
## Invarianti
1. ID stabili: … (quali oggetti, quale campo)
## Moduli e confini
| Modulo | Possiede | Parla con (contratto) |
## File del kernel
- `app/Services/Payout*.php`
- `database/migrations/**`
## Test
- `tests/**`
## Componenti unici
- `src/ui/Composer.vue` — montato in: `src/views/Mail.vue`, `src/views/Contact.vue`
## Controllo
- Blocco dal: AAAA-MM-GG   (7 giorni dopo l'arrivo del controllo: prima avvisa soltanto)
```

- **Controllo:** `.metodo/controlla_kernel.py` nel repository: copia **generata** da `sh _infra/metodo/lancia.sh _infra/metodo/controlla_kernel.py --copie --scrivi`, mai a mano.
  - Hook commit-msg: il modello qui sotto, in `.git/hooks/commit-msg`, eseguibile (`chmod +x`). Il codice 3 è il blocco.
  - CI: `python .metodo/controlla_kernel.py --range`. Ogni commit si giudica sulla sua data.

```bash
#!/bin/bash
PY="$(command -v py || command -v python3 || command -v python)"; PY="${PY:-py}"
"$PY" .metodo/controlla_kernel.py "$1"
[ $? -eq 3 ] && exit 1
exit 0
```
- **Non peggiorare (G.15):** nel pre-commit e nella CI del progetto, dopo il controllo del kernel, `python .metodo/non_peggiorare.py . --base origin/main` (copia di `_infra/metodo/non_peggiorare.py`; soglie in `.metodo/soglie.json`); il codice 3 è il blocco.
- **Senza `KERNEL.md`**, o con un percorso che non trova più file: avviso.
- **Piano:** elenca i commit del kernel degli ultimi 30 giorni, «da vedere dal pilota».
- **Limite:** un test nel commit è **un freno, non una prova**. La prova resta il «rosso prima» nella riga del punto.
- **Dipendenze tra moduli:** la misura la aggiunge ogni progetto, per il suo linguaggio (come A.4).
Esempi: un gioco online → PayoutCalculator, RoundStateMachine. Un prodotto con campi personalizzati: dati legati a un nome si staccano quando il nome cambia (invariante 1 violato).

## FLA — Functional Layered Architecture (5 principi ortogonali, giugno 2026)

### 1. Pragmatic Layered Architecture — «dove metto questo codice?»
- Tre livelli: **Controller → Service → Model/Repository**. Niente over-engineering (DDD, esagonale, Clean: troppo per team piccoli).
- **Controller**: solo routing e risposta. Max 30 righe. Zero logica.
- **Service**: tutta la logica di business, con docblock; testabile e sostituibile.
- **Interface** solo dove c'è variabilità reale, non per ogni classe.

### 2. Functional Core / Imperative Shell — «come testo la logica senza il database?»
- **Core**: funzioni pure, zero side effect, zero database. Test immediati (< 100 ms).
- **Shell**: database, rete, file, eventi: i side effect stanno solo qui e chiamano il core.
- È il lato «codice» del Kernel: il core è la parte che non si rompe.

### 3. Strategy + OCP al 100% — «come aggiungo senza rompere?»
- Aperto all'estensione, chiuso alla modifica. Una variante nuova = **1 file nuovo + 1 riga di registrazione** (registry).
- **Regola: un `match`/`switch` su un tipo che può crescere viola OCP.**
- Permessi: mai controllare il ruolo, sempre il permesso.

### 4. MinQuery — «perché la richiesta è lenta?»
- Tocca il database il meno possibile per richiesta.
- Impostazioni caricate una volta per richiesta e lette N volte; cache sulle query costose e sulle chiamate esterne.
- **Indici** su ogni colonna usata in filtro, join, ordinamento. **Mai query dentro un ciclo** (N+1): caricamento anticipato.

### 5. JSON nel database — «serve davvero un'altra tabella?»

| Caso | Regola |
|---|---|
| Dati fissi su cui si cerca (stato, data, utente) | colonna dedicata con indice |
| Dati a struttura variabile su cui non si cerca (es. previsioni di un gioco) | colonna JSON |
| **Campi definiti dall'utente**, su cui si cerca e si ordina | JSON con chiave = **ID stabile del campo** (mai il nome); tipi controllati in lettura e scrittura da **un solo punto di accesso** del codice; indici nel JSON solo quando una misura lo chiede (MinQuery). Se la misura non basta: tabella separata dei valori, con un ADR |

Fonte: la decisione sui campi personalizzati per ID e un caso reale di dati legati a un nome.
