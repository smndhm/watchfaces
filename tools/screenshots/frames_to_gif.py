#!/usr/bin/env python3
"""
Make the animated GIFs of tools/screenshots/make_gif.py's frames.
Usage: tools/screenshots/frames_to_gif.py <path/to/watchface/screenshots/store/animation.json>

Reads <config's directory>/frames/<platform>/*.png and writes
<config's directory>/<platform>.gif, looping, in "duration" seconds (30 by
default): 900 frames last 30 or 40 ms each, as the GIFs of the store do. Needs
Pillow.
"""
import argparse
import glob
import json
import os

from PIL import Image


def main():
    parser = argparse.ArgumentParser(description='Make animated GIFs of captured frames')
    parser.add_argument('config', help='Path to screenshots/store/animation.json')
    args = parser.parse_args()

    config_dir = os.path.dirname(os.path.abspath(args.config))
    with open(args.config) as f:
        config = json.load(f)
    for platform in config['platforms']:
        paths = sorted(glob.glob(os.path.join(config_dir, 'frames', platform, '*.png')))
        frames = [Image.open(path).convert('RGB') for path in paths]
        # GIF durations are in hundredths of a second: alternate 30 and 40 ms
        # for the average a frame should last
        total = config.get('duration', 30) * 1000
        durations = []
        elapsed = 0
        for index in range(len(frames)):
            target = round(total * (index + 1) / len(frames) / 10) * 10
            durations.append(target - elapsed)
            elapsed = target
        out = os.path.join(config_dir, f'{platform}.gif')
        frames[0].save(out, save_all=True, append_images=frames[1:], duration=durations, loop=0, optimize=True)
        print(f'{out}: {len(frames)} frames, {elapsed / 1000} s, {os.path.getsize(out)} bytes')


if __name__ == '__main__':
    main()
