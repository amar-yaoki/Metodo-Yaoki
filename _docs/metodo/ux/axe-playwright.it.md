# Accessibilità nei test di flusso — axe-core con Playwright

> Riferimento del modulo `ux` (Regola 8, A.2). Lo collega ogni progetto ai suoi test; il Metodo fissa solo la regola:
> **0 errori gravi** («serious», «critical»); quelli lievi si annotano. Altri strumenti di test: stessa regola, stesso controllo.

Installazione (una volta, nel progetto): `npm i -D @axe-core/playwright`

```js
// tests/e2e/a11y.js — da usare dentro ogni test di flusso di un punto ui
import AxeBuilder from '@axe-core/playwright';

export async function expectNoSeriousA11y(page) {
  const { violations } = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa'])            // WCAG 2.1 AA, l'essenziale
    .analyze();
  const serious = violations.filter(v => ['serious', 'critical'].includes(v.impact));
  for (const v of violations.filter(v => !serious.includes(v))) {
    console.log(`a11y lieve: ${v.id} (${v.nodes.length})`);   // annotati, non bloccano
  }
  if (serious.length) {
    throw new Error(serious.map(v => `${v.impact} ${v.id}: ${v.help} (${v.nodes.length})`).join('\n'));
  }
}
```

```js
// nel test di flusso, dopo che la schermata è pronta, a 360 px e su desktop
test('contatti: salvare un contatto', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 780 });
  await page.goto('/contatti');
  await expectNoSeriousA11y(page);
  // … il flusso dell'utente …
});
```

Errori vecchi: si misurano una volta (numero di partenza) e si scende; nessun errore grave **nuovo** sulle schermate toccate dal punto.
