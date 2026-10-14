#!/usr/bin/env python3
"""ROM space report from the linker map (pokered.map), with warnings.

Sections listed in layout.link are pinned to their bank (in ROM0, to the gap
before the next `org`). Other sections float: rgblink places them after the
pinned ones, in any bank with room, and moves them on the next link if a pinned
section grows. So the room of a pinned section is the bank size minus the pinned
sections of its bank (not the bank's free bytes, which floating sections fill),
and floating sections only need enough free ROMX space in total. The report warns
when a pinned bank or a ROM0 gap has less room than the threshold: the places
where adding code breaks the build first.

Usage: bank_space.py [--threshold BYTES] [--all] [map file]   (default 64, pokered.map)
See docs/tooling.md.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BANK_SIZE = 0x4000


def parse_layout(path):
    """{section name: bank} for the ROMX sections pinned in layout.link, and the ROM0 order."""
    pinned, rom0, bank = {}, [], None
    for line in open(path, encoding="utf-8"):
        line = line.split(";")[0].strip()
        if not line:
            continue
        word = line.split()[0]
        if word in ("ROM0", "ROMX"):
            m = re.match(r"(ROM0|ROMX)\s*\$?([0-9a-fA-F]*)", line)
            bank = 0 if m.group(1) == "ROM0" else int(m.group(2), 16)
            continue
        if word in ("WRAM0", "WRAMX", "SRAM", "VRAM", "HRAM", "OAM"):
            bank = None
            continue
        m = re.match(r'"(.+)"', line)
        if m and bank is not None:
            (rom0 if bank == 0 else pinned.setdefault(bank, [])).append(m.group(1))
    return pinned, rom0


def parse_map(path):
    """{bank: {"sections": [(start, end, name)], "empty": [(start, end)], "free": n}}"""
    banks, cur = {}, None
    for line in open(path, encoding="utf-8"):
        m = re.match(r"(ROM0|ROMX) bank #(\d+):", line)
        if m:
            cur = banks.setdefault(int(m.group(2)), {"sections": [], "empty": [], "free": 0})
            continue
        if re.match(r"(WRAM|SRAM|HRAM|VRAM|OAM)", line):
            cur = None
        if cur is None:
            continue
        m = re.match(r'\tSECTION: \$([0-9a-f]+)(?:-\$([0-9a-f]+))? \(\$[0-9a-f]+ bytes?\) \["(.*)"\]', line)
        if m:
            start = int(m.group(1), 16)
            cur["sections"].append((start, int(m.group(2) or m.group(1), 16), m.group(3)))
            continue
        m = re.match(r"\tEMPTY: \$([0-9a-f]+)-\$([0-9a-f]+)", line)
        if m:
            cur["empty"].append((int(m.group(1), 16), int(m.group(2), 16)))
            continue
        m = re.match(r"\tTOTAL EMPTY: \$([0-9a-f]+) bytes?", line)
        if m:
            cur["free"] = int(m.group(1), 16)
    return banks


def main(argv):
    threshold, show_all, mapfile = 64, False, ROOT / "pokered.map"
    args = iter(argv)
    for a in args:
        if a == "--threshold":
            threshold = int(next(args))
        elif a == "--all":
            show_all = True
        else:
            mapfile = Path(a)
    pinned, rom0_order = parse_layout(ROOT / "layout.link")
    banks = parse_map(mapfile)
    warnings = []

    # ROM0: the gap after each section, up to the next one
    rom0 = banks[0]
    print(f"ROM0: {rom0['free']} bytes free")
    for start, end in rom0["empty"]:
        before = max((s for s in rom0["sections"] if s[1] < start), key=lambda s: s[1], default=None)
        name = before[2] if before else "-"
        size = end - start + 1
        flag = "  <- under threshold" if size < threshold and name in ("Home", "JpPoint") else ""
        if size >= 8 or show_all:
            print(f"  after {name:<22} ${start:04x}-${end:04x}  {size:5} bytes{flag}")
        if flag:
            warnings.append(f"ROM0 section {name} can grow by {size} bytes only")

    # pinned ROMX banks
    print(f"\nPinned ROMX banks (layout.link) with less than {threshold} bytes of room:")
    for bank in sorted(pinned):
        info = banks.get(bank, {"sections": []})
        used = sum(e - s + 1 for s, e, n in info["sections"] if n in pinned[bank])
        room = BANK_SIZE - used
        if room < threshold or show_all:
            names = ", ".join(pinned[bank])
            print(f"  bank ${bank:02x} ({bank:2}): {room:5} bytes of room  [{names}]")
            if room < threshold:
                warnings.append(f"bank ${bank:02x} ({names}): {room} bytes of room")

    # floating sections: total room
    total_banks = 1 << (max(banks).bit_length())
    floating_free = sum(BANK_SIZE if b not in banks else banks[b]["free"]
                        for b in range(1, total_banks))
    empty = [b for b in range(1, total_banks) if b not in banks]
    largest = max((e - s + 1, n) for b, i in banks.items() if b for s, e, n in i["sections"])
    print(f"\nFloating ROMX sections: {floating_free} bytes free in ROMX"
          f" ({len(empty)} empty banks of {total_banks}: {', '.join(f'${b:02x}' for b in empty) or 'none'})")
    print(f"Largest section: {largest[1]} ({largest[0]} bytes, {BANK_SIZE - largest[0]} below the bank size)")
    if floating_free < BANK_SIZE:
        warnings.append(f"only {floating_free} bytes left for floating sections")

    print()
    for w in warnings:
        print("WARNING:", w)
    print(f"bank_space: {len(warnings)} warning(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
