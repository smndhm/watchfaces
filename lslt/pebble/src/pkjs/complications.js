// The Pebble complications: the readings the user picked in the Pebble app
// (Settings, Plugins, Complications), which installed plugins provide. The
// watch says which of its two slots show one; the first readable reading goes
// to the first of them, the next one to the other. Only their short text is
// shown: a reading without one, in error or without permission is skipped.
// Each slot's text goes to the watch only when it changes, with the time it
// expires, so that the watch clears it even with the phone gone.

const SLOTS = [
  { text: 'COMP_TOP_TEXT', expires: 'COMP_TOP_EXPIRES' },
  { text: 'COMP_BOTTOM_TEXT', expires: 'COMP_BOTTOM_EXPIRES' },
];

// Which slots show a complication, as the watch tells: bit 0 above the time,
// bit 1 below
let slotMask = 0;
// The user's readings, in their order, each { key, category, item, index, property }
let readings = [];
// What each reading says: { text, validUntilMs } or null, by its key
const values = {};
let subscriptions = [];
// What was last sent for each slot, to send only what changes
const sent = [null, null];
let expiryTimer = null;

function log(message) {
  console.log('[LSLT complications] ' + message);
}

/** Whether this Pebble app has plugins: older ones do not. */
function available() {
  return typeof Pebble.subscribeToSource === 'function';
}

function textOf(payloads) {
  return payloads && payloads.shortText && payloads.shortText.text ? payloads.shortText.text : '';
}

function fresh(value, now) {
  return value && value.text && (!value.validUntilMs || value.validUntilMs > now);
}

/** The texts for the two slots: the readable readings, in the user's order. */
function assign(now) {
  const readable = readings.filter(function (reading) {
    return fresh(values[reading.key], now);
  });
  const texts = [null, null];
  let next = 0;
  for (let slot = 0; slot < SLOTS.length; slot++) {
    if (!(slotMask & (1 << slot))) continue;
    texts[slot] = readable[next] ? values[readable[next].key] : null;
    next++;
  }
  return texts;
}

function send(message) {
  Pebble.sendAppMessage(
    message,
    function () {},
    function (error) {
      log('sendAppMessage failed: ' + JSON.stringify(error));
    }
  );
}

/** Sends each slot's text, if it changed, and wakes up when one expires. */
function update() {
  const now = Date.now();
  const texts = assign(now);
  let soonest = null;
  for (let slot = 0; slot < SLOTS.length; slot++) {
    const value = texts[slot];
    const text = value ? value.text : '';
    const expires = value && value.validUntilMs ? Math.floor(value.validUntilMs / 1000) : 0;
    if (value && value.validUntilMs && (soonest === null || value.validUntilMs < soonest)) {
      soonest = value.validUntilMs;
    }
    const last = sent[slot];
    if (last && last.text === text && last.expires === expires) continue;
    sent[slot] = { text: text, expires: expires };
    const message = {};
    message[SLOTS[slot].expires] = expires;
    message[SLOTS[slot].text] = text;
    send(message);
  }
  if (expiryTimer) clearTimeout(expiryTimer);
  expiryTimer = soonest ? setTimeout(update, Math.max(1000, soonest - now + 500)) : null;
}

function subscribeReadings() {
  subscriptions.forEach(function (subscription) {
    subscription.unsubscribe();
  });
  subscriptions = [];
  readings.forEach(function (reading) {
    values[reading.key] = null;
    try {
      subscriptions.push(
        Pebble.subscribeToSource({
          category: reading.category,
          item: reading.item,
          properties: [reading.property],
          onData: function (envelope) {
            const instance = (envelope.instances || [])[reading.index];
            const payloads = instance && instance.properties && instance.properties[reading.property];
            const text = textOf(payloads);
            values[reading.key] = text ? { text: text, validUntilMs: envelope.validUntilMs || null } : null;
            update();
          },
          onError: function (error) {
            // A permission refused, or a plugin gone: the next reading takes the slot
            log(reading.key + ': ' + (error && error.code));
            values[reading.key] = null;
            update();
          },
        })
      );
    } catch (error) {
      log(reading.key + ': ' + error);
    }
  });
  update();
}

function onPreferred(envelope) {
  readings = (envelope.instances || []).map(function (instance) {
    const p = instance.properties || {};
    const reading = {
      category: textOf(p.category),
      item: textOf(p.item),
      index: p.index && p.index.numericValue ? p.index.numericValue.value : 0,
      property: textOf(p.property),
    };
    reading.key = [reading.category, reading.item, reading.index, reading.property].join('/');
    return reading;
  });
  subscribeReadings();
}

/** Asks the watch which slots show a complication, as a restarted JS does not know. */
function hello(retries) {
  Pebble.sendAppMessage(
    { COMP_HELLO: 1 },
    function () {},
    function () {
      if (retries === 0) return;
      setTimeout(function () {
        hello(retries === undefined ? 2 : retries - 1);
      }, 1000);
    }
  );
}

function start() {
  if (!available()) return;
  hello();
  try {
    Pebble.subscribeToSource({
      category: 'preferences',
      item: 'complications',
      onData: onPreferred,
      onError: function (error) {
        log('preferences/complications: ' + (error && error.code));
      },
    });
  } catch (error) {
    log('preferences/complications: ' + error);
  }
}

/** The slots that show a complication, from the watch. */
function onSlots(mask) {
  // Without plugins, nothing to send: the slots stay empty on the watch
  if (!available() || mask === slotMask) return;
  slotMask = mask;
  // A slot that no longer shows one is cleared on the watch by its setting
  sent[0] = sent[1] = null;
  update();
}

/**
 * The readings that have a text now, in the user's order, for the settings
 * page to say which one each slot shows: { label, text }, the label being the
 * reading's property as a title (Temperature, Battery level).
 */
function readableReadings() {
  const now = Date.now();
  return readings
    .filter(function (reading) {
      return fresh(values[reading.key], now);
    })
    .map(function (reading) {
      const words = reading.property
        .replace(/[_-]+/g, ' ')
        .replace(/([a-z])([A-Z])/g, '$1 $2')
        .toLowerCase();
      return { label: words.charAt(0).toUpperCase() + words.slice(1), text: values[reading.key].text };
    });
}

module.exports = { available: available, start: start, onSlots: onSlots, readable: readableReadings };
