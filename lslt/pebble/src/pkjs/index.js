const clay = require('./clay');
const complications = require('./complications');
const settings = require('./settings');

// The settings page: the watch face's own (src/config.html), in a Pebble app
// that opens it, or Clay's in one that doesn't
Pebble.addEventListener('configmessage', settings.onMessage);
Pebble.addEventListener('showConfiguration', clay.open);
Pebble.addEventListener('webviewclosed', clay.closed);

// The Pebble complications, which the phone reads and sends to the watch
Pebble.addEventListener('ready', function () {
  complications.start();
});

Pebble.addEventListener('appmessage', function (event) {
  const payload = event.payload || {};
  if (payload.COMP_SLOTS !== undefined) complications.onSlots(payload.COMP_SLOTS);
});
