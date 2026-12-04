"""Helpers shared by the save tests of tools/gx/tests/save-compat/ (B6.3, docs/breeding.md "Save v3").

Everything here works on .sav bytes (32 KiB, 4 banks of 8 KiB) and on the symbols of the
build, read independently of the code under test: the file offset of an SRAM address,
the game's checksum (the complement of the sum of the bytes), and the layout of the GX
extension block (sGXExtPlay, sGXExtSaved, sGXExtChecksum).
"""
import fcntl
import hashlib
import os
import re
import subprocess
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


def _v4_key():
    """GX_V4_CHECKSUM_KEY of constants/ram_constants.asm (read from the source, not from the build)."""
    m = re.search(r"DEF GX_V4_CHECKSUM_KEY EQU \$([0-9a-fA-F]+)", (REPO / "constants/ram_constants.asm").read_text())
    return int(m[1], 16) if m else None


V4_KEY = _v4_key()


def _current_version():
    """GX_SAVE_VERSION of constants/ram_constants.asm (the version a load of an older file writes, and a New Game stamps)."""
    m = re.search(r"DEF GX_SAVE_VERSION EQU (\d+)", (REPO / "constants/ram_constants.asm").read_text())
    return int(m[1])


CURRENT = _current_version()


def main_sum_kind(sav):
    """How the main data checksum of a .sav file is stored: "plain" (the complement of the sum: every
    version up to 3), "keyed" (that XOR GX_V4_CHECKSUM_KEY: written by a build with save version 4),
    None if neither is right."""
    start, end = fpos(1, A("sGameData")), fpos(1, A("sGameDataEnd"))
    want, got = checksum(sav[start:end]), sav[fpos(1, A("sMainDataCheckSum"))]
    if got == want:
        return "plain"
    if V4_KEY is not None and got == want ^ V4_KEY:
        return "keyed"
    return None


def main_sum_ok(sav):
    """True if the main data checksum of a .sav file is right, plain or keyed (a v4 build reads both)."""
    return main_sum_kind(sav) is not None


def fix_main_sum(sav, keyed=False):
    """Write the main data checksum: the plain one (a file of an old build: the default, so the tests that
    craft old saves stay as they were) or the keyed one (a file as a v4 build writes it)."""
    start, end = fpos(1, A("sGameData")), fpos(1, A("sGameDataEnd"))
    sav[fpos(1, A("sMainDataCheckSum"))] = checksum(sav[start:end]) ^ (V4_KEY if keyed else 0)


def version(sav):
    """The save version byte of a .sav (wGXSaveVersion without the step phase bit)."""
    return sav[fpos(1, A("sMainData")) + A("wGXSaveVersion") - A("wMainDataStart")] & 0x7F


def set_version(sav, v):
    p = fpos(1, A("sMainData")) + A("wGXSaveVersion") - A("wMainDataStart")
    sav[p] = (sav[p] & 0x80) | v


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


def region_bytes(gx, r):
    """The bytes of a region of a fixture's JSON ({"sym", "bytes"}: read with the .sym of the build that made the file) in a
    running game. Everything is WRAM except the PC items (sym wNumBoxItems / wBoxItems), which are in SRAM since save v6
    (the play copy of sGXPCItems: the same layout, count first)."""
    n = len(r["bytes"])
    if r["sym"] == "wNumBoxItems":
        return list(gx.pc_items_raw()[:n])
    if r["sym"] == "wBoxItems":
        return list(gx.pc_items_raw()[1:1 + n])
    a = gx.addr(r["sym"])
    return [gx.mem(a + i) for i in range(n)]


def set_pc_block(sav, items=()):
    """Write the PC block of save v6 (play copy, saved copy, checksum) into a bytearray .sav: [(item, quantity)], empty by default.
    A file that claims the current version (v6) must hold one: the load keeps a well formed block and empties an ill formed one."""
    raw = bytearray(102)
    raw[0] = len(items)
    for i, (item, qty) in enumerate(items):
        raw[1 + 2 * i], raw[2 + 2 * i] = item, qty
    raw[1 + 2 * len(items)] = 0xFF
    p = fpos(1, A("sGXPCItems"))
    sav[p:p + 102] = raw
    sav[fpos(1, A("sGXPCItemsSaved")):fpos(1, A("sGXPCItemsSaved")) + 102] = raw
    sav[fpos(1, A("sGXPCItemsChecksum"))] = checksum(raw)


JOHTO_SIZE = 256


def johto_block(tag=None):
    """A 256-byte Johto block: the format byte 1 then zeros (a new game's), or with `tag` a recognisable pattern after it."""
    b = bytearray(JOHTO_SIZE)
    b[0] = 1
    if tag is not None:
        for i in range(1, JOHTO_SIZE):
            b[i] = (tag * 31 + i * 7) & 0xFF
    return bytes(b)


def johto(sav, which="play"):
    """The Johto block of a .sav (copy "play" or "saved") and its checksum byte: (256 bytes, checksum)."""
    p = fpos(1, A("sGXJohto" if which == "play" else "sGXJohtoSaved"))
    return bytes(sav[p:p + JOHTO_SIZE])


def johto_sum(sav):
    return sav[fpos(1, A("sGXJohtoChecksum"))]


def set_johto(sav, play=None, saved=None, csum=None):
    """Write the Johto block of save v6 (Lot 11.6) into a bytearray .sav: the play copy, the saved copy and the checksum byte (of `saved`
    unless `csum` is given: a wrong one for the corruption tests)."""
    if play is not None:
        p = fpos(1, A("sGXJohto"))
        sav[p:p + JOHTO_SIZE] = play
    if saved is not None:
        p = fpos(1, A("sGXJohtoSaved"))
        sav[p:p + JOHTO_SIZE] = saved
        sav[fpos(1, A("sGXJohtoChecksum"))] = checksum(saved) if csum is None else csum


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


BOX_STRUCT, PARTY_STRUCT = 33, 44


def struct_offsets(sav, ext="saved"):
    """Where every Pokémon struct (33 bytes, the box part) of a .sav is: [(location, index, file offset)]:
    the party (listed by its count), the current box, Day Care slot 1 (if in use), the 12 PC boxes of SRAM
    banks 2 and 3 (each with its own count; a count above 20 is a damaged box: none), and slot 2 of the
    extension block (the `ext` copy, "saved" or "play", if in use). The layout is read from the symbols
    of the build."""
    out = []
    party = fpos(1, A("sPartyData"))
    for i in range(min(sav[party], 6)):
        out.append(("party", i, party + A("wPartyMons") - A("wPartyDataStart") + i * PARTY_STRUCT))
    cur = fpos(1, A("sCurBoxData"))
    for i in range(sav[cur] if sav[cur] <= 20 else 0):
        out.append(("curbox", i, cur + A("wBoxMons") - A("wBoxDataStart") + i * BOX_STRUCT))
    main = fpos(1, A("sMainData"))
    if sav[main + A("wDayCareInUse") - A("wMainDataStart")]:
        out.append(("daycare1", 0, main + A("wDayCareMon") - A("wMainDataStart")))
    for bank, first in ((2, 1), (3, 7)):
        for k in range(6):
            b = fpos(bank, A(f"sBox{first + k}"))
            for i in range(sav[b] if sav[b] <= 20 else 0):
                out.append((f"box{first + k}", i, b + A("wBoxMons") - A("wBoxDataStart") + i * BOX_STRUCT))
    blk = fpos(1, A("sGXExtSaved" if ext == "saved" else "sGXExtPlay"))
    if sav[blk]:
        out.append(("daycare2", 0, blk + A("sGXDayCare2Mon") - A("sGXExtPlay")))
    return out


def structs(sav, ext="saved"):
    """Every Pokémon struct of a .sav as (location, index, 33 bytes), see struct_offsets."""
    return [(loc, i, bytes(sav[o:o + BOX_STRUCT])) for loc, i, o in struct_offsets(sav, ext)]


def recalc_box_checksums(sav):
    """The checksums of the PC boxes as the game writes them (RecalcBoxChecksums): the 6 boxes of each of
    SRAM banks 2 and 3 as a whole, and each box on its own."""
    box = A("sBox2") - A("sBox1")
    for bank in (2, 3):
        first = A("sBox1")
        total = fpos(bank, A(f"sBank{bank}AllBoxesChecksum"))
        sav[total] = checksum(sav[fpos(bank, first):total])
        ind = fpos(bank, A(f"sBank{bank}IndividualBoxChecksums"))
        for k in range(6):
            b = fpos(bank, first) + k * box
            sav[ind + k] = checksum(sav[b:b + box])


# ---------------------------------------------------------------------------------------------- the 10.0 build (save v5)
REF100_COMMIT = "023da799"  # the commit of release 10.0 (tag gx-10.0, v5 saves): the build every v6 migration test starts from
REF100_SHA1 = "5fbb3a401869b2a416eb42c5002e69fabb5b455d"  # its release ROM (releases/10.0/release.json), as `make` builds it


def _build_of(refs, sha1, name, env):
    """A build of the first of `refs` that exists, outside the repo: $env, else `git archive` made once in $GX_WORKDIR/`name` (a
    lock keeps parallel tests from building it twice). None when no ref can be had or the release ROM is not `sha1`'s."""
    d = Path(os.environ.get(env) or Path(os.environ["GX_WORKDIR"]) / name)
    d.mkdir(parents=True, exist_ok=True)
    with open(d.parent / f".{d.name}.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not (d / "pokered_debug.gbc").exists():
            ref = None
            for cand in refs:
                if not subprocess.run(["git", "cat-file", "-e", f"{cand}^{{commit}}"], cwd=REPO, capture_output=True).returncode:
                    ref = cand
                    break
            if ref is None:
                return None
            tar = subprocess.Popen(["git", "archive", ref], cwd=REPO, stdout=subprocess.PIPE)
            subprocess.run(["tar", "-x", "-C", str(d)], stdin=tar.stdout, check=True)
            tar.wait()
            if subprocess.run(["make", "-j4"], cwd=d, capture_output=True).returncode:
                return None
    if not (d / "pokered.gbc").exists() or hashlib.sha1((d / "pokered.gbc").read_bytes()).hexdigest() != sha1:
        return None
    return d


def ref100_dir():
    """A build of release 10.0 (the tag gx-10.0, else commit REF100_COMMIT), outside the repo ($GX_REF100_DIR, else
    $GX_WORKDIR/old-gx-10.0). None when it cannot be had or its release ROM is not the one of REF100_SHA1. The saves it writes are
    the v5 files that the v5 -> v6 step of save.asm (Lot 11.1) is tested on. (The fixtures of make_v5_fixtures.py were made, the
    day before the tag, by commit 6db668e9: ROM SHA1 feb25450..., the same save code; their JSON says so.)"""
    return _build_of(("gx-10.0", REF100_COMMIT), REF100_SHA1, "old-gx-10.0", "GX_REF100_DIR")


REF68_SHA1 = "f64f3e0e72af31e6f95fb043835c3b5658b0af76"  # the 6.8 release ROM given to the players (releases/6.8/release.json)


def ref68_dir():
    """A build of the gx-6.8 tag (save version 3 as 6.9 writes it: the delivered 5.11 file is upgraded by it), outside the repo
    ($GX_REF68_DIR, else $GX_WORKDIR/old-gx-6.8). None when the tag cannot be had or the release ROM is not 6.8's."""
    return _build_of(("gx-6.8",), REF68_SHA1, "old-gx-6.8", "GX_REF68_DIR")


LOT11INT_COMMIT = "e4c785dd"  # lot11-int before 11.6 (v6 stamp, PC block, no Johto block): the build that wrote the v6 files of the dev builds
LOT11INT_SHA1 = "3743fdb51b74247d0f4101f3e9a43fefdca73bf0"  # its release ROM as `make` builds it


def lot11int_dir():
    """A build of commit LOT11INT_COMMIT (a v6 writer without the Johto block of 11.6), outside the repo ($GX_LOT11INT_DIR, else
    $GX_WORKDIR/old-lot11int). None when the commit cannot be had or the release ROM is not the one of LOT11INT_SHA1."""
    return _build_of((LOT11INT_COMMIT,), LOT11INT_SHA1, "old-lot11int", "GX_LOT11INT_DIR")
