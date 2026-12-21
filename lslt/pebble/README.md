# LSLT

A minimalist Pebble/Rebble watchface that animates a custom variable font — digit weight grows smoothly over time.

| Thin | Mid | Bold |
|---|---|---|
| ![](screenshots/basalt/blue/thin.png) | ![](screenshots/basalt/blue/mid.png) | ![](screenshots/basalt/blue/bold.png) |
| ![](screenshots/basalt/christmas/thin.png) | ![](screenshots/basalt/christmas/mid.png) | ![](screenshots/basalt/christmas/bold.png) |

## How it works

Each digit transitions from thin to bold as time progresses:

- **Hour digits** — weight grows from 00 to 59 minutes, resets on the hour
- **Minute digits** — weight grows from 0 to 59 seconds, resets on the minute

## Settings

- **Preset** — the color presets LSLT shares with its Wear OS version, from `lslt/shared/presets.json`: black and white first, then Christmas and 16 more, and **Custom** last.
- **Background** and **Digits** — any Pebble color. A preset sets both, and changing one makes them custom; the page opens on the preset of the saved colors, or on custom.

The watch only receives the two colors (`BGCOLOR`, `FGCOLOR`). Black and white watches (aplite, diorite, flint) always show black and white. The settings page is in French when the watch is, in English otherwise.

## Presets

`generate.py` writes `src/pkjs/presets.js` (the names and colors) from `lslt/shared/presets.json`: do not edit it, change the presets and run it.

```bash
lslt/pebble/generate.py
```

Pebble shows 64 colors, so each color is rounded to the Pebble color that looks the closest (CIEDE2000). The generator fails if two presets become the same, or if one falls under the WCAG contrast of 4.5:1 without the exception it carries in `presets.json` (Christmas, at 2.9:1 on Pebble).

## Platforms

All six Pebble platforms: aplite, basalt, chalk, diorite, emery, flint.

## Build

```bash
cd lslt/pebble
pebble build
pebble install --emulator basalt
```

The `Pebble` workflow checks the generated files are up to date, builds the watch face and takes the screenshots in the emulator.

## Release

LSLT is on two stores, which no longer share their apps:

- **Core Devices' Pebble appstore**, the default in the Pebble app: run the `Publish LSLT on the Pebble appstore` workflow from `main` (Actions, Run workflow). It builds the watch face in one job, then uploads it in another as a new release of LSLT, with the version of `package.json` and the notes of its section in `CHANGELOG.md`. The upload signs in with the workflow's GitHub OIDC token, which the store accepts because LSLT's dashboard trusts this repository, workflow and branch ("Publish from GitHub Actions"). The release is a draft unless "visible" is checked, and the store keeps its screenshots.
- **Rebble's appstore**: upload `build/pebble.pbw` (the `lslt-pebble` artifact of the `Pebble` workflow) as a new release on [dev-portal.rebble.io](https://dev-portal.rebble.io).

Bump `version` in `package.json` and add its section to `CHANGELOG.md` first.

## Credits

Built with the [Rebble SDK](https://rebble.io) and [Clay](https://github.com/pebble/clay).  
Author: [smndhm](https://github.com/smndhm)
