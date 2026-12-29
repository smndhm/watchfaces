#!/usr/bin/env python3
"""
Generate LSLT's Pebble color presets from the presets it shares with Wear OS.

Usage: lslt/pebble/generate.py [--check]

Reads lslt/shared/presets.json and writes src/pkjs/presets.js: the name of each
preset, in English and French, and its background and digit colors, which the
settings page sets in its color pickers.

A color Pebble shows 64 colors, each channel in 00, 55, AA or FF: every color is
rounded to the Pebble color that looks the closest (CIEDE2000). Its screen
shows them duller than their codes (on-screen-colors.json): the contrast is
checked as it shows them. The generator fails if two presets look too much alike on screen
(MIN_DIFFERENCE), or if a preset falls under the WCAG contrast of 4.5:1 on screen without the
exception it carries in presets.json; SCREEN_FIXES brings the two that do over
it, for Pebble only.

--check only compares the files with what would be written, for CI.
"""
import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PRESETS_JSON = ROOT.parent / 'shared' / 'presets.json'
PRESETS_JS = ROOT / 'src' / 'pkjs' / 'presets.js'
ON_SCREEN_JSON = ROOT / 'on-screen-colors.json'

LEVELS = (0x00, 0x55, 0xAA, 0xFF)
PEBBLE_COLORS = [(r, g, b) for r in LEVELS for g in LEVELS for b in LEVELS]
MIN_CONTRAST = 4.5
# Two presets as different as this at least, as a Pebble's screen shows them: the CIEDE2000 difference of their
# backgrounds and of their digits, added
MIN_DIFFERENCE = 15


def rgb(hex_color):
    return tuple(int(hex_color[i:i + 2], 16) for i in (1, 3, 5))


def hex_color(color):
    return '#%02X%02X%02X' % color


def linear(channel):
    channel /= 255
    return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4


def luminance(color):
    r, g, b = map(linear, color)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(color1, color2):
    high, low = sorted((luminance(color1), luminance(color2)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def lab(color):
    r, g, b = map(linear, color)
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883

    def f(t):
        return t ** (1 / 3) if t > 216 / 24389 else (24389 / 27 * t + 16) / 116

    fx, fy, fz = f(x), f(y), f(z)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def ciede2000(color1, color2):
    """The CIEDE2000 color difference: how different two colors look."""
    l1, a1, b1 = lab(color1)
    l2, a2, b2 = lab(color2)
    c_mean = (math.hypot(a1, b1) + math.hypot(a2, b2)) / 2
    g = 0.5 * (1 - math.sqrt(c_mean ** 7 / (c_mean ** 7 + 25 ** 7)))
    a1, a2 = a1 * (1 + g), a2 * (1 + g)
    c1, c2 = math.hypot(a1, b1), math.hypot(a2, b2)
    h1 = math.degrees(math.atan2(b1, a1)) % 360
    h2 = math.degrees(math.atan2(b2, a2)) % 360

    delta_l = l2 - l1
    delta_c = c2 - c1
    if c1 * c2 == 0:
        delta_h = 0
    elif abs(h2 - h1) <= 180:
        delta_h = h2 - h1
    else:
        delta_h = h2 - h1 - 360 if h2 > h1 else h2 - h1 + 360
    delta_h = 2 * math.sqrt(c1 * c2) * math.sin(math.radians(delta_h / 2))

    l_mean = (l1 + l2) / 2
    c_mean = (c1 + c2) / 2
    if c1 * c2 == 0:
        h_mean = h1 + h2
    elif abs(h1 - h2) <= 180:
        h_mean = (h1 + h2) / 2
    else:
        h_mean = (h1 + h2 + 360) / 2 if h1 + h2 < 360 else (h1 + h2 - 360) / 2

    t = (1 - 0.17 * math.cos(math.radians(h_mean - 30))
         + 0.24 * math.cos(math.radians(2 * h_mean))
         + 0.32 * math.cos(math.radians(3 * h_mean + 6))
         - 0.20 * math.cos(math.radians(4 * h_mean - 63)))
    rotation = 30 * math.exp(-((h_mean - 275) / 25) ** 2)
    r_c = 2 * math.sqrt(c_mean ** 7 / (c_mean ** 7 + 25 ** 7))
    s_l = 1 + 0.015 * (l_mean - 50) ** 2 / math.sqrt(20 + (l_mean - 50) ** 2)
    s_c = 1 + 0.045 * c_mean
    s_h = 1 + 0.015 * c_mean * t
    r_t = -math.sin(math.radians(2 * rotation)) * r_c
    return math.sqrt((delta_l / s_l) ** 2 + (delta_c / s_c) ** 2 + (delta_h / s_h) ** 2
                     + r_t * (delta_c / s_c) * (delta_h / s_h))


# Each Pebble color, as its screen shows it: duller than its code
ON_SCREEN = {rgb(code): rgb(shown) for code, shown in json.loads(ON_SCREEN_JSON.read_text())['colors'].items()}


def on_screen(color):
    return ON_SCREEN[color]


def pebble_color(color):
    """The Pebble color whose code looks the closest. Its screen shows it duller (ON_SCREEN), which the contrast is
    checked against; rounding against it would change the presets too much, a navy becoming black."""
    return min(PEBBLE_COLORS, key=lambda candidate: ciede2000(color, candidate))


# Presets whose rounded colors fall under the contrast on a Pebble's screen, and the Pebble color that brings them
# over it, the smallest change: Pebble only, as only its screen is in cause
SCREEN_FIXES = {
    # #005500 and #FF5555: 3.3:1 on screen; the fir green kept, cream digits: 9.1:1
    'Christmas': {'digits': rgb('#FFFFAA')},
    # #0000AA and #FF55FF: 4.4:1 on screen; the blue kept, a paler pink: 6.3:1
    'Pebble': {'digits': rgb('#FFAAFF')},
}


def read_presets(path):
    presets = []
    for preset in json.loads(path.read_text())['presets']:
        fix = SCREEN_FIXES.get(preset['name']['en'], {})
        background = fix.get('background') or pebble_color(rgb(preset['background']))
        digits = fix.get('digits') or pebble_color(rgb(preset['digits']))
        ratio = contrast(on_screen(background), on_screen(digits))
        if ratio < MIN_CONTRAST and 'contrastException' not in preset:
            sys.exit(f"{preset['name']['en']}: {hex_color(background)} and {hex_color(digits)} "
                     f"only reach {ratio:.1f}:1 on a Pebble's screen, under {MIN_CONTRAST}:1")
        presets.append({'name': preset['name'], 'background': background, 'digits': digits})

    for index, preset in enumerate(presets):
        for other in presets[:index]:
            difference = (ciede2000(on_screen(preset['background']), on_screen(other['background']))
                          + ciede2000(on_screen(preset['digits']), on_screen(other['digits'])))
            if difference < MIN_DIFFERENCE:
                sys.exit(f"{preset['name']['en']} looks too much like {other['name']['en']} on a Pebble's screen: "
                         f"{difference:.1f}, under {MIN_DIFFERENCE}")
    return presets


def js_string(text):
    return "'" + text.replace('\\', '\\\\').replace("'", "\\'") + "'"


def js_color(color):
    return '0x' + hex_color(color)[1:].lower()


def presets_js(presets):
    rows = '\n'.join(
        f"  {{\n    en: {js_string(p['name']['en'])},\n    fr: {js_string(p['name']['fr'])},\n"
        f"    background: {js_color(p['background'])},\n    digits: {js_color(p['digits'])},\n  }},"
        for p in presets)
    return f"""// Generated by lslt/pebble/generate.py from lslt/shared/presets.json: do not edit.
// The presets, their colors rounded to Pebble's 64.
module.exports = [
{rows}
];
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--check', action='store_true',
                        help='fail if the generated files are not up to date')
    args = parser.parse_args()

    presets = read_presets(PRESETS_JSON)
    files = {PRESETS_JS: presets_js(presets)}

    if args.check:
        stale = [path for path, text in files.items()
                 if not path.exists() or path.read_text() != text]
        if stale:
            sys.exit('Out of date, run lslt/pebble/generate.py: '
                     + ', '.join(str(path.relative_to(ROOT)) for path in stale))
        return

    for path, text in files.items():
        path.write_text(text)
    for preset in presets:
        print(f"{preset['name']['en']:22} {hex_color(preset['background'])} "
              f"{hex_color(preset['digits'])} "
              f"{contrast(on_screen(preset['background']), on_screen(preset['digits'])):.1f}:1 on screen")


if __name__ == '__main__':
    main()
