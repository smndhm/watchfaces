// Clay's settings page, for a Pebble app that doesn't open the watch face's
// own page (src/config.html): one older than 2.0.0, or Rebble's. Without
// plugins, it has no Pebble complications: it only sets the colors.

const Clay = require('@rebble/clay');
const presets = require('./presets');

const TEXT = {
  en: {
    colors: 'Colors',
    preset: 'Preset',
    custom: 'Custom',
    background: 'Background',
    digits: 'Digits',
    blackAndWhite: 'This watch shows LSLT in black and white.',
    save: 'Save',
  },
  fr: {
    colors: 'Couleurs',
    preset: 'Préréglage',
    custom: 'Personnalisé',
    background: 'Fond',
    digits: 'Chiffres',
    blackAndWhite: 'Cette montre affiche LSLT en noir et blanc.',
    save: 'Enregistrer',
  },
};

// The settings page, in the watch's language. Color watches get the presets
// and two color pickers, which the watch reads; black and white ones a note.
function config(language) {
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
    { type: 'submit', defaultValue: text.save },
  ];
}

// Runs in the settings page, where it only knows the presets' colors through
// userData: a preset sets the two colors, and changing a color makes them
// custom. The page opens on the preset of the saved colors, or on custom.
function linkPresetAndColors() {
  const clayConfig = this;
  clayConfig.on(clayConfig.EVENTS.AFTER_BUILD, function () {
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

const clay = new Clay(config('en'), linkPresetAndColors, {
  autoHandleEvents: false,
});

function open() {
  const watch = Pebble.getActiveWatchInfo ? Pebble.getActiveWatchInfo() : null;
  clay.config = config(watch && watch.language.startsWith('fr') ? 'fr' : 'en');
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
    },
  };
  Pebble.openURL(clay.generateUrl());
}

function closed(event) {
  // No response when the page is closed without saving.
  if (!event.response) return;
  Pebble.sendAppMessage(clay.getSettings(event.response));
}

module.exports = { open: open, closed: closed };
