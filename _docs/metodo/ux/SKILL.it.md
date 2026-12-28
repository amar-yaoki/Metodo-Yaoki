---
name: ux
description: "Si progetta o si cambia un'interfaccia (qualsiasi progetto): sistema grafico e dizionari condivisi, usabilità, leggibilità per tutti, responsive, prove."
---

# UX — interfaccia coerente, leggibile, usabile da tutti

> Approvato dal pilota il 13/10/2026 (A.2), dopo tre bozze. Vale per qualsiasi progetto e tecnologia.
> Accessibilità e leggibilità di base, non certificazione. Le pagine pubbliche seguono anche il modulo `seo`.

## Regola 1 — Prima si decide il sistema grafico (una volta per progetto)
- Ogni progetto sceglie **un solo framework grafico** (es. Tailwind, un design system esistente o uno proprio) e lo scrive
  in un documento del progetto (`docs/design/SISTEMA-GRAFICO.md`). Cambiarlo richiede una decisione scritta (ADR).
- **Dizionari condivisi**, un solo posto per ciascuno, usati da tutte le schermate:
  - **token**: colori, caratteri, dimensioni, spaziature, raggi, ombre (anche per il tema scuro, se c'è);
  - **componenti**: pulsanti, campi, tabelle, finestre, messaggi — con i loro stati (normale, sopra, focus, disattivo, errore);
  - **icone e immagini strutturali** (carrello, checkout, menu…): **SVG da una sola libreria** con licenza scritta
    (es. MIT); quelle che mancano si disegnano nello stesso stile e si **aggiungono alla libreria**. Mai font di icone.
- Niente stili o componenti scritti al momento in una schermata: si usa il dizionario o lo si estende.
- Vedi «Componenti unici» in `KERNEL.md`.
- **I dizionari sono il kernel dell'interfaccia** (`kernel-fla`): cambiarli cambia tutte le schermate. Chi li tocca lo
  dichiara nel punto e porta gli screenshot delle schermate principali prima e dopo.

## Regola 2 — Grafica e comandi
- Icone e immagini strutturali in **SVG** (colori dai token); foto e raster solo per contenuti.
- **Comandi con parole**: un pulsante dice cosa fa («Salva», «Invia a 3 contatti»). Le icone si usano poco e mai da sole
  al posto delle parole; se accompagnano il testo vengono dalla libreria e hanno `aria-hidden`.

## Regola 3 — Mockup solo dove conta
- Mockup approvato dal pilota **prima del codice** per: schermate nuove, flussi importanti (registrazione, acquisto, invio),
  cambi di struttura di una pagina. **Non** per singoli elementi: per quelli basta il dizionario.
- Il criterio del punto dice cosa vedrà l'utente e i casi limite (lista vuota, errore, testo lungo, molti elementi).

## Regola 4 — Usabilità
- Ogni schermata ha gli stati: **caricamento**, **vuoto** (con cosa fare), **errore** (cosa è successo e come rimediare), **successo**.
- Un'azione principale per schermata, riconoscibile; percorsi brevi per le azioni frequenti.
- Errori vicino al campo, in lingua chiara, mai solo codici tecnici. Azioni distruttive: conferma o annulla.
- **Moduli**: tipo di campo giusto (su mobile la tastiera adatta: email, telefono, numeri), completamento automatico,
  controllo mentre si compila, dati inseriti mai persi dopo un errore.
- **Messaggi** importanti restano finché l'utente non li chiude (chi legge lentamente deve fare in tempo).
- Stesse parole per le stesse cose in tutto il prodotto (glossario del progetto, anche nelle traduzioni IT/EN).

## Regola 5 — Leggibilità per tutti (anche dislessia, ipovisione, età, stanchezza)
| Cosa | Regola |
|---|---|
| Testo | carattere semplice senza grazie; corpo ≥ **16 px**; interlinea ≈ **1,5**; righe di **60–80 caratteri** |
| Allineamento | testo a sinistra (mai giustificato); niente MAIUSCOLO o corsivo per paragrafi interi |
| Contrasto | testo ≥ **4,5:1**; testo grande ed elementi grafici utili ≥ **3:1** |
| Zoom | la pagina regge lo zoom al **200%** e il testo ingrandito senza perdere contenuto |
| Lingua | frasi brevi, parole comuni, un'idea per paragrafo; titoli che dicono cosa c'è sotto |
| Colore | l'informazione non passa solo dal colore |
| Movimento | niente animazioni che non si fermano; rispetto di «riduci movimento» |

## Regola 6 — Accessibilità di base (WCAG 2.1 AA, l'essenziale)
- Ogni campo ha un'etichetta collegata; ogni elemento interattivo ha un nome leggibile dagli screen reader.
- Tutto si usa da **tastiera**, in ordine logico, con il **focus sempre visibile**; nessuna trappola.
- Struttura semantica: titoli in ordine, `lang` corretto, `alt` sulle immagini (vuoto se decorative), punti di riferimento (header, main, nav).

## Regola 7 — Responsive
- Si progetta **prima per mobile**, da **360 px** in su, senza scorrimento orizzontale; tablet e desktop allargano, non cambiano logica.
- Aree toccabili ≥ **44 × 44 px**; tabelle larghe diventano schede o scorrono dentro il loro riquadro.
- I testi reggono un 30% di lunghezza in più (traduzioni).
- Finestre vere nei test (N.36): i test d'interfaccia misurano lo spazio che resta alla pagina, non la risoluzione dello schermo; la finestra più stretta da computer viene dalle scale comuni di Windows (es. 1920×1080 al 150% = circa 1280×600).

## Regola 8 — Prove
- Ogni punto `ui` ha un **test di flusso** che fa ciò che fa l'utente e guarda il risultato, a 360 px e su desktop.
- Nel test gira un controllo automatico di accessibilità (es. axe-core, righe pronte in `_docs/metodo/ux/axe-playwright.md`):
  **0 errori gravi** («serious», «critical»).
- Controllo dei dizionari: nessun colore o dimensione scritto fuori dai token nei file toccati dal punto
  (`sh _infra/metodo/lancia.sh _infra/metodo/controlla_token.py --git <commit base>`; avviso, non blocco).
- Prova per il pilota: la schermata vera o uno screenshot, con il flusso in una riga.
- Icone con il nome (N.37): ogni pulsante solo-icona ha nome accessibile e suggerimento al passaggio del mouse in tutte le lingue dell'interfaccia; un test lo controlla.
- Facoltativa, mai bloccante: per i flussi importanti una **prova con una persona vera** (il pilota o un cliente), 3–5 compiti,
  annotando dove si blocca: è l'unica misura dell'usabilità vera, i controlli automatici trovano solo difetti tecnici.

## Cosa NON chiede
- Nessuna certificazione, nessun livello AAA, nessun mockup per singoli elementi.
- Gli errori vecchi si misurano una volta e si scende, senza fermare il lavoro (come A.4: «niente errori nuovi»).
