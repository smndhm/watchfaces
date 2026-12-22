#!/usr/bin/env python3
"""
Put LSLT's watch face in the teaser's round watch, in three sizes, for the
feature graphic.

Usage: lslt/wear-os/store/watches.py

The watch is teaser/round_watch.py's, its strap cut above and below; its
screen shows the watch face from the thinnest digits to the boldest: 00:00 in
black and white, 12:34 in the Pebble colors, 23:59 in the Christmas ones.
Writes watch-*.png next to this script, each its own width.
"""
import importlib.util
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
# The height kept, in screen diameters: the case, and the strap beyond the
# graphic's edges
HEIGHT = 6.6
# The strap's length, each side of the center, longer than the teaser's
STRAP = 5400
# Three sizes of watch, as Wear OS watches come in, smallest to largest
WATCHES = [
    ('watch-00-00.png', (0, 0, 0), 'Black and white', 144),
    ('watch-12-34.png', (12, 34, 56), 'Pebble', 168),
    ('watch-23-59.png', (23, 59, 55), 'Christmas', 192),
]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    generate = load('generate', HERE.parent / 'generate.py')
    round_watch = load('round_watch', HERE / 'teaser' / 'round_watch.py')
    glyphs = generate.read_glyphs(generate.DIGITS_C)
    colors = {palette[0]: palette[2:] for palette in generate.PALETTES}
    round_watch.LENGTH = STRAP
    picture, glass, (cx, cy) = round_watch.build()
    diameter = round_watch.S
    for out, time, palette, width in WATCHES:
        background, foreground = colors[palette]
        face = generate.render(glyphs, time, background, foreground, pixels=diameter).convert('RGBA')
        mask = Image.new('L', face.size, 0)
        ImageDraw.Draw(mask).ellipse((0, 0, diameter - 1, diameter - 1), fill=255)
        watch = picture.copy()
        watch.paste(face, (round(cx - diameter / 2), round(cy - diameter / 2)), mask)
        watch.alpha_composite(glass)
        half = HEIGHT * diameter / 2
        watch = watch.crop(watch.getbbox()[:1] + (round(cy - half),) + watch.getbbox()[2:3] + (round(cy + half),))
        watch = watch.resize((width, round(watch.height * width / watch.width)), Image.LANCZOS)
        watch.save(HERE / out)
        print(out, watch.size)


if __name__ == '__main__':
    main()
