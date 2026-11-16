"""B5: a save made before Batch 5 keeps loading and playing.

fixtures/b54ff977.sav was written by the RELEASE build of commit b54ff977 (the last
one before Batch 5: English only, no happiness, no clock), with a 6-mon party
(nicknames, a traded OT, custom moves, a hurt and poisoned mon), a 3-mon box, bag, PC
items, TM case, money, 2 badges, options, event flags and a spot on Route 1.
fixtures/b54ff977.json holds the values read with the OLD .sym (make_old_save.py
rebuilds both; this test needs no old ROM).

The CURRENT release ROM then: CONTINUE (the helper confirms any one-time screen a
later build adds on CONTINUE, e.g. "set the clock", with A = its default), compares
every saved region with the JSON, takes a step, START > SAVE, reloads that new save
in a fresh emulator and compares again. Only the debug ROM is left out: it always
starts a new debug game (DebugMenu) and has no CONTINUE.

How the comparison is loose, on purpose:
- struct byte MON_CATCH_RATE of every party / box mon is skipped: B5 turns it into the
  happiness byte (70 on load for an old save);
- play time: hours and minutes may only grow (the clock runs while the test plays);
- pokedex and event flags: every old bit must still be set (later builds may add bits);
- the clock bytes a later build adds are outside every compared region.
Everything else (names, species, levels, moves, HP, DVs, exp, items, money, badges,
options, box, map, coordinates) must be byte for byte the same."""
import json
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"
SAV = FIX / "b54ff977.sav"
EXP = json.loads((FIX / "b54ff977.json").read_text())
MON_CATCH_RATE = 7
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def compare_regions(gx, tag):
    for r in EXP["regions"]:
        got = [gx.mem(gx.addr(r["sym"]) + i) for i in range(len(r["bytes"]))]
        want = r["bytes"]
        skip = set(r["skip"])
        if r["mode"] == "superset":
            bad = [i for i, (g, w) in enumerate(zip(got, want)) if g & w != w]
        else:
            bad = [i for i, (g, w) in enumerate(zip(got, want)) if i not in skip and g != w]
        check(f"{tag}: {r['name']}", not bad,
              f"{len(want)} bytes" + (f", first diffs at {bad[:5]}: got {[got[i] for i in bad[:5]]}"
                                      f" want {[want[i] for i in bad[:5]]}" if bad else ""))


def compare_world(gx, tag, pos):
    check(f"{tag}: map Route 1", gx.cur_map() == EXP["map"], gx.cur_map())
    check(f"{tag}: coordinates", (gx.r8("wXCoord"), gx.r8("wYCoord")) == pos,
          f"{(gx.r8('wXCoord'), gx.r8('wYCoord'))} want {pos}")
    h, m = gx.r8("wPlayTimeHours"), gx.r8("wPlayTimeMinutes")
    check(f"{tag}: play time only grew", (h, m) >= (EXP["play_hours"], EXP["play_minutes"])
          and h <= EXP["play_hours"] + 1, f"{h}:{m:02d} (saved {EXP['play_hours']}:{EXP['play_minutes']:02d})")
    n = gx.r8("wPartyCount")
    rates = [gx.r8("wPartyMons", i * 44 + MON_CATCH_RATE) for i in range(n)]
    old = [EXP["regions"][4]["bytes"][i * 44 + MON_CATCH_RATE] for i in range(n)]
    print(f"INFO {tag}: struct byte {MON_CATCH_RATE} (catch rate -> happiness) {old} -> {rates} (not compared)")


def load(name, sav):
    gx = GX(name, debug=False, sav=sav)
    gx.encounters = False
    check(f"{name}: CONTINUE reaches the overworld", gx.continue_game())
    gx.settle(stable=20)
    return gx


# ---------------------------------------------------------------- 1. the old save
gx = load("b5_old_save_1", SAV)
gx.snap("1_continue")
start = (EXP["x"], EXP["y"])
compare_world(gx, "old save", start)
compare_regions(gx, "old save")

# ---------------------------------------------------------------- 2. play, save, reload
gx.caption = "step + START > SAVE"
check("a step on the route (down: up is a ledge)", gx.step("down"))
gx.settle(stable=20)
pos = gx.pos()
check("position moved one tile", pos == (start[0], start[1] + 1), pos)
gx.press("start", after=20)  # the START menu opens
check("START menu open", gx.on_screen("SAUVER"))
gx.snap("2_start_menu")
gx.press("b", after=20)
gx.settle()
check("saved the game", gx.save_game())
gx.snap("3_saved")
resaved = gx.work / "resaved.sav"
gx.stop_save(resaved)
gx.close()

gx = load("b5_old_save_2", resaved)
gx.snap("4_reloaded")
compare_world(gx, "re-saved", pos)
compare_regions(gx, "re-saved")
gx.close()

print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
