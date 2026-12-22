"""A round smartwatch, rendered in high definition, without any brand, after
the Pixel Watch's shape: a matte black case under a domed glass, a ridged
crown, a sport band. build() gives the watch, its glass's reflections to lay
over the watch face, and its screen's center."""
import numpy as np
from PIL import Image, ImageFilter

S = 1600                     # the screen's diameter, in pixels
CASE = 0.625 * S             # the case's radius
GLASS = 0.600 * S            # the domed glass's radius, its black border around the screen
STRAP = 0.70 * S             # the strap's width
LENGTH = 2700                # the strap's length, each side of the center


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def blur(array, radius):
    image = Image.fromarray(np.clip(array * 255, 0, 255).astype(np.uint8))
    return np.asarray(image.filter(ImageFilter.GaussianBlur(radius)), np.float32) / 255


def build():
    w, h = int(2 * CASE + 0.24 * S), int(2 * LENGTH)
    cx, cy = w / 2, h / 2
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    dx, dy = x - cx, y - cy
    r = np.hypot(dx, dy)
    angle = np.arctan2(dy, dx)
    rng = np.random.default_rng(1)

    # The strap: a sport band, flat on top with chamfered edges, widening to
    # meet the case's curve, a fine matte grain, a satin sheen waving along
    # it, darker away from the watch
    meet = smooth(-np.abs(dy), -CASE * 1.08, -CASE * 0.80)
    half = STRAP / 2 + meet * 0.05 * S
    across = np.clip(dx / half, -1, 1)
    a = np.abs(across)
    strap = smooth(-np.abs(dx), -half, -half + 2.5)
    away = np.clip(np.abs(dy) - CASE, 0, None)
    tone = (0.60 + 0.22 * np.sqrt(np.clip(1 - across ** 2, 0, 1))
            + 0.16 * np.exp(-((a - 0.90) / 0.025) ** 2)
            - 0.30 * smooth(a, 0.95, 1.0))
    tone += 0.10 * np.exp(-((across + 0.28) / 0.32) ** 2) * (0.6 + 0.4 * np.cos(dy / (0.85 * S)))
    tone *= 1 - 0.30 * smooth(away, 0.25 * S, 2.2 * S)
    tone *= 1 - 0.45 * np.exp(-away / (0.06 * S)) * smooth(np.abs(dy), CASE * 0.80, CASE * 1.0)
    grain = blur(rng.random((h, w)).astype(np.float32), 1.2) - 0.5
    strap_rgb = np.array([58, 60, 64], np.float32)[None, None] * (tone + 0.10 * grain)[..., None]
    # Holes, in the lower part: oval, deep, their lower lip catching the light
    for k in range(8):
        hy = CASE + 0.62 * S + k * 0.16 * S
        d = np.hypot(dx / 0.022, (dy - hy) / 0.040) / S
        inside = d < 1
        depth = np.clip(1 - d, 0, 1)
        strap_rgb[inside] *= (0.10 + 0.25 * (1 - depth[inside]))[..., None]
        lip = (d >= 1) & (d < 1.4)
        strap_rgb[lip & (dy > hy)] *= 1.30
        strap_rgb[lip & (dy < hy)] *= 0.80
    # The peg, in the upper part, raised
    py = -(CASE + 1.15 * S)
    pd = np.hypot(dx, dy - py) / (0.028 * S)
    peg = pd < 1
    strap_rgb[peg] = (40 + 50 * np.clip(1 - np.hypot(dx[peg] + 0.012 * S, dy[peg] - py + 0.012 * S) / (0.028 * S), 0, 1))[..., None]
    ring = (pd >= 1) & (pd < 1.5) & (dy > py)
    strap_rgb[ring] *= 0.65
    rgb = strap_rgb * strap[..., None]
    alpha = strap
    # Its shadow on what the watch lies on
    halo = np.roll(blur(strap, 0.02 * S), int(0.012 * S), axis=0) * (1 - strap) * 0.55
    alpha = np.maximum(alpha, halo)

    # The case: matte black aluminium, lit from the top left, a soft bounce at
    # the bottom right, a fine grain
    light = np.cos(angle + 2.3)
    case = smooth(-r, -CASE, -CASE + 2.5)
    edge = smooth(r, CASE * 0.90, CASE)
    case_rgb = (20 + 8 * (1 - r / CASE)
                + edge * (16 + 46 * np.clip(light, 0, 1) ** 2 + 10 * np.clip(-light, 0, 1) ** 4)
                + np.exp(-((r - CASE * 0.988) / (0.005 * S)) ** 2) * (30 + 90 * np.clip(light, 0, 1) ** 3)
                + rng.normal(0, 1.2, (h, w)).astype(np.float32))
    rgb = rgb * (1 - case[..., None]) + np.repeat(case_rgb[..., None], 3, 2) * case[..., None]
    alpha = np.maximum(alpha, case)

    # The crown, at 3 o'clock: a polished cylinder, finely knurled, its ends
    # rounded, a little gap between it and the case
    crown_h = 0.085 * S
    out_x = cx + CASE + 0.060 * S
    in_x = cx + CASE - 0.04 * S
    corner = 0.018 * S
    cy_rel = np.clip(np.abs(dy) - (crown_h - corner), 0, None)
    cx_rel = np.clip(x - (out_x - corner), 0, None)
    in_crown = (x >= in_x) & (x <= out_x) & (np.hypot(cx_rel, cy_rel) <= corner) & (np.abs(dy) <= crown_h)
    t = np.clip(dy / crown_h, -1, 1)
    knurl = 0.5 + 0.5 * np.sin(dy / (0.0035 * S) * np.pi)
    cylinder = np.sqrt(np.clip(1 - t ** 2, 0, 1))
    crown_rgb = (22 + 60 * cylinder * (0.75 + 0.25 * knurl)
                 + 110 * np.exp(-((t + 0.45) / 0.14) ** 2) * (0.7 + 0.3 * knurl)
                 + 25 * np.exp(-((x - out_x + 0.006 * S) / (0.004 * S)) ** 2))
    crown = in_crown & (r > CASE * 0.985)
    rgb[crown] = np.repeat(crown_rgb[crown][..., None], 3, 1)
    alpha[crown] = 1
    gap = (np.abs(r - CASE * 0.995) < 0.003 * S) & (np.abs(dy) <= crown_h * 1.05) & (dx > 0)
    rgb[gap] *= 0.35
    # Its shadow on the case's edge, below it
    near = (dx > 0) & (r < CASE) & (r > CASE * 0.94) & (dy > crown_h * 0.6) & (dy < crown_h * 1.6)
    rgb[near] *= (0.7 + 0.3 * smooth(dy[near], crown_h * 0.6, crown_h * 1.6))[..., None]

    # The domed glass over the case's middle: black around the screen, darker
    # where it curves at its edge
    glass = smooth(-r, -GLASS, -GLASS + 2)
    border_rgb = 4 + 5 * (r / GLASS) - 4 * smooth(r, GLASS * 0.96, GLASS)
    rgb = rgb * (1 - glass[..., None]) + border_rgb[..., None] * glass[..., None]
    rgb = np.clip(rgb, 0, 255)

    # The shadow the case casts on the strap
    case_shadow = blur(case, 0.03 * S) * (1 - case) * strap
    rgb *= (1 - 0.45 * np.roll(case_shadow, int(0.02 * S), axis=0))[..., None]
    out = np.dstack([rgb, np.clip(alpha * 255, 0, 255)]).astype(np.uint8)

    # The glass's reflections, over the screen: a window reflected along a
    # diagonal band, a crescent along the top edge, a soft dome
    u = (dx * 0.70 + dy * 0.71) / GLASS                 # across the diagonal
    window = smooth(u, -0.62, -0.50) * (1 - smooth(u, -0.28, -0.16)) * 0.07
    crescent = np.exp(-((r - GLASS * 0.95) / (0.016 * S)) ** 2) * np.clip(np.cos(angle + 2.0), 0, 1) ** 3 * 0.35
    dome = np.clip(1 - np.hypot((dx + 0.2 * S) / (0.6 * S), (dy + 0.25 * S) / (0.45 * S)), 0, 1) ** 2 * 0.06
    shine = (window + crescent + dome) * smooth(-r, -GLASS, -GLASS + 2)
    overlay = np.dstack([np.full((h, w, 3), 255, np.float32), shine * 255]).astype(np.uint8)
    return Image.fromarray(out, 'RGBA'), Image.fromarray(overlay, 'RGBA'), (cx, cy)
