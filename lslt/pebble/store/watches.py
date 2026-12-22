#!/usr/bin/env python3
"""
Put LSLT's store screenshots in pictures of Pebble watches, for the banner.

Usage: lslt/pebble/store/watches.py

The pictures are CloudPebble's (MIT License, github.com/pebble/cloudpebble,
ide/static/ide/img/pebbles/): pebble-black.png (tintin-black.png), the
original Pebble, its 144 × 168 screen at 46, 104; pebble-time-black.png
(snowy-black.png), the Pebble Time, its screen at 50, 91, its corners rounded;
pebble-time-round-black.png (spalding-20mm-black.png), the Pebble Time Round,
its 180-pixel round screen at 35.5, 85.5. Each watch is scaled to SCALE, and to STORY_SCALE for the
story as story-watch-*.png, to
fit the banner three abreast, spaced, their digits
from the thinnest to the boldest: 00:00, 12:34, 23:59, and written as watch-*.png next to this script.
"""
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
SCREENSHOTS = HERE.parent / 'screenshots' / 'store'
# The banner's own, from screenshots/config.json, taken by the Pebble workflow
BANNER_SCREENSHOTS = HERE / 'screenshots'
SCALE = 0.42
# The story's, larger
STORY_SCALE = 2.0
WATCHES = [
    # picture, its screen (left, top), its shape, screenshot, out
    ('pebble-black.png', (46, 104), 'rectangle', 'aplite/00-00.png', 'watch-original.png'),
    ('pebble-time-black.png', (50, 91), 'rounded', 'basalt/pebble-12-34.png', 'watch-time.png'),
    ('pebble-time-round-black.png', (35.5, 85.5), 'round', 'chalk/2-christmas.png', 'watch-time-round.png'),
]

for picture, (left, top), shape, screenshot, out in WATCHES:
    watch = Image.open(HERE / picture).convert('RGBA')
    own = BANNER_SCREENSHOTS / screenshot
    screen = Image.open(own if own.exists() else SCREENSHOTS / screenshot).convert('RGBA')
    # Drawn at four times the size, for the round screen's edge, then scaled down
    big = watch.resize((watch.width * 4, watch.height * 4), Image.NEAREST)
    face = screen.resize((screen.width * 4, screen.height * 4), Image.NEAREST)
    mask = Image.new('L', face.size, 0)
    draw = ImageDraw.Draw(mask)
    if shape == 'round':
        draw.ellipse((0, 0, face.width - 1, face.height - 1), fill=255)
    elif shape == 'rounded':
        draw.rounded_rectangle((0, 0, face.width - 1, face.height - 1), radius=24, fill=255)
    else:
        draw.rectangle((0, 0, face.width - 1, face.height - 1), fill=255)
    big.paste(face, (round(left * 4), round(top * 4)), mask)
    for scale, name in ((SCALE, out), (STORY_SCALE, f'story-{out}')):
        small = big.resize((round(watch.width * scale), round(watch.height * scale)), Image.LANCZOS)
        small.save(HERE / name)
        print(name, small.size)
