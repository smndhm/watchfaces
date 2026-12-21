const Clay = require('@rebble/clay');
const presets = require('./presets');

const TEXT = {
  en: {
    colors: 'Colors',
    preset: 'Preset',
    blackAndWhite: 'This watch shows LSLT in black and white.',
    save: 'Save'
  },
  fr: {
    colors: 'Couleurs',
    preset: 'Préréglage',
    blackAndWhite: 'Cette montre affiche LSLT en noir et blanc.',
    save: 'Enregistrer'
  }
};

// The settings page, in the watch's language: a list of the presets on color
// watches, the colors they show on black and white ones.
function config(language) {
  const text = TEXT[language];
  return [
    { type: 'heading', defaultValue: 'LSLT' },
    {
      type: 'section',
      items: [
        { type: 'heading', defaultValue: text.colors },
        {
          type: 'select',
          messageKey: 'PRESET',
          label: text.preset,
          defaultValue: '0',
          capabilities: ['COLOR'],
          options: presets.map(function (name, index) {
            return { label: name[language], value: String(index) };
          })
        },
        {
          type: 'text',
          defaultValue: text.blackAndWhite,
          capabilities: ['BW']
        }
      ]
    },
    { type: 'submit', defaultValue: text.save }
  ];
}

const clay = new Clay(config('en'), null, { autoHandleEvents: false });

Pebble.addEventListener('showConfiguration', function () {
  const watch = Pebble.getActiveWatchInfo ? Pebble.getActiveWatchInfo() : null;
  clay.config = config(watch && /^fr/.test(watch.language) ? 'fr' : 'en');
  // What Clay sets itself when it handles the events: the watch tells which
  // items its capabilities show.
  clay.meta = {
    activeWatchInfo: watch,
    accountToken: Pebble.getAccountToken(),
    watchToken: Pebble.getWatchToken(),
    userData: {}
  };
  Pebble.openURL(clay.generateUrl());
});

Pebble.addEventListener('webviewclosed', function (event) {
  // No response when the page is closed without saving.
  if (!event.response) return;
  const settings = clay.getSettings(event.response);
  // A select gives its value as text: the watch reads a number.
  Object.keys(settings).forEach(function (key) {
    if (typeof settings[key] === 'string') {
      settings[key] = parseInt(settings[key], 10);
    }
  });
  Pebble.sendAppMessage(settings);
});
