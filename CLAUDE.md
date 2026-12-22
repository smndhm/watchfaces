# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository Overview

A monorepo of watch faces, one directory per watch face with one per platform: Pebble/Rebble (each a standalone Pebble SDK 3 app, targeting aplite, basalt, chalk, diorite, emery and flint, and gabbro, the Pebble Round 2, for lslt and fwc26) and Wear OS. What a watch face's versions share goes in its `shared/` directory.

```
lslt/
  shared/        ← presets.json: the color presets of its versions
  pebble/        ← minimalist variable-font animation
  wear-os/       ← the same as a Wear OS watch face (Watch Face Format)
fwc26/
  pebble/        ← World Cup 2026 (active)
claude-fails/
  pebble/        ← archived: earlier WC2026 PDC approach
tools/
  font/          ← glyph generation (fwc26)
  screenshots/   ← emulator capture + grid compositor
site/            ← the watch faces' pages (privacy policy), published by the Pages workflow
```

| Watchface              | Description                                                                                  |
| ---------------------- | -------------------------------------------------------------------------------------------- |
| `fwc26/pebble/`        | World Cup 2026 watchface using a custom FWC26 typeface (active development)                  |
| `lslt/pebble/`         | Minimalist watchface that animates a variable font — digit weight grows over the minute/hour |
| `claude-fails/pebble/` | Earlier WC2026 attempt using pre-baked PDC resources instead of drawn paths                  |

## Lint and checks

From the root: `pnpm lint` (Prettier, oxlint, Stylelint and `dev-config sync --check`, from `@dume/dev-config`) and `pnpm test` (the generators' `--check`). The pre-commit hook fixes and formats the staged files. `.claude/settings.json`, `.claude/CLAUDE.md` and `.husky/pre-commit` are copied by `pnpm exec dev-config sync`: do not edit them.

## Build & Run

From inside a watchface directory:

```bash
cd fwc26/pebble
pebble build                              # build all platforms
pebble install --emulator basalt          # install on emulator (basalt = most common)
pebble install --emulator chalk           # round screen (Pebble Time Round)
pebble install --emulator emery           # large color screen (Pebble 2)
pebble logs --emulator basalt             # stream app logs
```

There are no test suites. Validation is by running on the emulator; for lslt, the `Pebble` workflow builds it and takes the screenshots.

## Releasing

A pull request that changes a watch face adds a changeset (`pnpm changeset`, or a `.changeset/*.md` file naming the package, `lslt`, `lslt-wear-os`, `fwc26` or `claude-fails`, its bump and a line for its CHANGELOG). Do not edit versions or CHANGELOGs by hand: the `Release` workflow's "Version watch faces" pull request does, and merging it publishes the Pebble watch faces whose version changed, visible at once, and builds the signed bundle of a Wear OS one. `lslt/wear-os/build.gradle.kts` reads its version from its `package.json`.

The `Publish a Pebble watch face` workflow, run by hand from `main`, uploads a watch face's release to Core Devices' appstore: the version and CHANGELOG notes of its `package.json`, to the app `pebble.appStoreId`, signed in with the GitHub OIDC token its dashboard trusts. See the README, Publishing on the Pebble appstore.

## Screenshots

Each watchface has a `screenshots/config.json` that defines shots (time + AppMessage config per platform). B&W vs color platform split is automatic from `package.json` `targetPlatforms`.

```bash
# Capture all screenshots for a watchface
tools/screenshots/make_screenshots.py fwc26/pebble/screenshots/config.json

# Generate the grid overview image
tools/screenshots/make_grid.py fwc26/pebble/screenshots/

# Same for lslt
tools/screenshots/make_screenshots.py lslt/pebble/screenshots/config.json
tools/screenshots/make_grid.py lslt/pebble/screenshots/
```

`make_screenshots.py` must be run with the pebble-tool Python (shebang handles this). `make_grid.py` uses system Python + Pillow.

## Architecture

### Pebble app structure

Every watchface follows the same pattern:

- `init()` → `app_event_loop()` → `deinit()` in `main()`
- Drawing happens in `layer_set_update_proc` callbacks — `layer_mark_dirty()` triggers a redraw
- Phone settings are sent via AppMessage, parsed in `inbox_received_callback`, and saved with `persist_write_*`
- Clay (`src/pkjs/index.js`) defines the phone-side settings UI; `messageKeys` in `package.json` declare the communication keys

### fwc26 — custom typeface rendering

Digits are stored as polygon point arrays in `src/c/digit_paths.h` (generated — do not edit directly). The coordinate space is `x ∈ [0,1000], y ∈ [0,750]`; `draw_digit()` scales them at draw time to any `GRect` via integer arithmetic:

```c
pt.x * rect.w / 1000 + origin.x
pt.y * rect.h / 750  + origin.y
```

Two display modes toggled by tap or settings:

- **Clock mode**: four digits H1 H2 M1 M2 in two vertically-stacked, overlapping pairs. The overlap column is painted by a separate `s_overlap_layers[]` on top, blending to `TRANSCOLOR` in that zone (color platforms only).
- **Logo mode**: just the minute digits (M1 M2), stacked vertically at a larger size.

Platform-specific digit sizes are set via `#ifdef PBL_PLATFORM_EMERY / PBL_ROUND / else` at the top of `fwc26.c`.

#### Regenerating digit_paths.h

Two scripts produce the same output format — use whichever source you have:

```bash
# From Fontra glyph editor (requires ~/fonts/fwc26/Untitled.fontra/glyphs/)
python3 tools/font/fontra_to_c.py fwc26/pebble

# From SVG files in resources/svg/
python3 tools/font/svg_to_c.py fwc26/pebble
```

`tools/font/svg_to_pdc.py` converts `resources/svg/` → `resources/digits/*.pdc` (used by `claude-fails`, not `fwc26`).

### lslt — variable font animation

Glyphs are axis-aligned rectangles (up to `MAX_CONTOURS=6` contours of 4 points each), not outline paths. Two data arrays per digit (`*_regular`, `*_bold`) are interpolated using fixed-point arithmetic (`FP_SHIFT=8`).

The interpolation factor encodes time progression:

- **Hour digits**: weight = minutes/59 (grows bolder across the hour, resets on hour change)
- **Minute digits**: weight = seconds/59 (grows bolder across the minute, resets on minute change)

Glyph results are cached in `CachedGlyph` structs and only recalculated when the digit or interpolation value changes, reducing per-second CPU work.

The settings page offers presets, shared with the Wear OS version, and two color pickers: a preset sets the colors, changing a color makes them custom, and the watch only receives `BGCOLOR` and `FGCOLOR`. `lslt/pebble/generate.py` writes `src/pkjs/presets.js` from `lslt/shared/presets.json`, rounding each color to Pebble's 64. Do not edit the generated file. The `Pebble` workflow checks the generated files, builds the watch face and takes the screenshots.

### claude-fails — PDC resource approach

Digits are pre-converted SVG→PDC files embedded as raw resources. The wscript converts `resources/svg/*.svg` → `resources/digits/*.pdc` at build time using `tools/font/svg_to_pdc.py`. Separate PDC sets exist for std (aplite/basalt/diorite/flint), chalk (round), and emery platforms.

### lslt/wear-os — Wear OS port

A Watch Face Format watch face (XML, no code) generated from lslt's glyphs and presets: `lslt/wear-os/generate.py` reads `lslt/pebble/src/c/digits.c` and `lslt/shared/presets.json`, and writes `src/main/res/raw/watchface.xml`, the color and preset names and the previews. Do not edit the generated files: change `digits.c`, `presets.json` or `generate.py`, then run it. The `Wear OS` workflow checks they are up to date, validates the XML, builds the APK and takes emulator screenshots. See `lslt/wear-os/README.md`.
