# Watch faces

My watch faces, one folder each, with a folder per platform: [Rebble](https://rebble.io) / Pebble SDK 3, and Wear OS.

```
lslt/
  shared/    ← what its versions share: the color presets
  pebble/    ← minimalist variable-font animation
  wear-os/   ← the same as a Wear OS watch face (Watch Face Format)
fwc26/
  pebble/    ← World Cup 2026
claude-fails/
  pebble/    ← archived: earlier WC2026 PDC approach
tools/
  font/         ← glyph generation scripts
  screenshots/  ← emulator capture + grid compositor
site/        ← the watch faces' pages (privacy policy), on GitHub Pages
```

---

## fwc26 — World Cup 2026

A watchface inspired by the FWC2026 typeface. Digits are drawn as filled polygons scaled at runtime. Three display modes (logo, overlap, classic) with per-team color themes.

| basalt | chalk |
|--------|-------|
| ![](fwc26/pebble/screenshots/basalt/france/logo.png) | ![](fwc26/pebble/screenshots/chalk/france/logo.png) |
| ![](fwc26/pebble/screenshots/basalt/france/sup_hm.png) | ![](fwc26/pebble/screenshots/chalk/france/sup_hm.png) |
| ![](fwc26/pebble/screenshots/basalt/france/classic.png) | ![](fwc26/pebble/screenshots/chalk/france/classic.png) |

[→ Full grid](fwc26/pebble/screenshots/grid.png) · [→ README](fwc26/pebble/README.md)

---

## lslt — variable font animation

Digits interpolate between a thin and bold weight as time progresses — hour digits grow bolder over the hour, minute digits over the minute.

| thin | mid | bold |
|------|-----|------|
| ![](lslt/pebble/screenshots/basalt/thin.png) | ![](lslt/pebble/screenshots/basalt/mid.png) | ![](lslt/pebble/screenshots/basalt/bold.png) |

[→ README](lslt/pebble/README.md) · [→ Wear OS version](lslt/wear-os/README.md)
