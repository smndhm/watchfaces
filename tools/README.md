# tools

Shared scripts for all watchfaces in this monorepo.

```
tools/
  font/           ← glyph generation scripts (fwc26)
  screenshots/    ← emulator capture + grid compositor
```

---

## screenshots/

### `make_gif.py` and `frames_to_gif.py`

The animated GIF of a store listing: `make_gif.py` (pebble-tool Python) sets the emulator's time step by step, as `screenshots/store/animation/animation.json` says, and saves a frame each time; `frames_to_gif.py` (Pillow) makes a looping GIF of them, 30 seconds long by default.

```bash
tools/screenshots/make_gif.py lslt/pebble/screenshots/store/animation/animation.json
tools/screenshots/frames_to_gif.py lslt/pebble/screenshots/store/animation/animation.json
```

### `make_screenshots.py`

Captures screenshots for a watchface by driving the Pebble emulator.

**Requires:** pebble-tool Python (shebang auto-selects it)

```bash
tools/screenshots/make_screenshots.py fwc26/pebble/screenshots/config.json
tools/screenshots/make_screenshots.py lslt/pebble/screenshots/config.json
```

Reads the given config, `screenshots/config.json` or another below the watchface directory, such as `screenshots/store/config.json`, and writes next to it. Derives platforms from `package.json` and the app binary from `build/`. Outputs to `screenshots/<platform>/[team/]<slug>.png`.

**Config format — simple shots** (same set for all platforms):

```json
{ "shots": [{ "slug": "thin", "time": [0, 0, 0], "appmessage": { "BGCOLOR": 0, "FGCOLOR": 16777215 } }] }
```

**Config format — matrix** (color platforms) + **bw_shots** (B&W platforms):

```json
{
  "time": [20, 26, 0],
  "matrix": {
    "teams": [{ "slug": "france", "team_index": 23, "bg": 43775, "fg": 255, "fg2": 16711680, "col": 16777215 }],
    "modes": [{ "slug": "logo", "team_mode": "colors", "DISPLAY_MODE": 0, "LOGO_PIXEL": 0, "SUB_MODE": 0 }]
  },
  "bw_shots": [{ "slug": "logo", "appmessage": { "DISPLAY_MODE": 0 } }]
}
```

`team_mode: "colors"` sends `BGCOLOR`/`FGCOLOR`/`COLOR_RIGHT`/`COL_COLOR` from the team entry.
`team_mode: "index"` sends `TEAM_INDEX`.

### `make_grid.py`

Composes a grid PNG from all captured screenshots.

**Requires:** system Python + Pillow

```bash
tools/screenshots/make_grid.py fwc26/pebble/screenshots/
tools/screenshots/make_grid.py lslt/pebble/screenshots/
```

Reads `config.json` for column ordering. Outputs `screenshots/grid.png`.

### `pebble_emulator.py`

Internal module imported by `make_screenshots.py`. Provides helpers for controlling the Pebble emulator: `connect_emulator`, `set_time`, `send_appmessage`, `take_screenshot`, `shutdown_emulator`.

---

## font/

Scripts for generating `src/c/digit_paths.h` from glyph sources. Pass any watchface directory as argument.

### `svg_to_c.py`

Converts `<watchface>/resources/svg/0.svg` … `9.svg` into C path arrays.

```bash
python3 tools/font/svg_to_c.py fwc26/pebble
```

### `fontra_to_c.py`

Converts Fontra glyph JSON files into C path arrays.

```bash
python3 tools/font/fontra_to_c.py fwc26/pebble
# or with a custom glyphs directory:
python3 tools/font/fontra_to_c.py fwc26/pebble --fontra ~/fonts/myfont/glyphs
```

Default Fontra path: `~/fonts/fwc26/Untitled.fontra/glyphs/`.

Both scripts produce identical output — use whichever source is available.

### `svg_to_pdc.py`

Converts SVGs to Pebble PDC format. Used by `claude-fails/pebble/` only — not needed for fwc26.
