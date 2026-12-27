// The watch face's settings, for its settings page (src/config.html), which a
// Pebble app with plugins opens from the pbw and which talks to this script
// with 'configmessage' events. They're kept where Clay keeps them, in
// localStorage's 'clay-settings', so that Clay's page in an older Pebble app
// opens on them too.

const presets = require('./presets');
const complications = require('./complications');

const STORAGE = 'clay-settings';
const BLACK_AND_WHITE = ['aplite', 'diorite', 'flint'];
// The infos as the watch numbers them
const INFO_NONE = 0;
const INFO_COMPLICATION = 4;

function stored() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE)) || {};
  } catch (error) {
    // The SDK's webpack needs the binding
    console.log('[LSLT settings] ' + error);
    return {};
  }
}

/** A color as Clay or this script keeps it: a number, or a hex text. */
function colorOf(value, fallback) {
  const color = typeof value === 'string' ? parseInt(value.replace('#', ''), 16) : value;
  return Number.isInteger(color) && color >= 0 && color <= 0xffffff ? color : fallback;
}

/** Whether a kept info shows a Pebble complication: Clay's switch, or the watch's number. */
function showsComplication(value) {
  return value === true || Number(value) === INFO_COMPLICATION;
}

function watchInfo() {
  return Pebble.getActiveWatchInfo ? Pebble.getActiveWatchInfo() : null;
}

/** What the page shows: the settings, the presets, the watch's language and whether it shows colors, and the complications' readings. */
function load() {
  const watch = watchInfo();
  const kept = stored();
  const available = complications.available();
  return {
    language: watch && watch.language && watch.language.startsWith('fr') ? 'fr' : 'en',
    color: !(watch && BLACK_AND_WHITE.indexOf(watch.platform) !== -1),
    presets: presets,
    settings: {
      background: colorOf(kept.BGCOLOR, 0x000000),
      digits: colorOf(kept.FGCOLOR, 0xffffff),
      top: showsComplication(kept.TOP_INFO),
      bottom: showsComplication(kept.BOTTOM_INFO),
    },
    complications: available,
    readings: available ? complications.readable() : [],
  };
}

/** Sends the page's settings to the watch, keeps them once it has them, and answers whether it did. */
function save(settings, respond) {
  const kept = stored();
  const message = {};
  if (load().color) {
    message.BGCOLOR = colorOf(settings.background, colorOf(kept.BGCOLOR, 0x000000));
    message.FGCOLOR = colorOf(settings.digits, colorOf(kept.FGCOLOR, 0xffffff));
  }
  // An info changes only with its switch: a date, steps or battery saved by
  // an earlier version stays until it is turned on
  [
    ['top', 'TOP_INFO'],
    ['bottom', 'BOTTOM_INFO'],
  ].forEach(function (pair) {
    const on = Boolean(settings[pair[0]]);
    if (on !== showsComplication(kept[pair[1]])) message[pair[1]] = on ? INFO_COMPLICATION : INFO_NONE;
  });
  Pebble.sendAppMessage(
    message,
    function () {
      Object.keys(message).forEach(function (key) {
        kept[key] = message[key];
      });
      localStorage.setItem(STORAGE, JSON.stringify(kept));
      respond({ saved: true });
    },
    function () {
      respond({ saved: false });
    }
  );
}

function onMessage(event) {
  const message = typeof event.data === 'string' ? JSON.parse(event.data) : event.data;
  if (message && message.type === 'load') event.respond(load());
  else if (message && message.type === 'save') save(message.settings || {}, event.respond);
  else event.respond({ error: 'unknown message' });
}

module.exports = { onMessage: onMessage, load: load, save: save };
