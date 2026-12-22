// Renders the feature graphics of the Google Play listing, 1024 × 500, from
// their pages, which use the design system: run it from the repository root,
// after lslt/wear-os/store/watches.py and pnpm install.
// Usage: node lslt/wear-os/store/feature-graphic.mjs
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

// Playwright as installed on the machine, or by NODE_PATH for a global one.
const { chromium } = createRequire(import.meta.url)('playwright');

const store = fileURLToPath(new URL('.', import.meta.url));
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1200, height: 600 } });
for (const lang of ['en', 'fr']) {
  await page.goto(new URL(`feature-graphic-${lang}.html`, import.meta.url).href);
  // The design system's fonts load when used: load them all before the screenshot
  await page.evaluate(() => Promise.all([...document.fonts].map(font => font.load())));
  await page.evaluate(() => document.fonts.ready);
  await page.locator('.feature-graphic').screenshot({ path: `${store}feature-graphic-${lang}.png` });
}
await browser.close();
