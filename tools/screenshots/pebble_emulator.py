"""Shared Pebble emulator helpers (imported by make_screenshots.py)."""
import sys, os, time, datetime, signal, errno

SITE = '/home/simonduhem/.local/share/uv/tools/pebble-tool/lib/python3.11/site-packages'
sys.path.insert(0, SITE)

from libpebble2.communication import PebbleConnection
from libpebble2.communication.transports.websocket import MessageTargetPhone
from libpebble2.communication.transports.websocket.protocol import WebSocketRelayQemu
from libpebble2.communication.transports.qemu.protocol import QemuPacket, QemuTimeFormat, QemuTimelinePeek, QemuBattery
from libpebble2.services.appmessage import AppMessageService, Int32, CString
from libpebble2.protocol.system import TimeMessage, SetUTC
import pebble_tool.sdk.emulator as emu_mod
from pebble_tool.sdk.emulator import ManagedEmulatorTransport
from pebble_tool.sdk import sdk_manager

# qemu-pebble comes with the current SDK, in its toolchain
_toolchain = os.path.join(sdk_manager.root_path_for_sdk(sdk_manager.get_current_sdk()), 'toolchain')
for _dir, _, _files in os.walk(_toolchain):
    if 'qemu-pebble' in _files:
        os.environ['PATH'] = _dir + os.pathsep + os.environ.get('PATH', '')
        break

BW_PLATFORMS = {'aplite', 'diorite', 'flint'}


def connect_emulator(platform, retries=3):
    for attempt in range(retries):
        try:
            transport = ManagedEmulatorTransport(platform, sdk_manager.get_current_sdk())
            pebble = PebbleConnection(transport)
            pebble.connect()
            pebble.run_async()
            return pebble
        except Exception as e:
            if attempt < retries - 1:
                # An emulator that started badly refuses every connection:
                # stop it, so that the next attempt starts a new one.
                print(f'  retry {attempt+1} after {e}…')
                shutdown_emulator(platform)
                time.sleep(5 * (attempt + 1))
            else:
                raise


def set_24h(pebble):
    transport = pebble.transport
    tf = QemuTimeFormat(is_24_hour=True)
    packet = QemuPacket(data=tf)
    packet.serialise()
    transport.send_packet(
        WebSocketRelayQemu(protocol=packet.protocol, data=tf.serialise()),
        target=MessageTargetPhone()
    )
    time.sleep(0.2)


def _send_qemu(pebble, data):
    packet = QemuPacket(data=data)
    packet.serialise()
    pebble.transport.send_packet(
        WebSocketRelayQemu(protocol=packet.protocol, data=data.serialise()),
        target=MessageTargetPhone()
    )
    time.sleep(0.5)


def set_quick_view(pebble, enabled):
    """Timeline Quick View: the bottom of the screen taken by the timeline's peek."""
    _send_qemu(pebble, QemuTimelinePeek(enabled=enabled))
    time.sleep(1.5)


def set_battery(pebble, percent, charging=False):
    _send_qemu(pebble, QemuBattery(percent=percent, charging=charging))


def set_time(pebble, hour, minute, second=0, settle=1.5):
    # Use tomorrow as base so the timestamp is always in the future — the
    # Pebble emulator rejects backward time jumps, which happens whenever
    # the target H:M:S is earlier than the current real-world time.
    tomorrow = datetime.datetime.now() + datetime.timedelta(days=1)
    target = tomorrow.replace(hour=hour, minute=minute, second=second, microsecond=0)
    ts = int(target.timestamp())
    tz_offset = -time.altzone if time.localtime(ts).tm_isdst and time.daylight else -time.timezone
    tz_minutes = tz_offset // 60
    tz_name = "UTC%+d" % (tz_minutes // 60)
    pebble.send_packet(TimeMessage(message=SetUTC(unix_time=ts, utc_offset=tz_minutes, tz_name=tz_name)))
    # The time the watch face takes to draw the new time
    time.sleep(settle)


def send_appmessage(pebble, app_uuid, msg):
    """Send AppMessage. msg: {int_key: int_value or text}"""
    svc = AppMessageService(pebble)
    svc.send_message(app_uuid, {k: CString(v) if isinstance(v, str) else Int32(v) for k, v in msg.items()})
    svc.shutdown()
    time.sleep(1.5)


def take_screenshot(pebble, retries=2):
    import argparse
    from pebble_tool.commands.screenshot import ScreenshotCommand
    for attempt in range(retries + 1):
        try:
            sc = ScreenshotCommand()
            sc.pebble = pebble
            return sc._grab_processed_image(argparse.Namespace(no_correction=False, scale=1), show_progress=False)
        except Exception:
            if attempt < retries:
                time.sleep(1.0)
            else:
                raise


def shutdown_emulator(platform):
    info = emu_mod.get_emulator_info(platform, sdk_manager.get_current_sdk())
    if not info:
        return
    for key in ('qemu', 'pypkjs', 'websockify'):
        pid = info.get(key, {}).get('pid')
        if not pid:
            continue
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError as e:
            if e.errno != errno.ESRCH:
                raise
    emu_mod.update_emulator_info(platform, info['version'], None)


def close_pebble(pebble):
    if not pebble:
        return
    ws = getattr(getattr(pebble, 'transport', None), 'ws', None)
    if ws:
        try:
            ws.close()
        except Exception:
            pass
