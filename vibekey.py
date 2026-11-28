#!/usr/bin/env python3
"""vibekey - minimal key remapper for the Ulanzi Vibe Key (AU05). Unofficial.

Writes the mapping into the device itself, so no resident software is needed.

  vibekey dump                 show current mapping
  vibekey set key1 ctrl+c      map key 1 to Ctrl+C
  vibekey set press cmd+shift+4
  vibekey clear key3
  vibekey apply keymap.json    {"key1": "ctrl+c", "right": "volup", ...}

Controls: right / left / press (dial), key1 / key2 / key3
"""
import argparse
import json
import struct
import sys
import time

import hid

VID, PID, VENDOR_PAGE, REPORT_ID = 0xFFF1, 0x00DD, 0xFFFC, 0x55
# user-facing control name -> device slot
CONTROLS = {"key1": 0, "key2": 1, "key3": 2, "press": 3, "right": 4, "left": 5}
CONTROL_DESC = {"press": "dial press", "right": "dial right", "left": "dial left",
                "key1": "key 1", "key2": "key 2", "key3": "key 3"}
ORDER = ["right", "left", "press", "key1", "key2", "key3"]
MAX_KEYS = 4

# ---------------------------------------------------------------- crypto (TEA)
_KEY = struct.unpack("<4I", bytes.fromhex("cabaa5ca6d8a2abcba9e5acaca8bb89b"))
_DELTA, _M = 0x9E3779B9, 0xFFFFFFFF


def _tea(block: bytes, decrypt: bool) -> bytes:
    v0, v1 = struct.unpack("<2I", block)
    k0, k1, k2, k3 = _KEY
    if not decrypt:
        s = 0
        for _ in range(32):
            s = (s + _DELTA) & _M
            v0 = (v0 + ((((v1 << 4) + k0) ^ (v1 + s) ^ ((v1 >> 5) + k1)) & _M)) & _M
            v1 = (v1 + ((((v0 << 4) + k2) ^ (v0 + s) ^ ((v0 >> 5) + k3)) & _M)) & _M
    else:
        s = (_DELTA * 32) & _M
        for _ in range(32):
            v1 = (v1 - ((((v0 << 4) + k2) ^ (v0 + s) ^ ((v0 >> 5) + k3)) & _M)) & _M
            v0 = (v0 - ((((v1 << 4) + k0) ^ (v1 + s) ^ ((v1 >> 5) + k1)) & _M)) & _M
            s = (s - _DELTA) & _M
    return struct.pack("<2I", v0, v1)


def _crypt(data: bytes, decrypt: bool) -> bytes:
    n = len(data) - len(data) % 8
    return b"".join(_tea(data[i:i + 8], decrypt) for i in range(0, n, 8))


# ---------------------------------------------------------------- key names
PAGE_KEY, PAGE_MOD, PAGE_MOUSE = 0x02, 0x03, 0x07

MOUSE = {"lclick": 0, "click": 0, "rclick": 1, "mclick": 2, "back": 3, "forward": 4,
         "wheelup": 5, "scrollup": 5, "wheeldown": 6, "scrolldown": 6}
_MOUSE_NAME = {0: "lclick", 1: "rclick", 2: "mclick", 3: "back", 4: "forward", 5: "wheelup", 6: "wheeldown"}

MODIFIERS = {
    "ctrl": 0x01, "control": 0x01, "lctrl": 0x01,
    "shift": 0x02, "lshift": 0x02,
    "alt": 0x04, "opt": 0x04, "option": 0x04, "lalt": 0x04,
    "cmd": 0x08, "win": 0x08, "gui": 0x08, "meta": 0x08, "super": 0x08, "lcmd": 0x08, "lwin": 0x08,
    "rctrl": 0x10, "rshift": 0x20, "ralt": 0x40, "ropt": 0x40, "rcmd": 0x80, "rwin": 0x80,
}

KEYS = {chr(ord("a") + i): 0x04 + i for i in range(26)}
KEYS.update({str(i): 0x1E + i - 1 for i in range(1, 10)})
KEYS["0"] = 0x27
KEYS.update({f"f{i}": 0x3A + i - 1 for i in range(1, 13)})
KEYS.update({f"f{i}": 0x68 + i - 13 for i in range(13, 25)})
KEYS.update({
    "enter": 0x28, "return": 0x28, "esc": 0x29, "escape": 0x29,
    "backspace": 0x2A, "bs": 0x2A, "tab": 0x2B, "space": 0x2C,
    "-": 0x2D, "minus": 0x2D, "=": 0x2E, "equal": 0x2E,
    "[": 0x2F, "]": 0x30, "\\": 0x31, ";": 0x33, "'": 0x34, "`": 0x35,
    ",": 0x36, "comma": 0x36, ".": 0x37, "period": 0x37, "/": 0x38, "slash": 0x38,
    "capslock": 0x39, "printscreen": 0x46, "scrolllock": 0x47, "pause": 0x48,
    "insert": 0x49, "home": 0x4A, "pageup": 0x4B, "pgup": 0x4B,
    "delete": 0x4C, "del": 0x4C, "end": 0x4D, "pagedown": 0x4E, "pgdn": 0x4E,
    "right": 0x4F, "left": 0x50, "down": 0x51, "up": 0x52,
    "numlock": 0x53, "menu": 0x65, "app": 0x65,
    "mute": 0x7F, "volup": 0x80, "voldown": 0x81,
    "kp/": 0x54, "kp*": 0x55, "kp-": 0x56, "kp+": 0x57, "kpenter": 0x58,
    **{f"kp{i}": 0x59 + i - 1 for i in range(1, 10)}, "kp0": 0x62, "kp.": 0x63,
    "intl_ro": 0x87, "kana": 0x88, "yen": 0x89, "henkan": 0x8A, "muhenkan": 0x8B,
    "lang1": 0x90, "eisu": 0x91, "lang2": 0x91,
})
_KEY_NAME = {}
for _n, _c in KEYS.items():
    _KEY_NAME.setdefault(_c, _n)
_MOD_NAME = {0x01: "ctrl", 0x02: "shift", 0x04: "alt", 0x08: "cmd",
             0x10: "rctrl", 0x20: "rshift", 0x40: "ralt", 0x80: "rcmd"}


def parse_combo(text: str):
    """'ctrl+shift+a' -> [(page, value), ...]"""
    entries = []
    for tok in text.lower().replace(" ", "").split("+"):
        if not tok:
            raise ValueError(f"empty key in '{text}'")
        if tok in MOUSE:
            entries.append((PAGE_MOUSE, MOUSE[tok]))
        elif tok in MODIFIERS:
            entries.append((PAGE_MOD, MODIFIERS[tok]))
        elif tok in KEYS:
            entries.append((PAGE_KEY, KEYS[tok]))
        elif tok.startswith("0x"):
            entries.append((PAGE_KEY, int(tok, 16)))
        else:
            raise ValueError(f"unknown key '{tok}'")
    if len(entries) > MAX_KEYS:
        raise ValueError(f"max {MAX_KEYS} keys per button")
    return entries


def format_combo(entries) -> str:
    if not entries:
        return "(none)"
    out = []
    for page, val in entries:
        if page & 0x7F == PAGE_MOD:
            out.append("+".join(n for b, n in _MOD_NAME.items() if val & b))
        elif page & 0x7F == PAGE_KEY:
            out.append(_KEY_NAME.get(val, f"0x{val:02x}"))
        elif page & 0x7F == PAGE_MOUSE:
            out.append(_MOUSE_NAME.get(val, f"mouse{val}"))
        else:
            out.append(f"[page {page:02x}:{val:02x}]")
    return "+".join(out)


# ---------------------------------------------------------------- device
class VibeKey:
    def __init__(self):
        path = next((d["path"] for d in hid.enumerate(VID, PID)
                     if d["usage_page"] == VENDOR_PAGE), None)
        if path is None:
            raise SystemExit("Vibe Key receiver not found (VID fff1 / PID 00dd).")
        self.dev = hid.device()
        self.dev.open_path(path)

    def close(self):
        self.dev.close()

    def request(self, payload: bytes, timeout=1.0) -> bytes:
        plain = payload.ljust(64, b"\0")
        self.dev.write([REPORT_ID] + list(_crypt(plain, False)[:63]))
        want = bytes([payload[0] | 0x80, payload[1], payload[2]])
        end = time.time() + timeout
        while time.time() < end:
            data = bytes(self.dev.read(64, 100))
            if not data:
                continue
            if data[0] == REPORT_ID:
                data = data[1:]
            reply = _crypt(data, True)
            if reply[:3] == want:
                return reply
        raise TimeoutError(f"no reply to {payload[:4].hex(' ')}")

    def get_button(self, idx: int):
        r = self.request(bytes([0x01, 0x06, 0x50, 0x01, idx]))
        n = r[6] if r[5] else 0
        return [(r[7 + 2 * i], r[8 + 2 * i]) for i in range(min(n, MAX_KEYS))]

    def set_button(self, idx: int, entries):
        msg = bytearray(16)
        msg[0:6] = bytes([0x01, 0x06, 0x50, 0x04, idx, 0x01])
        msg[6] = len(entries)
        for i, (page, val) in enumerate(entries):
            msg[7 + 2 * i], msg[8 + 2 * i] = page, val
        self.request(bytes(msg))
        if self.get_button(idx) != list(entries):
            raise RuntimeError(f"verify failed for button {idx}")


# ---------------------------------------------------------------- cli
def main(argv=None):
    ap = argparse.ArgumentParser(prog="vibekey", description="Ulanzi Vibe Key remapper (unofficial)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("dump", help="show current mapping")
    p = sub.add_parser("set", help="assign a key combo to a control")
    p.add_argument("button", choices=ORDER)
    p.add_argument("combo", help="e.g. ctrl+c, cmd+shift+4, f13, enter")
    p = sub.add_parser("clear", help="unassign a control")
    p.add_argument("button", choices=ORDER)
    p = sub.add_parser("apply", help="apply a JSON keymap {\"key1\": \"ctrl+c\", ...}")
    p.add_argument("file")
    sub.add_parser("keys", help="list key names")
    a = ap.parse_args(argv)

    if a.cmd == "keys":
        print("modifiers:", " ".join(sorted(MODIFIERS)))
        print("keys:     ", " ".join(sorted(KEYS)))
        print("mouse:    ", " ".join(MOUSE))
        return

    plan = []
    try:
        if a.cmd in ("set", "clear"):
            plan = [(a.button, parse_combo(a.combo) if a.cmd == "set" else [])]
        elif a.cmd == "apply":
            with open(a.file, encoding="utf-8") as f:
                cfg = json.load(f)
            for k in cfg:
                if k not in CONTROLS:
                    raise ValueError(f"unknown control '{k}' (use {', '.join(ORDER)})")
            plan = [(k, parse_combo(v) if v else []) for k, v in cfg.items()]
    except ValueError as e:
        sys.exit(f"error: {e}")

    vk = VibeKey()
    try:
        for name, entries in plan:
            vk.set_button(CONTROLS[name], entries)
            print(f"{CONTROL_DESC[name]:<11} <- {format_combo(entries)}")
        if a.cmd == "dump":
            for name in ORDER:
                combo = vk.get_button(CONTROLS[name])
                note = " (default scroll)" if not combo and name in ("right", "left") else ""
                print(f"{CONTROL_DESC[name]:<11} : {format_combo(combo)}{note}")
    finally:
        vk.close()


if __name__ == "__main__":
    main()
