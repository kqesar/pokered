"""P1: HOME code moved to ROMX (docs/home-budget.md, docs/johto-engine-plan.md "P1").

  room      the release ROM has at least 800 bytes of ROM0 room (400 before P1 + 1 KiB, minus the 11.4 and 11.5 helpers; the b72 floor is 300)
  stubs     each moved routine's old name is a 3-byte stub in ROM0 (`rst $30`, its hook id, `ret`), the routine, the
            map header table and its reader are in ROMX, and the hook ids sit in the P1 block ($48-$4f)
  table     GetMapHeaderPointer returns the entry of MapHeaderPointers for every map id (the ROMX table is read from
            the ROM file), and keeps de
  sprites   the unpacking back end (UnpackSprite, behind its hook) decodes every Pokémon front picture to the same
            sprite buffers as the ROM0 code did (hashes recorded with the build before P1, `3b63783a`), flipped and
            not, and the three unpacking modes all occur among them. The hashes cover the Gen 1 pictures of this
            build: if a later lot changes a picture, re-record them (run with GX_RECORD=1)
  (the list menu and the quantity box run for real in q3_bill_and_mart, b84_mints and b52_french_tour; a stub is
  transparent for a, f, bc, de and hl: b91_hook_dispatch)"""
import hashlib
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO, _parse_sym
import bank_space

ok = True
RECORD = os.environ.get("GX_RECORD") == "1"
ROM0_FREE = 470  # (Lot 15d: the machine-name and TM-case helpers, 60 B: 500 to 470) 400 + 1 KiB at P1; 11.4 spent about 300 B on the 16-bit species helpers, 11.4 e 230 B on the Pokédex flags, 11.5 about 450 B on the 9-bit move helpers (the b72 floor is 300)
GOLDEN = {0: "b49779de840e4eaab1ea85ea606246e47c791054", 1: "b121a07377609dcbccb6258913da80694eff3603"}


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


# ---------------------------------------------------------------- room, stubs, ids
banks = bank_space.parse_map(REPO / "pokered.map")
check(f"room: ROM0 has at least {ROM0_FREE:,} bytes of room", banks[0]["free"] >= ROM0_FREE, banks[0]["free"])

rom = (REPO / "pokered.gbc").read_bytes()
sym = _parse_sym(REPO / "pokered.sym")


def byte_at(bank, addr):
    return rom[bank * 0x4000 + (addr - 0x4000 if bank else addr)]


stubs = {"UnpackSprite": "_UnpackSprite", "DisplayChooseQuantityMenu": "_DisplayChooseQuantityMenu",
         "PrintListMenuEntries": "_PrintListMenuEntries"}
table = sym["GXHookTable"]
for stub, real in ({} if RECORD else stubs).items():
    bank, addr = sym[stub]
    hook_id = byte_at(bank, addr + 1)
    check(f"stubs: {stub} is rst $30, an id and ret in ROM0",
          bank == 0 and byte_at(bank, addr) == 0xF7 and byte_at(bank, addr + 2) == 0xC9, f"bank {bank:02x} ${addr:04x}")
    check(f"stubs: hook id ${hook_id:02x} of {stub} is in the P1 block $48-$4f", 0x48 <= hook_id <= 0x4F, hex(hook_id))
    e = table[1] + 3 * hook_id
    entry = (byte_at(table[0], e), byte_at(table[0], e + 1) | byte_at(table[0], e + 2) << 8)
    check(f"stubs: GXHookTable[${hook_id:02x}] is {real}", entry == (sym[real][0], sym[real][1]), entry)
    check(f"stubs: {real} is not in ROM0", sym[real][0] != 0, sym[real])
for name in (() if RECORD else ("MapHeaderPointers", "GetMapHeaderPointer")):
    check(f"stubs: {name} is not in ROM0", sym[name][0] != 0, sym[name])

# ---------------------------------------------------------------- table and sprites
gx = GX("p1_home_budget", feature="tooling")
gx.boot_debug()
C = gx.const

# the emulator runs the debug ROM (a few maps differ there): read its table from its own ROM file
rom = (REPO / "pokered_debug.gbc").read_bytes()
ptr_bank, ptr_addr = gx.sym.get("MapHeaderPointers", (0, 0))
bad = []
for m in range(0 if RECORD else C("NUM_MAPS")):
    expected = byte_at(ptr_bank, ptr_addr + 2 * m) | byte_at(ptr_bank, ptr_addr + 2 * m + 1) << 8
    # the game keeps running around the call: wCurMap holds `m` only between the entry and the return of the routine
    regs = gx.call("GetMapHeaderPointer", regs={"D": 0x12, "E": 0x34, "HL": 0},
                   on_start=lambda *a, m=m: gx.w8("wCurMap", m), on_return=lambda *a: gx.w8("wCurMap", 0))
    if regs["HL"] != expected or (regs["D"], regs["E"]) != (0x12, 0x34):
        bad.append((m, hex(regs["HL"]), hex(expected)))
gx.w8("wCurMap", 0)
check("table: GetMapHeaderPointer = MapHeaderPointers[map] for every map, de kept", not bad, bad[:3])

modes = set()
hashes = {0: hashlib.sha1(), 1: hashlib.sha1()}
pics = 0
for flipped in (0, 1):
    for species in range(1, 191):
        gx.w8("wCurSpecies", species)
        gx.w8("wCurPartySpecies", species)  # UncompressMonSprite reads it for the fossils and the ghost
        gx.call("GetMonHeader")
        gx.w8("wSpriteFlipped", flipped)
        gx.call("UncompressMonSprite", regs={"HL": gx.addr("wMonHFrontSprite") - gx.addr("wMonHeader")})
        modes.add(gx.r8("wSpriteUnpackMode"))  # the mode of this picture, left in WRAM by the decoder
        buf = gx.sram(0, gx.addr("sSpriteBuffer1"), 2 * 392)
        hashes[flipped].update(bytes([species]) + buf)
        if os.environ.get("GX_DUMP"):
            open(os.environ["GX_DUMP"], "a").write(f"{flipped} {species} {hashlib.sha1(buf).hexdigest()}\n")
        pics += flipped == 0
gx.w8("wSpriteFlipped", 0)
check("sprites: the three unpacking modes all ran", modes == {0, 1, 2}, sorted(modes))
for flipped in (0, 1):
    got = hashes[flipped].hexdigest()
    if RECORD:
        print(f"RECORD flipped={flipped}: {got} ({pics} pictures)")
    else:
        check(f"sprites: {pics} front pictures, flipped={flipped}, decode to the recorded buffers", got == GOLDEN[flipped], got)

gx.close()
if RECORD:
    sys.exit(0)
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
