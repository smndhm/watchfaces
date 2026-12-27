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
    rounded: 'Colors are rounded to the 64 the watch shows.',
    blackAndWhite: 'This watch shows LSLT in black and white.',
    infos: 'Infos',
    where: 'Pebble complications are chosen in Settings, Plugins, Complications.',
    top: 'Above the time',
    bottom: 'Below the time',
    none: 'No reading for now',
    save: 'Save',
    saving: 'Saving…',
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
    rounded: 'Les couleurs sont arrondies aux 64 que la montre affiche.',
    blackAndWhite: 'Cette montre affiche LSLT en noir et blanc.',
    infos: 'Infos',
    where: 'Les complications Pebble se choisissent dans Réglages, Plugins, Complications.',
    top: "Au-dessus de l'heure",
    bottom: "Au-dessous de l'heure",
    none: 'Aucune donnée pour l’instant',
    save: 'Enregistrer',
    saving: 'Enregistrement…',
    saved: 'Enregistré.',
    failed: 'La montre n’a pas reçu les réglages. Réessayez.',
  },
};

const LEVELS = [0x00, 0x55, 0xaa, 0xff];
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

function toHex(value) {
  return '#' + value.toString(16).padStart(6, '0');
}

function fromHex(hex) {
  return parseInt(hex.slice(1), 16);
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
  const background = fromHex(byId('background').value);
  const digits = fromHex(byId('digits').value);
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

function showStatus(message, error) {
  const status = byId('status');
  status.textContent = message;
  status.classList.toggle('config__status--error', Boolean(error));
}

function show(loaded) {
  state = loaded;
  text = TEXT[state.language] || TEXT.en;
  showTexts();

  byId('colors').hidden = !state.color;
  byId('blackAndWhite').hidden = state.color;
  if (state.color) {
    showPresets();
    byId('background').value = toHex(state.settings.background);
    byId('digits').value = toHex(state.settings.digits);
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
    byId('background').value = toHex(preset.background);
    byId('digits').value = toHex(preset.digits);
  });
  ['background', 'digits'].forEach(function (id) {
    byId(id).addEventListener('change', function (event) {
      event.target.value = toHex(pebbleColor(fromHex(event.target.value)));
      byId('preset').value = matchingPreset();
    });
  });
  ['top', 'bottom'].forEach(function (id) {
    byId(id).addEventListener('change', showReadings);
  });
  byId('form').addEventListener('submit', function (event) {
    event.preventDefault();
    showStatus(text.saving);
    const settings = {
      background: pebbleColor(fromHex(byId('background').value)),
      digits: pebbleColor(fromHex(byId('digits').value)),
      top: byId('top').checked,
      bottom: byId('bottom').checked,
    };
    Pebble.sendMessage('pkjs', { type: 'save', settings: settings }).then(
      function (result) {
        if (result && result.saved) showStatus(text.saved);
        else showStatus(text.failed, true);
      },
      function () {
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
