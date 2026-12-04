"""11.2 (review I1): a save made by the REAL 10.0 release ROM keeps the state of the NPCs of a map that has trainer or
Pokémon objects when this build loads it (CONTINUE).

SavedMapPlace puts the saved NPC state (cell, facing, walking) back only if the NPCs the ROM describes are those of the save.
Lot 11.2 changed what the ROM writes into wMapSpriteExtraData for a trainer (its class, no longer class + 200) and for a
Pokémon object (bit 7 of the level), so a table compare that included it failed on the 74 maps with such objects, and every
NPC went back to its ROM cell: a boulder pushed in Victory Road returned while the player stayed where he saved.
  boulder   Victory Road 2F (5 trainers, Moltres, 3 boulders): a boulder pushed up one cell with Strength before the save
            (a sprite that is only turned goes back to its ROM facing within frames, and a boulder turns at random a second
            after the load, so the facing is read at the first frame; the cell is what proves the restore)
Each save goes through the menu (SAUVER) of the 10.0 build (link_tools.ref100_dir), from the 8.0 fixture that 10.0 upgrades;
the whole NPC state (picture, cell, facing of the 15 sprites) read right after the save must equal the one read after this
build's CONTINUE."""
import os
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO
import link_tools as L

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


OLD = L.ref100_dir()
if OLD is None:
    print("SKIP: the gx-10.0 tag cannot be built here")
    sys.exit(0)
FIX = REPO / "tools/gx/tests/save-compat/fixtures"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="b112_npcs_", dir=os.environ.get("GX_WORKDIR")))


def npcs(g):
    """(picture, map y, map x, facing) of the 15 NPC sprites."""
    return [(g.r8("wSpriteStateData1", n * 16), g.r8("wSpriteStateData2", n * 16 + 4), g.r8("wSpriteStateData2", n * 16 + 5),
             g.r8("wSpriteStateData1", n * 16 + 9)) for n in range(1, 16)]


def goto(g, map_name, warp):
    g.w8("hWarpDestinationMap", g.const(map_name))
    g.w8("wDestinationWarpID", warp)
    g.set_bit("wStatusFlags3", g.const("BIT_WARP_FROM_CUR_SCRIPT"))
    g.wait_until(lambda: g.cur_map() == g.const(map_name), 900)
    g.wait_ready(extra=40)
    g.tick(60)


def make_100(name, map_name, edit):
    """The save of the 10.0 release ROM, and what the NPCs looked like when it was written."""
    g = GX(f"b112_100_{name}", debug=False, sav=FIX / "v4_gx80.sav", rtc=FIX / "v4_gx80.rtc", rom_dir=OLD,
           workdir=TMP / f"a_{name}", feature="trainers")
    g.encounters = False
    assert g.continue_game(), "10.0 CONTINUE"
    g.settle(stable=20)
    goto(g, map_name, 0)
    g.set_bit("wStatusFlags4", g.const("BIT_NO_BATTLES"))
    before = npcs(g)
    edit(g)
    # (a STAY sprite goes back to its ROM facing a few frames later: the menu that saves does not run the sprites)
    assert g.save_game(), "10.0 save"
    state, pos = npcs(g), g.pos()
    sav, rtc = TMP / f"{name}.sav", TMP / f"{name}.rtc"
    g.stop_save(sav, rtc)
    g.close()
    return sav, rtc, before, state, pos


def push_boulder(g):
    g.set_bit("wStatusFlags1", g.const("BIT_STRENGTH_ACTIVE"))
    assert g.walk_to(5, 6), "10.0: cannot walk below the boulder"
    g.step("up")  # (False: the player stays, the boulder moves)
    g.tick(40)


def run(name, map_name, edit):
    sav, rtc, before, state, pos = make_100(name, map_name, edit)
    check(f"{name}: the 10.0 save holds a changed NPC state (the test is not vacuous)", before != state,
          [(b, s) for b, s in zip(before, state) if b != s])
    g = GX(f"b112_new_{name}", debug=False, sav=sav, rtc=rtc, workdir=TMP / f"b_{name}", feature="trainers")
    g.encounters = False
    assert g.continue_game(), "CONTINUE"
    got = npcs(g)  # (at the first frame: a boulder turns at random after a second, in every build)
    check(f"{name}: CONTINUE on {map_name}: the player stands where the save put him", g.cur_map() == g.const(map_name) and g.pos() == pos,
          (g.cur_map(), g.pos(), pos))
    check(f"{name}: every NPC (picture, cell, facing) is as the 10.0 save left it", got == state,
          [(a, b) for a, b in zip(got, state) if a != b])
    g.close()


run("boulder", "VICTORY_ROAD_2F", push_boulder)
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
