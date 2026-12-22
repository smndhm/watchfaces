#!/usr/bin/env python3
"""
Capture the frames of a watch face's animated GIF in the Pebble emulator.
Usage: tools/screenshots/make_gif.py <path/to/watchface/screenshots/store/animation.json>

Run with the pebble-tool Python, as make_screenshots.py. For each platform of
the config, it sets the emulator's time from "from" to "to", every "step"
seconds, takes a screenshot each time, and saves them as PNG frames in
<config's directory>/frames/<platform>/. tools/screenshots/frames_to_gif.py
then makes <config's directory>/<platform>.gif of them.

Config:
  {
    "platforms": ["chalk", "gabbro"],
    "from": [12, 0, 0],
    "to": [12, 59, 56],
    "step": 4,
    "appmessage": {"BGCOLOR": 0, "FGCOLOR": 16777215}
  }
"""
import argparse
import json
import os
import sys
import time

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS_DIR)
import pebble_emulator as emu
from make_screenshots import load_project, resolve_msg

import png


def seconds(hms):
    hour, minute, second = hms
    return hour * 3600 + minute * 60 + second


def capture(platform, app_uuid, pbw_path, config, msg_keys, out_dir):
    from pebble_tool.commands.install import ToolAppInstaller
    os.makedirs(out_dir, exist_ok=True)
    pebble = emu.connect_emulator(platform)
    try:
        ToolAppInstaller(pebble, pbw_path, quiet=True).install()
        time.sleep(3.0)
        emu.set_24h(pebble)
        if config.get('appmessage'):
            emu.send_appmessage(pebble, app_uuid, resolve_msg(config['appmessage'], msg_keys))
        times = range(seconds(config['from']), seconds(config['to']) + 1, config['step'])
        for index, t in enumerate(times):
            emu.set_time(pebble, t // 3600, t // 60 % 60, t % 60, settle=config.get('settle', 0.5))
            image = emu.take_screenshot(pebble)
            png.from_array(image, mode='RGBA;8').save(os.path.join(out_dir, f'{index:04d}.png'))
            if index % 60 == 0:
                print(f'  {platform}: frame {index + 1}/{len(times)}', flush=True)
    finally:
        emu.close_pebble(pebble)
        emu.shutdown_emulator(platform)
        time.sleep(2.0)


def main():
    parser = argparse.ArgumentParser(description='Capture the frames of a watch face animated GIF')
    parser.add_argument('config', help='Path to screenshots/store/animation.json')
    args = parser.parse_args()

    config_path = os.path.abspath(args.config)
    config_dir = os.path.dirname(config_path)
    project_dir = config_dir
    while not os.path.exists(os.path.join(project_dir, 'package.json')):
        parent = os.path.dirname(project_dir)
        if parent == project_dir:
            sys.exit(f'No package.json above {config_path}')
        project_dir = parent

    with open(config_path) as f:
        config = json.load(f)
    app_uuid, pbw_path, _, msg_keys = load_project(project_dir)
    for platform in config['platforms']:
        print(f'=== {platform} ===', flush=True)
        capture(platform, app_uuid, pbw_path, config, msg_keys, os.path.join(config_dir, 'frames', platform))


if __name__ == '__main__':
    main()
