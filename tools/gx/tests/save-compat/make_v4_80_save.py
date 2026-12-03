#!/usr/bin/env python3
"""Regenerates the two fixtures of a save WRITTEN BY THE 8.0 RELEASE (save v4), for the v4 -> v5 migration of B9.3:
fixtures/v4_gx80.sav (+ .rtc + .json), the PIERRE STASE given to the Day Care gentleman (slot 1), and
fixtures/v4_gx80_slot2.sav, the same file with the stone given to the old woman (slot 2) instead.

How it is made. The 7.0 fixture (v4_gx70: 87 Pokémon, both Day Care slots, bag, PC) is CONTINUEd by the 8.0 release
ROM (link_tools.ref80_dir: the gx-8.0 tag built outside the repo, its SHA1 checked), then, in that running 8.0:
  - a mint (AROM. RIGIDE) is used on party mon 1 from the real bag and party menu (8.0's ApplyMint and its stats);
  - party mon 2 learns HIDDEN POWER in its last move slot (move $C0 and its PP written in WRAM: 8.0 knows the move);
  - the current box and the 12 PC boxes are filled to 20 with copies of the file's own v4 structs (their names and
    OT names too; the PC boxes in cartridge RAM with the checksums RecalcBoxChecksums writes);
  - the PIERRE STASE is in the bag and the Day Care holds it: BIT_BREED_EVERSTONE_GIVEN and the slot's bit of
    sGXBreedFlags in the play copy of the extension block, the state 8.0's keeper leaves after "oui";
and START > SAUVER writes the file with 8.0's own code (main data, party, current box, extension block). The JSON
holds the WRAM regions of the 7.0 fixture's list (the whole party, current box and Day Care slot 1 among them), read
with the 8.0 .sym right after that save.

usage: GX_WORKDIR=/scratch python tools/gx/tests/save-compat/make_v4_80_save.py --regenerate"""
import hashlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from harness import GX  # noqa: E402
import link_tools as L  # noqa: E402
import save_tools as S  # noqa: E402

FIX = Path(__file__).resolve().parent / "fixtures"
SRC = "v4_gx70"
LIST, MENU, PARTY = "DisplayListMenuID", "HandleMenuInput", "DisplayPartyMenu"
A = S.A
BOX = A("wBoxDataEnd") - A("wBoxDataStart")
OFF_SPECIES, OFF_MONS = A("wBoxSpecies") - A("wBoxDataStart"), A("wBoxMons") - A("wBoxDataStart")
OFF_OT, OFF_NICK = A("wBoxMonOT") - A("wBoxDataStart"), A("wBoxMonNicks") - A("wBoxDataStart")


def regions(gx):
    """The regions of the 7.0 fixture's list (names, party, bag, current box, Day Care slot 1...), read in this 8.0."""
    out = []
    for r in json.loads((FIX / f"{SRC}.json").read_text())["regions"]:
        a = gx.addr(r["sym"])
        out.append({"name": r["name"], "sym": r["sym"], "bytes": [gx.mem(a + i) for i in range(len(r["bytes"]))]})
    return out


def fill_box(box, pool):
    """box: the bytes of a box (wBoxDataStart layout); pool: [(species, struct, OT, nick)] to copy from."""
    box = bytearray(box)
    n = box[0]
    k = 0
    while n < 20:
        sp, raw, ot, nick = pool[k % len(pool)]
        box[OFF_SPECIES + n] = sp
        box[OFF_MONS + 33 * n:OFF_MONS + 33 * (n + 1)] = raw
        box[OFF_OT + 11 * n:OFF_OT + 11 * (n + 1)] = ot
        box[OFF_NICK + 11 * n:OFF_NICK + 11 * (n + 1)] = nick
        n += 1
        k += 1
    box[0] = 20
    box[OFF_SPECIES + 20] = 0xFF
    return bytes(box)


def use_mint(gx, item, slot):
    n = gx.r8("wNumBagItems")
    index = gx.give_item(item, 1)
    assert gx.r8("wNumBagItems") == n + 1
    gx.start_menu("OBJET")
    assert gx.until_called(LIST, None), "bag"
    gx.list_select(index)
    gx.press("a")
    assert gx.until_called(MENU, None), "USE / TOSS"
    gx.press("a")
    assert gx.until_called(PARTY, None), "party menu"
    gx.until_called(MENU, None, max_frames=120)
    gx.menu_select(slot)
    gx.tick(6)
    gx.press("a")
    for _ in range(400):
        gx.tick(2)
        if gx.screen_text(18, 16, 1) == "▼":
            gx.press("a", after=4)
        if gx.bag_index(item) is None:
            break
    gx.settle(stable=30, button="b")


def make(name, slot):
    ref = L.ref80_dir()
    if ref is None:
        sys.exit("the gx-8.0 build cannot be had (tag missing, build failed or SHA1 not 8.0's)")
    tmp = Path(tempfile.mkdtemp(prefix="mk80_", dir=os.environ.get("GX_WORKDIR")))
    gx = GX(f"mk_{name}", debug=False, rom_dir=ref, sav=FIX / f"{SRC}.sav", rtc=FIX / f"{SRC}.rtc", feature="save-compat")
    gx.encounters = False
    gx.watch(LIST, MENU, PARTY)
    C = gx.const
    assert gx.continue_game(), "8.0: CONTINUE"
    # a mint, from the real bag and party menu
    before = gx.nature_byte(1)
    use_mint(gx, "MINT_ADAMANT", 1)
    assert gx.nature_byte(1) == 0x80 | C("ADAMANT") != before, (hex(before), hex(gx.nature_byte(1)))
    # Hidden Power in the last move slot of party mon 2
    mon = gx.mon_addr(2)
    gx.set_mem(mon + C("MON_MOVES") + 3, C("HIDDEN_POWER"))
    gx.set_mem(mon + C("MON_PP") + 3, 15)
    # full boxes: the current one in WRAM, the 12 of SRAM in cartridge RAM
    cur = bytes(gx.mem(A("wBoxDataStart") + i) for i in range(BOX))
    pool = [(cur[OFF_SPECIES + i], cur[OFF_MONS + 33 * i:OFF_MONS + 33 * (i + 1)], cur[OFF_OT + 11 * i:OFF_OT + 11 * (i + 1)],
             cur[OFF_NICK + 11 * i:OFF_NICK + 11 * (i + 1)]) for i in range(cur[0])]
    for i, b in enumerate(fill_box(cur, pool)):
        gx.set_mem(A("wBoxDataStart") + i, b)
    sram = bytearray(bytes(gx.pb.memory[bank, 0xA000 + i] for bank in range(4) for i in range(0x2000)))
    for bank, first in ((2, 1), (3, 7)):
        for k in range(6):
            o = S.fpos(bank, A(f"sBox{first + k}"))
            sram[o:o + BOX] = fill_box(sram[o:o + BOX], pool)
    S.recalc_box_checksums(sram)
    for bank in (2, 3):
        gx.set_sram(bank, 0xA000, sram[bank * 0x2000:(bank + 1) * 0x2000])
    gx.set_bit("wCurrentBoxNum", C("BIT_HAS_CHANGED_BOXES"))  # the SRAM boxes are real
    # the Everstone: in the bag, given to the keeper of the slot (play copy of the extension block)
    if gx.bag_index("EVERSTONE") is None:
        gx.give_item("EVERSTONE", 1)
    flags = A("sGXBreedFlags")
    f = gx.sram(1, flags)[0] | 1 << C("BIT_BREED_EVERSTONE_GIVEN") | 1 << C(f"BIT_BREED_EVERSTONE_SLOT{slot}")
    gx.set_sram(1, flags, [f])
    assert gx.save_game(), "8.0: START > SAUVER"
    assert gx.r8("wGXSaveVersion") & 0x7F == 4, gx.r8("wGXSaveVersion")
    data = {"made_by": f"gx-8.0 release ROM, SHA1 {L.REF80_SHA1}, from fixtures/{SRC}.sav (CONTINUE, a mint, Hidden Power, "
                       f"full boxes, the Everstone given to the Day Care slot {slot}, "
                       "START > SAUVER)",
            "version": 4, "map": gx.cur_map(), "x": gx.r8("wXCoord"), "y": gx.r8("wYCoord"),
            "mint_slot": 1, "hidden_power_slot": 2, "everstone_day_care_slot": slot,
            "regions": regions(gx)}
    gx.stop_save(tmp / f"{name}.sav", tmp / f"{name}.rtc")
    gx.close()
    for ext in ("sav", "rtc"):
        shutil.copy(tmp / f"{name}.{ext}", FIX / f"{name}.{ext}")
    (FIX / f"{name}.json").write_text(json.dumps(data, indent=1) + "\n")
    print("written", FIX / f"{name}.sav", hashlib.sha1((FIX / f"{name}.sav").read_bytes()).hexdigest())
    shutil.rmtree(tmp, ignore_errors=True)


def main():
    make("v4_gx80", 1)
    make("v4_gx80_slot2", 2)


if __name__ == "__main__":
    if "--regenerate" not in sys.argv:  # run_tests.sh runs every script of the folder
        sys.exit(print("SKIP fixture generator, not a test: pass --regenerate to rebuild fixtures/"))
    main()
