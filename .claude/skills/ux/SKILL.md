---
name: ux
description: "An interface is designed or changed (any project): graphic system and shared dictionaries, usability, readability for all, responsive, proofs."
---
<!-- GENERATED from _docs/metodo/ux/SKILL.md with `sh _infra/metodo/lancia.sh _infra/metodo/gen_skill.py` — DO NOT EDIT: change the module and regenerate. -->
> Copy of a module of the Metodo Yaoki. The paths `_docs/…` and `_infra/…` are in the root of the Metodo.

# UX — consistent interface, readable, usable by all

> Approved by the pilot on 13/10/2026 (A.2), after three drafts. It applies to any project and technology.
> Base accessibility and readability, not certification. Public pages also follow the `seo` module.

## Rule 1 — First the graphic system is decided (once per project)
- Every project chooses **a single graphic framework** (e.g. Tailwind, an existing design system or its own) and writes it
  in a project document (`docs/design/SISTEMA-GRAFICO.md`). Changing it requires a written decision (ADR).
- **Shared dictionaries**, one single place for each, used by all screens:
  - **tokens**: colours, fonts, sizes, spacings, radii, shadows (also for the dark theme, if there is one);
  - **components**: buttons, fields, tables, windows, messages — with their states (normal, hover, focus, disabled, error);
  - **icons and structural images** (cart, checkout, menu…): **SVG from a single library** with a written licence
    (e.g. MIT); the missing ones are drawn in the same style and **added to the library**. Never icon fonts.
- No styles or components written on the spot in a screen: the dictionary is used or extended.
- See «Unique components» in `KERNEL.md`.
- **The dictionaries are the kernel of the interface** (`kernel-fla`): changing them changes all screens. Whoever touches them
  declares it in the point and brings the screenshots of the main screens before and after.

## Rule 2 — Graphics and commands
- Icons and structural images in **SVG** (colours from the tokens); photos and raster only for content.
- **Commands with words**: a button says what it does («Save», «Send to 3 contacts»). Icons are used little and never alone
  in place of words; if they accompany the text they come from the library and have `aria-hidden`.

## Rule 3 — Mockups only where it matters
- Mockup approved by the pilot **before the code** for: new screens, important flows (sign-up, purchase, sending),
  changes to the structure of a page. **Not** for single elements: for those the dictionary is enough.
- The criterion of the point says what the user will see and the edge cases (empty list, error, long text, many elements).

## Rule 4 — Usability
- Every screen has the states: **loading**, **empty** (with what to do), **error** (what happened and how to fix it), **success**.
- One main action per screen, recognisable; short paths for frequent actions.
- Errors near the field, in plain language, never only technical codes. Destructive actions: confirm or cancel.
- **Forms**: right field type (on mobile the suited keyboard: email, phone, numbers), autocomplete,
  check while typing, entered data never lost after an error.
- Important **messages** stay until the user closes them (who reads slowly must have the time).
- Same words for the same things throughout the product (project glossary, also in the IT/EN translations).

## Rule 5 — Readability for all (also dyslexia, low vision, age, tiredness)
| What | Rule |
|---|---|
| Text | simple font without serifs; body ≥ **16 px**; line spacing ≈ **1.5**; lines of **60–80 characters** |
| Alignment | text on the left (never justified); no UPPERCASE or italics for whole paragraphs |
| Contrast | text ≥ **4.5:1**; large text and useful graphic elements ≥ **3:1** |
| Zoom | the page withstands zoom at **200%** and the enlarged text without losing content |
| Language | short sentences, common words, one idea per paragraph; titles that say what is below |
| Colour | the information does not pass through colour alone |
| Movement | no animations that do not stop; respect «reduce motion» |

## Rule 6 — Base accessibility (WCAG 2.1 AA, the essentials)
- Every field has a linked label; every interactive element has a name readable by screen readers.
- Everything is used from the **keyboard**, in logical order, with the **focus always visible**; no trap.
- Semantic structure: headings in order, correct `lang`, `alt` on the images (empty if decorative), landmarks (header, main, nav).

## Rule 7 — Responsive
- It is designed **mobile first**, from **360 px** upwards, without horizontal scrolling; tablet and desktop widen, they do not change logic.
- Touch areas ≥ **44 × 44 px**; wide tables become cards or scroll inside their box.
- The texts withstand 30% more length (translations).
- Real windows in the tests (N.36): the interface tests measure the space left to the page, not the screen resolution; the narrowest desktop window comes from the common Windows scales (e.g. 1920×1080 at 150% = about 1280×600).

## Rule 8 — Proofs
- Every `ui` point has a **flow test** that does what the user does and looks at the result, at 360 px and on desktop.
- In the test runs an automatic accessibility check (e.g. axe-core, ready lines in `_docs/metodo/ux/axe-playwright.md`):
  **0 serious errors** («serious», «critical»).
- Dictionary check: no colour or size written outside the tokens in the files touched by the point
  (`sh _infra/metodo/lancia.sh _infra/metodo/controlla_token.py --git <commit base>`; warning, not a block).
- Proof for the pilot: the real screen or a screenshot, with the flow in one line.
- Icons with the name (N.37): every icon-only button has an accessible name and a tooltip in all the languages of the interface; a test checks it.
- Optional, never blocking: for important flows a **test with a real person** (the pilot or a client), 3–5 tasks,
  noting where they get stuck: it is the only measurement of real usability, automatic checks find only technical defects.

## What it does NOT ask
- No certification, no AAA level, no mockup for single elements.
- Old errors are measured once and go down, without stopping the work (as A.4: «no new errors»).
