#!/usr/bin/env node
// Builds LSLT's Pebble settings page, src/config.html, from config/page.html,
// page.css and page.js, lslt/pebble/on-screen-colors.json and @dume/ds's
// stylesheet.
//
// Usage: node lslt/pebble/config/build.mjs [--check]
//
// The Pebble app opens the page from the pbw as a data: URL, where it can
// load nothing: the design system's stylesheet goes in the page, with its
// heading font as a data: URL, in its Latin face only, the one French and
// English need. The other fonts are left out: Instrument Sans is only for
// print, the latin-ext faces for other languages. The page is committed, as
// the Pebble workflows don't install the repository's packages.
//
// --check only compares src/config.html with what would be written, for CI.

import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const output = join(here, '..', 'src', 'config.html');
const ds = dirname(createRequire(import.meta.url).resolve('@dume/ds/styles.css'));

/** The design system's stylesheet, its font faces kept only for the Latin heading font, inlined. */
function designSystem() {
  const css = readFileSync(join(ds, 'styles.css'), 'utf8');
  return css.replace(/@font-face\s*{[^}]*}\s*/g, function (face) {
    const url = /url\("([^"]+)"\)/.exec(face)[1];
    if (!url.startsWith('fonts/bricolage-grotesque-latin-wght')) return '';
    const font = readFileSync(join(ds, url)).toString('base64');
    return face.replace(/url\("[^"]+"\)/, `url("data:font/woff2;base64,${font}")`);
  });
}

function page() {
  const html = readFileSync(join(here, 'page.html'), 'utf8');
  const css = readFileSync(join(here, 'page.css'), 'utf8');
  // The colors as a Pebble's screen shows them, by their codes, for the swatches
  const colors = JSON.parse(readFileSync(join(here, '..', 'on-screen-colors.json'), 'utf8')).colors;
  const onScreen = Object.fromEntries(Object.entries(colors).map(([code, shown]) => [parseInt(code.slice(1), 16), parseInt(shown.slice(1), 16)]));
  const js = `const ON_SCREEN = ${JSON.stringify(onScreen)};\n` + readFileSync(join(here, 'page.js'), 'utf8');
  const notice = '<!-- Built by lslt/pebble/config/build.mjs from config/page.html, page.css and page.js: do not edit. -->';
  return html
    .replace('<!doctype html>', () => '<!doctype html>\n' + notice)
    .replace('<!-- styles -->', () => `<style>\n${designSystem()}\n</style>\n    <style>\n${css}</style>`)
    .replace('<!-- script -->', () => `<script>\n${js}</script>`);
}

const built = page();
if (process.argv.includes('--check')) {
  let current = '';
  try {
    current = readFileSync(output, 'utf8');
  } catch {
    // Not built yet
  }
  if (current !== built) {
    console.error('lslt/pebble/src/config.html is out of date: run node lslt/pebble/config/build.mjs');
    process.exit(1);
  }
} else {
  writeFileSync(output, built);
  console.log(`wrote ${output} (${built.length} characters)`);
}
