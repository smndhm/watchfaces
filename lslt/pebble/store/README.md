# Pebble store

The marketing banner of LSLT's listing on the Pebble appstore, `banner.png` (720 × 320), to upload in
the Core Devices dashboard: its tagline, **Watch the hour grow bold**, is the one of the Google Play
listing ([`../../wear-os/store/listing.md`](../../wear-os/store/listing.md#tagline)), beside the
original Pebble, the Pebble Time and the Pebble Time Round, their digits from the thinnest to the
boldest: 00:00, 12:34, 23:59.

- `watches.py` puts the screenshots in CloudPebble's pictures of the watches (MIT License,
  github.com/pebble/cloudpebble), as `watch-*.png`.
- `banner.mjs` renders `banner.html`, laid out with the design system, as `banner.png`, and
  `story.html` as `story.png` (1080 × 1920), the story of the release: the title as wide as the
  tagline, above the three watches down a diagonal, `story-watch-*.png`.
- `screenshots/config.json` lists the banner's own screenshots, which the Pebble workflow takes in
  the emulator and shows in its log: 00:00 on the original Pebble, 12:34 in color on the Pebble
  Time.
