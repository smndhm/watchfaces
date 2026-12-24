#!/usr/bin/env python3
"""
Generate the LSLT Wear OS watch face (Watch Face Format) from the Pebble glyphs.

Usage: lslt/wear-os/generate.py [--check]

Reads the regular and bold rectangles of each digit from
lslt/pebble/src/c/digits.c, so both watch faces share one drawing, and the color
presets from lslt/shared/presets.json, and writes:

  src/main/res/raw/watchface.xml             the watch face
  src/main/res/values/palettes_strings.xml    the names of the presets
  src/main/res/values-fr/palettes_strings.xml the names of the presets in French
  src/main/res/drawable-nodpi/preview.png the picture shown in the watch face picker
  previews/*.png                         thin, mid and bold, as in the Pebble screenshots

Every rectangle of a glyph moves linearly between its regular and bold
position, so it is written once with its regular position and a Transform
per coordinate that adds the distance to its bold position times the weight:
the minutes over the hour for the hour digits, the seconds over the minute for
the minute digits, as on Pebble.

--check only compares the XML files with what would be written, for CI.
"""
import argparse
import json
import re
import sys
from pathlib import Path
from xml.sax.saxutils import quoteattr

ROOT = Path(__file__).resolve().parent
DIGITS_C = ROOT.parent / 'pebble' / 'src' / 'c' / 'digits.c'
PRESETS_JSON = ROOT.parent / 'shared' / 'presets.json'
RES = ROOT / 'src' / 'main' / 'res'
WATCHFACE_XML = RES / 'raw' / 'watchface.xml'
STRINGS_XML = RES / 'values' / 'palettes_strings.xml'
STRINGS_FR_XML = RES / 'values-fr' / 'palettes_strings.xml'
PREVIEW_PNG = RES / 'drawable-nodpi' / 'preview.png'
PREVIEWS_DIR = ROOT / 'previews'
STORE_DIR = ROOT / 'store'

NAMES = ['zero', 'one', 'two', 'three', 'four',
         'five', 'six', 'seven', 'eight', 'nine']

# Glyph space of digits.c: x from 2, y from 0 to 44 (upwards), 45 units high.
GLYPH_MIN_X = 2
GLYPH_TOP = 44
GLYPH_BBOX_HEIGHT = 45

# Layout of lslt.c for a round screen, on the 450 x 450 canvas of Wear OS.
CANVAS = 450
DIGIT_EDGE_PADDING_H = 4
BASE_GLYPH_SIZE = 44
BASE_GLYPH_SPACING = 4

HOUR = '([IS_24_HOUR_MODE] ? [HOUR_0_23] : [HOUR_1_12])'
POSITIONS = [
    # (value of the digit, weight, aligned to the centre on the right?)
    (f'floor({HOUR} / 10)', '([MINUTE] / 59)', True),
    (f'({HOUR} % 10)', '([MINUTE] / 59)', False),
    ('floor([MINUTE] / 10)', '([SECOND] / 59)', True),
    ('([MINUTE] % 10)', '([SECOND] / 59)', False),
]

MIN_CONTRAST = 4.5

# Two complication slots, empty until the user picks them in the watch face
# editor: above and below the digits, which reach y = 72 and y = 377 at their
# boldest. 48 high, 160 wide, the round screen's edge clearing their corners.
COMPLICATION_WIDTH = 160
COMPLICATION_HEIGHT = 48
COMPLICATION_SLOTS = [
    # (slot id, name's string, top)
    ('1', 'complication_top', 18),
    ('2', 'complication_bottom', CANVAS - 18 - COMPLICATION_HEIGHT),
]
# The editor gives a data source the first of these it offers: a short text
# before a ranged value, so that the battery or the steps show as their value,
# as the date does; a bar only for a source with nothing but a ranged value.
COMPLICATION_TYPES = 'SHORT_TEXT RANGED_VALUE MONOCHROMATIC_IMAGE SMALL_IMAGE EMPTY'
COMPLICATION_FONT_SIZE = 20
COMPLICATION_ICON = 24
# With an icon, the icon and the text after it, as a pair: WFF does not measure
# text, so the icon starts where a text of about five characters would center
# the pair, and the text follows it, aligned to its start.
COMPLICATION_ICON_X = 36
COMPLICATION_ICON_GAP = 6


# In ambient mode, when the watch is not looked at, it only redraws once a
# minute and should keep most of the screen off: the background goes black and
# the four digits stay thin, in the digits color of the preset.

# Previews: the times and colors of lslt/pebble/screenshots/config.json.
PREVIEW_SHOTS = [('thin', (0, 0, 0)), ('mid', (12, 34, 56)), ('bold', (23, 58, 56))]
PREVIEW_COLORS = ('0000AA', 'FF55FF')

# Google Play: in ambient mode, a watch face lights 15% of its pixels at most,
# on average, white counting 100% (WO-P7).
MAX_AMBIENT_LIGHT = 0.15
# Store screenshots: 1:1, the watch face only, showing its presets (WO-G6),
# those of the Pebble store (lslt/pebble/screenshots/store/config.json): four
# backgrounds, and the ten digits between the four times.
STORE_SHOTS = [('Black and white', (12, 34, 56)), ('Christmas', (23, 59, 55)),
               ('Plum and peach', (6, 0, 0)), ('Pebble', (17, 58, 30))]
# The icon: 12:34:56, as the first of the Pebble store's screenshots.
ICON_TIME = (12, 34, 56)
STORE_SIZE = 1024
ICON_SIZE = 512


def read_presets(path):
    """(english name, french name, background, digits, contrast exception) of
    the shared presets, the default first, colors as RRGGBB."""
    return [(preset['name']['en'], preset['name']['fr'],
             preset['background'].lstrip('#').upper(), preset['digits'].lstrip('#').upper(),
             preset.get('contrastException'))
            for preset in json.loads(path.read_text())['presets']]


# Presets: a dark background and light digits, from lslt/shared/presets.json.
PALETTES = [preset[:4] for preset in read_presets(PRESETS_JSON)]
CONTRAST_EXCEPTIONS = {english for english, _, _, _, why in read_presets(PRESETS_JSON) if why}
DEFAULT_PALETTE = PALETTES[0][0]


def contrast(color1, color2):
    """WCAG contrast ratio of two RRGGBB colors."""
    def luminance(color):
        channels = [int(color[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        r, g, b = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
                   for c in channels]
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    light, dark = sorted((luminance(color1), luminance(color2)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def read_glyphs(path):
    """{digit: (regular, bold)}, each a list of contours of (x, y) points."""
    source = path.read_text()
    glyphs = {}
    pattern = r'const Point (\w+)_(regular|bold)\[\w+\]\[\w+\] = \{(.*?)\};'
    for name, weight, body in re.findall(pattern, source, re.S):
        contours = [
            [(int(x), int(y)) for x, y in re.findall(r'\{(-?\d+), (-?\d+)\}', c)]
            for c in re.findall(r'\{(\{.*?\})\}', body)
        ]
        glyphs.setdefault(NAMES.index(name), {})[weight] = contours
    return {d: (g['regular'], g['bold']) for d, g in sorted(glyphs.items())}


class Linear:
    """a + b * t, for t the weight from 0 (regular) to 1 (bold)."""

    def __init__(self, at0, at1):
        self.a, self.b = at0, at1 - at0

    def __call__(self, t):
        return self.a + self.b * t


def extreme(values0, values1, pick):
    """min or max of points that each move linearly, checked to stay linear."""
    line = Linear(pick(values0), pick(values1))
    for t in (0.25, 0.5, 0.75):
        actual = pick(v0 + (v1 - v0) * t for v0, v1 in zip(values0, values1))
        assert abs(actual - line(t)) < 1e-9, 'a bound does not move linearly'
    return line


def layout():
    """Digit size and the top-left corner of the four digits, as in lslt.c."""
    square = CANVAS
    r_inner = CANVAS // 2 - DIGIT_EDGE_PADDING_H
    max_square = r_inner * 1448 // 1024
    max_square -= max_square % 2
    square = min(square, max_square)
    needed = BASE_GLYPH_SIZE * 2 + BASE_GLYPH_SPACING
    stroke = BASE_GLYPH_SPACING * square // needed
    if square % 2 == 0 and stroke % 2:
        stroke += 1
    size = (square - stroke) // 2
    size -= size % 2
    half_stroke = stroke // 2
    from_circle = (r_inner * 724 // 1024 - half_stroke) * 2
    from_circle -= from_circle % 2
    size = min(size, from_circle)
    centre = CANVAS // 2
    near, far = centre - size - half_stroke, centre + half_stroke
    return size, [(near, near), (far, near), (near, far), (far, far)]


def glyph_rectangles(regular, bold, size, align_right):
    """Rectangles of a digit in its square, each as (x, y, width, height) Linears."""
    scale = size / GLYPH_BBOX_HEIGHT
    xs = lambda glyph: [x for contour in glyph for x, _ in contour]
    assert min(xs(regular)) == min(xs(bold)) == GLYPH_MIN_X
    right = extreme(xs(regular), xs(bold), max)
    top_margin = (size - GLYPH_TOP * scale) / 2
    rectangles = []
    for contour0, contour1 in zip(regular, bold):
        cx0, cx1 = [x for x, _ in contour0], [x for x, _ in contour1]
        cy0, cy1 = [y for _, y in contour0], [y for _, y in contour1]
        left, rect_right = extreme(cx0, cx1, min), extreme(cx0, cx1, max)
        bottom, top = extreme(cy0, cy1, min), extreme(cy0, cy1, max)
        if align_right:
            # Glyph against the right edge: x = size - (right - left) * scale.
            x = Linear(size - (right.a - left.a) * scale,
                       size - (right(1) - left(1)) * scale)
        else:
            x = Linear((left.a - GLYPH_MIN_X) * scale,
                       (left(1) - GLYPH_MIN_X) * scale)
        y = Linear(top_margin + (GLYPH_TOP - top.a) * scale,
                   top_margin + (GLYPH_TOP - top(1)) * scale)
        width = Linear((rect_right.a - left.a) * scale,
                       (rect_right(1) - left(1)) * scale)
        height = Linear((top.a - bottom.a) * scale,
                        (top(1) - bottom(1)) * scale)
        rectangles.append((x, y, width, height))
    return rectangles


def number(value):
    text = f'{value:.3f}'.rstrip('0').rstrip('.')
    return '0' if text == '-0' else text


def rectangle_xml(rectangle, weight, color, indent):
    x, y, width, height = rectangle
    attributes = ' '.join(
        f'{name}="{number(line.a)}"'
        for name, line in zip(('x', 'y', 'width', 'height'), rectangle))
    lines = [f'{indent}<Rectangle {attributes}>',
             f'{indent}  <Fill color="{color}" />']
    for name, line in zip(('x', 'y', 'width', 'height'), rectangle):
        if weight is not None and abs(line.b) > 1e-9:
            sign = '-' if line.b < 0 else '+'
            value = f'{number(line.a)} {sign} {number(abs(line.b))} * {weight}'
            lines.append(f'{indent}  <Transform target="{name}" value={quoteattr(value)} />')
    lines.append(f'{indent}</Rectangle>')
    return lines


def time_xml(glyphs, size, corners, ambient, color, name):
    """The four digits: growing bolder, or thin for ambient mode only."""
    if ambient:
        out = [f'    <Group name="{name}_time_ambient" x="0" y="0" width="{CANVAS}" height="{CANVAS}" alpha="0">',
               '      <Variant mode="AMBIENT" target="alpha" value="255" />']
    else:
        out = [f'    <Group name="{name}_time" x="0" y="0" width="{CANVAS}" height="{CANVAS}">',
               '      <Variant mode="AMBIENT" target="alpha" value="0" />']
    prefix = f'{name}_ambient_digit' if ambient else f'{name}_digit'
    for index, ((value, weight, align_right), (left, top)) in enumerate(zip(POSITIONS, corners)):
        out += [
            f'      <Group name="{prefix}{index}" x="{left}" y="{top}" width="{size}" height="{size}">',
            '        <Condition>',
            '          <Expressions>',
        ]
        out += [f'            <Expression name="is{d}">{value} == {d}</Expression>' for d in glyphs]
        out.append('          </Expressions>')
        for digit, (regular, bold) in glyphs.items():
            out += [
                f'          <Compare expression="is{digit}">',
                f'            <PartDraw name="{prefix}{index}_{digit}" x="0" y="0" width="{size}" height="{size}">',
            ]
            for rectangle in glyph_rectangles(regular, bold, size, align_right):
                out += rectangle_xml(rectangle, None if ambient else weight, color, '              ')
            out += ['            </PartDraw>', '          </Compare>']
        out += ['        </Condition>', '      </Group>']
    out.append('    </Group>')
    return out


def background_xml(color, name):
    """The whole screen in a color, off in ambient mode."""
    return [
        f'    <PartDraw name="{name}" x="0" y="0" width="{CANVAS}" height="{CANVAS}">',
        '      <Variant mode="AMBIENT" target="alpha" value="0" />',
        f'      <Rectangle x="0" y="0" width="{CANVAS}" height="{CANVAS}">',
        f'        <Fill color="{color}" />',
        '      </Rectangle>',
        '    </PartDraw>',
    ]


def digits_xml(glyphs, size, corners, color, name):
    """The digits growing bolder, and thin in ambient mode, in a color."""
    return (time_xml(glyphs, size, corners, False, color, name)
            + time_xml(glyphs, size, corners, True, color, name))


def complication_text_xml(x, y, width, height, color, with_title, indent, align='CENTER'):
    """The complication's text, and its title after it, on one line, cut short
    with an ellipsis when too long for its width."""
    template = '%s %s' if with_title else '%s'
    parameters = ['[COMPLICATION.TEXT]'] + (['[COMPLICATION.TITLE]'] if with_title else [])
    return ([f'{indent}<PartText x="{x}" y="{y}" width="{width}" height="{height}">',
             f'{indent}  <Text align="{align}" ellipsis="TRUE" maxLines="1">',
             f'{indent}    <Font family="SYNC_TO_DEVICE" size="{COMPLICATION_FONT_SIZE}" color="{color}">',
             f'{indent}      <Template><![CDATA[{template}]]>']
            + [f'{indent}        <Parameter expression="{p}" />' for p in parameters]
            + [f'{indent}      </Template>',
               f'{indent}    </Font>',
               f'{indent}  </Text>',
               f'{indent}</PartText>'])


def complication_icon_xml(x, y, size, color, indent):
    """The complication's monochromatic icon, in the digits' color."""
    return [f'{indent}<PartImage x="{x}" y="{y}" width="{size}" height="{size}" tintColor="{color}">',
            f'{indent}  <Image resource="[COMPLICATION.MONOCHROMATIC_IMAGE]" />',
            f'{indent}</PartImage>']


def complication_line_xml(y, height, color, indent, text_optional=False):
    """One line of text, with the icon before it when there is one, and the
    title after the text when there is one. A ranged value may have no text:
    then its icon alone, centered, or nothing."""
    w = COMPLICATION_WIDTH
    icon = COMPLICATION_ICON
    icon_y = y + (height - icon) // 2
    # With an icon, the text right after it, to 4 from the right edge
    text_x = COMPLICATION_ICON_X + icon + COMPLICATION_ICON_GAP
    text_width = w - text_x - 4
    image, title = '[COMPLICATION.MONOCHROMATIC_IMAGE] != null', '[COMPLICATION.TITLE] != null'
    text = ' && [COMPLICATION.TEXT] != null' if text_optional else ''
    # (name, expression, icon, title, text)
    cases = [
        ('icon_title', f'{image} && {title}{text}', True, True, True),
        ('icon', f'{image}{text}', True, False, True),
        ('title', f'{title}{text}', False, True, True),
    ]
    if text_optional:
        cases += [('text', '[COMPLICATION.TEXT] != null', False, False, True),
                  ('icon_only', image, True, False, False)]
    out = [f'{indent}<Condition>', f'{indent}  <Expressions>']
    out += [f'{indent}    <Expression name="{name}"><![CDATA[{expression}]]></Expression>'
            for name, expression, _, _, _ in cases]
    out.append(f'{indent}  </Expressions>')
    inner = indent + '    '
    for name, _, with_icon, with_title, with_text in cases:
        out.append(f'{indent}  <Compare expression="{name}">')
        if with_icon and not with_text:
            out += complication_icon_xml((w - icon) // 2, icon_y, icon, color, inner)
        elif with_icon:
            out += complication_icon_xml(COMPLICATION_ICON_X, icon_y, icon, color, inner)
            out += complication_text_xml(text_x, y, text_width, height, color, with_title, inner, 'START')
        else:
            out += complication_text_xml(4, y, w - 8, height, color, with_title, inner)
        out.append(f'{indent}  </Compare>')
    if not text_optional:
        # A short text always has its text
        out.append(f'{indent}  <Default>')
        out += complication_text_xml(4, y, w - 8, height, color, False, inner)
        out.append(f'{indent}  </Default>')
    out.append(f'{indent}</Condition>')
    return out


def complications_xml(color):
    """The two complication slots: sober, in the digits' color, without a
    background; nothing drawn when empty; hidden in ambient mode. A tap opens
    the complication's own action, as for any slot."""
    w, h = COMPLICATION_WIDTH, COMPLICATION_HEIGHT
    left = (CANVAS - w) // 2
    bar_x, bar_width, bar_height = 20, w - 40, 6
    fraction = ('(clamp([COMPLICATION.RANGED_VALUE_VALUE], [COMPLICATION.RANGED_VALUE_MIN], '
                '[COMPLICATION.RANGED_VALUE_MAX]) - [COMPLICATION.RANGED_VALUE_MIN]) / '
                '([COMPLICATION.RANGED_VALUE_MAX] - [COMPLICATION.RANGED_VALUE_MIN])')
    out = []
    for slot_id, name, top in COMPLICATION_SLOTS:
        out += [
            f'    <ComplicationSlot slotId="{slot_id}" displayName="@string/{name}" x="{left}" y="{top}" '
            f'width="{w}" height="{h}" supportedTypes="{COMPLICATION_TYPES}" isCustomizable="TRUE">',
            '      <Variant mode="AMBIENT" target="alpha" value="0" />',
            f'      <BoundingRoundBox x="0" y="0" width="{w}" height="{h}" cornerRadius="{h // 2}" />',
            '      <Complication type="SHORT_TEXT">',
        ]
        out += complication_line_xml(0, h, color, '        ')
        out += ['      </Complication>', '      <Complication type="RANGED_VALUE">']
        # The value, with its icon and title, above a bar that fills up.
        out += complication_line_xml(0, h - bar_height - 6, color, '        ', text_optional=True)
        bar = (f'x="{bar_x}" y="{h - bar_height - 2}" width="{bar_width}" height="{bar_height}"')
        rounded = (f'x="0" y="0" width="{bar_width}" height="{bar_height}" '
                   f'cornerRadiusX="{bar_height // 2}" cornerRadiusY="{bar_height // 2}"')
        out += [
            # The bar's track, faint, then its value
            f'        <PartDraw {bar} alpha="77">',
            f'          <RoundRectangle {rounded}>',
            f'            <Fill color="{color}" />',
            '          </RoundRectangle>',
            '        </PartDraw>',
            f'        <PartDraw {bar}>',
            f'          <RoundRectangle {rounded}>',
            f'            <Fill color="{color}" />',
            f'            <Transform target="width" value={quoteattr(f"{bar_width} * ({fraction})")} />',
            '          </RoundRectangle>',
            '        </PartDraw>',
            '      </Complication>',
            '      <Complication type="MONOCHROMATIC_IMAGE">',
        ]
        out += complication_icon_xml((w - 32) // 2, (h - 32) // 2, 32, color, '        ')
        out += [
            '      </Complication>',
            '      <Complication type="SMALL_IMAGE">',
            f'        <PartImage x="{(w - 40) // 2}" y="{(h - 40) // 2}" width="40" height="40">',
            '          <Image resource="[COMPLICATION.SMALL_IMAGE]" />',
            '        </PartImage>',
            '      </Complication>',
            '    </ComplicationSlot>',
        ]
    return out


def watchface_xml(glyphs):
    for english, _, dark, light in PALETTES:
        assert (contrast(dark, light) >= MIN_CONTRAST
                or english in CONTRAST_EXCEPTIONS), f'{english}: contrast too low'
    default = [english for english, _, _, _ in PALETTES].index(DEFAULT_PALETTE)
    size, corners = layout()
    out = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<!-- Generated by lslt/wear-os/generate.py from lslt/pebble/src/c/digits.c: do not edit. -->',
        f'<WatchFace width="{CANVAS}" height="{CANVAS}" clipShape="CIRCLE">',
        '  <Metadata key="CLOCK_TYPE" value="DIGITAL" />',
        '  <Metadata key="PREVIEW_TIME" value="12:34:56" />',
        '  <UserConfigurations>',
        f'    <ColorConfiguration id="palette" displayName="@string/palette" defaultValue="{default}">',
    ]
    # Two colors per option: the background, then the digits. (With a single
    # color, the watch face would not follow the editor.)
    out += [f'      <ColorOption id="{index}" displayName="@string/palette{index}" '
            f'colors="#FF{dark} #FF{light}" />'
            for index, (_, _, dark, light) in enumerate(PALETTES)]
    out += [
        '    </ColorConfiguration>',
        '  </UserConfigurations>',
        '  <Scene backgroundColor="#FF000000">',
    ]
    out += background_xml('[CONFIGURATION.palette.0]', 'background')
    out += digits_xml(glyphs, size, corners, '[CONFIGURATION.palette.1]', 'digits')
    out += complications_xml('[CONFIGURATION.palette.1]')
    out += ['  </Scene>', '</WatchFace>', '']
    return '\n'.join(out)


def strings_xml(french=False):
    out = ['<?xml version="1.0" encoding="utf-8"?>',
           '<!-- Generated by lslt/wear-os/generate.py: do not edit. -->',
           '<resources>']
    out += [f'  <string name="palette{index}">{french_name if french else english}</string>'
            for index, (english, french_name, _, _) in enumerate(PALETTES)]
    out += ['</resources>', '']
    return '\n'.join(out)


def render(glyphs, time, background, foreground, ambient=False, pixels=CANVAS):
    """The watch face at a time, drawn from the same Linears as the XML."""
    from PIL import Image, ImageDraw

    supersample = 4
    side = CANVAS * supersample
    image = Image.new('RGB', (side, side), '#000000')
    draw = ImageDraw.Draw(image)
    if not ambient:
        draw.rectangle((0, 0, side, side), fill=f'#{background}')
    hour, minute, second = time
    digits = [hour // 10, hour % 10, minute // 10, minute % 10]
    weights = [0] * 4 if ambient else [minute / 59, minute / 59, second / 59, second / 59]
    size, corners = layout()
    color = f'#{foreground}'
    for index, (digit, weight, (left, top)) in enumerate(zip(digits, weights, corners)):
        regular, bold = glyphs[digit]
        for x, y, width, height in glyph_rectangles(regular, bold, size, POSITIONS[index][2]):
            x0, y0 = (left + x(weight)) * supersample, (top + y(weight)) * supersample
            x1 = x0 + width(weight) * supersample
            y1 = y0 + height(weight) * supersample
            draw.rectangle((x0, y0, x1 - 1, y1 - 1), fill=color)
    mask = Image.new('L', (side, side), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, side - 1, side - 1), fill=255)
    round_image = Image.new('RGB', (side, side), '#000000')
    round_image.paste(image, mask=mask)
    return round_image.resize((pixels, pixels), Image.LANCZOS)


def check_complications_clear(glyphs):
    """Assert that no digit reaches a complication slot, at any hour, in 12 or
    24-hour mode, at the boldest the digits get (minute and second 59)."""
    import numpy as np
    w, h = COMPLICATION_WIDTH, COMPLICATION_HEIGHT
    left = (CANVAS - w) // 2
    for hour in range(24):
        for minute in (0, 59):
            lit = np.array(render(glyphs, (hour, minute, 59), '000000', 'FFFFFF').convert('L')) > 0
            for _, name, top in COMPLICATION_SLOTS:
                assert not lit[top:top + h, left:left + w].any(), f'{hour:02}:{minute:02} reaches {name}'


def ambient_light(glyphs):
    """The largest share of the screen the thin white digits light, over a day."""
    from PIL import ImageStat

    pixels = 150
    def light(time):
        image = render(glyphs, time, '000000', 'FFFFFF', ambient=True, pixels=pixels)
        lit = ImageStat.Stat(image.convert('L')).sum[0] / 255
        return lit / (3.14159 * (pixels / 2) ** 2)
    # Each digit lights its own area: the largest of each position adds up.
    hours = range(24)
    tens = max(light((hour // 10 * 10, 0, 0)) - light((0, 0, 0)) for hour in hours)
    units = max(light((hour % 10, 0, 0)) - light((0, 0, 0)) for hour in hours)
    minute_tens = max(light((0, minute * 10, 0)) - light((0, 0, 0)) for minute in range(6))
    minute_units = max(light((0, minute, 0)) - light((0, 0, 0)) for minute in range(10))
    return light((0, 0, 0)) + tens + units + minute_tens + minute_units


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--check', action='store_true',
                        help='fail if the XML files are not up to date')
    args = parser.parse_args()

    glyphs = read_glyphs(DIGITS_C)
    files = {
        WATCHFACE_XML: watchface_xml(glyphs),
        STRINGS_XML: strings_xml(),
        STRINGS_FR_XML: strings_xml(french=True),
    }

    if args.check:
        stale = [p for p, text in files.items()
                 if not p.exists() or p.read_text() != text]
        for path in stale:
            print(f'{path.relative_to(ROOT)} is not up to date: run lslt/wear-os/generate.py',
                  file=sys.stderr)
        sys.exit(1 if stale else 0)

    for path, text in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    PREVIEW_PNG.parent.mkdir(parents=True, exist_ok=True)
    render(glyphs, (12, 34, 56), '000000', 'FFFFFF', pixels=300).save(PREVIEW_PNG)
    check_complications_clear(glyphs)
    share = ambient_light(glyphs)
    assert share <= MAX_AMBIENT_LIGHT, f'ambient mode lights {share:.0%} of the screen'
    print(f'Ambient mode lights {share:.1%} of the screen at most (limit {MAX_AMBIENT_LIGHT:.0%}).')

    STORE_DIR.mkdir(exist_ok=True)
    presets = {english: (dark, light) for english, _, dark, light in PALETTES}
    for stale in STORE_DIR.glob('screenshot-*.png'):
        stale.unlink()
    for index, (name, time) in enumerate(STORE_SHOTS, start=1):
        render(glyphs, time, *presets[name], pixels=STORE_SIZE).save(
            STORE_DIR / f'screenshot-{index}.png')
    # The icon: the watch face, centered, touching the edges (WO-G4).
    render(glyphs, ICON_TIME, *presets[DEFAULT_PALETTE], pixels=ICON_SIZE).save(
        STORE_DIR / 'icon.png')

    PREVIEWS_DIR.mkdir(exist_ok=True)
    for slug, time in PREVIEW_SHOTS:
        render(glyphs, time, *PREVIEW_COLORS).save(PREVIEWS_DIR / f'{slug}.png')
    render(glyphs, PREVIEW_SHOTS[1][1], *PREVIEW_COLORS, ambient=True).save(
        PREVIEWS_DIR / 'ambient.png')


if __name__ == '__main__':
    main()
