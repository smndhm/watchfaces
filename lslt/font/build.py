#!/usr/bin/env python3
"""
Build LSLT's variable font from the digits of the Pebble watch face.

Usage: lslt/font/build.py [--check]

lslt/pebble/src/c/digits.c holds each digit, 0 to 9, as rectangles, in a
regular and a bold version with the same points: the two masters of a variable
font with a weight axis (wght), from 100, the regular digits, to 900, the bold
ones, every point moving linearly between them as on the watch faces. The font
has the digits and a space only: other characters come from the system's font.

Writes lslt/font/LSLT[wght].ttf, and lslt/wear-os/src/main/res/font/lslt.ttf
for the Wear OS watch face's complications. Needs fontTools.
"""
import argparse
import importlib.util
import io
import sys
from pathlib import Path

from fontTools.designspaceLib import AxisDescriptor, DesignSpaceDocument, SourceDescriptor
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools import varLib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FONT = HERE / 'LSLT[wght].ttf'
WEAR_OS_FONT = ROOT / 'wear-os' / 'src' / 'main' / 'res' / 'font' / 'lslt.ttf'

FAMILY = 'LSLT'
UNITS_PER_EM = 1000
# The glyphs' space: x from 2, y from 0 to 44, 45 units high, scaled so that
# the digits are 880 units high, as figures of a text at its cap height.
SCALE = 20
SIDE_BEARING = 2
WEIGHTS = (100, 900)
NAMES = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine']


def read_glyphs():
    """The digits, {digit: (regular, bold)}, as generate.py reads them."""
    spec = importlib.util.spec_from_file_location('generate', ROOT / 'wear-os' / 'generate.py')
    generate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(generate)
    return generate.read_glyphs(generate.DIGITS_C)


def master(glyphs, bold):
    """One master: every digit in its regular or bold version."""
    order = ['.notdef', 'space'] + NAMES
    builder = FontBuilder(UNITS_PER_EM, isTTF=True)
    builder.setupGlyphOrder(order)
    builder.setupCharacterMap({ord(' '): 'space', **{ord(str(d)): NAMES[d] for d in range(10)}})
    outlines, metrics = {}, {}
    empty = TTGlyphPen(None).glyph()
    outlines['.notdef'] = outlines['space'] = empty
    metrics['.notdef'] = metrics['space'] = (UNITS_PER_EM // 4, 0)
    for digit, versions in glyphs.items():
        contours = versions[1 if bold else 0]
        pen = TTGlyphPen(None)
        for contour in contours:
            # Clockwise, as TrueType draws its outer contours: digits.c has them
            # counterclockwise, and the same way all, so that overlaps fill.
            points = [(x * SCALE, y * SCALE) for x, y in reversed(contour)]
            pen.moveTo(points[0])
            for point in points[1:]:
                pen.lineTo(point)
            pen.closePath()
        outlines[NAMES[digit]] = pen.glyph()
        right = max(x for contour in contours for x, _ in contour)
        metrics[NAMES[digit]] = ((right + SIDE_BEARING) * SCALE, SIDE_BEARING * SCALE)
    builder.setupGlyf(outlines)
    builder.setupHorizontalMetrics(metrics)
    builder.setupHorizontalHeader(ascent=900, descent=-100)
    builder.setupOS2(sTypoAscender=900, sTypoDescender=-100, sTypoLineGap=0,
                     usWinAscent=900, usWinDescent=100, sCapHeight=880, sxHeight=880,
                     usWeightClass=WEIGHTS[1] if bold else WEIGHTS[0])
    builder.setupNameTable({'familyName': FAMILY, 'styleName': 'Black' if bold else 'Thin',
                            'manufacturer': 'smndhm', 'version': 'Version 1.000'})
    builder.setupPost()
    builder.setupHead(unitsPerEm=UNITS_PER_EM)
    font = builder.font
    # Its rectangles overlap: tell renderers, so that they fill the overlaps.
    for name in NAMES:
        glyph = font['glyf'][name]
        if glyph.numberOfContours > 0:
            glyph.flags[0] |= 0x40
    return font


def build():
    """The variable font, as bytes."""
    glyphs = read_glyphs()
    document = DesignSpaceDocument()
    axis = AxisDescriptor()
    axis.tag, axis.name = 'wght', 'Weight'
    axis.minimum, axis.default, axis.maximum = WEIGHTS[0], WEIGHTS[0], WEIGHTS[1]
    document.addAxis(axis)
    for bold in (False, True):
        source = SourceDescriptor()
        source.font = master(glyphs, bold)
        source.location = {'Weight': WEIGHTS[1] if bold else WEIGHTS[0]}
        source.styleName = 'Black' if bold else 'Thin'
        document.addSource(source)
    font, _, _ = varLib.build(document)
    font['name'].setName('Thin', 2, 3, 1, 0x409)
    # Fixed dates, so that a build gives the same bytes each time
    font['head'].created = font['head'].modified = 3786825600  # 2024-01-01
    out = io.BytesIO()
    font.save(out)
    return out.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--check', action='store_true', help='fail if the fonts are not up to date')
    args = parser.parse_args()
    data = build()
    # The font reads back
    TTFont(io.BytesIO(data))
    files = [FONT, WEAR_OS_FONT]
    if args.check:
        stale = [path for path in files if not path.exists() or path.read_bytes() != data]
        for path in stale:
            print(f'{path.relative_to(ROOT.parent)} is not up to date: run lslt/font/build.py', file=sys.stderr)
        sys.exit(1 if stale else 0)
    for path in files:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        print(f'{path.relative_to(ROOT.parent)}: {len(data)} bytes')


if __name__ == '__main__':
    main()
