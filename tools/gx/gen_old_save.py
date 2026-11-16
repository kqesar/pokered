#!/usr/bin/env python3
"""Makes tools/gx/tests/day-night/fixtures/save_before_b56.ram: a save written by the
game as it was before Batch 5 (commit b54ff977, MBC3+RAM+BATTERY, no clock), to prove
that a newer ROM still loads it (docs/day-night.md, "Old saves").

    mkdir /tmp/gx_old; git archive b54ff977 | tar -x -C /tmp/gx_old; make -C /tmp/gx_old
    GX_WORKDIR=/tmp/gxwork python tools/gx/gen_old_save.py /tmp/gx_old

It boots the old debug ROM (7 badges, Pidgey with SURF and so on), changes a few
values to recognise (money, bag items), saves through START > SAVE and keeps the
cartridge RAM. Run it once: the fixture is committed (32 KB), the tests never need
the old ROM.
"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from harness import GX

OUT = Path(__file__).resolve().parent / "tests/day-night/fixtures/save_before_b56.ram"

rom_dir = sys.argv[1]
gx = GX("gen_old_save", rom_dir=rom_dir, feature="day-night")
assert gx.boot_debug(), "no debug game"
# recognisable values: 12345 yen (BCD), 5 Rare Candy, 3 Ultra Ball
gx.w8("wPlayerMoney", 0x01)
gx.w8("wPlayerMoney", 0x23, 1)
gx.w8("wPlayerMoney", 0x45, 2)
gx.give_item("RARE_CANDY", 5)
gx.give_item("ULTRA_BALL", 3)
assert gx.save_game()
gx.pb.stop(save=True)           # writes <rom>.gbc.ram
OUT.parent.mkdir(parents=True, exist_ok=True)
shutil.copy(gx.ram_path, OUT)
print("wrote", OUT, OUT.stat().st_size, "bytes")
