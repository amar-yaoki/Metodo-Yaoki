# Accessibility in flow tests — axe-core with Playwright

> Reference of the `ux` module (Rule 8, A.2). Every project links it to its tests; the Metodo fixes only the rule:
> **0 serious errors** («serious», «critical»); light ones are noted. Other test tools: same rule, same check.

Installation (once, in the project): `npm i -D @axe-core/playwright`

```js
// tests/e2e/a11y.js — to use inside every flow test of a ui point
import AxeBuilder from '@axe-core/playwright';

export async function expectNoSeriousA11y(page) {
  const { violations } = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa'])            // WCAG 2.1 AA, the essentials
    .analyze();
  const serious = violations.filter(v => ['serious', 'critical'].includes(v.impact));
  for (const v of violations.filter(v => !serious.includes(v))) {
    console.log(`a11y minor: ${v.id} (${v.nodes.length})`);   // noted, they do not block
  }
  if (serious.length) {
    throw new Error(serious.map(v => `${v.impact} ${v.id}: ${v.help} (${v.nodes.length})`).join('\n'));
  }
}
```

```js
// in the flow test, after the screen is ready, at 360 px and on desktop
test('contacts: save a contact', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 780 });
  await page.goto('/contatti');
  await expectNoSeriousA11y(page);
  // … the user flow …
});
```

Old errors: they are measured once (starting number) and go down; no **new** serious error on the screens touched by the point.
