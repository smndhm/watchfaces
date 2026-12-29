# LSLT

A minimalist Pebble/Rebble watchface that animates a custom variable font — digit weight grows smoothly over time.

| Thin                                       | Mid                                       | Bold                                       |
| ------------------------------------------ | ----------------------------------------- | ------------------------------------------ |
| ![](screenshots/basalt/blue/thin.png)      | ![](screenshots/basalt/blue/mid.png)      | ![](screenshots/basalt/blue/bold.png)      |
| ![](screenshots/basalt/christmas/thin.png) | ![](screenshots/basalt/christmas/mid.png) | ![](screenshots/basalt/christmas/bold.png) |

## How it works

Each digit transitions from thin to bold as time progresses:

- **Hour digits** — weight grows from 00 to 59 minutes, resets on the hour
- **Minute digits** — weight grows from 0 to 59 seconds, resets on the minute

## Settings

The settings page is the watch face's own, built with [@dume/ds](https://github.com/smndhm/blu/tree/main/packages/ds) in the Pebble app's colors (its orange, darker in the light theme and lighter in the dark one for a contrast of 4.5:1, and its dark gray), which the Pebble app opens from the pbw (`configPage`). An older Pebble app, or Rebble's, doesn't: it gets Clay's page, with the colors only, as it has no plugins.

- **Preset** — the color presets LSLT shares with its Wear OS version, from `lslt/shared/presets.json`: black and white first, then Christmas and 12 more, and **Custom** last.
- **Background** and **Digits** — a palette each of the 64 colors a color Pebble shows, radio buttons as swatches, in a `details` whose summary shows the color chosen. The swatches show each color as a Pebble's screen does, duller than its code (`on-screen-colors.json`, Clay's sunlight palette); the watch gets the code. A preset sets both, and changing one makes them custom; the page opens on the preset of the saved colors, or on custom.
- **Above the time** and **Below the time** — a checkbox each, off by default: on, it shows a Pebble complication, the next of those chosen in the Pebble app (Settings, Plugins, Complications). Offered with a Pebble app that has plugins; under the Infos heading, a note says where they are chosen, and under each checkbox that is on, the page says which reading it shows, with its current text. Saving sends `4` for one on, `0` for off, as the watch numbers the infos, and only for one that changed: a date, steps or battery saved by an earlier version stays until it is turned on.

The watch receives the two colors (`BGCOLOR`, `FGCOLOR`) and the two infos (`TOP_INFO`, `BOTTOM_INFO`). Black and white watches (aplite, diorite, flint) always show black and white, and the page sends them no colors. The settings page is in French when the watch is, in English otherwise.

### The settings page

`config/page.html`, `page.css` and `page.js` are the page; `node config/build.mjs` builds them into `src/config.html` with the design system's stylesheet and its heading font inside, as the Pebble app opens the page as a `data:` URL, where it can load nothing. `src/config.html` is committed, as the Pebble workflows don't install the repository's packages, and `pnpm test` checks it is up to date. The wscript adds it to the pbw after `pebble build`, which bundles no other file.

The page talks to the watch face's JavaScript (`src/pkjs/settings.js`) with `Pebble.sendMessage('pkjs', …)`, which answers in its `configmessage` event: `load` gives the settings, the presets, the watch's language and whether it shows colors, and the complications' readings; `save` sends the settings to the watch and answers once it has them. The settings are kept in localStorage's `clay-settings`, where Clay's page finds them too.

## Infos

| Date and steps                                      | Steps and battery                                     | Timeline Quick View                            |
| --------------------------------------------------- | ----------------------------------------------------- | ---------------------------------------------- |
| ![](screenshots/infos/basalt/4-date-steps-thin.png) | ![](screenshots/infos/basalt/6-steps-battery-mid.png) | ![](screenshots/infos/basalt/7-quick-view.png) |
| ![](screenshots/infos/chalk/4-date-steps-thin.png)  | ![](screenshots/infos/chalk/6-steps-battery-mid.png)  | ![](screenshots/infos/chalk/7-quick-view.png)  |

| Two Pebble complications                        | A long text                                      | Date and complication                                             |
| ----------------------------------------------- | ------------------------------------------------ | ----------------------------------------------------------------- |
| ![](screenshots/complications/basalt/2-two.png) | ![](screenshots/complications/basalt/3-long.png) | ![](screenshots/complications/basalt/4-date-and-complication.png) |
| ![](screenshots/complications/gabbro/2-two.png) | ![](screenshots/complications/gabbro/3-long.png) | ![](screenshots/complications/gabbro/4-date-and-complication.png) |

The watch face reads and draws them itself, or shows the Pebble complications of the plugins installed in the Pebble app:

The settings no longer offer the date, the steps and the battery, which the plugins can provide as complications; the watch still draws them for a choice saved by an earlier version (`1`, `2`, `3`), until the settings are saved again.

- **Date** — the day, in the watch's language (`strftime`, `%a`), and its number without a zero.
- **Steps** — today's total, from HealthService (the `health` capability), its thousands grouped as the watch's language writes them: `12 345 pas`, `12,345 steps`. Aplite has no health data: the settings do not offer it there, and the watch face shows nothing where the data is unavailable.
- **Battery** — its percent, from the battery state service: `42 %` in French, `42%` in English.
- **Pebble complication** — a reading from the plugins installed in the Pebble app, among those the user picked there (Settings, Plugins, Complications), read by the watch face's JavaScript on the phone (`preferences/complications`, then each source with `Pebble.subscribeToSource`). The first reading with a short text goes to the first slot that shows a complication, the next one to the other; a reading without a short text, in error or whose permission is refused is skipped. The phone sends each slot's text (`COMP_TOP_TEXT`, `COMP_BOTTOM_TEXT`) only when it changes, with the time it expires (`COMP_TOP_EXPIRES`, `COMP_BOTTOM_EXPIRES`, from `validUntilMs`), which the watch checks every minute, so that it clears it even with the phone gone. When its JavaScript starts, it asks the watch which slots show one (`COMP_HELLO`, answered by `COMP_SLOTS`). Without plugins, or without data, the slot stays empty.

Pebble's C library only follows the watch's language for `strftime`: `setlocale` changes `LC_ALL` and `LC_TIME` only, and `localeconv()` groups no digits, so the watch face writes those rules itself.

They are in the digits' color, without a background, in a system font as large as the free space above and below the digits allows: Gothic 14 on 144 × 168 watches, 18 on emery and chalk, 24 on gabbro. On round watches, that space is there already; on rectangular ones, the digits shrink just enough to leave a line above and below them, 17 pixels high (22 on emery), only when an info is shown, the time staying centered. With nothing chosen, the layout is the same as without infos, to the pixel. In Timeline Quick View, the infos are hidden and the time keeps its layout. Their texts are only made again when what they show changes: the date and the steps once a minute, the battery when its state changes; the watch face only subscribes to the services its infos read.

`screenshots/infos/config.json` lists their screenshots, which the Pebble workflow takes with a build counting 12,345 steps (`LSLT_DEMO_STEPS`, for the emulator, which counts none), and shows in its log.

### Permissions

The watch face is built with `"manifestVersion": 2`, which plugins need, and declares the permissions the plugins' data may need, none of them required: `Health` (steps), `Location` (weather) and `Calendar` (events), each with its reason. Neither `Internet` nor `Notifications`: its JavaScript only reads the plugins and answers the settings page, which loads nothing from the network.

`screenshots/complications/config.json` lists the complications' screenshots. The emulator's phone runs the watch face's JavaScript with demonstration plugins, whose readings it sends to the watch (18°C, 87%); the screenshot tool sends the shots' own texts again once it has (`"resend": true`). A text too long for its slot ends in an ellipsis, within the circle on a round watch.

## Presets

`generate.py` writes `src/pkjs/presets.js` (the names and colors) from `lslt/shared/presets.json`: do not edit it, change the presets and run it.

```bash
lslt/pebble/generate.py
```

Pebble shows 64 colors, so each color is rounded to the Pebble color that looks the closest (CIEDE2000). Its screen shows them duller than their codes (`on-screen-colors.json`), and the contrast is checked as it shows them. The generator fails if two presets look too much alike on screen (the CIEDE2000 differences of their backgrounds and of their digits, added, under 15: the presets too close were removed from the shared list, on both versions), or if one falls under the WCAG contrast of 4.5:1 on screen without the exception it carries in `presets.json`. Two fall under it once rounded, and `SCREEN_FIXES` changes one of their colors, on Pebble only: Christmas gets cream digits on its fir green (`#FFFFAA`, 9.1:1, rather than a red at 3.3:1), Pebble paler pink digits (`#FFAAFF`, 6.3:1). Wear OS keeps their colors.

## Platforms

All seven Pebble platforms: aplite, basalt, chalk, diorite, emery, flint, and gabbro, the Pebble Round 2 (260 × 260, round, color).

## Build

```bash
cd lslt/pebble
pebble build
pebble install --emulator basalt
```

The `Pebble` workflow checks the generated files are up to date, builds the watch face and takes the screenshots in the emulator.

## Release

LSLT is on two stores, which no longer share their apps:

- **Core Devices' Pebble appstore**, the default in the Pebble app: run the `Publish a Pebble watch face` workflow from `main` (Actions, Run workflow), choosing `lslt`. See the repository's README, Publishing on the Pebble appstore. The release is a draft unless "visible" is checked, and the store keeps its screenshots.
- **Rebble's appstore**: upload `build/pebble.pbw` (the `lslt-pebble` artifact of the `Pebble` workflow) as a new release on [dev-portal.rebble.io](https://dev-portal.rebble.io).

Its store screenshots, in `screenshots/store/` from `screenshots/store/config.json`, are its animation, then black and white at 12:34:56, Christmas at 23:59:55, plum and peach at 06:00:00, and Pebble at 17:58:30 with two Pebble complications above and below the time (18°C, Dinner 19:30), which show the ten digits between them; black and white watches get the four times, the last with the two complications. A release sends them to the store. Its version and CHANGELOG come from changesets: see the repository's README, Releasing.

## Privacy

The privacy policy, shared with the Wear OS version, is a page of the repository's site, in `site/`: https://smndhm.github.io/watchfaces/lslt/privacy/ (French: https://smndhm.github.io/watchfaces/lslt/confidentialite/). The watch face reads the steps and the battery only on the watch, to draw them, and stores and sends nothing.

## Credits

Built with the [Rebble SDK](https://rebble.io), [@dume/ds](https://github.com/smndhm/blu/tree/main/packages/ds) and, for older Pebble apps, [Clay](https://github.com/pebble/clay).  
Author: [smndhm](https://github.com/smndhm)
