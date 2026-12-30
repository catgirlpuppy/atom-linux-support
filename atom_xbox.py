#!/usr/bin/env python3
"""Turtle Beach Atom (raw HID) -> virtual Xbox 360 pad."""
import glob
import math
import os
import struct
import time

import evdev
from evdev import AbsInfo, UInput, ecodes as e

NAME = "Turtle Beach Atom"
STICK_DEADZONE = 0.15   # raise if the sticks still drift, lower if mushy
TRIGGER_DEADZONE = 40   # out of 1023

# (byte, bit, button)
BUTTONS = [
    (0, 0x10, e.BTN_A), (0, 0x20, e.BTN_B),
    (0, 0x40, e.BTN_X), (0, 0x80, e.BTN_Y),
    (1, 0x01, e.BTN_TL), (1, 0x02, e.BTN_TR),
    (1, 0x04, e.BTN_THUMBL), (1, 0x08, e.BTN_THUMBR),
    (1, 0x10, e.BTN_MODE), (1, 0x20, e.BTN_SELECT),
    (1, 0x40, e.BTN_START),
]

stick_info = AbsInfo(0, -32768, 32767, 16, 128, 0)
trigger_info = AbsInfo(0, 0, 1023, 0, 0, 0)
hat_info = AbsInfo(0, -1, 1, 0, 0, 0)

CAPS = {
    e.EV_KEY: [b for _, _, b in BUTTONS],
    e.EV_ABS: [
        (e.ABS_X, stick_info), (e.ABS_Y, stick_info),
        (e.ABS_RX, stick_info), (e.ABS_RY, stick_info),
        (e.ABS_Z, trigger_info), (e.ABS_RZ, trigger_info),
        (e.ABS_HAT0X, hat_info), (e.ABS_HAT0Y, hat_info),
    ],
}


def clamp(v):
    return max(-32768, min(32767, int(v)))


def stick(x, y):
    """Round dead zone, rescaled so movement starts smoothly."""
    size = math.hypot(x, y) / 32767
    if size <= STICK_DEADZONE:
        return 0, 0
    scale = min(1.0, (size - STICK_DEADZONE) / (1 - STICK_DEADZONE)) / size
    # keep the corners reachable
    if size > 1:
        scale = 1.0
    return clamp(x * scale), clamp(y * scale)


def trigger(v):
    if v <= TRIGGER_DEADZONE:
        return 0
    return min(1023, (v - TRIGGER_DEADZONE) * 1023 // (1023 - TRIGGER_DEADZONE))


def decode(report):
    b0, b1, lx, ly, rx, ry, lt, rt = struct.unpack("<BB4h2H", report)
    keys = {btn: int(bool((b0, b1)[i] & bit)) for i, bit, btn in BUTTONS}
    lx, ly = stick(lx, ly)
    rx, ry = stick(rx, ry)
    axes = {
        e.ABS_X: lx, e.ABS_Y: clamp(-ly),
        e.ABS_RX: rx, e.ABS_RY: clamp(-ry),
        e.ABS_Z: trigger(lt), e.ABS_RZ: trigger(rt),
        e.ABS_HAT0X: bool(b0 & 0x02) - bool(b0 & 0x08),
        e.ABS_HAT0Y: bool(b0 & 0x04) - bool(b0 & 0x01),
    }
    return keys, axes


def find_hidraw():
    for d in glob.glob("/sys/class/hidraw/*"):
        try:
            with open(d + "/device/uevent") as f:
                if NAME in f.read():
                    return "/dev/" + os.path.basename(d)
        except OSError:
            pass
    return None


def find_evdev():
    for path in evdev.list_devices():
        dev = evdev.InputDevice(path)
        if dev.name == NAME:
            return dev
        dev.close()
    return None


def run(hidraw, original):
    original.grab()  # stop apps seeing the broken original
    fd = os.open(hidraw, os.O_RDONLY)
    try:
        with UInput(CAPS, name="Microsoft X-Box 360 pad", vendor=0x045E,
                    product=0x028E, version=0x110, bustype=e.BUS_USB) as pad:
            print("Atom connected", flush=True)
            while True:
                report = os.read(fd, 64)
                if not report:
                    raise OSError("closed")
                if len(report) != 14:
                    continue
                keys, axes = decode(report)
                for code, value in keys.items():
                    pad.write(e.EV_KEY, code, value)
                for code, value in axes.items():
                    pad.write(e.EV_ABS, code, int(value))
                pad.syn()
    finally:
        os.close(fd)
        original.close()


def main():
    while True:
        try:
            hidraw, original = find_hidraw(), find_evdev()
            if hidraw and original:
                run(hidraw, original)
        except OSError as err:
            print("Waiting for Atom:", err, flush=True)
        time.sleep(2)


if __name__ == "__main__":
    main()
