// Renders the marketing banner of the Pebble appstore listing, 720 × 320, from
// its page, which uses the design system: run it from the repository root,
// after pnpm install.
// Usage: node lslt/pebble/store/banner.mjs
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

// Playwright as installed on the machine, or by NODE_PATH for a global one.
const { chromium } = createRequire(import.meta.url)('playwright');

const store = fileURLToPath(new URL('.', import.meta.url));
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 800, height: 400 } });
await page.goto(new URL('banner.html', import.meta.url).href);
// The design system's fonts load when used: load them all before the screenshot
await page.evaluate(() => Promise.all([...document.fonts].map(font => font.load())));
await page.evaluate(() => document.fonts.ready);
await page.locator('.banner').screenshot({ path: `${store}banner.png` });
await browser.close();
