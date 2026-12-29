# CHANGELOG

## 0.11.1

### Patch Changes

- 7235b46: The settings page in the Pebble app's colors: its orange, rather than the design system's purple, and its dark gray in the dark theme, with a contrast of 4.5:1 kept.
- cf80b27: The settings page's swatches show each color as a Pebble's screen does, duller than its code, and the presets' contrast of 4.5:1 is checked as the screen shows them: Pebble gets paler pink digits, on Pebble only, and Christmas keeps its red on green and its exception. Four presets too close to others on a Pebble's screen are removed: Klein and yellow, Violet and orange, Klein and pink, Magenta and pink. A watch on one of their colors, or on Pebble's former colors, keeps them, the page showing them as custom.

## 0.11.0

### Minor Changes

- 96d6a40: A new settings page, the watch face's own, built with the design system and opened by the Pebble app from the pbw: a preset, a palette of Pebble's 64 colors for the background and the digits, and a checkbox for each Pebble complication, with the reading it shows. An older Pebble app, or Rebble's, still gets Clay's page, with the colors only.

## 0.10.0

### Minor Changes

- 4034485: The infos above and below the time are now Pebble complications: a switch each, which shows the short text of the next reading the user picked in the Pebble app (Settings, Plugins, Complications), cleared when it expires, even with the phone gone. The settings page says which reading each switch shows, and where to choose them. The settings no longer offer the date, the steps and the battery, which the plugins can provide; a choice of them saved by an earlier version is still drawn until the settings are saved again. Offered with a Pebble app that has plugins; the watch face declares the Health, Location and Calendar permissions, none required.

## 0.9.0

### Minor Changes

- d6360f6: Two optional infos, above and below the time, each chosen in the settings: nothing (by default), the date, the steps or the battery. In the digits' color, in a system font; on rectangular watches, the digits shrink just enough to make room for them. Hidden in Timeline Quick View; no steps on aplite.

## 0.8.1

### Patch Changes

- d5ed3c7: Updated dependency `@rebble/clay` to `1.1.0`.

## 0.8.0

### Minor Changes

- a1285ab: Run on the Pebble Round 2 (gabbro).

## 0.7.0

Features:

- Choose among the color presets of the Wear OS version: black and white, Christmas and 16 more. A preset sets the background and digit colors, which can still be any color: changing one makes them custom.
- Show the settings page in French when the watch is in French.

## 0.6.0

Chore:

- Update `@rebble/clay` to 1.0.8.
- Replace floating-point arithmetic with fixed-point for glyph rendering.

## 0.5.0

Fix:

- Respect user 12/24h preference.

## 0.4.0

Chore:

- Use `@rebble/clay` instead of `pebble-clay`.

## 0.3.0

Fix:

- Preserve color settings when returning from menus.

## 0.2.0

Features:

- Add the ability to customize background and foreground colors.
- Automatically resize displayed time when "Timeline Quick View" is active.

## 0.1.0

Release
