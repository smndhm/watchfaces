# LSLT for Wear OS

An experiment: the [LSLT](../../watchfaces/lslt/) Pebble watchface as a Wear OS watch face, in the [Watch Face Format](https://developer.android.com/training/wearables/wff) (WFF), version 1 (Wear OS 4 and later).

| Thin | Mid | Bold | Ambient |
|---|---|---|---|
| ![](previews/thin.png) | ![](previews/mid.png) | ![](previews/bold.png) | ![](previews/ambient.png) |

These previews are drawn by `generate.py`. On a Wear OS emulator:

| 12:47:48 | Ambient, 08:46 | Duke blue and shocking pink, 08:56 |
|---|---|---|
| ![](previews/emulator.png) | ![](previews/emulator-ambient.png) | ![](previews/emulator-colors.png) |

## How it works

A WFF watch face is XML that the watch draws itself: there is no code. `generate.py` writes it from the Pebble glyphs in `watchfaces/lslt/src/c/digits.c`, so both watch faces share one drawing:

- Each digit is the same set of rectangles as on Pebble. Every rectangle moves linearly between its regular and bold position, so it is written once, with a `Transform` per coordinate that adds the distance to its bold position times the weight.
- The weight is the same as on Pebble: the minutes over the hour for the hour digits, the seconds over the minute for the minute digits.
- A `Condition` per position picks the glyph of the current digit. Hours follow the watch's 12/24-hour setting.
- The layout is the one of `lslt.c` for a round screen, on the 450 × 450 canvas of WFF.
- Colors are chosen in the watch face editor: one of 17 palettes, black and white by default, then a dark and a light color from known palettes (Pantone colors of the year, Klein blue, Coolors). A style setting picks the palette or the custom colors, each on its side or inverted. Each palette reaches the WCAG contrast of 4.5:1 for text, which `generate.py` checks; 10 of them reach 7:1.
- The custom style picks the background and digits among 100 colors instead: 10 families of 10, light to dark, named after their family and rank. They hold the colors of the palettes, with colors too close to tell apart on a watch merged (CIEDE2000), completed with the colors farthest from all others. No contrast is checked there.
- The watch face holds four drawings, one per style. One list rather than two nested switches: nested, the switches do not follow the editor. Each color option holds two colors: with a single one, the watch face does not follow the editor.
- In ambient mode, when the watch is not looked at, it only redraws once a minute and should keep most of the screen off: the background goes black and the four digits stay thin, in the light color of the palette or in the custom digits color, inverted or not.

## Develop

`generate.py` needs Python 3 and Pillow, for the previews:

```bash
wearos/lslt/generate.py          # write watchface.xml, the color names and the previews
wearos/lslt/generate.py --check  # fail if the XML files are not up to date
```

Building the APK needs the Android SDK (Android Studio, or `ANDROID_HOME`) and JDK 17:

```bash
cd wearos/lslt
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
