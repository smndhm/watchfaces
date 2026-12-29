# LSLT for Wear OS

An experiment: the [LSLT](../pebble/) Pebble watchface as a Wear OS watch face, in the [Watch Face Format](https://developer.android.com/training/wearables/wff) (WFF), version 1 (Wear OS 4 and later).

| Thin                   | Mid                   | Bold                   | Ambient                   |
| ---------------------- | --------------------- | ---------------------- | ------------------------- |
| ![](previews/thin.png) | ![](previews/mid.png) | ![](previews/bold.png) | ![](previews/ambient.png) |

These previews are drawn by `generate.py`. On a Wear OS emulator:

| 12:47:48                   | Ambient, 08:46                     | Duke blue and shocking pink, 08:56 |
| -------------------------- | ---------------------------------- | ---------------------------------- |
| ![](previews/emulator.png) | ![](previews/emulator-ambient.png) | ![](previews/emulator-colors.png)  |

## How it works

A WFF watch face is XML that the watch draws itself: there is no code. `generate.py` writes it from the Pebble glyphs in `lslt/pebble/src/c/digits.c`, so both watch faces share one drawing:

- Each digit is the same set of rectangles as on Pebble. Every rectangle moves linearly between its regular and bold position, so it is written once, with a `Transform` per coordinate that adds the distance to its bold position times the weight.
- The weight is the same as on Pebble: the minutes over the hour for the hour digits, the seconds over the minute for the minute digits.
- A `Condition` per position picks the glyph of the current digit. Hours follow the watch's 12/24-hour setting.
- The layout is the one of `lslt.c` for a round screen, on the 450 × 450 canvas of WFF.
- Colors are chosen in the watch face editor among 14 presets, from `lslt/shared/presets.json`, which LSLT's versions share: black and white first, then Christmas (red on fir green), then a dark background and light digits from known palettes (Pantone colors of the year, Klein blue, Coolors). Each reaches the WCAG contrast of 4.5:1 for text, which `generate.py` checks, except Christmas: it is only Christmas in its classic green and red, at 3.6:1 with the darkest green and a bright red, and colors too close to tell apart on a watch (CIEDE2000) are merged. Presets that look too much alike on a Pebble's screen are not in the list, on either version. Each option's id is its English name (`black_and_white`), not its place in the list, so that adding or removing a preset leaves the user's choice as it was. Each option holds both colors, the background and the digits: with a single color per option, the watch face would not follow the editor.
- In ambient mode, when the watch is not looked at, it only redraws once a minute and should keep most of the screen off: the background goes black and the four digits stay thin, in the digits color of the preset.
- Four complication slots, above, below, left and right of the digits, are empty until the user picks them in the watch face editor ("Top", "Bottom", "Left", "Right"): short text, ranged value, monochromatic or small image, such as the date and the step count. Above and below the digits (160 × 48 on the 450 canvas), they show their icon, then their value and its title after it, on one line; on the sides (56 × 100), the icon above the value, and the title under it, smaller and fainter. A ranged value shows as its value, without a bar. In the digits' color without a background, each line cut short with an ellipsis. Empty, they draw nothing, and they are hidden in ambient mode. A tap opens the complication's own action. The digits never reach them, at any hour: `generate.py` checks it.

## Develop

`generate.py` needs Python 3 and Pillow, for the previews:

```bash
lslt/wear-os/generate.py          # write watchface.xml, the color names and the previews
lslt/wear-os/generate.py --check  # fail if the XML files are not up to date
```

Building the APK needs the Android SDK (Android Studio, or `ANDROID_HOME`) and JDK 17:

```bash
cd lslt/wear-os
./gradlew assembleDebug
```

The [Wear OS workflow](../../.github/workflows/wear-os.yml) does all of this on pull requests: it checks the generated files, validates the XML with Google's [WFF validator](https://github.com/google/watchface), builds the APK and takes screenshots on a Wear OS emulator. Both are uploaded as workflow artifacts.

### Try it on an emulator or a watch

Create a Wear OS emulator in Android Studio (Device Manager, a round Wear OS device, API 34), then:

```bash
adb install build/outputs/apk/debug/lslt-debug.apk
adb shell am broadcast -a com.google.android.wearable.app.DEBUG_SURFACE --es operation set-watchface --es watchFaceId io.github.smndhm.lslt
```

Touch the screen if it still shows the previous watch face. On a watch, turn on wireless debugging in its developer options and `adb connect` to it first.

## Release on Google Play

- The version is the one of `package.json`, which Changesets bumps (the package `lslt-wear-os`, with its `CHANGELOG.md`): it is the app's `versionName`, and gives its `versionCode`, major × 1000000 + minor × 1000 + patch, which grows with each version as Google Play requires. When it changes on `main`, the `Release` workflow builds the signed bundle.

- `generate.py` also writes the listing's icon and screenshots in `store/`, and checks that ambient mode lights at most 15% of the screen, as Google Play requires.
- `store/feature-graphic.mjs` renders the feature graphics (1024 × 500) from their pages, which use the design system (`@dume/ds`): `pnpm install`, then `node lslt/wear-os/store/feature-graphic.mjs` from the repository root, with Playwright installed.
- `store/listing.md` holds the listing's texts, in English and French, to paste in the Play Console.
- The privacy policy is a page of the repository's site, in `site/`, published by the [Pages workflow](../../.github/workflows/pages.yml) with the design system: https://smndhm.github.io/watchfaces/lslt/privacy/.
- The Wear OS workflow builds the bundle for Google Play (`bundleRelease`), signed with the upload key when the repository's secrets hold it (`LSLT_KEYSTORE_BASE64`, `LSLT_KEYSTORE_PASSWORD`, `LSLT_KEY_ALIAS`, `LSLT_KEY_PASSWORD`), and checks its memory footprint with Google Play's evaluator.
