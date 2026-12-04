#!/usr/bin/env python3
"""Regenerates the fixtures of Lot 11.6 (docs/save-v6-plan.md "Tests and fixtures"): two v6 files in fixtures/v6/ (kept apart: the
older tests glob fixtures/*.sav, which are all older than v6 and go through the 10.0 reference build).

  v6_lot11int_pc50   WRITTEN BY lot11-int before 11.6 (commit e4c785dd, save_tools.lot11int_dir): the v5 file v5_gx100_pc50 CONTINUEd (the
                     v5 -> v6 step) and saved. A v6 file WITHOUT the Johto block: what a development build left on the cartridges
                     of the people who tested 11.1-11.5. The load of 11.6 must build the block and change nothing else.
  v6_gx110_fullbox   a v6 file for the DEBUG ROM of this tree with every place that holds a Pokemon full: the party (6), the current box (20) and
                     the 12 PC boxes (20 each) = 266 Pokemon, with species of 256 and above (the debug ROM's test species), moves of 256
                     and above (high bits in byte 25), the second Day Care slot, and the Pokedex flags 201-296 of the GX block in both copies. The base is this
                     tree's own migration of v5_gx100_base (so the Main Data, the PC block and the Johto block are the build's); the Pokemon are
                     written by this script (a Python model of the structs, box checksums as the game computes them).

usage: GX_WORKDIR=/scratch python tools/gx/tests/save-compat/make_v6_fixtures.py --regenerate [name ...]"""
import json
import os
import random
import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from harness import GX  # noqa: E402
import save_tools as S  # noqa: E402

HERE = Path(__file__).resolve().parent
FIX = HERE / "fixtures"
OUT = FIX / "v6"
A = S.A
BOX_LEN = A("wBoxDataEnd") - A("wBoxDataStart")  # 1122
STRUCT_BOX, STRUCT_PARTY, NAME = 33, 44, 11
T1, T2, T3 = 0x101, 0x102, 0x103


def species_ids():
    ids = []
    for line in open(S.REPO / "constants/pokemon_constants.asm"):
        m = re.match(r"\s*const (\w+)\s*; \$([0-9A-F]+)", line)
        if m and not m.group(1).startswith("MISSINGNO"):
            ids.append(int(m.group(2), 16))
    return ids


def box_mon(rng, k, party=False):
    """Pokemon k of the stress file: a v5/v6 struct (33 bytes, 44 for the party). Every 4th is a test species (256+), every 3rd has a move of 256+."""
    ids = species_ids()
    sp = (T1, T2, T3)[k % 3] if k % 4 == 0 else ids[(k * 7) % len(ids)]
    r = bytearray(STRUCT_PARTY if party else STRUCT_BOX)
    r[0] = sp & 255
    lvl = 5 + k % 90
    r[1:3] = bytes([0, 20 + k % 80])
    r[3] = lvl
    r[7] = 70
    moves = [1 + (k * 5 + j * 11) % 160 for j in range(4)]
    nib = 0
    if k % 3 == 0:
        for j in range(1 + k % 3):
            moves[j] = 1 + (k + j * 13) % 0x46  # the low byte of a move of 256+: $101 + this - 1
            nib |= 1 << j
    r[8:12] = bytes(moves)
    r[12:14] = bytes([k & 255, (k >> 8) | 0x40])  # the OT ID names the Pokemon (k)
    r[14:17] = bytes([0, k & 255, 1])
    r[17:23] = bytes(rng.choice((0, 5, 100, 252)) for _ in range(6))
    r[23] = 0x80 | (k % 25) | (k % 3) << 5
    r[24] = 0 if k % 5 else 1 + k % 0xA0
    r[25] = (k % 5) | nib << 4
    r[26] = sp >> 8
    r[27:29] = bytes([0x98 ^ k & 255, 0x88])
    r[29:33] = bytes(10 + j for j in range(4))
    if party:
        r[33] = lvl
        r[34:36] = bytes([0, 20 + k % 80])
        for j in range(4):
            r[36 + 2 * j:38 + 2 * j] = bytes([0, 10 + (k + j) % 90])
    return bytes(r)


def box_blob(rng, base, count):
    """A PC box as the game keeps it: count, species list (low bytes, $ff), 20 structs, 20 OT names, 20 nicknames, zero-filled."""
    mons = [box_mon(rng, base + i) for i in range(count)]
    b = bytearray(BOX_LEN)
    off = A("wBoxCount") - A("wBoxDataStart")
    b[off] = count
    for i, m in enumerate(mons):
        b[off + 1 + i] = m[0]
    b[off + 1 + count] = 0xFF
    mo = A("wBoxMons") - A("wBoxDataStart")
    for i, m in enumerate(mons):
        b[mo + i * STRUCT_BOX:mo + (i + 1) * STRUCT_BOX] = m
    oo, no = A("wBoxMonOT") - A("wBoxDataStart"), A("wBoxMonNicks") - A("wBoxDataStart")
    for i in range(count):
        name = bytes([0x80 + (base + i) % 26, 0x80 + (base + i * 3) % 26, 0x50]).ljust(NAME, b"\x50")
        b[oo + i * NAME:oo + (i + 1) * NAME] = name
        b[no + i * NAME:no + (i + 1) * NAME] = name
    return bytes(b)


def party_blob(rng):
    n = 6
    mons = [box_mon(rng, 900 + i, party=True) for i in range(n)]
    b = bytearray(A("wPartyDataEnd") - A("wPartyDataStart"))
    b[0] = n
    for i, m in enumerate(mons):
        b[1 + i] = m[0]
    b[1 + n] = 0xFF
    mo = A("wPartyMons") - A("wPartyDataStart")
    for i, m in enumerate(mons):
        b[mo + i * STRUCT_PARTY:mo + (i + 1) * STRUCT_PARTY] = m
    oo, no = A("wPartyMonOT") - A("wPartyDataStart"), A("wPartyMonNicks") - A("wPartyDataStart")
    for i in range(n):
        name = bytes([0x90 + i, 0x91 + i, 0x50]).ljust(NAME, b"\x50")
        b[oo + i * NAME:oo + (i + 1) * NAME] = name
        b[no + i * NAME:no + (i + 1) * NAME] = name
    return bytes(b)


def migrate(src, tmp):
    """The v6 file this tree's release ROM writes from `src` (a CONTINUE migrates and saves at once)."""
    gx = GX("mk116_base", debug=False, sav=FIX / f"{src}.sav", rtc=FIX / f"{src}.rtc", feature="save-compat", video=False)
    gx.encounters = False
    assert gx.continue_game(), "CONTINUE"
    gx.settle(stable=20)
    gx.stop_save(tmp / "base.sav", tmp / "base.rtc")
    gx.close()
    return bytearray((tmp / "base.sav").read_bytes()), tmp / "base.rtc"


def make_lot11int():
    ref = S.lot11int_dir()
    if ref is None:
        sys.exit("the lot11-int build (commit e4c785dd) cannot be had (commit missing, build failed or SHA1 changed)")
    gx = GX("mk116_l11", debug=False, rom_dir=ref, sav=FIX / "v5_gx100_pc50.sav", rtc=FIX / "v5_gx100_pc50.rtc", feature="save-compat", video=False)
    gx.encounters = False
    assert gx.continue_game(), "CONTINUE (the lot11-int build migrates v5_gx100_pc50)"
    gx.settle(stable=20)
    assert gx.r8("wGXSaveVersion") & 0x7F == 6
    assert gx.save_game(), "START > SAUVER"
    tmp = Path(tempfile.mkdtemp(prefix="mk116_", dir=os.environ.get("GX_WORKDIR")))
    gx.stop_save(tmp / "f.sav", tmp / "f.rtc")
    gx.close()
    OUT.mkdir(exist_ok=True)
    shutil.copy(tmp / "f.sav", OUT / "v6_lot11int_pc50.sav")
    shutil.copy(tmp / "f.rtc", OUT / "v6_lot11int_pc50.rtc")
    data = {"made_by": f"lot11-int commit {S.LOT11INT_COMMIT} (release ROM SHA1 {S.LOT11INT_SHA1}), CONTINUE of v5_gx100_pc50.sav (the v5 -> v6 step), START > SAUVER: "
            "a v6 file with no Johto block", "version": 6}
    (OUT / "v6_lot11int_pc50.json").write_text(json.dumps(data, indent=1) + "\n")
    shutil.rmtree(tmp, ignore_errors=True)
    print("v6_lot11int_pc50: written")


def make_fullbox():
    tmp = Path(tempfile.mkdtemp(prefix="mk116f_", dir=os.environ.get("GX_WORKDIR")))
    sav, rtc = migrate("v5_gx100_base", tmp)
    assert S.version(sav) == 6 and len(sav) == 32768
    rng = random.Random(0x1160)
    p = S.fpos(1, A("sPartyData"))
    pb = party_blob(rng)
    assert len(pb) == A("wPartyDataEnd") - A("wPartyDataStart")
    sav[p:p + len(pb)] = pb
    c = S.fpos(1, A("sCurBoxData"))
    sav[c:c + BOX_LEN] = box_blob(rng, 600, 20)
    for n in range(12):
        bank, first = (2, 1) if n < 6 else (3, 7)
        o = S.fpos(bank, A(f"sBox{n + 1}"))
        sav[o:o + BOX_LEN] = box_blob(rng, 20 * n, 20)
    S.recalc_box_checksums(sav)
    # the second Day Care slot too (a Pokemon of 256+ in it, both copies of the GX block) and the dex flags 201-296
    blk = bytearray(S.ext_saved(sav))
    blk[0] = 1
    mon = box_mon(rng, 700)
    o = A("sGXDayCare2Mon") - A("sGXExtPlay")
    blk[o:o + STRUCT_BOX] = mon
    d = A("sGXDexOwnedExt") - A("sGXExtPlay")
    for i in range(2 * (A("sGXDexSeenExt") - A("sGXDexOwnedExt"))):
        blk[d + i] = (0x5A + 17 * i) & 0xFF
    S.set_ext(sav, play=bytes(blk), saved=bytes(blk))
    S.fix_main_sum(sav, keyed=True)
    assert len(sav) == 32768
    OUT.mkdir(exist_ok=True)
    (OUT / "v6_gx110_fullbox.sav").write_bytes(bytes(sav))
    shutil.copy(rtc, OUT / "v6_gx110_fullbox.rtc")
    data = {"made_by": "this tree: the release ROM's own v5 -> v6 migration of v5_gx100_base, then the Pokemon of the party, the current box, the 12 boxes "
            "and the Day Care slot 2 written by make_v6_fixtures.py (266 Pokemon, every 4th a test species of 256+, every 3rd with a move of 256+, "
            "dex flags 201-296 in both copies of the GX block). For the DEBUG ROM.", "version": 6, "pokemon": 6 + 20 + 240}
    (OUT / "v6_gx110_fullbox.json").write_text(json.dumps(data, indent=1) + "\n")
    shutil.rmtree(tmp, ignore_errors=True)
    print("v6_gx110_fullbox: written")


MAKERS = {"v6_lot11int_pc50": make_lot11int, "v6_gx110_fullbox": make_fullbox}

if __name__ == "__main__":
    if "--regenerate" not in sys.argv:
        print("SKIP make_v6_fixtures: pass --regenerate to rebuild the committed fixtures")
        sys.exit(0)
    for n in [a for a in sys.argv[1:] if not a.startswith("--")] or list(MAKERS):
        MAKERS[n]()
