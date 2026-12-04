#!/usr/bin/env python3
"""List-pointer audit (P1 review C1, docs/home-budget.md): every list handed to DisplayListMenuID is readable from
any ROM bank.

`_PrintListMenuEntries` runs in the "Moved from Home" ROMX bank and reads the entries through `wListPointer`. A list in
WRAM is always readable; one in ROM0 too; one in another ROMX bank prints garbage (the Old Man's list did, in the
Battle Core's bank, until it moved to ROM0).

Static check of the sources: for every site that stores `wListPointer` (`ld [wListPointer], a`, `ld hl, wListPointer`)
and every `call DisplayMonListMenu` (it takes hl from its callers), the address loaded just above (the nearest `ld hl|bc, X` above,
within 12 lines and the routine) must be a WRAM label (`w...`) or a label that the release `.sym` puts in
bank 00, or (since Lot 11.1) an SRAM label (the PC item list: the PC menu opens cartridge RAM before every use of it and the menu tests
check that it is open while a list is on screen). Exit status 1 and one line per offender otherwise.

Usage: list_pointer_audit.py [--sym FILE]   (default: pokered.sym; without it only the WRAM rule applies)
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOOKBACK = 12
SITE = re.compile(r"^\s*(ld \[wListPointer\], a|ld (hl|bc|de), wListPointer\b|call DisplayMonListMenu\b)")
LOAD = re.compile(r"^\s*ld (?:hl|bc), (?:(?:LOW|HIGH)\()?([A-Za-z_][\w.]*)\)?\s*(?:;.*)?$")
LABEL = re.compile(r"^[A-Za-z_]\w*::?\s*(?:;.*)?$")  # a global label: another routine starts, hl is the caller's
IGNORED = {"wListPointer"}


def sites(root=ROOT):
    """(file, line number, [operands loaded just above]) for every site."""
    for path in sorted(list(root.rglob("*.asm")) + list(root.rglob("*.inc"))):
        rel = path.relative_to(root)
        if rel.parts[0] in ("ram", "tools", "gfx", "build") or ".claude" in rel.parts:
            continue
        lines = path.read_text(errors="replace").splitlines()
        for i, line in enumerate(lines):
            if SITE.match(line):
                ops = []
                for prev in reversed(lines[max(0, i - LOOKBACK):i]):  # the nearest load of hl or bc above
                    m = LOAD.match(prev)
                    if m and m.group(1) not in IGNORED:
                        ops.append(m.group(1))
                        break
                    if LABEL.match(prev):
                        break
                yield rel, i + 1, ops


def audit(root=ROOT, sym=None):
    banks, addrs = {}, {}
    if sym and Path(sym).exists():
        for line in Path(sym).read_text().splitlines():
            m = re.match(r"([0-9a-f]{2}):([0-9a-f]{4}) (\S+)$", line)
            if m:
                banks[m.group(3)] = int(m.group(1), 16)
                addrs[m.group(3)] = int(m.group(2), 16)
    bad, count = [], 0
    for rel, n, ops in sites(root):
        count += 1
        for op in ops:
            if op.startswith("w") or op.isupper():  # WRAM label, or a constant
                continue
            if banks.get(op) == 0:
                continue
            if 0xA000 <= addrs.get(op, 0) < 0xC000:  # a list in cartridge RAM (the PC items since save v6, Lot 11.1)
                continue  # readable from any ROM bank while the menu keeps SRAM open: players_pc.asm, tested by b111_pc_paths.py
            bad.append(f"{rel}:{n}: list at {op} (bank {banks.get(op, '?')}): not WRAM, not ROM0")
    return count, bad


def main(argv):
    sym = ROOT / "pokered.sym"
    if "--sym" in argv:
        sym = Path(argv[argv.index("--sym") + 1])
    count, bad = audit(sym=sym)
    print(f"list_pointer_audit: {count} wListPointer sites, {len(bad)} list(s) a ROMX bank could hide")
    for b in bad:
        print("  " + b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
