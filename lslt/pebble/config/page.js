// LSLT's settings page, which the Pebble app opens from the watch face's pbw.
// It talks to the watch face's JavaScript ('pkjs') with Pebble.sendMessage:
// 'load' answers with the settings, the presets, the watch's language and
// whether it shows colors, and the Pebble complications each info would show;
// 'save' sends the settings to the watch, and answers once it has them.

const TEXT = {
  en: {
    title: 'LSLT settings',
    colors: 'Colors',
    preset: 'Preset',
    custom: 'Custom',
    background: 'Background',
    digits: 'Digits',
    blackAndWhite: 'This watch shows LSLT in black and white.',
    infos: 'Infos',
    where: 'Pebble complications are chosen in Settings, Plugins, Complications.',
    top: 'Above the time',
    bottom: 'Below the time',
    none: 'No reading for now',
    save: 'Save',
    close: 'Close',
    saved: 'Saved.',
    failed: 'The watch did not get the settings. Try again.',
  },
  fr: {
    title: 'Réglages de LSLT',
    colors: 'Couleurs',
    preset: 'Préréglage',
    custom: 'Personnalisé',
    background: 'Fond',
    digits: 'Chiffres',
    blackAndWhite: 'Cette montre affiche LSLT en noir et blanc.',
    infos: 'Infos',
    where: 'Les complications Pebble se choisissent dans Réglages, Plugins, Complications.',
    top: "Au-dessus de l'heure",
    bottom: "Au-dessous de l'heure",
    none: 'Aucune donnée pour l’instant',
    save: 'Enregistrer',
    close: 'Fermer',
    saved: 'Enregistré.',
    failed: 'La montre n’a pas reçu les réglages. Réessayez.',
  },
};

const LEVELS = [0x00, 0x55, 0xaa, 0xff];
// Each of a Pebble's 64 colors as its screen shows it, duller than its code:
// ON_SCREEN, which config/build.mjs writes before this script from
// lslt/pebble/on-screen-colors.json. The swatches show it; the watch gets the
// color's code.
let text = TEXT.en;
let state = null;

function byId(id) {
  return document.getElementById(id);
}

/** The Pebble color closest to a color: each channel to the nearest of its 4 levels. */
function pebbleColor(value) {
  let color = 0;
  for (let shift = 16; shift >= 0; shift -= 8) {
    const channel = (value >> shift) & 0xff;
    let nearest = LEVELS[0];
    LEVELS.forEach(function (level) {
      if (Math.abs(level - channel) < Math.abs(nearest - channel)) nearest = level;
    });
    color |= nearest << shift;
  }
  return color;
}

/** A color as a Pebble's screen shows it. */
function onScreen(color) {
  // oxlint-disable-next-line no-undef -- written by config/build.mjs
  return ON_SCREEN[color] === undefined ? color : ON_SCREEN[color];
}

function toHex(value) {
  return '#' + value.toString(16).padStart(6, '0').toUpperCase();
}

/** A color's place in the palette: grays first, then by hue, then lightness. */
function colorOrder(color) {
  const r = (color >> 16) & 0xff;
  const g = (color >> 8) & 0xff;
  const b = color & 0xff;
  const max = Math.max(r, g, b);
  const min = Math.min(r, g, b);
  if (max === min) return [-1, max];
  let hue;
  if (max === r) hue = ((g - b) / (max - min) + 6) % 6;
  else if (max === g) hue = (b - r) / (max - min) + 2;
  else hue = (r - g) / (max - min) + 4;
  return [hue, max + min];
}

/** The 64 colors of a Pebble, grays first, then by hue and lightness. */
function palette() {
  const colors = [];
  LEVELS.forEach(function (red) {
    LEVELS.forEach(function (green) {
      LEVELS.forEach(function (blue) {
        colors.push((red << 16) | (green << 8) | blue);
      });
    });
  });
  return colors.toSorted(function (a, b) {
    const oa = colorOrder(a);
    const ob = colorOrder(b);
    return oa[0] - ob[0] || oa[1] - ob[1];
  });
}

/** A palette's 64 colors, as radio buttons, each a swatch named by its hex code. */
function showPalette(id) {
  const fieldset = byId(id);
  palette().forEach(function (color) {
    const input = document.createElement('input');
    input.type = 'radio';
    input.name = id;
    input.value = String(color);
    input.id = id + '-' + color;
    input.className = 'config__swatch-input ds-u-visually-hidden';
    const label = document.createElement('label');
    label.htmlFor = input.id;
    label.className = 'config__swatch';
    label.style.setProperty('--config-swatch', toHex(onScreen(color)));
    const name = document.createElement('span');
    name.className = 'ds-u-visually-hidden';
    name.textContent = toHex(color);
    label.append(name);
    fieldset.append(input, label);
  });
}

/** The color a palette has chosen. */
function colorOf(id) {
  const checked = document.querySelector('input[name="' + id + '"]:checked');
  return checked ? Number(checked.value) : 0;
}

/** Chooses a color in a palette, and shows it in its summary. */
function choose(id, color) {
  const value = pebbleColor(color);
  const input = byId(id + '-' + value);
  if (input) input.checked = true;
  showCurrent(id);
}

function showCurrent(id) {
  const current = byId(id + '-current');
  current.style.setProperty('--config-swatch', toHex(onScreen(colorOf(id))));
  current.textContent = toHex(colorOf(id));
}

function showTexts() {
  document.documentElement.lang = state.language;
  document.title = text.title;
  byId('title').textContent = text.title;
  document.querySelectorAll('[data-text]').forEach(function (element) {
    element.textContent = text[element.dataset.text];
  });
}

function showPresets() {
  const select = byId('preset');
  state.presets.forEach(function (preset, index) {
    select.append(new Option(preset[state.language], String(index)));
  });
  select.append(new Option(text.custom, 'custom'));
}

/** The preset of the colors chosen, or custom. */
function matchingPreset() {
  const background = colorOf('background');
  const digits = colorOf('digits');
  const index = state.presets.findIndex(function (preset) {
    return preset.background === background && preset.digits === digits;
  });
  return index === -1 ? 'custom' : String(index);
}

/** Under each info that is on, the Pebble complication it shows: the first readable reading for the first, the next for the other. */
function showReadings() {
  let next = 0;
  ['top', 'bottom'].forEach(function (slot) {
    const description = byId(slot + '-reading');
    if (!byId(slot).checked) {
      description.hidden = true;
      return;
    }
    const reading = state.readings[next++];
    description.firstElementChild.textContent = reading ? reading.label + ' (' + reading.text + ')' : text.none;
    description.hidden = false;
  });
}

// The time between showing the alert and its text, for screen readers to
// notice its status region first, as the design system's alert does
const ANNOUNCE_DELAY = 100;

/** The alert under the button: what saving did, an error in the danger color. */
function showStatus(message, error) {
  const alert = byId('alert');
  const status = byId('status');
  status.textContent = '';
  alert.classList.toggle('ds-c-alert--danger', Boolean(error));
  alert.hidden = false;
  setTimeout(function () {
    status.textContent = message;
  }, ANNOUNCE_DELAY);
}

function show(loaded) {
  state = loaded;
  text = TEXT[state.language] || TEXT.en;
  showTexts();

  byId('colors').hidden = !state.color;
  byId('blackAndWhite').hidden = state.color;
  if (state.color) {
    showPresets();
    showPalette('background');
    showPalette('digits');
    choose('background', state.settings.background);
    choose('digits', state.settings.digits);
    byId('preset').value = matchingPreset();
  }

  byId('infos').hidden = !state.complications;
  byId('top').checked = state.settings.top;
  byId('bottom').checked = state.settings.bottom;
  showReadings();
  byId('form').hidden = false;
}

function listen() {
  byId('preset').addEventListener('change', function (event) {
    const preset = state.presets[event.target.value];
    if (!preset) return;
    choose('background', preset.background);
    choose('digits', preset.digits);
  });
  ['background', 'digits'].forEach(function (id) {
    byId(id).addEventListener('change', function () {
      showCurrent(id);
      byId('preset').value = matchingPreset();
    });
  });
  ['top', 'bottom'].forEach(function (id) {
    byId(id).addEventListener('change', showReadings);
  });
  byId('close').setAttribute('aria-label', text.close);
  byId('close').addEventListener('click', function () {
    byId('alert').hidden = true;
  });
  byId('form').addEventListener('submit', function (event) {
    event.preventDefault();
    byId('alert').hidden = true;
    byId('save').disabled = true;
    const settings = {
      background: colorOf('background'),
      digits: colorOf('digits'),
      top: byId('top').checked,
      bottom: byId('bottom').checked,
    };
    Pebble.sendMessage('pkjs', { type: 'save', settings: settings }).then(
      function (result) {
        byId('save').disabled = false;
        if (result && result.saved) showStatus(text.saved);
        else showStatus(text.failed, true);
      },
      function () {
        byId('save').disabled = false;
        showStatus(text.failed, true);
      },
    );
  });
}

let started = false;

function start() {
  if (started) return;
  started = true;
  Pebble.sendMessage('pkjs', { type: 'load' }).then(function (loaded) {
    if (!loaded || loaded.error) return;
    show(loaded);
    listen();
  });
}

// The watch face's JavaScript answers once it has started
Pebble.addEventListener('ready', function (event) {
  if (event.target === 'pkjs') start();
});
