---
name: lavoro
description: "Sessione di lavoro su un punto: ciclo del punto, formato della lista ACCETTAZIONE, prove, stati, revisioni."
---

# ACCETTAZIONE — Quando un lavoro è finito

> Modulo del Metodo Yaoki. Definito: 27/09/2026. Autore: Amar Amoretti.
> Nato da un caso reale (27/09/2026): punti dichiarati "fatti" da un'AI e mai visti funzionare
> (immagini email sempre 404, modifica contatto che cancellava campi, sync sempre "OK").

---

## Regola 1 — Stati di ogni punto

| Stato | Chi lo assegna | Cosa serve |
|---|---|---|
| `in lavorazione` | AI | Codice in corso o scritto. **Non vale come chiuso.** |
| `provato` | AI | Test che prima falliva (`test:`), di flusso se si vede dall'interfaccia, più la suite intera verde sul lavoro: `suite:`, `ci:` o `giro:` (G.34). Giro veloce (G.38, `giro_veloce`): prima, la suite e2e in locale. Senza test possibile: screenshot o output |
| `verificato` | Pilota (`AGENTS.md` §2) | Il pilota ha visto il comportamento (locale o produzione) e conferma |
| `passato al progetto` | Regia, con l'ok del pilota | Un punto del Metodo che si fa dentro un progetto: si chiude qui con il motivo e lo mette la Regia del progetto nella sua lista (N.29). Non è un «NON approvato» |

- Checkpoint, handoff e riassunti di sessione mostrano **solo `verificato` come chiuso**.
- `in lavorazione` e `provato` vanno elencati a parte, con la prova (nome test, path screenshot).
- Nessuna AI scrive "completato", "risolto", "100%" per un punto non `verificato`.

## Regola 2 — Criterio di accettazione prima del codice

Ogni punto ha **una riga** di criterio osservabile, scritta **prima** di toccare codice:

> "Apro l'email X di un cliente nella timeline e vedo il logo."
> "Modifico solo il telefono di un contatto: tutti gli altri campi restano uguali."

- La scrive il pilota, oppure la propone l'AI e il pilota la approva.
- Il criterio descrive un comportamento, non un'implementazione.
- Se il criterio non è chiaro → l'AI chiede, non interpreta.

## Regola 3 — Ogni bug corretto ha un test che prima falliva

- Backend: test automatico che riproduce il bug (fallisce senza fix, passa con fix).
- Frontend: pochi test end-to-end sui flussi chiave del prodotto (non su ogni componente).
- **Test di flusso obbligatori (R02, 06/10/2026)**: ogni percorso chiave del prodotto (es. login, lista con filtri e ordinamento, modifica contatto, apertura mail, sync, pagine pubbliche) ha un test che lo percorre **come un utente**, dall'interfaccia al database. Lezione di un caso reale: 10 test backend verdi, funzione rotta dall'interfaccia.
- Il test si chiama come il punto (es. `test_contact_update_b1_b2.py`) → attribuibile.
- Test esistenti (N.38): si cambiano solo con l'ok della Regia, con l'elenco file:riga:perché prima e la riga «Test cambiato: <file:riga> — <perché>, criterio <ID> approvato» nel commit; mai per far passare il codice, e il test resta forte almeno come prima.
- Molti dati, campi veri, controlli ciechi: `DICHIARATI.md`.

## Regola 4 — Anteprima locale stabile

- Ogni progetto con interfaccia ha uno **script di anteprima versionato nel repo** con dati realistici
  (seed tipo cliente reale, anonimizzato). Niente file provvisori nello scratchpad.
- È il luogo dove si produce lo stato `provato` e dove il pilota può fare `verificato` prima del deploy.

## Regola 5 — L'interfaccia si decide una volta

- Niente ridisegni non richiesti: `AGENTS.md` §4.
- Bug e richieste di interfaccia stanno in **liste separate**: i bug si chiudono, l'interfaccia si decide.

## Regola 6 — Una sola AI alla volta per modulo

Vedi `regia` Regole 1 e 2.

---

## Regola 7 — Revisioni della lista (R03)

- Un punto nuovo si aggiunge **in fondo alla sua sezione nella revisione corrente**, con la data e "approvato dal pilota gg/mm" (oppure stato `da approvare`).
- Una **revisione nuova** (`R<nn+1>`) si apre solo a ogni **cambio di fase**; la vecchia resta intatta (ALCOA: originale).
- Le righe sono **corte**: il racconto va nel riassunto di sessione, non nella cella.

---

## Formato standard di una lista punti

```markdown
| ID | Titolo | Criterio di accettazione (1 riga) | Tipo | Stato | Data | Prove | Note |
|----|--------|-----------------------------------|------|-------|------|-------|------|
| E.3 | Immagini inline nelle email | Apro un'email con immagine inline e la vedo | bug | verificato | 28/09 | criterio · rosso-prima · test:tests/test_email_inline_e3.py · ci:37765162224 · commit:a297e53 · prod:27/09 · pilota:28/09 | |
| A.1 | Filtro con più tag | Filtro per più tag contemporaneamente | ui | da approvare | 27/09 | — | |
```

Titolo (N.10, colonna **facoltativa**): ≤ 6 parole; il punto si cita come «ID — Titolo» nei messaggi al pilota, nei brief, nelle PR e nel Piano. Gli script trovano le colonne per nome; senza colonna il Piano mostra la sigla da sola.
Tipo (elenco unico per tutte le liste): `bug` | `ux` | `feature` | `dati` | `sicurezza` | `privacy` | `operazioni` | `processo` | `guardrail` | `documentazione` | `test` | `decisione`. I tipi si scrivono così in ogni lingua (come gli stati) e si traducono solo dove si mostrano; `ux` resta UX anche in italiano. Tipi vecchi: i18n, UX, SEO, ui → `ux`; prodotto → `feature`; migrazione → `dati`; legale → `privacy`; configurazione → `operazioni`; regola → `processo`; comunicazione → `documentazione`; qualità, verifica → `test`; architettura, studio → `decisione`.
Stato: come nel nucleo (`AGENTS.md` §2) e nella tabella sopra.
Data: dell'ultimo cambio di stato. Note: al massimo ~300 caratteri.

**Prove** (separate da ` · `), lette dal Piano per l'indice di affidabilità:

| Etichetta | Significa | Peso |
|---|---|---|
| `criterio` | criterio approvato dal pilota prima del codice | 10 |
| `rosso-prima` | il test era rosso prima della correzione | 15 |
| `test:<percorso>` | test automatici che coprono il punto | 15 |
| `ci:<run>` | CI verde su quel commit | 10 |
| `anteprima` | provato nell'anteprima locale | 5 |
| `prod:<gg/mm>` / `commit:<hash>` | in produzione / commit di riferimento | 15 |
| `<pilota>:<gg/mm>` | verificato dal pilota | 30 |
