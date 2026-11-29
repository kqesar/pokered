"""Helpers shared by the save tests of tools/gx/tests/save-compat/ (B6.3, docs/breeding.md "Save v3").

Everything here works on .sav bytes (32 KiB, 4 banks of 8 KiB) and on the symbols of the
build, read independently of the code under test: the file offset of an SRAM address,
the game's checksum (the complement of the sum of the bytes), and the layout of the GX
extension block (sGXExtPlay, sGXExtSaved, sGXExtChecksum).
"""
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
GX_EXT_SIZE = 128


def read_sym(path=None):
    syms = {}
    for line in open(path or REPO / "pokered.sym"):
        m = re.match(r"([0-9a-f]+):([0-9a-f]+) (\S+)", line)
        if m:
            syms[m[3]] = (int(m[1], 16), int(m[2], 16))
    return syms


SYM = read_sym()
A = lambda name: SYM[name][1]


def fpos(bank, addr):
    """Offset in a .sav of an SRAM address."""
    return bank * 0x2000 + addr - 0xA000


def checksum(data):
    return (~sum(data)) & 0xFF


def main_sum_ok(sav):
    """True if the main data checksum of a .sav file is right."""
    start, end = fpos(1, A("sGameData")), fpos(1, A("sGameDataEnd"))
    return sav[fpos(1, A("sMainDataCheckSum"))] == checksum(sav[start:end])


def fix_main_sum(sav):
    start, end = fpos(1, A("sGameData")), fpos(1, A("sGameDataEnd"))
    sav[fpos(1, A("sMainDataCheckSum"))] = checksum(sav[start:end])


def ext_play(sav):
    p = fpos(1, A("sGXExtPlay"))
    return bytes(sav[p:p + GX_EXT_SIZE])


def ext_saved(sav):
    p = fpos(1, A("sGXExtSaved"))
    return bytes(sav[p:p + GX_EXT_SIZE])


def ext_sum(sav):
    return sav[fpos(1, A("sGXExtChecksum"))]


def ext_sum_ok(sav):
    return ext_sum(sav) == checksum(ext_saved(sav))


def set_ext(sav, play=None, saved=None, csum=None):
    """Write the copies into a bytearray .sav; `csum` None = the right checksum of `saved`."""
    if play is not None:
        p = fpos(1, A("sGXExtPlay"))
        sav[p:p + GX_EXT_SIZE] = play
    if saved is not None:
        p = fpos(1, A("sGXExtSaved"))
        sav[p:p + GX_EXT_SIZE] = saved
        sav[fpos(1, A("sGXExtChecksum"))] = checksum(saved) if csum is None else csum


def noise(n, seed):
    """n deterministic pseudo-random bytes (the content of a cartridge RAM never written)."""
    x, out = seed, bytearray()
    for _ in range(n):
        x = (x * 1103515245 + 12345) & 0x7FFFFFFF
        out.append((x >> 16) & 0xFF)
    return bytes(out)


def block(tag):
    """A recognisable 128-byte extension block: the Day Care slot 2 filled with a pattern
    (in use, name, OT, mon struct), flags, steps, compatibility, tag in the reserved bytes."""
    b = bytearray(GX_EXT_SIZE)
    b[0] = 1
    b[1:12] = bytes([0x80 + i for i in range(11)])
    b[12:23] = bytes([0x90 + i for i in range(11)])
    b[23:56] = bytes([(tag * 7 + i) & 0xFF for i in range(33)])
    b[56], b[57], b[58] = 0b101, 0x42, 0xFE
    for i in range(59, GX_EXT_SIZE):
        b[i] = (tag + i) & 0xFF
    return bytes(b)
