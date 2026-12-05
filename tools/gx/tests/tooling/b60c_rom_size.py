"""B6.0c: the ROM is 2 MB (MBC3, banks $00-$7f).
Header of both ROMs: MBC3+TIMER+RAM+BATTERY ($10), size byte $06, 4 RAM banks, both checksums
valid, file size exactly 2 MiB; the ROM space report (tools/gx/bank_space.py) sees 128 banks
and the used banks of $40-$7e contiguous from $40 (the follower views sit in $40-$44, B6.8 / B6.8b); the release
and debug ROMs boot; the top bank is reached through
the MBC3 register ($2000 write), by the game's own bank switch (`gx.call` of a routine in
bank $7f) and by a direct read of the first and last bytes of banks $40 and $7f."""
import subprocess, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO, _parse_sym
import bank_space

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


MIB2 = 2 * 1024 * 1024
for rom in ("pokered", "pokered_debug"):
    data = (REPO / f"{rom}.gbc").read_bytes()
    check(f"{rom}: file size is 2 MiB", len(data) == MIB2, len(data))
    check(f"{rom} header $0147: MBC3+TIMER+RAM+BATTERY", data[0x147] == 0x10, hex(data[0x147]))
    check(f"{rom} header $0148: ROM size 2 MB (128 banks)", data[0x148] == 0x06, hex(data[0x148]))
    check(f"{rom} header $0149: 32 KB of RAM (4 banks)", data[0x149] == 0x03, hex(data[0x149]))
    x = 0
    for b in data[0x134:0x14D]:
        x = (x - b - 1) & 0xFF
    check(f"{rom} header checksum ($014d)", x == data[0x14D], f"{x:02x} vs {data[0x14D]:02x}")
    g = (sum(data) - data[0x14E] - data[0x14F]) & 0xFFFF
    check(f"{rom} global checksum ($014e-$014f)", g == (data[0x14E] << 8 | data[0x14F]), f"{g:04x}")
    sym = _parse_sym(REPO / f"{rom}.sym")
    check(f"{rom}: Rom2MBCheck is in bank $7f at $7ff0", sym["Rom2MBCheck"] == (0x7F, 0x7FF0), sym["Rom2MBCheck"])
    off = 0x7F * 0x4000 + 0x3FF0
    check(f"{rom}: its code is the last bytes of the file (ldh a, [hLoadedROMBank]; ret)",
          data[off + 2] == 0xC9 and data[off] == 0xF0 and len(data) == off + 0x10, data[off:off + 3].hex())

# the ROM space report reads the map: 128 banks, the new half is free
banks = bank_space.parse_map(REPO / "pokered.map")
check("map: banks $00-$7f listed", max(banks) == 0x7F and len(banks) == 128, f"{len(banks)} banks, max ${max(banks):02x}")
free_new = sum(banks[b]["free"] for b in range(0x40, 0x80))
# (946,992 before Lot 13: the Johto species data took 23,000 B and their pictures, icons, views and cries 104,000 B: 820,806 after)
# (Lot 14t's trainer classes, pictures and parties then took 15,556 B of the release ROM's floating ROMX, 795,163 B free in $40-$7f measured on
# the 14w merge: see b101_dmg_error's floor, same figure)
# (Lot 16, Johto in the release: the 224 maps, the 31 tilesets, the sprites, the wild data, the engine and the story took the rest of the Johto budget:
# 316,069 B free in $40-$7f measured on the release build; the floor keeps a 1,000 B margin and the 96 KiB reserve is johto_budget.py's own rule)
check("map: at least 315000 bytes free in banks $40-$7f (Lot 16: the whole of Johto is in the release, 316,069 measured)", free_new >= 315_000, free_new)
# (B6.8b pins the follower views to banks $40-$44, see layout.link. The floating sections (pictures, catch table) fill $01-$3f, then
# $40-$44 after the pinned ones, and since Batch 9 four small ones sit in $45: measured 1.6 KB there, 966428 bytes free in $40-$7f.
# The test keeps its meaning without a fixed bound that every new step would move: the used banks of $40-$7e form one
# run from $40 (growth stays contiguous, no stray section high up), and Rom2MBCheck is alone in $7f.)
used = [b for b in range(0x40, 0x7F) if banks[b]["sections"]]
check("map: the used banks of $40-$7e are contiguous from $40", used == list(range(0x40, 0x40 + len(used))), [f"${b:02x}" for b in used])
check("map: bank $7f holds only the Rom2MBCheck section at $7ff0", [(a, n) for a, _, n in banks[0x7F]["sections"]] == [(0x7FF0, "ROM size")], banks[0x7F]["sections"])
out = subprocess.run([sys.executable, str(REPO / "tools/gx/bank_space.py")], capture_output=True, text=True).stdout
check("bank_space reports 2048 KiB, 128 banks, header byte $06", "ROM: 2048 KiB, 128 banks ($00-$7f), header size byte $06" in out)
check("bank_space reports the empty banks up to $7e", "Empty banks:" in out and "-$7e)" in out)

# boot both ROMs, then reach the new banks
for debug in (False, True):
    gx = GX("rom2mb", debug=debug, video=False)
    name = "debug" if debug else "release"
    gx.tick(600)
    check(f"{name} ROM boots and runs 600 frames", gx.r8("hLoadedROMBank") >= 1, f"bank ${gx.r8('hLoadedROMBank'):02x}")
    if debug:
        check("debug ROM reaches Pallet Town", gx.boot_debug() and gx.r8("wCurMap") == 0)
    rom = (gx.rom_path).read_bytes()
    mem = gx.pb.memory
    bank = gx.r8("hLoadedROMBank")
    for b in (0x40, 0x7F, 0x45):
        mem[0x2000] = b
        got = bytes(mem[a] for a in range(0x4000, 0x4010)) + bytes(mem[a] for a in range(0x7FF0, 0x8000))
        want = rom[b * 0x4000:b * 0x4000 + 16] + rom[b * 0x4000 + 0x3FF0:b * 0x4000 + 0x4000]
        check(f"{name}: bank ${b:02x} read through the MBC3 = the file", got == want, got.hex()[:24])
    mem[0x2000] = 0x7F
    top = bytes(mem[a] for a in range(0x7FF0, 0x7FF3))
    mem[0x2000] = 0x40
    low = bytes(mem[a] for a in range(0x7FF0, 0x7FF3))
    check(f"{name}: banks $7f and $40 differ at $7ff0 (the register selects the bank)",
          top == bytes([0xF0, 0xB8, 0xC9]) and top != low, f"{top.hex()} vs {low.hex()}")
    mem[0x2000] = bank
    res = gx.call("Rom2MBCheck")
    check(f"{name}: the game's bank switch reaches Rom2MBCheck in bank $7f", res["A"] == 0x7F, f"A=${res['A']:02x}")
    check(f"{name}: the caller's bank is back after the call", gx.r8("hLoadedROMBank") not in (0, 0x7F),
          f"${gx.r8('hLoadedROMBank'):02x}")
    gx.tick(60)
    gx.close()

print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
