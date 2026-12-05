#!/usr/bin/env python3
"""Johto budget: the room left in the build against the projected cost of Johto.

The plan is docs/johto-engine-plan.md (§1 space audit, §4 budget per lot). This tool keeps §1 measurable:

- **Room** (default, run by `make check`): reads the release build (`pokered.map`, `pokered.sym`), `layout.link`,
  `ram/*.asm`, `color/wram.asm` and the constants (an rgbasm state file of `includes.asm`). It measures the free ROM,
  ROM0, the Battle Core, WRAM0 and each WRAMX bank, HRAM, SRAM, and the free ids (event flags, toggles, hooks, items,
  moves, 8-bit species).
- **Projection**: `tools/gx/johto_budget.json` holds the plan's rates (KiB per species, per map, fixed costs per lot,
  each with a low / central / high value). The projection is what is not built yet; the margin is the free floating
  ROMX minus that projection minus the reserve (96 KiB). Re-based on T1 at 11.0: Johto's tilesets are their own item.
- **Crystal** (`--crystal`, not run by `make check`): measures Johto in the read-only clones of pokecrystal and
  pokecrystal-mobile-fra (§1.1 / §3.1 of the plan) without building them; `--write` stores the result in the JSON.

Rule (the only failure): exit 1 when the central projection does not fit, i.e. its margin after the reserve is
below 0. A worst-case margin below 0 is a warning. Everything else is a report.

Usage: johto_budget.py [--full] [--map FILE] [--sym FILE] [--rates FILE]
       johto_budget.py --crystal [--crystal-dir DIR] [--crystal-fr-dir DIR] [--write]
See docs/tooling.md.
"""
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bank_space  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RATES = ROOT / "tools/gx/johto_budget.json"
KIB = 1024
ROM0_FLOOR = 300           # natures/b72_calcstat_golden.py fails below it (release ROM)
WRAMX_USABLE = (0xD000, 0xDF00)   # $df00-$dfff is the CPU stack's page in every bank


# ---------------------------------------------------------------- build files

def parse_sym(path):
    """{name: (bank, address)} of a .sym file (local labels keep their `Parent.local` name)."""
    out = {}
    for line in open(path, encoding="utf-8"):
        m = re.match(r"([0-9a-fA-F]{2}):([0-9a-fA-F]{4}) (\S+)", line)
        if m:
            out[m.group(3)] = (int(m.group(1), 16), int(m.group(2), 16))
    return out


def parse_ram_map(path):
    """{("WRAM0", 0): {"sections": [(start, end, name)], "free": n}, ("SRAM", 1): ..., ("HRAM", 0): ...}"""
    regions, cur = {}, None
    for line in open(path, encoding="utf-8"):
        m = re.match(r"(WRAM0|WRAMX|HRAM|SRAM|VRAM|OAM|ROM0|ROMX) bank #(\d+):", line)
        if m:
            cur = None if m.group(1) in ("ROM0", "ROMX") else \
                regions.setdefault((m.group(1), int(m.group(2))), {"sections": [], "free": 0})
            continue
        if cur is None:
            continue
        m = re.match(r'\tSECTION: \$([0-9a-f]+)(?:-\$([0-9a-f]+))? \(\$[0-9a-f]+ bytes?\) \["(.*)"\]', line)
        if m:
            cur["sections"].append((int(m.group(1), 16), int(m.group(2) or m.group(1), 16), m.group(3)))
            continue
        m = re.match(r"\tTOTAL EMPTY: \$([0-9a-f]+) bytes?", line)
        if m:
            cur["free"] = int(m.group(1), 16)
    return regions


def rgbasm_constants(root=ROOT):
    """{NAME: value} of every numeric constant of includes.asm (release defines), from an rgbasm state file."""
    rgbasm = os.environ.get("RGBASM", "rgbasm")
    with tempfile.TemporaryDirectory() as tmp:
        empty, state = Path(tmp, "empty.asm"), Path(tmp, "state.txt")
        empty.write_text("")
        subprocess.run([rgbasm, "-Q8", "-P", "includes.asm", "-D", "_RED", "-s", f"equ,var:{state}",
                        "-o", str(Path(tmp, "empty.o")), str(empty)], cwd=root, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        out = {}
        for line in state.read_text().splitlines():
            m = re.match(r"def (\w+) (?:equ|=) (-?)\$([0-9a-fA-F]+)", line)
            if m:
                out[m.group(1)] = int(m.group(3), 16) * (-1 if m.group(2) else 1)
        return out


# ---------------------------------------------------------------- RAM sources

def number(text, consts):
    """Value of a `ds` argument: a literal, or one constant name (None if neither)."""
    text = text.strip()
    for prefix, base in (("$", 16), ("%", 2), ("0x", 16)):
        if text.startswith(prefix):
            try:
                return int(text[len(prefix):], base)
            except ValueError:
                return None
    if text.isdigit():
        return int(text)
    return consts.get(text)


def anonymous_ds(path, consts):
    """Unnamed `ds` outside any UNION, per SECTION: {section: [run, ...]}, a run = [bytes, first line, comment].

    pret names every byte the game reads or writes (a byte that is only written is `wUnused*`), so an unnamed
    `ds` is a byte no code names. Adjacent unnamed `ds` lines (only blank or comment lines between) form one run.
    A `ds` inside a UNION only pads one branch to the others: it is not counted."""
    sections, section, depth, last, labelled = {}, None, 0, None, False
    for no, raw in enumerate(open(path, encoding="utf-8"), 1):
        code, _, comment = raw.partition(";")
        word = code.split()
        if not word:
            continue                      # blank or comment: does not break a run
        head = word[0].upper()
        if re.fullmatch(r"[\w.]+::?", word[0]) and len(word) == 1:
            labelled, last = True, None   # a label alone on its line names the next `ds`
            continue
        named, labelled = labelled, False
        if head == "SECTION":
            section, depth, last = re.search(r'"(.+?)"', code).group(1), 0, None
            sections.setdefault(section, [])
            continue
        if head == "UNION":
            depth += 1
        elif head == "ENDU":
            depth -= 1
        if depth == 0 and head == "DS" and section is not None and not named:
            size = number(code.strip()[2:].split(",")[0], consts)
            if size is not None:
                if last is not None:
                    last[0] += size
                else:
                    last = [size, no, comment.strip()]
                    sections[section].append(last)
                continue
        last = None
    return sections


def run_stats(runs):
    return sum(r[0] for r in runs), max((r[0] for r in runs), default=0), len(runs)


# WRAMX: color/wram.asm gives each label an address; its size comes from this table (the comments of the file).
# kind "scratch": used only during the evolution scene, free otherwise. A label of the file missing from the table
# (or one at another address) is reported, so the table follows the file.
WRAMX_EXTENTS = {
    "W2_BgPaletteData": (2, 0xD000, 0x40, "perm"), "W2_SprPaletteData": (2, 0xD040, 0x40, "perm"),
    "W2_LastBGP": (2, 0xD080, 1, "perm"), "W2_LastOBP0": (2, 0xD081, 1, "perm"), "W2_LastOBP1": (2, 0xD082, 1, "perm"),
    "W2_TilesetPaletteMap": (2, 0xD200, 0x180, "perm"), "W2_SpritePaletteMap": (2, 0xD400, 0x100, "perm"),
    "W2_ScreenPalettesBuffer": (2, 0xD500, 0xC0, "perm"),
    "W2_TownMapLoaded": (2, 0xD700, 1, "perm"), "W2_TileBasedPalettes": (2, 0xD701, 1, "perm"),
    "W2_StaticPaletteMapChanged": (2, 0xD702, 1, "perm"), "W2_UseOBP1": (2, 0xD703, 1, "perm"),
    "W2_BgPaletteDataBuffer": (2, 0xD704, 0x40, "perm"), "W2_SprPaletteDataBuffer": (2, 0xD744, 0x40, "perm"),
    "W2_BgPaletteDataModified": (2, 0xD784, 1, "perm"), "W2_SprPaletteDataModified": (2, 0xD785, 1, "perm"),
    "W2_StaticPaletteMapChanged_vbl": (2, 0xD786, 1, "perm"), "W2_LastAutoCopyDest": (2, 0xD787, 1, "perm"),
    "W2_ForceBGPUpdate": (2, 0xD788, 1, "perm"), "W2_ForceOBPUpdate": (2, 0xD789, 1, "perm"),
    "W2_UpdatedWindowPortion": (2, 0xD78A, 1, "perm"), "W2_DrewRowOrColumn": (2, 0xD78B, 1, "perm"),
    "W2_BattleMonPalette": (2, 0xD78C, 1, "perm"), "W2_VBCOPYBGNUMROWS": (2, 0xD78D, 1, "perm"),
    "W2_FlipWindowMap": (2, 0xD78E, 1, "perm"), "W2_EzFlags": (2, 0xD7FE, 1, "perm"),  # 11.0 Goomba flags
    "W2_EnemyMonPalette": (2, 0xD78F, 1, "perm"), "W2_BattleMonColors": (2, 0xD790, 4, "perm"),  # 11.3
    "W2_TintOn": (2, 0xD800, 1, "perm"), "W2_TintTables": (2, 0xD900, 0x60, "perm"),
    # 10.6b Crystal nights: rows number and fade flags, the mask, the blend scratch; the two fade snapshots live only during a fade
    "W2_PeriodRows": (2, 0xD801, 1, "perm"), "W2_FadeTarget": (2, 0xD802, 1, "perm"), "W2_FadeBlend": (2, 0xD803, 1, "perm"),
    "W2_BlendStep": (2, 0xD804, 1, "perm"), "W2_BlendFrom": (2, 0xD810, 3, "perm"), "W2_BlendTo": (2, 0xD813, 3, "perm"),
    "W2_TintPalMask": (2, 0xD820, 16, "perm"),
    # 12.2 T1 renderer: the attribute map and its state, the row/column attributes, the animation program of the tileset
    "W2_T1AttrMap": (2, 0xD083, 360, "perm"), "W2_T1Active": (2, 0xD1EB, 1, "perm"), "W2_T1RowCount": (2, 0xD1EC, 1, "perm"),
    "W2_T1Tmp": (2, 0xD1ED, 2, "perm"), "W2_T1AttrPage": (2, 0xD1EF, 1, "perm"), "W2_T1VramTileset": (2, 0xD1F0, 1, "perm"),
    "W2_T1MapAttr": (2, 0xD1F1, 1, "perm"), "W2_T1PalDst": (2, 0xD1F2, 1, "perm"), "W2_T1PalSrc": (2, 0xD1F3, 2, "perm"),
    "W2_T1AttrSrc": (2, 0xD960, 40, "perm"), "W2_T1AnimCycle": (2, 0xD990, 1, "perm"), "W2_T1AnimTick": (2, 0xD991, 1, "perm"),
    "W2_T1AnimSched": (2, 0xD992, 20, "perm"), "W2_T1AnimEntries": (2, 0xD9A6, 30, "perm"), "W2_T1AnimTimer": (2, 0xD9C4, 1, "perm"),
    "W2_FadeFrom": (2, 0xDB00, 0x80, "scratch"), "W2_FadeTo": (2, 0xDC00, 0x80, "scratch"),
    "W3_ListMenuBottomTiles": (3, 0xD000, 120, "perm"),
    # bank 4: the silhouette work map $d000-$dd97 (W4_SilhouetteMap points one ring in), the flag, the seed page
    "W4_SilhouetteMap": (4, 0xD03A, 0xDD98 - 0xD000, "scratch"),
    "W4_SilhouetteLost": (4, 0xDD98, 1, "scratch"), "W4_SilhouetteSeeds": (4, 0xDE00, 0x100, "scratch"),
    "W5_EvoBGMap": (5, 0xD000, 0x480, "scratch"),
}
WRAMX_START_FIX = {"W4_SilhouetteMap": 0xD000}   # the extent starts before the label


def wramx_room(path):
    """{bank: {"perm": free bytes, "scratch": bytes, "holes": [(start, end)]}} for banks 2-7, and the mismatches."""
    found, problems = {}, []
    for line in open(path, encoding="utf-8"):
        m = re.match(r"\s*DEF (W(\d)_\w+)\s+EQU \$([0-9a-fA-F]+)", line)
        if m:
            found[m.group(1)] = int(m.group(3), 16)
    for name, addr in found.items():
        if name not in WRAMX_EXTENTS:
            problems.append(f"{name} (${addr:04x}) has no size in johto_budget.WRAMX_EXTENTS")
        elif WRAMX_EXTENTS[name][1] != addr:
            problems.append(f"{name} moved to ${addr:04x}")
    for name in WRAMX_EXTENTS:
        if name not in found:
            problems.append(f"{name} is gone from color/wram.asm")
    banks = {}
    for bank in range(2, 8):
        used = bytearray(WRAMX_USABLE[1] - WRAMX_USABLE[0])
        scratch = bytearray(len(used))
        for name, (b, addr, size, kind) in WRAMX_EXTENTS.items():
            if b != bank:
                continue
            start = WRAMX_START_FIX.get(name, addr) - WRAMX_USABLE[0]
            end = addr - WRAMX_USABLE[0] + size
            for i in range(start, min(end, len(used))):
                (used if kind == "perm" else scratch)[i] = 1
        if bank == 4:                     # the whole bank is the scene's work area
            scratch = bytearray([1]) * len(used)
        holes, run = [], None
        for i, u in enumerate(used):
            if not u and not scratch[i]:
                run = [i, i] if run is None else [run[0], i]
            elif run is not None:
                holes.append(tuple(x + WRAMX_USABLE[0] for x in run))
                run = None
        if run is not None:
            holes.append(tuple(x + WRAMX_USABLE[0] for x in run))
        banks[bank] = {"perm": sum(e - s + 1 for s, e in holes), "scratch": sum(scratch), "holes": holes}
    return banks, problems


# ---------------------------------------------------------------- the room

def hook_blocks(path, consts):
    """[(first id, last id, step, used)] from the `const_next` lines of constants/gx_hook_constants.asm."""
    starts = []
    for line in open(path, encoding="utf-8"):
        m = re.match(r"\s*const_next \$([0-9a-fA-F]+)\s*;\s*([^:(]+)", line)
        if m:
            starts.append((int(m.group(1), 16), m.group(2).strip()))
    starts.insert(0, (0, "B9.1"))
    used = {v for k, v in consts.items() if k.startswith("HOOK_")}
    blocks = []
    for i, (first, step) in enumerate(starts):
        last = (starts[i + 1][0] if i + 1 < len(starts) else 0x100) - 1
        blocks.append((first, last, step, sum(first <= v <= last for v in used)))
    return blocks


def measure_room(root=ROOT, mapfile=None, symfile=None):
    mapfile = Path(mapfile or root / "pokered.map")
    symfile = Path(symfile or root / "pokered.sym")
    pinned, _ = bank_space.parse_layout(root / "layout.link")
    banks = bank_space.parse_map(mapfile)
    ram = parse_ram_map(mapfile)
    sym = parse_sym(symfile)
    consts = rgbasm_constants(root)
    r = {}

    total_banks = 1 << max(banks).bit_length()
    free = {b: banks[b]["free"] if b in banks else bank_space.BANK_SIZE for b in range(1, total_banks)}
    r["romx_free"] = sum(free.values())
    r["romx_free_low"] = sum(f for b, f in free.items() if b < 0x40)
    r["empty_banks"] = sum(f == bank_space.BANK_SIZE for f in free.values())
    r["rom0_free"] = banks[0]["free"]
    r["rom0_largest_gap"] = max((e - s + 1 for s, e in banks[0]["empty"]), default=0)

    def room(bank):
        used = sum(e - s + 1 for s, e, n in banks.get(bank, {"sections": []})["sections"] if n in pinned[bank])
        return bank_space.BANK_SIZE - used
    r["pinned"] = {b: room(b) for b in sorted(pinned)}
    r["battle_core"] = r["pinned"].get(0x0F)
    r["has_bank31"] = any(n == "bank31" for b in banks.values() for _, _, n in b["sections"])

    wram0 = ram.get(("WRAM0", 0), {"free": 0})
    r["wram0_empty"] = wram0["free"]
    spare = anonymous_ds(root / "ram/wram.asm", consts)
    gx_free = [x for x in spare.get("WRAM", []) if "free (GX)" in x[2]]
    r["wram0_gx_free"] = sum(x[0] for x in gx_free)
    r["wram_script_block"] = (sym["wGXScriptStateEnd"][1] - sym["wGXScriptState"][1]
                              if "wGXScriptState" in sym and "wGXScriptStateEnd" in sym else 0)
    r["wram_w1_range"] = (sym["wGXV6PersistentEnd"][1] - sym["wGXV6Transient"][1]
                          if "wGXV6Transient" in sym and "wGXV6PersistentEnd" in sym else 0)  # (11.1) the PC items' old bytes
    r["wram_spare"] = {s: run_stats([x for x in runs if "free (GX)" not in x[2]]) for s, runs in spare.items() if runs}
    r["wram_spare_runs"] = {s: sorted(runs, key=lambda x: -x[0]) for s, runs in spare.items()}
    r["hram_free"] = ram.get(("HRAM", 0), {"free": 0})["free"]
    r["hram_spare"] = run_stats(anonymous_ds(root / "ram/hram.asm", consts).get("HRAM", []))
    r["sram"] = {b: ram.get(("SRAM", b), {"free": 0})["free"] for b in range(4)}
    if "sGXExtSaved" in sym and "sGXExtReserved" in sym:
        r["sram_gx_ext_reserved"] = sym["sGXExtSaved"][1] - sym["sGXExtReserved"][1]
    if "sGameData" in sym:
        r["sram_bank1_head"] = sym["sGameData"][1] - 0xA000
    if "sHallOfFame" in sym and "sSpriteBuffer2" in sym and "SPRITEBUFFERSIZE" in consts:
        r["sram_bank0_gap"] = sym["sHallOfFame"][1] - sym["sSpriteBuffer2"][1] - consts["SPRITEBUFFERSIZE"]
    r["wramx"], r["wramx_problems"] = wramx_room(root / "color/wram.asm")

    n_events = consts["NUM_EVENTS"]
    named = {v for k, v in consts.items() if k.startswith("EVENT_") and 0 <= v < n_events}
    r["events"] = (n_events - len(named), n_events)
    if "wToggleableObjectFlags" in sym and "wToggleableObjectFlagsEnd" in sym:
        bits = 8 * (sym["wToggleableObjectFlagsEnd"][1] - sym["wToggleableObjectFlags"][1])
        r["toggles"] = (bits - consts["NUM_TOGGLEABLE_OBJECTS"], bits)
    r["hooks"] = hook_blocks(root / "constants/gx_hook_constants.asm", consts)
    r["items_free"] = consts["ITEM_MACHINE"] - (consts["NUM_ITEMS"] + 1)  # Lot 15d: the machines are no item ids: the free ids end at the ITEM_MACHINE marker
    r["items_floors"], r["items_machines"] = consts["NUM_FLOORS"], consts["NUM_TM_HM"]
    r["moves_free"] = consts["CANNOT_MOVE"] - consts["NUM_ATTACK_ANIMS"] - 1
    r["species_free"] = consts["OPPONENT_TRAINER"] - consts["EGG"] - 1
    return r


# ---------------------------------------------------------------- projection

def probe(cond, room, sym):
    """`nosection:NAME` (true when the release ROM has no such section) or `label:NAME` (the label exists)."""
    kind, _, name = cond.partition(":")
    if kind == "nosection":
        return not room.get("has_" + name, False)
    if kind == "label":
        return name in sym
    raise ValueError(f"unknown probe {cond!r}")


def project(rates, room, sym=()):
    """Per item: (lot, name, low, central, high) still to come, in KiB. An item whose `built` is true (or whose
    `built_if` probe holds) is already inside the measured room; a counted item subtracts its `built` units."""
    rows = []
    for it in rates["items"]:
        if "per" in it:
            p = it["per"]
            n = max(p["count"] - p.get("built", 0), 0)
            vals = [n * p[k] for k in ("low", "central", "high")]
        elif it.get("built") or ("built_if" in it and probe(it["built_if"], room, sym)):
            vals = [0, 0, 0]
        else:
            vals = [it["low"], it["central"], it["high"]]
        rows.append((it["lot"], it["name"], *vals))
    return rows


def margins(rates, room, sym=()):
    rows = project(rates, room, sym)
    free_kib = room["romx_free"] / KIB
    totals = [sum(r[i] for r in rows) for i in (2, 3, 4)]   # low, central, high
    reserve = rates["reserve_kib"]
    return rows, free_kib, totals, reserve, [free_kib - t - reserve for t in totals]


# ---------------------------------------------------------------- Crystal (read-only clones)

def _strip(line):
    out, quote = [], False
    for ch in line:
        if ch == '"':
            quote = not quote
        if ch == ";" and not quote:
            break
        out.append(ch)
    return "".join(out).strip()


def _split_args(text):
    args, cur, quote, depth = [], "", False, 0
    for ch in text:
        if ch == '"':
            quote = not quote
        if not quote and ch in "([":
            depth += 1
        if not quote and ch in ")]":
            depth -= 1
        if ch == "," and not quote and depth == 0:
            args.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        args.append(cur.strip())
    return args


def string_bytes(s):
    """Bytes of a charmap string: `<XXX>` is one byte, every other character one."""
    return len(re.sub(r"<[^>]*>", "#", s))


def data_bytes(head, args, macros):
    """Encoded size of one data directive or known macro call, else None."""
    if head == "db":
        return sum(string_bytes(a[1:-1]) if a.startswith('"') else 1 for a in args)
    sizes = {"dw": 2, "bigdw": 2, "dl": 3, "dba": 3, "dab": 3, "dbw": 3, "dwb": 3, "dt": 3, "dd": 4}
    if head in sizes:
        return sizes[head] * (len(args) if head in ("dw", "bigdw", "dl", "dd", "dba", "dab") else 1)
    if head == "dn":
        return (len(args) + 1) // 2
    return macros.get(head)


def macro_sizes(files):
    """{macro: encoded bytes} from MACRO bodies: data directives and calls of known macros. Of an `if` / `else`
    the larger branch counts: in these macros it is the default-argument pattern (`if _NARG == 1` calls the macro
    again with the default, `else` emits the bytes). Text commands that are EQUS (pokecrystal-mobile-fra's `text`,
    `line`...) are handled by the caller."""
    bodies, name = {}, None
    for f in files:
        for raw in open(f, encoding="utf-8"):
            line = _strip(raw)
            m = re.match(r"MACRO (\w+)", line)
            if m:
                name = m.group(1)
                bodies[name] = []
                continue
            if line == "ENDM":
                name = None
                continue
            if name is not None and line:
                bodies[name].append(line)
    sizes = {}

    def block(lines, i, stack):
        """(bytes, index of the `else` / `endc` that ends the block, or len(lines))"""
        total = 0
        while i < len(lines):
            word = lines[i].split(None, 1)
            head = word[0].lower()
            if head in ("else", "endc", "elif"):
                return total, i
            if head == "if":
                branches = []
                while True:
                    b, i = block(lines, i + 1, stack)
                    branches.append(b)
                    if i >= len(lines) or lines[i].split()[0].lower() == "endc":
                        break
                total += max(branches)
            elif word[0] in bodies:
                total += size(word[0], stack) or 0
            else:
                total += data_bytes(head, _split_args(word[1]) if len(word) > 1 else [], {}) or 0
            i += 1
        return total, i

    def size(n, stack=()):
        if n in sizes:
            return sizes[n]
        if n in stack or n not in bodies:
            return None
        total = block(bodies[n], 0, stack + (n,))[0]
        sizes[n] = total
        return total

    for n in bodies:
        size(n)
    return sizes


TEXT_CMDS = {"text": 1, "next": 1, "line": 1, "page": 1, "para": 1, "cont": 1, "done": 1, "prompt": 1}
EVENT_MACROS = {"object_event", "warp_event", "coord_event", "bg_event", "scene_script", "callback",
                "def_scene_scripts", "def_callbacks", "def_warp_events", "def_coord_events", "def_bg_events",
                "def_object_events"}


def johto_maps(crystal):
    """The Johto maps of Crystal: Johto landmarks (Battle Tower excluded), plus Routes 26-28, Tohjo Falls and the
    Victory Road Gate (Kanto landmarks in Crystal), plus the five rooms of the Johto Elite Four; minus the
    mobile room of the Pokécom Center. Cable Club rooms and the Pokémon Center 2F have LANDMARK_SPECIAL."""
    lm, value, kanto = {}, 0, None
    for line in open(crystal / "constants/landmark_constants.asm", encoding="utf-8"):
        m = re.match(r"\s*const (LANDMARK_\w+)", line)
        if m:
            lm[m.group(1)] = value
            value += 1
        if re.match(r"DEF KANTO_LANDMARK EQU", line):
            kanto = value
    keep_kanto = {"LANDMARK_ROUTE_26", "LANDMARK_ROUTE_27", "LANDMARK_TOHJO_FALLS", "LANDMARK_ROUTE_28"}
    e4 = {"WillsRoom", "KogasRoom", "BrunosRoom", "KarensRoom", "LancesRoom"}
    out = []
    for line in open(crystal / "data/maps/maps.asm", encoding="utf-8"):
        m = re.match(r"\s*map (\w+), (TILESET_\w+), \w+, (LANDMARK_\w+)", line)
        if not m:
            continue
        name, tileset, landmark = m.groups()
        johto = 0 < lm[landmark] < kanto and landmark != "LANDMARK_BATTLE_TOWER"
        if (johto or landmark in keep_kanto or name in e4) and "Mobile" not in name:
            out.append((name, tileset))
    return out


def tileset_files(crystal):
    """{TILESET_X: (png, metatiles, collision)} through data/tilesets.asm and gfx/tilesets.asm."""
    order = [re.match(r"\s*tileset (\w+)", l).group(1) for l in open(crystal / "data/tilesets.asm", encoding="utf-8")
             if re.match(r"\s*tileset \w+", l)]
    consts = [re.match(r"\s*const (TILESET_\w+)", l).group(1)
              for l in open(crystal / "constants/tileset_constants.asm", encoding="utf-8")
              if re.match(r"\s*const TILESET_\w+", l)]
    files, labels = {}, []
    for line in open(crystal / "gfx/tilesets.asm", encoding="utf-8"):
        m = re.match(r"(\w+)::", line)
        if m:
            labels.append(m.group(1))
            continue
        m = re.match(r'\s*(?:INCBIN|INCLUDE) "(.+?)"', line)
        if m:
            for lab in labels:
                files.setdefault(lab, m.group(1))
            labels = []
    out = {}
    for i, tileset in enumerate(order):
        const = consts[i - 1] if i else "TILESET_0"   # TILESET_JOHTO is 1: entry 0 is Tileset0
        gfx = files.get(tileset + "GFX", "").replace(".2bpp.lz", ".png").replace(".2bpp", ".png")
        out[const] = (gfx, files.get(tileset + "Meta"), files.get(tileset + "Coll"))
    return out


def measure_crystal(crystal, fr):
    crystal, fr = Path(crystal), Path(fr)
    macros = macro_sizes(sorted((crystal / "macros").rglob("*.asm")))
    maps = johto_maps(crystal)
    names = {n for n, _ in maps}
    # blocks: one .blk per map label (shared files counted once)
    blk_of, pending = {}, []
    for line in open(crystal / "data/maps/blocks.asm", encoding="utf-8"):
        m = re.match(r"(\w+)_Blocks:", line)
        if m:
            pending.append(m.group(1))
        m = re.match(r'\s*INCBIN "(.+?)"', line)
        if m:
            for n in pending:
                blk_of[n] = m.group(1)
            pending = []
    blk_files = {blk_of[n] for n in names if n in blk_of}
    m = {"maps": len(maps), "blk_bytes": sum((crystal / f).stat().st_size for f in blk_files)}
    events = scripts = movement = unknown_lines = 0
    trainers = objects = 0
    flags, sprites, scene_maps, scene_scripts, callbacks = set(), set(), 0, 0, 0
    movement_names = {k for k in macros if (crystal / "macros/scripts/movement.asm").read_text().find(
        f"MACRO {k}\n") >= 0}
    for name in sorted(names):
        path = crystal / "maps" / f"{name}.asm"
        if not path.exists():
            continue
        scenes = 0
        for raw in open(path, encoding="utf-8"):
            line = _strip(raw)
            flags.update(re.findall(r"\bEVENT_\w+", line))
            if not line or re.match(r"[\w.]+:{0,2}$", line) or line.startswith("."):
                continue
            word = line.split(None, 1)
            head = word[0]
            args = _split_args(word[1]) if len(word) > 1 else []
            if head in ("object_const_def", "const", "const_def", "const_skip", "def_scene_scripts",
                        "DEF", "def", "if", "else", "endc", "assert", "ASSERT", "INCLUDE", "rept", "endr"):
                if head == "def_scene_scripts":
                    events += 1
                continue
            if head in TEXT_CMDS:
                continue                    # text is measured in the French clone
            if head.startswith("text_") or head.startswith("sound_"):
                continue
            if head in EVENT_MACROS:
                events += macros.get(head, 0)
                if head == "object_event":
                    objects += 1
                    if len(args) > 2:
                        sprites.add(args[2])
                if head == "scene_script":
                    scenes += 1
                if head == "callback":
                    callbacks += 1
                continue
            if head == "trainer":
                trainers += 1
            size = data_bytes(head.lower() if head.lower() in ("db", "dw", "dba", "dbw", "dn", "dl") else head,
                              args, macros)
            if size is None:
                size, unknown_lines = 3, unknown_lines + 1
            if head in movement_names:
                movement += size
            else:
                scripts += size
        scene_scripts += scenes
        scene_maps += scenes > 0
    m.update(events=events, scripts=scripts, movement=movement, unknown_lines=unknown_lines, objects=objects,
             trainers=trainers, event_flags=len(flags), npc_sprites=len(sprites), scene_maps=scene_maps,
             scene_scripts=scene_scripts, callbacks=callbacks)
    # headers: map_attributes (12) + the maps.asm entry (9) per map, 12 per connection
    conns, current = 0, None
    for line in open(crystal / "data/maps/attributes.asm", encoding="utf-8"):
        a = re.match(r"\s*map_attributes (\w+),", line)
        if a:
            current = a.group(1)
        if re.match(r"\s*connection ", line) and current in names:
            conns += 1
    m["connections"] = conns
    m["headers"] = len(maps) * (12 + 9) + conns * 12
    # French text of the same maps: per text line, its characters plus one command byte
    text = 0
    for name in sorted(names):
        path = fr / "maps" / f"{name}.asm"
        if not path.exists():
            continue
        for raw in open(path, encoding="utf-8"):
            line = _strip(raw)
            word = line.split(None, 1)
            if not word:
                continue
            if word[0] in TEXT_CMDS:
                s = re.search(r'"(.*)"', line)
                text += 1 + (string_bytes(s.group(1)) if s else 0)
            elif word[0] == "text_end":
                text += 1
    m["text_fr"] = text
    # tilesets used by these maps
    files = tileset_files(crystal)
    used = sorted({t for _, t in maps})
    gfx = meta = coll = 0
    for t in used:
        png, mt, co = files.get(t, (None, None, None))
        if png and (crystal / png).exists():
            w, h = struct.unpack(">II", (crystal / png).read_bytes()[16:24])
            gfx += w * h // 64 * 16
        if mt and (crystal / mt).exists():
            meta += (crystal / mt).stat().st_size
        if co and (crystal / co).exists():
            coll += 4 * sum(1 for l in open(crystal / co, encoding="utf-8") if l.strip().startswith("tilecoll"))
    m.update(tilesets=len(used), tileset_gfx=gfx, metatiles=meta, collision=coll)
    return m


# ---------------------------------------------------------------- output

def kib(n):
    return f"{n / KIB:.1f}"


def report(room, rates, sym, full=False):
    rows, free_kib, (low, central, high), reserve, (m_low, m_central, m_high) = margins(rates, room, sym)
    print(f"johto_budget: floating ROMX {free_kib:.1f} KiB free; Johto still to build {central:.0f} KiB "
          f"({low:.0f}-{high:.0f}); reserve {reserve} KiB")
    lz = rates.get("lz_option_kib")
    print(f"johto_budget: margin {m_central:.1f} KiB central, {m_high:.1f} KiB worst case "
          f"(T1 tilesets" + (f"; R5 LZ on Johto tiles would add {lz} KiB" if lz else "") + "; rule: central >= 0)")
    ev, tg = room["events"], room.get("toggles", (0, 0))
    johto_hooks = [b for b in room["hooks"] if b[2].lower().startswith("johto")]
    hooks = f"{johto_hooks[0][1] - johto_hooks[0][0] + 1 - johto_hooks[0][3]}" if johto_hooks else "?"
    print(f"johto_budget: ROM0 {room['rom0_free']} (floor {ROM0_FLOOR}), Battle Core {room['battle_core']}, "
          f"WRAM0 {room['wram0_gx_free']}+{room['wram0_empty']} (+{room.get('wram_script_block', 0)} in wGXScriptState, +{room.get('wram_w1_range', 0)} in W1's range), "
          f"HRAM {room['hram_free']}; free ids: events {ev[0]}, "
          f"toggles {tg[0]}, Johto hooks {hooks}, items {room['items_free']}, moves {room['moves_free']}, "
          f"species {room['species_free']}")
    if full:
        print("\nProjection (KiB still to build: low / central / high):")
        for lot, name, lo, ce, hi in rows:
            print(f"  Lot {lot!s:<5} {name:<62} {lo:6.1f} {ce:6.1f} {hi:6.1f}")
        print(f"  {'':11}{'total':<62} {low:6.1f} {central:6.1f} {high:6.1f}")
        print(f"\nROM: floating ROMX {room['romx_free']} B free ({room['romx_free_low']} in $01-$3f), "
              f"{room['empty_banks']} empty banks; ROM0 {room['rom0_free']} B (largest gap "
              f"{room['rom0_largest_gap']}); bank31 {'present' if room['has_bank31'] else 'removed'}")
        tight = ", ".join(f"${b:02x} {v}" for b, v in room["pinned"].items() if v < 1024)
        print(f"Pinned banks under 1 KiB of room: {tight}")
        print(f"WRAM0: {room['wram0_empty']} B empty at the end, {room['wram0_gx_free']} B declared free (GX), "
              f"{room.get('wram_script_block', 0)} B in wGXScriptState (Lot 10.1b), {room.get('wram_w1_range', 0)} B in W1's range "
              f"(wGXV6Transient 67 + wGXV6Persistent 35, Lot 11.1)")
        for sec, (total, largest, n) in room["wram_spare"].items():
            print(f"  unnamed top-level ds in \"{sec}\": {total} B in {n} runs (largest {largest})")
        hs = room["hram_spare"]
        print(f"HRAM: {room['hram_free']} B empty; unnamed top-level ds: {hs[0]} B in {hs[2]} runs (largest {hs[1]})")
        for bank, w in room["wramx"].items():
            holes = ", ".join(f"${s:04x}-${e:04x}" for s, e in w["holes"] if e - s >= 63)
            print(f"WRAMX bank {bank}: {w['perm']} B free, {w['scratch']} B evolution scratch"
                  + (f"; holes of 64 B or more: {holes}" if holes else ""))
        print("SRAM free per bank: " + ", ".join(f"{b}: {v}" for b, v in room["sram"].items())
              + f"; reserved: bank 0 gap {room.get('sram_bank0_gap')}, bank 1 head {room.get('sram_bank1_head')}, "
              f"GX extension block {room.get('sram_gx_ext_reserved')} per copy")
        print(f"Event flags: {room['events'][0]} of {room['events'][1]} free; toggles {tg[0]} of {tg[1]} free")
        if "items_floors" in room:      # the id plan frozen at 11.0 (docs/save-v6-plan.md, "The id plans")
            print(f"Ids: animations {room['moves_free']} free in 8 bits, 9-bit moves add $101-$1ff (70 new: $101-$146); "
                  f"items {room['items_free']} free (11.5: the {room['items_floors']} floors left the item ids, Lot 15d: the {room['items_machines']} machines are bits of the TM case)")
        print("Hook ids per block (used / size): " + ", ".join(
            f"${a:02x} {s} {u}/{b - a + 1}" for a, b, s, u in room["hooks"]))
    for p in room["wramx_problems"]:
        print("WARNING: WRAMX table:", p)
    if m_high < 0:
        print(f"WARNING: the worst case does not fit: {m_high:.1f} KiB")
    if m_central < 0:
        print(f"FAIL: the central projection does not fit: {m_central:.1f} KiB (docs/johto-engine-plan.md §4)")
        return 1
    return 0


def print_crystal(c, recorded=None):
    rows = [("maps", "maps"), ("blk_bytes", "map blocks (.blk) B"), ("events", "events B"),
            ("objects", "object_events"), ("trainers", "trainers"), ("scripts", "script bytecode B"),
            ("movement", "movement B"), ("unknown_lines", "script lines counted at 3 B"), ("headers", "headers B"),
            ("connections", "connections"), ("text_fr", "map text, French, B"), ("tilesets", "tilesets"),
            ("tileset_gfx", "tile gfx B"), ("metatiles", "metatiles B"), ("collision", "collision B"),
            ("event_flags", "event flags named"), ("scene_maps", "maps with scene scripts"),
            ("scene_scripts", "scene scripts"), ("callbacks", "callbacks"), ("npc_sprites", "distinct NPC sprites")]
    for key, label in rows:
        old = f"   (recorded {recorded[key]})" if recorded and key in recorded and recorded[key] != c[key] else ""
        print(f"  {label:<32} {c[key]:>8}{old}")


def main(argv):
    args = list(argv)
    opt = {}
    for flag in ("--map", "--sym", "--rates", "--crystal-dir", "--crystal-fr-dir"):
        if flag in args:
            i = args.index(flag)
            opt[flag] = args[i + 1]
            del args[i:i + 2]
    rates_path = Path(opt.get("--rates", RATES))
    rates = json.loads(rates_path.read_text(encoding="utf-8"))
    if "--crystal" in args:
        home = Path.home() / "wd"
        crystal = Path(opt.get("--crystal-dir", home / "pokecrystal"))
        fr = Path(opt.get("--crystal-fr-dir", home / "pokecrystal-mobile-fra"))
        if not (crystal / "data/maps/maps.asm").exists() or not (fr / "maps").exists():
            print(f"johto_budget: no Crystal clones at {crystal} / {fr}: SKIP")
            return 0
        c = measure_crystal(crystal, fr)
        print("Johto in Crystal (read-only clones, not built):")
        print_crystal(c, rates.get("crystal"))
        if "--write" in args:
            rates["crystal"] = c
            rates_path.write_text(json.dumps(rates, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"written to {rates_path}")
        return 0
    room = measure_room(ROOT, opt.get("--map"), opt.get("--sym"))
    sym = parse_sym(Path(opt.get("--sym", ROOT / "pokered.sym")))
    return report(room, rates, sym, full="--full" in args)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
