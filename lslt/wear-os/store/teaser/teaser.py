#!/usr/bin/env python3
"""
Make the teaser of LSLT's Wear OS version: a story, 1080 × 1920.

Usage: lslt/wear-os/store/teaser/teaser.py [--size 1080x1920] [--no-fade] [--out teaser.mp4]

--size gives another frame, --center the watch's place in
it; --no-fade
leaves out the fades at the start and the end.

A Pebble Time shows LSLT, its 144 × 168 screen those of the store's GIF, the
time going by from 12:30 to 12:40, the whole frame in slightly large pixels.
The camera zooms in until the screen fills the frame, beyond its edges, its
pixels 12 wide: a reflective screen, grey background, off-white digits. The
Wear OS watch face takes its place on the same pixels, which grow smaller as
the screen turns into a LED one, deep black and glowing white, its shape from
the Pebble's rounded rectangle to a circle; then the camera zooms out to a
round watch, round_watch.py's, a reflection sweeping its glass, and the video
fades to black.

The Pebble Time is CloudPebble's picture (MIT License, github.com/pebble/cloudpebble,
ide/static/ide/img/pebbles/snowy-black.png), pebble.png, its screen at 50, 91,
its strap drawn on to the frame's edges, open. The round watch is drawn by
round_watch.py, in high definition, without any brand.
Needs Pillow, NumPy and ffmpeg; writes teaser.mp4 next to this script.
"""
import argparse
import importlib.util
import math
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
WEAR_OS = HERE.parent.parent
GENERATE = WEAR_OS / 'generate.py'
PEBBLE_GIF = WEAR_OS.parent / 'pebble' / 'screenshots' / 'store' / 'animation' / 'basalt.gif'
PEBBLE_PICTURE = HERE / 'pebble.png'

WIDTH, HEIGHT = 1080, 1920
CENTER = (WIDTH / 2, HEIGHT / 2)
FPS = 30
SECONDS = 11

# The time, in seconds of the hour 12, from 12:30 to 12:40 over the video but
# its last second: about a second a minute, for the minute digits to be seen
# growing bolder.
TIME_FROM, TIME_TO, TIME_END = 30 * 60, 40 * 60, 10.0

# One steady move, in seconds: zoom in, the watch fading to black as the
# screen fills the frame, the Pebble's digits giving way to the Wear OS watch
# face's at the same size, the screen sharpening and turning from reflective
# to LED, zoom out, the round watch coming back.
# The camera holds on the Pebble's large pixels, and on the round watch at
# the end, a reflection sweeping its glass, before a short fade to black.
ZOOM_IN = (1.0, 3.8)
SWAP = (4.1, 4.3)
SHARPEN = (4.3, 5.9)
ZOOM_OUT = (5.9, 8.6)
SWEEP = (8.8, 9.8)
FADE_IN = (0.0, 0.5)
FADE_OUT = (10.5, 11.0)
# The whole frame in slightly large pixels at first, the watch too, until the
# screen sharpens.
FRAME_PIXELS = 4

# The Pebble Time: its 144 × 168 screen drawn 2.5 times larger, until the zoom
# makes each pixel 12 pixels wide: the screen then fills the frame, beyond its
# edges, and the watch is out of sight.
PEBBLE_SCREEN = (144, 168)
PEBBLE_PICTURE_SCREEN = (50, 91)
PEBBLE_SCREEN_RADIUS = 6
PEBBLE_SCALE = 2.5
PIXEL = 12
PEBBLE_ZOOM_MAX = PIXEL / PEBBLE_SCALE
# The round watch: a 600-pixel round screen, after the zoom out. Its digits, at
# their boldest, are 736 of the watch face's 1080 pixels high, the Pebble's 141
# of its 168: zoomed in, the watch face's digits are as large as the Pebble's.
ROUND_SCREEN = 600
ROUND_ZOOM_MAX = 141 * PIXEL * 1080 / 736 / ROUND_SCREEN
# The size of the pixels as the screen sharpens, from the Pebble's to 1.
STEPS = [12, 10, 8, 6, 4, 3, 2, 1]

# The screens: reflective (the Pebble's: grey background, off-white digits),
# and LED (deep black, white glowing).
REFLECTIVE = ((28, 29, 27), (222, 224, 214))
LED = ((0, 0, 0), (255, 255, 255))
GLOW = 0.45

# One plain background, the same all along
BACKGROUND = ('#121212', '#121212')
# The rows of the pictures' straps that are the strap itself: their ends fade
# to dark.
STRAP_ROWS = (16, 16)
BACKDROP = None
ROUND = None


def load_generate():
    spec = importlib.util.spec_from_file_location('generate', GENERATE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def linear(t, span):
    """0 before the span, 1 after, linear within it."""
    start, end = span
    return min(1.0, max(0.0, (t - start) / (end - start)))


def zoom(t, span, start, end):
    """A zoom that looks steady: linear in its logarithm."""
    return math.exp(math.log(start) + (math.log(end) - math.log(start)) * linear(t, span))


def mix(a, b, x):
    return tuple(a[c] + (b[c] - a[c]) * x for c in range(3))


def background():
    top, bottom = (np.array(Image.new('RGB', (1, 1), color).getpixel((0, 0)), float) for color in BACKGROUND)
    column = top + (bottom - top) * np.linspace(0, 1, HEIGHT)[:, None]
    return Image.fromarray(np.repeat(column[:, None, :], WIDTH, axis=1).astype(np.uint8))


def shadow(image, box, ellipse=False):
    """A soft shadow under the watch's case."""
    small = 8
    mask = Image.new('L', (WIDTH // small, HEIGHT // small), 0)
    x0, y0, x1, y1 = [value / small for value in box]
    draw = ImageDraw.Draw(mask)
    shape = (x0, y0 + 4, x1, y1 + 8)
    if ellipse:
        draw.ellipse(shape, fill=150)
    else:
        draw.rounded_rectangle(shape, radius=max(1, (x1 - x0) / 10), fill=150)
    mask = mask.filter(ImageFilter.GaussianBlur(max(1, (x1 - x0) / 14))).resize((WIDTH, HEIGHT), Image.BILINEAR)
    image.paste('#000000', mask=mask)


def open_strap(picture, above, below):
    """The picture with its strap drawn on, above and below rows longer, in
    place of its ends, which fade to dark, holes in the lower part."""
    top, bottom = STRAP_ROWS
    out = Image.new('RGBA', (picture.width, picture.height + above + below))
    out.paste(picture, (0, above))
    clean_top = picture.crop((0, top, picture.width, top + 1))
    out.paste(clean_top.resize((picture.width, above + top)), (0, 0))
    clean_bottom = picture.crop((0, picture.height - bottom - 1, picture.width, picture.height - bottom))
    out.paste(clean_bottom.resize((picture.width, below + bottom)), (0, above + picture.height - bottom))
    draw = ImageDraw.Draw(out)
    cx = picture.width / 2
    for y in range(above + picture.height + 40, out.height, 30):
        draw.ellipse((cx - 4, y - 6, cx + 4, y + 6), fill='#161616')
    return out


def watch(picture_path, screen_center, scale, ellipse):
    """The frame with the watch's picture, its screen centered on the frame's
    center, scale times larger, its strap open to the frame's edges."""
    image = BACKDROP.copy()
    picture = Image.open(picture_path).convert('RGBA')
    sx, sy = screen_center
    left, top = CENTER[0] - sx * scale, CENTER[1] - sy * scale
    shadow(image, (left + 0.06 * picture.width * scale, top + 0.12 * picture.height * scale,
                   left + 0.94 * picture.width * scale, top + 0.88 * picture.height * scale), ellipse)
    above = max(0, math.ceil(top / scale) + 2)
    below = max(0, math.ceil((HEIGHT - top) / scale - picture.height) + 2)
    picture = open_strap(picture, above, below)
    big = picture.resize((round(picture.width * scale), round(picture.height * scale)), Image.LANCZOS)
    image.paste(big, (round(left), round(top - above * scale)), big)
    return image


def panel(mask, size, led):
    """A screen showing mask's lit pixels, scaled to size: reflective at led 0,
    LED at 1, glowing."""
    lit_pixels = np.array(mask.resize(size, Image.NEAREST)) > 127
    background_color, foreground = (np.array(mix(a, b, led), float) for a, b in zip(REFLECTIVE, LED))
    image = np.where(lit_pixels[..., None], foreground, background_color)
    if led > 0:
        glow = Image.fromarray((lit_pixels * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(max(2, size[0] / 120)))
        image = image + np.array(glow, float)[..., None] * GLOW * led
    return Image.fromarray(np.clip(image, 0, 255).astype(np.uint8))


def aligned(face, size):
    """The lit pixels of the watch face, size wide, on the same grid as the
    Pebble's screen's pixels when it fills the frame, at full size."""
    diameter = face.width
    face_left = round(CENTER[0] - diameter / 2)
    face_top = round(CENTER[1] - diameter / 2)
    screen_left = round(CENTER[0] - PEBBLE_SCREEN[0] * PIXEL / 2)
    screen_top = round(CENTER[1] - PEBBLE_SCREEN[1] * PIXEL / 2)
    if size <= 1:
        return lit(face)
    pad_x = (size - (screen_left - face_left) % size) % size
    pad_y = (size - (screen_top - face_top) % size) % size
    padded = Image.new('RGB', (diameter + pad_x + size, diameter + pad_y + size))
    padded.paste(face, (pad_x, pad_y))
    cells = padded.resize((padded.width // size, padded.height // size), Image.BOX, box=(0, 0, padded.width // size * size, padded.height // size * size))
    mask = cells.convert('L').point(lambda value: 255 if value >= 128 else 0)
    mask = mask.resize((cells.width * size, cells.height * size), Image.NEAREST)
    return mask.crop((pad_x, pad_y, pad_x + diameter, pad_y + diameter))


def lit(image, size=1):
    """The lit pixels of a black and white image, in pixels size wide."""
    if size > 1:
        image = image.resize((round(image.width / size), round(image.height / size)), Image.BOX)
    return image.convert('L').point(lambda value: 255 if value >= 128 else 0)


def pebble(z, gif_frame, chrome):
    """The Pebble Time, zoomed z times on its screen; chrome how much of the
    watch shows around the screen, black at 0."""
    scale = z * PEBBLE_SCALE
    sw, sh = round(PEBBLE_SCREEN[0] * scale), round(PEBBLE_SCREEN[1] * scale)
    screen = panel(lit(gif_frame), (sw, sh), 0)
    mask = Image.new('L', screen.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, sw - 1, sh - 1), radius=PEBBLE_SCREEN_RADIUS * scale, fill=255)
    sx, sy = PEBBLE_PICTURE_SCREEN
    center = (sx + PEBBLE_SCREEN[0] / 2, sy + PEBBLE_SCREEN[1] / 2)
    frame = BACKDROP.copy()
    covered = sw >= WIDTH and sh >= HEIGHT
    if chrome > 0 and not covered:
        frame = Image.blend(frame, watch(PEBBLE_PICTURE, center, scale, ellipse=False), chrome)
    frame.paste(screen, (round(CENTER[0] - sw / 2), round(CENTER[1] - sh / 2)), mask)
    return frame


def inside(face, size, led):
    """The zoomed in screen showing the Wear OS watch face, its pixels size wide,
    from reflective to LED as led goes from 0 to 1, its shape from the Pebble's
    rounded rectangle to the round watch's circle."""
    diameter = face.width
    sw = round(PEBBLE_SCREEN[0] * PIXEL + (diameter - PEBBLE_SCREEN[0] * PIXEL) * led)
    sh = round(PEBBLE_SCREEN[1] * PIXEL + (diameter - PEBBLE_SCREEN[1] * PIXEL) * led)
    radius = PEBBLE_SCREEN_RADIUS * PIXEL + (diameter / 2 - PEBBLE_SCREEN_RADIUS * PIXEL) * led
    screen = panel(aligned(face, size), (diameter, diameter), led)
    left, top = (diameter - sw) // 2, (diameter - sh) // 2
    screen = screen.crop((left, top, left + sw, top + sh))
    mask = Image.new('L', screen.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, sw - 1, sh - 1), radius=min(radius, sw / 2, sh / 2), fill=255)
    frame = BACKDROP.copy()
    frame.paste(screen, (round(CENTER[0] - sw / 2), round(CENTER[1] - sh / 2)), mask)
    return frame


def round_watch(z, face, chrome, sweep=None):
    """The round watch, zoomed z times on its screen, showing face, LED, under
    its glass's reflections; sweep, from 0 to 1, a reflection crossing it."""
    global ROUND
    if ROUND is None:
        spec = importlib.util.spec_from_file_location('round_watch', HERE / 'round_watch.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        ROUND = (module.S, module.GLASS, *module.build())
    screen, glass_radius, picture, glass, (sx, sy) = ROUND
    diameter = face.width
    if diameter / 2 >= math.hypot(WIDTH, HEIGHT) / 2:
        # The screen covers the frame: the watch is out of sight
        shown = panel(lit(face), (diameter, diameter), 1)
        frame = BACKDROP.copy()
        frame.paste(shown, (round(CENTER[0] - diameter / 2), round(CENTER[1] - diameter / 2)))
        return frame
    scale = diameter / screen
    left, top = round(CENTER[0] - sx * scale), round(CENTER[1] - sy * scale)
    size = (round(picture.width * scale), round(picture.height * scale))
    frame = BACKDROP.copy()
    shadow(frame, (CENTER[0] - 0.62 * diameter, CENTER[1] - 0.62 * diameter, CENTER[0] + 0.62 * diameter, CENTER[1] + 0.62 * diameter), ellipse=True)
    big = picture.resize(size, Image.LANCZOS)
    frame.paste(big, (left, top), big)
    shown = panel(lit(face), (diameter, diameter), 1)
    mask = Image.new('L', shown.size, 0)
    ImageDraw.Draw(mask).ellipse((0, 0, diameter - 1, diameter - 1), fill=255)
    frame.paste(shown, (round(CENTER[0] - diameter / 2), round(CENTER[1] - diameter / 2)), mask)
    shine = glass.resize(size, Image.LANCZOS)
    frame = frame.convert('RGBA')
    frame.alpha_composite(shine, (max(0, left), max(0, top)), (max(0, -left), max(0, -top)))
    if sweep is not None and 0 < sweep < 1:
        frame.alpha_composite(sweeping(glass_radius * scale, sweep))
    frame = frame.convert('RGB')
    if chrome < 1:
        bare = BACKDROP.copy()
        bare.paste(shown, (round(CENTER[0] - diameter / 2), round(CENTER[1] - diameter / 2)), mask)
        frame = Image.blend(bare, frame, chrome)
    return frame


def sweeping(radius, x):
    """A reflection crossing the glass, of radius centered on the frame, x from
    0 to 1, along the diagonal from the top left."""
    y, xs = np.mgrid[0:HEIGHT, 0:WIDTH].astype(np.float32)
    dx, dy = xs - CENTER[0], y - CENTER[1]
    inside_glass = np.clip(radius - np.hypot(dx, dy), 0, 1)
    u = (dx * 0.71 + dy * 0.71) / radius - (-1.4 + 2.8 * x)
    band = np.exp(-(u / 0.10) ** 2) * 0.18 + np.exp(-((u + 0.22) / 0.04) ** 2) * 0.10
    alpha = (band * inside_glass * 255).astype(np.uint8)
    layer = np.dstack([np.full((HEIGHT, WIDTH, 3), 255, np.uint8), alpha])
    return Image.fromarray(layer, 'RGBA')


def frame_pixels(t):
    """The size of the whole frame's pixels at t."""
    if t < SHARPEN[0]:
        return FRAME_PIXELS
    return min(FRAME_PIXELS, STEPS[min(len(STEPS) - 1, int(linear(t, SHARPEN) * len(STEPS)))])


def blocky(frame, size):
    """The frame in pixels size wide, each the average of its colors."""
    size = round(size)
    if size <= 1:
        return frame
    small = frame.resize((math.ceil(WIDTH / size), math.ceil(HEIGHT / size)), Image.BOX)
    return small.resize((small.width * size, small.height * size), Image.NEAREST).crop((0, 0, WIDTH, HEIGHT))


def main():
    global BACKDROP, WIDTH, HEIGHT, CENTER
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--size', default=f'{WIDTH}x{HEIGHT}', help='the frame, WIDTHxHEIGHT')
    parser.add_argument('--center', help='where the watch is, X,Y; the middle of the frame by default')
    parser.add_argument('--no-fade', action='store_true', help='no fade at the start and the end')
    parser.add_argument('--out', default=str(HERE / 'teaser.mp4'), help='the video to write')
    args = parser.parse_args()
    WIDTH, HEIGHT = (int(value) for value in args.size.split('x'))
    CENTER = tuple(float(value) for value in args.center.split(',')) if args.center else (WIDTH / 2, HEIGHT / 2)
    BACKDROP = background()
    generate = load_generate()
    glyphs = generate.read_glyphs(generate.DIGITS_C)
    gif = Image.open(PEBBLE_GIF)

    def face(time, pixels):
        return generate.render(glyphs, time, '000000', 'FFFFFF', pixels=pixels)

    with tempfile.TemporaryDirectory() as frames:
        for index in range(SECONDS * FPS):
            t = index / FPS
            seconds = round(TIME_FROM + (TIME_TO - TIME_FROM) * linear(t, (0, TIME_END)))
            time = (12, seconds // 60, seconds % 60)
            gif.seek(min(gif.n_frames - 1, seconds * gif.n_frames // 3600))
            if t < SWAP[0]:
                frame = pebble(zoom(t, ZOOM_IN, 1, PEBBLE_ZOOM_MAX), gif.convert('RGB'), 1)
            elif t < ZOOM_OUT[0]:
                x = linear(t, SHARPEN)
                size = STEPS[min(len(STEPS) - 1, int(x * len(STEPS)))]
                frame = inside(face(time, round(ROUND_SCREEN * ROUND_ZOOM_MAX)), size, x)
                if t < SWAP[1]:
                    frame = Image.blend(pebble(PEBBLE_ZOOM_MAX, gif.convert('RGB'), 1), frame, linear(t, SWAP))
            else:
                z = zoom(t, ZOOM_OUT, ROUND_ZOOM_MAX, 1)
                frame = round_watch(z, face(time, round(ROUND_SCREEN * z)), 1, linear(t, SWEEP) if t >= SWEEP[0] else None)
            frame = blocky(frame, frame_pixels(t))
            if t < FADE_IN[1] and not args.no_fade:
                frame = Image.blend(Image.new('RGB', frame.size), frame, linear(t, FADE_IN))
            if t >= FADE_OUT[0] and not args.no_fade:
                frame = Image.blend(frame, Image.new('RGB', frame.size), linear(t, FADE_OUT))
            frame.save(f'{frames}/{index:05d}.png')

        out = Path(args.out).resolve()
        subprocess.run([
            shutil.which('ffmpeg') or 'ffmpeg', '-y', '-loglevel', 'error',
            '-framerate', str(FPS), '-i', f'{frames}/%05d.png',
            '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-movflags', '+faststart',
            str(out),
        ], check=True)
    print(f'{out}: {SECONDS} s, {out.stat().st_size // 1024} KiB')


if __name__ == '__main__':
    main()
