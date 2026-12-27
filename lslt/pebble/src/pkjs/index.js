const Clay = require('@rebble/clay');
const presets = require('./presets');
const complications = require('./complications');

const TEXT = {
  en: {
    colors: 'Colors',
    preset: 'Preset',
    custom: 'Custom',
    background: 'Background',
    digits: 'Digits',
    blackAndWhite: 'This watch shows LSLT in black and white.',
    infos: 'Infos',
    top: 'Above the time',
    bottom: 'Below the time',
    none: 'Nothing',
    date: 'Date',
    steps: 'Steps',
    battery: 'Battery',
    complication: 'Pebble complication',
    complicationAbove: 'Above the time',
    complicationBelow: 'Below the time',
    complicationNone: 'no reading for now',
    complicationWhere: 'To choose the Pebble complications and their order: Pebble app, Settings, Plugins, Complications.',
    save: 'Save',
  },
  fr: {
    colors: 'Couleurs',
    preset: 'Préréglage',
    custom: 'Personnalisé',
    background: 'Fond',
    digits: 'Chiffres',
    blackAndWhite: 'Cette montre affiche LSLT en noir et blanc.',
    infos: 'Infos',
    top: "Au-dessus de l'heure",
    bottom: "Au-dessous de l'heure",
    none: 'Rien',
    date: 'Date',
    steps: 'Pas',
    battery: 'Batterie',
    complication: 'Complication Pebble',
    complicationAbove: "Au-dessus de l'heure",
    complicationBelow: "Au-dessous de l'heure",
    complicationNone: 'aucune donnée pour l’instant',
    complicationWhere: 'Pour choisir les complications Pebble et leur ordre : app Pebble, Réglages, Plugins, Complications.',
    save: 'Enregistrer',
  },
};

// The infos an emplacement can show, as the watch numbers them: nothing, the
// date, the steps, the battery, a Pebble complication. Aplite counts no steps,
// and a Pebble app without plugins has no complications.
function infoOptions(text, platform) {
  return [
    { label: text.none, value: '0' },
    { label: text.date, value: '1' },
    { label: text.steps, value: '2' },
    { label: text.battery, value: '3' },
    { label: text.complication, value: '4' },
  ].filter(function (option) {
    if (option.value === '2' && platform === 'aplite') return false;
    if (option.value === '4' && !complications.available()) return false;
    return true;
  });
}

// The settings page, in the watch's language. Color watches get the presets
// and two color pickers, which the watch reads; black and white ones a note.
// Then the two infos, above and below the time.
function config(language, platform) {
  const text = TEXT[language];
  return [
    { type: 'heading', defaultValue: 'LSLT' },
    {
      type: 'section',
      capabilities: ['COLOR'],
      items: [
        { type: 'heading', defaultValue: text.colors },
        {
          type: 'select',
          id: 'preset',
          label: text.preset,
          defaultValue: '0',
          options: presets
            .map(function (preset, index) {
              return { label: preset[language], value: String(index) };
            })
            .concat({ label: text.custom, value: 'custom' }),
        },
        {
          type: 'color',
          messageKey: 'BGCOLOR',
          label: text.background,
          allowGray: false,
          defaultValue: '000000',
        },
        {
          type: 'color',
          messageKey: 'FGCOLOR',
          label: text.digits,
          allowGray: false,
          defaultValue: 'ffffff',
        },
      ],
    },
    {
      type: 'section',
      capabilities: ['BW'],
      items: [{ type: 'text', defaultValue: text.blackAndWhite }],
    },
    {
      type: 'section',
      items: [
        { type: 'heading', defaultValue: text.infos },
        {
          type: 'select',
          messageKey: 'TOP_INFO',
          label: text.top,
          defaultValue: '0',
          options: infoOptions(text, platform),
        },
        {
          type: 'select',
          messageKey: 'BOTTOM_INFO',
          label: text.bottom,
          defaultValue: '0',
          options: infoOptions(text, platform),
        },
        // Which Pebble complication each slot shows, and where to change them:
        // filled in by the page, shown when a slot shows one
        { type: 'text', id: 'complications', defaultValue: '' },
      ],
    },
    { type: 'submit', defaultValue: text.save },
  ];
}

// Runs in the settings page, where it only knows the presets' colors through
// userData: a preset sets the two colors, and changing a color makes them
// custom. The page opens on the preset of the saved colors, or on custom.
function linkPresetAndColors() {
  const clayConfig = this;
  // Under the infos, which Pebble complication each slot set to one shows,
  // the first readable reading in the first, the next in the other, as the
  // phone sends them, and where to change them. Everything it uses is in
  // here: Clay sends this function to the page as its text.
  function showComplications() {
    const item = clayConfig.getItemById('complications');
    const top = clayConfig.getItemByMessageKey('TOP_INFO');
    const bottom = clayConfig.getItemByMessageKey('BOTTOM_INFO');
    const data = clayConfig.meta.userData.complications;
    if (!item || !top || !bottom || !data) return;

    // oxlint-disable-next-line unicorn/consistent-function-scoping -- the page only gets this function's text
    function escape(value) {
      return String(value).replace(/[&<>"]/g, function (character) {
        return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[character];
      });
    }

    function update() {
      const slots = [
        { select: top, name: data.above },
        { select: bottom, name: data.below },
      ];
      const lines = [];
      let next = 0;
      slots.forEach(function (slot) {
        if (slot.select.get() !== '4') return;
        const reading = data.readings[next++];
        const shown = reading ? escape(reading.label) + ' (' + escape(reading.text) + ')' : escape(data.none);
        lines.push(escape(slot.name) + escape(data.separator) + shown);
      });
      if (!lines.length) {
        item.hide();
        return;
      }
      item.set(lines.join('<br>') + '<div class="description">' + escape(data.where) + '</div>');
      item.show();
    }

    top.on('change', update);
    bottom.on('change', update);
    update();
  }

  clayConfig.on(clayConfig.EVENTS.AFTER_BUILD, function () {
    showComplications();
    const preset = clayConfig.getItemById('preset');
    const background = clayConfig.getItemByMessageKey('BGCOLOR');
    const digits = clayConfig.getItemByMessageKey('FGCOLOR');
    if (!preset || !background || !digits) return;
    const colors = clayConfig.meta.userData.colors;
    let applying = false;

    function matchingPreset() {
      for (let index = 0; index < colors.length; index++) {
        if (colors[index][0] === background.get() && colors[index][1] === digits.get()) {
          return String(index);
        }
      }
      return 'custom';
    }

    preset.set(matchingPreset());
    preset.on('change', function () {
      const chosen = colors[preset.get()];
      if (!chosen) return;
      applying = true;
      background.set(chosen[0]);
      digits.set(chosen[1]);
      applying = false;
    });
    function followColors() {
      if (!applying) preset.set(matchingPreset());
    }
    background.on('change', followColors);
    digits.on('change', followColors);
  });
}

const clay = new Clay(config('en', null), linkPresetAndColors, {
  autoHandleEvents: false,
});

Pebble.addEventListener('showConfiguration', function () {
  const watch = Pebble.getActiveWatchInfo ? Pebble.getActiveWatchInfo() : null;
  const language = watch && watch.language.startsWith('fr') ? 'fr' : 'en';
  const text = TEXT[language];
  clay.config = config(language, watch ? watch.platform : null);
  // What Clay sets itself when it handles the events, and the presets' colors
  // for the page: the watch tells which items its capabilities show.
  clay.meta = {
    activeWatchInfo: watch,
    accountToken: Pebble.getAccountToken(),
    watchToken: Pebble.getWatchToken(),
    userData: {
      colors: presets.map(function (preset) {
        return [preset.background, preset.digits];
      }),
      complications: complications.available()
        ? {
            readings: complications.readable(),
            above: text.complicationAbove,
            below: text.complicationBelow,
            none: text.complicationNone,
            where: text.complicationWhere,
            separator: language === 'fr' ? ' : ' : ': ',
          }
        : null,
    },
  };
  Pebble.openURL(clay.generateUrl());
});

Pebble.addEventListener('webviewclosed', function (event) {
  // No response when the page is closed without saving.
  if (!event.response) return;
  Pebble.sendAppMessage(clay.getSettings(event.response));
});

// The Pebble complications, which the phone reads and sends to the watch
Pebble.addEventListener('ready', function () {
  complications.start();
});

Pebble.addEventListener('appmessage', function (event) {
  const payload = event.payload || {};
  if (payload.COMP_SLOTS !== undefined) complications.onSlots(payload.COMP_SLOTS);
});
