#!/usr/bin/env python3
"""
Generate the LSLT Wear OS watch face (Watch Face Format) from the Pebble glyphs.

Usage: wearos/lslt/generate.py [--check]

Reads the regular and bold rectangles of each digit from
watchfaces/lslt/src/c/digits.c, so both watch faces share one drawing, and writes:

  src/main/res/raw/watchface.xml             the watch face
  src/main/res/values/palettes_strings.xml    the names of the palettes
  src/main/res/values-fr/palettes_strings.xml the names of the palettes in French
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
import re
import sys
from pathlib import Path
from xml.sax.saxutils import quoteattr

ROOT = Path(__file__).resolve().parent
DIGITS_C = ROOT.parent.parent / 'watchfaces' / 'lslt' / 'src' / 'c' / 'digits.c'
RES = ROOT / 'src' / 'main' / 'res'
WATCHFACE_XML = RES / 'raw' / 'watchface.xml'
STRINGS_XML = RES / 'values' / 'palettes_strings.xml'
STRINGS_FR_XML = RES / 'values-fr' / 'palettes_strings.xml'
PREVIEW_PNG = RES / 'drawable-nodpi' / 'preview.png'
PREVIEWS_DIR = ROOT / 'previews'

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

# Palettes: names in English and French, the dark and the light color. Both
# are picked with one setting, and another swaps them. Each must reach the
# WCAG contrast of 4.5:1 for text, checked below.
PALETTES = [
    ('Black and white', 'Noir et blanc', '000000', 'FFFFFF'),
    ('Fir and lime', 'Vert sapin et citron', '0B3D2E', 'E4F04E'),
    ('Violet and yellow', 'Violet et jaune', '3D1A78', 'FFD500'),
    ('Plum and peach', 'Prune et pêche', '4A1942', 'FFC09F'),
    ('Burgundy and pink', 'Bordeaux et rose', '6D071A', 'F8C8DC'),
    ('Navy and sky blue', 'Marine et bleu ciel', '1D3557', 'A8DADC'),
    ('Navy and orange', 'Marine et orange', '023047', 'FFB703'),
    ('Forest and mint', 'Forêt et menthe', '0B3D2E', 'B7E4C7'),
    ('Klein and yellow', 'Klein et jaune', '002FA7', 'FFD500'),
    ('Brick and cream', 'Brique et crème', '9B2226', 'FAF3DD'),
    ('Indigo and lavender', 'Indigo et lavande', '2B2D6E', 'C8B6FF'),
    ('Blue and yellow', 'Bleu et jaune', '0F4C81', 'FFD500'),
    ('Violet and orange', 'Violet et orange', '3D1A78', 'FF8C42'),
    ('Klein and pink', 'Klein et rose', '002FA7', 'F8C8DC'),
    ('Emerald and cream', 'Émeraude et crème', '00674F', 'FAF3DD'),
    ('Magenta and pink', 'Magenta et rose', 'BB2649', 'FFE4E8'),
    ('Pebble', 'Pebble', '0000AA', 'FF55FF'),
]
DEFAULT_PALETTE = 'Black and white'
MIN_CONTRAST = 4.5

# Custom colors, for any other pair: 10 families of 10 colors, light to dark,
# named after their family and rank ("Blue 6"). They hold the colors of the
# palettes, colors too close to tell apart on a watch merged, and are
# completed with the colors farthest from all others (CIEDE2000).
CUSTOM_COLORS = [
    ('Gray', 'Gris', ['FFFFFF', 'DFDFDF', 'C0C0C0', 'A2A2A2', '858585', '696969', '4E4E4E', '353535', '1E1E1E', '000000']),
    ('Red', 'Rouge', ['FF8877', 'FF6688', 'BB7766', 'FF1111', 'BB6677', 'BB4422', 'BB2649', '9B2226', '6D071A', '442222']),
    ('Pink', 'Rose', ['FFE4E8', 'F8C8DC', 'FF88CC', 'FF55FF', 'BB66AA', 'EE0088', 'BB00AA', '884466', '771177', '4A1942']),
    ('Orange', 'Orange', ['FFCC88', 'FFC09F', 'FFB703', 'FF9900', 'FF8C42', 'CC9955', 'FF6633', 'CC6611', '997722', '995500']),
    ('Brown', 'Brun', ['888855', '666633', '775544', '775500', '883300', '554433', '444422', '663322', '553300', '332211']),
    ('Yellow', 'Jaune', ['FAF3DD', 'E4F04E', 'FFD500', 'DDCC77', 'BBCC55', 'BBAA66', 'AAAA00', 'BB9922', '778800', '554400']),
    ('Green', 'Vert', ['33FFCC', '00FF66', 'B7E4C7', '33BB00', '00AA77', '559944', '448877', '007700', '004400', '0B3D2E']),
    ('Teal', 'Turquoise', ['00FFFF', 'A8DADC', '55DDEE', '22CCFF', '33CCAA', '00BBBB', '2299BB', '009999', '006677', '00674F']),
    ('Blue', 'Bleu', ['66AAFF', '6677FF', '0077BB', '5544FF', '0F4C81', '002FA7', '2B2D6E', '1D3557', '0000AA', '023047']),
    ('Purple', 'Violet', ['C8B6FF', 'BB88FF', 'AA55EE', '7755AA', '8800CC', '663399', '3300EE', '553366', '3D1A78', '110044']),
]
# Styles: the palette or the custom colors, on their side or inverted, with the
# background, digits and ambient digits colors each draws.
PALETTE_DARK, PALETTE_LIGHT = '[CONFIGURATION.palette.0]', '[CONFIGURATION.palette.1]'
CUSTOM_BACKGROUND, CUSTOM_DIGITS = '[CONFIGURATION.background.0]', '[CONFIGURATION.foreground.0]'
STYLES = [
    ('palette', PALETTE_DARK, PALETTE_LIGHT, PALETTE_LIGHT),
    ('palette_inverted', PALETTE_LIGHT, PALETTE_DARK, PALETTE_LIGHT),
    ('custom', CUSTOM_BACKGROUND, CUSTOM_DIGITS, CUSTOM_DIGITS),
    ('custom_inverted', CUSTOM_DIGITS, CUSTOM_BACKGROUND, CUSTOM_DIGITS),
]
DEFAULT_CUSTOM_BACKGROUND = '000000'
DEFAULT_CUSTOM_FOREGROUND = 'FFFFFF'

# In ambient mode, when the watch is not looked at, it only redraws once a
# minute and should keep most of the screen off: the background goes black and
# the four digits stay thin, in the light color of the palette, or in the
# custom foreground color.

# Previews: the times and colors of watchfaces/lslt/screenshots/config.json.
PREVIEW_SHOTS = [('thin', (0, 0, 0)), ('mid', (12, 34, 56)), ('bold', (23, 58, 56))]
PREVIEW_COLORS = ('0000AA', 'FF55FF')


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


def drawing_xml(glyphs, size, corners, background, foreground, ambient, name):
    """Background and digits, in the colors these configuration values give."""
    out = [
        f'    <PartDraw name="{name}_background" x="0" y="0" width="{CANVAS}" height="{CANVAS}">',
        '      <Variant mode="AMBIENT" target="alpha" value="0" />',
        f'      <Rectangle x="0" y="0" width="{CANVAS}" height="{CANVAS}">',
        f'        <Fill color="{background}" />',
        '      </Rectangle>',
        '    </PartDraw>',
    ]
    out += time_xml(glyphs, size, corners, False, foreground, name)
    out += time_xml(glyphs, size, corners, True, ambient, name)
    return out


def custom_colors():
    """(english name, french name, RRGGBB) of the 100 custom colors, in order."""
    return [(f'{english} {rank}', f'{french} {rank}', color)
            for english, french, colors in CUSTOM_COLORS
            for rank, color in enumerate(colors, start=1)]


def indent(lines, spaces):
    return [' ' * spaces + line for line in lines]


def watchface_xml(glyphs):
    for english, _, dark, light in PALETTES:
        assert contrast(dark, light) >= MIN_CONTRAST, f'{english}: contrast too low'
    customs = custom_colors()
    colors = [color for _, _, color in customs]
    assert len(colors) == len(set(colors)) <= 100, 'custom colors: 100 at most, all different'
    assert all(color in colors for _, _, dark, light in PALETTES for color in (dark, light))
    default = [english for english, _, _, _ in PALETTES].index(DEFAULT_PALETTE)
    size, corners = layout()
    out = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<!-- Generated by wearos/lslt/generate.py from watchfaces/lslt/src/c/digits.c: do not edit. -->',
        f'<WatchFace width="{CANVAS}" height="{CANVAS}" clipShape="CIRCLE">',
        '  <Metadata key="CLOCK_TYPE" value="DIGITAL" />',
        '  <Metadata key="PREVIEW_TIME" value="12:34:56" />',
        '  <UserConfigurations>',
        f'    <ColorConfiguration id="palette" displayName="@string/palette" defaultValue="{default}">',
    ]
    # Two colors per option: the dark one, then the light one. (With a single
    # color, the watch face would not follow the editor either.)
    out += [f'      <ColorOption id="{index}" displayName="@string/palette{index}" '
            f'colors="#FF{dark} #FF{light}" />'
            for index, (_, _, dark, light) in enumerate(PALETTES)]
    out += [
        '    </ColorConfiguration>',
        # One setting picks the colors and their side: two switches, nested,
        # do not follow the editor.
        '    <ListConfiguration id="style" displayName="@string/style" defaultValue="palette">',
    ]
    out += [f'      <ListOption id="{style}" displayName="@string/style_{style}" />'
            for style, _, _, _ in STYLES]
    out += [
        '    </ListConfiguration>',
    ]
    for config, default_color in (('background', DEFAULT_CUSTOM_BACKGROUND),
                                  ('foreground', DEFAULT_CUSTOM_FOREGROUND)):
        out.append(f'    <ColorConfiguration id="{config}" displayName="@string/{config}" '
                   f'defaultValue="{colors.index(default_color)}">')
        # The color twice, as above.
        out += [f'      <ColorOption id="{index}" displayName="@string/custom{index}" '
                f'colors="#FF{color} #FF{color}" />'
                for index, color in enumerate(colors)]
        out.append('    </ColorConfiguration>')
    out += [
        '  </UserConfigurations>',
        '  <Scene backgroundColor="#FF000000">',
        # One drawing per style. In ambient mode each keeps its light color,
        # or the custom digits color, on black.
        '    <ListConfiguration id="style">',
    ]
    for style, background, foreground, ambient in STYLES:
        out += [
            f'      <ListOption id="{style}">',
            f'        <Group name="{style}" x="0" y="0" width="{CANVAS}" height="{CANVAS}">',
        ]
        out += indent(drawing_xml(glyphs, size, corners, background, foreground, ambient, style), 6)
        out += ['        </Group>', '      </ListOption>']
    out += ['    </ListConfiguration>', '  </Scene>', '</WatchFace>', '']
    return '\n'.join(out)


def strings_xml(french=False):
    out = ['<?xml version="1.0" encoding="utf-8"?>',
           '<!-- Generated by wearos/lslt/generate.py: do not edit. -->',
           '<resources>']
    out += [f'  <string name="palette{index}">{french_name if french else english}</string>'
            for index, (english, french_name, _, _) in enumerate(PALETTES)]
    out += [f'  <string name="custom{index}">{french_name if french else english}</string>'
            for index, (english, french_name, _) in enumerate(custom_colors())]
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
            print(f'{path.relative_to(ROOT)} is not up to date: run wearos/lslt/generate.py',
                  file=sys.stderr)
        sys.exit(1 if stale else 0)

    for path, text in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    PREVIEW_PNG.parent.mkdir(parents=True, exist_ok=True)
    render(glyphs, (12, 34, 56), '000000', 'FFFFFF', pixels=300).save(PREVIEW_PNG)
    PREVIEWS_DIR.mkdir(exist_ok=True)
    for slug, time in PREVIEW_SHOTS:
        render(glyphs, time, *PREVIEW_COLORS).save(PREVIEWS_DIR / f'{slug}.png')
    render(glyphs, PREVIEW_SHOTS[1][1], *PREVIEW_COLORS, ambient=True).save(
        PREVIEWS_DIR / 'ambient.png')


if __name__ == '__main__':
    main()
