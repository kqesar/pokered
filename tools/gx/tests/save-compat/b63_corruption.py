"""B6.3: a corrupted extension block is cleared and the game goes on (release ROM, CONTINUE).

The base is a valid version 4 save (keyed checksum; a version 3 file would be migrated, which changes the
structs and the block's mon: b73_v4_migration.py's job): the v2 fixture with its version set to 4 and a block in
both copies. One byte of the file is then damaged, and the CURRENT ROM loads it:
  data      one byte of the saved copy flipped (the checksum is stale)
  checksum  the checksum byte flipped
  erased    block and checksum all $ff (a RAM that was erased)
  zeros     block and checksum all 0 (the checksum of 128 zeros is $ff, so this is damaged)
  noise     257 bytes of noise
  tail      last byte of the saved copy (the edge of the checksum range)
  control   nothing damaged: the block loads as it is
  play      only the PLAY copy is noise (it has no checksum): the saved copy replaces it
For every damaged case: CONTINUE reaches the overworld without "file data destroyed"
(wSaveFileStatus is 2), both copies are 0 with the checksum $ff, version 4, the rest of
the save is the fixture's (16 byte regions) and the main checksum right. The game is then
saved with a new block, written to the file and loaded again: the block is back."""
import json
import os
import sys
import pathlib
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import save_tools as S
import nature_tools as N

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"
V2 = (FIX / "v2_205ed4d4.sav").read_bytes()
RTC = FIX / "v2_205ed4d4.rtc"
EXP = json.loads((FIX / "v2_205ed4d4.json").read_text())
ok = True
TMP = pathlib.Path(tempfile.mkdtemp(prefix="b63c_", dir=os.environ.get("GX_WORKDIR")))
GOOD = S.block(11)
EXT_START = S.fpos(1, S.A("sGXExtPlay"))
EXT_END = S.fpos(1, S.A("sGXJohtoChecksum")) + 1
SAVED = S.fpos(1, S.A("sGXExtSaved"))
CSUM = S.fpos(1, S.A("sGXExtChecksum"))


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def base():
    d = bytearray(V2)
    S.set_version(d, S.CURRENT)  # the current version: no migration at the load
    S.set_pc_block(d)  # (a v6 file holds the PC block)
    S.fix_main_sum(d, keyed=True)
    S.set_ext(d, play=GOOD, saved=GOOD)
    return d


def flip(d, pos):
    d[pos] ^= 0x10


def damage(kind, d):
    if kind == "data":
        flip(d, SAVED + 40)
    elif kind == "checksum":
        flip(d, CSUM)
    elif kind == "erased":
        d[EXT_START:EXT_END] = bytes([0xFF]) * (EXT_END - EXT_START)
    elif kind == "zeros":
        d[EXT_START:EXT_END] = bytes(EXT_END - EXT_START)
    elif kind == "noise":
        d[EXT_START:EXT_END] = S.noise(EXT_END - EXT_START, 3)
    elif kind == "tail":
        flip(d, SAVED + S.GX_EXT_SIZE - 1)
    elif kind == "play":
        d[EXT_START:EXT_START + S.GX_EXT_SIZE] = S.noise(S.GX_EXT_SIZE, 5)


def run(kind):
    print(f"--- {kind}")
    d = base()
    damage(kind, d)
    assert kind in ("control", "play") or not S.ext_sum_ok(d), kind  # the damage is a real one
    sav = TMP / f"{kind}.sav"
    sav.write_bytes(bytes(d))
    old = bytes(d)
    gx = GX(f"b63_corrupt_{kind}", debug=False, sav=sav, rtc=RTC)
    gx.encounters = False
    gx.watch("FileDataDestroyedText")
    check(f"{kind}: CONTINUE reaches the overworld", gx.continue_game())
    gx.settle(stable=20)
    gx.snap("1_loaded")
    check(f"{kind}: no 'file data destroyed' (wSaveFileStatus 2)", gx.r8("wSaveFileStatus") == 2, gx.r8("wSaveFileStatus"))
    check(f"{kind}: version 5", gx.r8("wGXSaveVersion") & 0x7F == gx.const("GX_SAVE_VERSION") == S.CURRENT)
    play = gx.sram(1, S.A("sGXExtPlay"), S.GX_EXT_SIZE)
    saved = gx.sram(1, S.A("sGXExtSaved"), S.GX_EXT_SIZE)
    csum = gx.sram(1, S.A("sGXExtChecksum"))[0]
    if kind in ("control", "play"):
        check(f"{kind}: the saved block is loaded as it is", play == GOOD and saved == GOOD and csum == S.checksum(GOOD))
    else:
        check(f"{kind}: both copies cleared, checksum $ff", not any(play) and not any(saved) and csum == 0xFF,
              (play.hex()[:16], saved.hex()[:16], csum))
    base_stats = N.rom_base_stats(gx)
    party_n = next(r["bytes"][0] for r in EXP["regions"] if r["name"] == "party count + species")
    for r in EXP["regions"]:
        got = S.region_bytes(gx, r)
        want = r["bytes"]
        if r["name"] == "party structs":  # B10.6c: CONTINUE gives the party the species' types and the stats of the base data
            want = bytearray(want)
            for k in range(party_n):
                want[k * 44:k * 44 + 44] = N.recalc_party_struct(bytes(want[k * 44:k * 44 + 44]), base_stats)
            want = list(want)
        check(f"{kind}: {r['name']}", got == want, [(i, g, w) for i, (g, w) in enumerate(zip(got, want)) if g != w][:6])
    # the game goes on: save a new block, reload it
    blk = S.block(21)
    gx.set_sram(1, S.A("sGXExtPlay"), blk)
    check(f"{kind}: START > SAVE", gx.save_game())
    out, rtc = TMP / f"{kind}_out.sav", TMP / f"{kind}_out.rtc"
    gx.stop_save(out, rtc)
    gx.close()
    new = out.read_bytes()
    check(f"{kind}: file: main checksum, block checksum right, block saved",
          S.main_sum_ok(new) and S.ext_sum_ok(new) and S.ext_saved(new) == blk)
    check(f"{kind}: file: banks 0, 2, 3 and bank 1 after the block unchanged",
          new[:0x2000] == old[:0x2000] and new[0x4000:] == old[0x4000:]
          and new[EXT_END:S.fpos(1, 0xC000)] == old[EXT_END:S.fpos(1, 0xC000)])
    gx = GX(f"b63_corrupt_{kind}_2", debug=False, sav=out, rtc=rtc)
    gx.encounters = False
    check(f"{kind}: reload reaches the overworld", gx.continue_game())
    gx.settle(stable=20)
    check(f"{kind}: reload: the new block is the play copy",
          gx.sram(1, S.A("sGXExtPlay"), S.GX_EXT_SIZE) == blk and gx.r8("wSaveFileStatus") == 2)
    gx.close()


for kind in ("control", "play", "data", "checksum", "erased", "zeros", "noise", "tail"):
    run(kind)
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
