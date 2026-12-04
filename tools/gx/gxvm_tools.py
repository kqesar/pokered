"""Helpers of the script VM tests (tests/johto/b105c_script_vm.py) : a small assembler for the VM's bytecode (opcodes and ids read from the
assembled constants, so a renumbering cannot make a test lie) and a way to run a script that lives in WRAM."""
import re
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[0]))
from harness import REPO

DIRS = {"DOWN": 0, "UP": 1, "LEFT": 2, "RIGHT": 3}
_CHARS = None


def charmap():
    """Text of the charmap: every "x" (also <PARA>...) -> byte."""
    global _CHARS
    if _CHARS is None:
        _CHARS = {}
        for line in open(REPO / "constants/charmap.asm", encoding="utf-8"):
            m = re.match(r'\s*charmap "([^"]+)",\s*\$([0-9a-fA-F]{2})', line)
            if m and m.group(1) not in _CHARS:
                _CHARS[m.group(1)] = int(m.group(2), 16)
    return _CHARS


def text(*parts):
    """A text script in the game's encoding: TX_START, then the parts. A part is a string, or one of "<LINE>", "<PARA>",
    "<DONE>", "<PROMPT>" (which map to their charmap byte)."""
    cm = charmap()
    out = [0x00]
    for part in parts:
        if part in ("<LINE>", "<PARA>", "<DONE>", "<PROMPT>", "<CONT>", "<NEXT>"):
            out.append(cm[part])
        else:
            for ch in part:
                out.append(cm[ch])
    return bytes(out)


class Asm:
    """Assembles VM commands into bytes. `labels` may hold absolute WRAM addresses (the script lives in WRAM)."""

    def __init__(self, gx, base):
        self.gx = gx
        self.base = base
        self.out = bytearray()

    def here(self):
        return self.base + len(self.out)

    def raw(self, *b):
        self.out += bytes(b)
        return self

    def op(self, name, *args):
        """args: ints are bytes unless wrapped: ("w", x) is a little-endian word, ("d", "UP") a direction."""
        self.out.append(self.gx.const("gxs_" + name))
        for a in args:
            if isinstance(a, tuple):
                kind, v = a if isinstance(a[0], str) else ("a", a)  # (address, bank) is a far address
                if kind == "w":
                    self.out += bytes((v & 0xFF, v >> 8))
                elif kind == "d":
                    self.out.append(DIRS[v])
                elif kind == "a":  # a far address: word then bank
                    self.out += bytes((v[0] & 0xFF, v[0] >> 8, v[1]))
            elif isinstance(a, str):
                self.out.append(self.gx.const(a))
            else:
                self.out.append(a & 0xFF)
        return self

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)
        return lambda *a: self.op(name, *a)


def ev(gx, name):
    return ("w", gx.const(name))

