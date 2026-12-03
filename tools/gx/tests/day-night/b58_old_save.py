"""B5.8: a save written before Batch 5 (fixtures/save_before_b56.ram, the game at b54ff977)
still works with time-based encounters, on the release ROM. Two cases:
1. the save as it is (Pallet Town): CONTINUE, answer the clock, walk to Route 1: the grass
   table of the period is there and encounters happen;
2. the same save patched to be a save made ON Route 1 by the old engine (map, coordinates and
   the old one-table wGrassRate / wGrassMons, wTimeOfDay 0 as it was never kept): after
   CONTINUE the buffers hold the table of the real period (night here), the species follow.
Nothing new is read from the save: wTimeOfDay is whatever the save has and gets refreshed."""
import shutil
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from collections import Counter
from harness import GX, REPO
import wild_data

FIXTURE = REPO / "tools/gx/tests/day-night/fixtures/save_before_b56.ram"
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


rec = wild_data.wild_maps()["ROUTE_1"]
ids = {n: i for i, n in __import__("harness")._species_names().items()}
OLD_ROUTE_1 = [(3, "PIDGEY"), (3, "RATTATA"), (3, "RATTATA"), (2, "RATTATA"), (2, "PIDGEY"),
               (3, "EEVEE"), (3, "PIDGEY"), (4, "RATTATA"), (4, "EEVEE"), (5, "PIDGEY")]


def boot_continue(gx, hour):
    """CONTINUE on an old save: the clock question is answered with `hour`:00."""
    gx.watch("HandleMenuInput", "InitClock", "OverworldLoop")
    gx.tick(400)
    assert gx.until_called("HandleMenuInput", "start", blind=True, max_frames=3000), "no main menu"
    gx.tick(30)
    gx.press("a")                       # CONTINUE: the save info
    gx.tick(60)
    gx.set_rtc(5, 21, 0, 0)
    gx.press("a")
    assert gx.until_called("InitClock", max_frames=1500), "an old save is not asked the time"
    assert gx.clock_ui(hour=hour, minute=30, weekday=3), "clock not set"
    assert gx.until_called("OverworldLoop", max_frames=3000), "the game does not start"
    gx.settle()


# ------------------------------------------------------------------ 1. the save as it is
gx = GX("b58_old_save", debug=False, sav=FIXTURE)
boot_continue(gx, 15)
check("the old save loads (Pallet Town, party kept, 15:30 = day)", gx.cur_map() == 0 and gx.r8("wPartyCount") >= 1
      and gx.r8("wTimeOfDay") == gx.const("DAY_F"), (gx.cur_map(), gx.r8("wPartyCount")))
check("Pallet: no grass data loaded", gx.r8("wGrassRate") == 0)
cell = wild_data.go_to_route1_grass(gx)
check("Route 1 on an old save: the day table and its rate", wild_data.loaded_table(gx) == (rec["rates"][1], rec["grass"][1]),
      wild_data.loaded_table(gx)[0])
for n in ("wStartDay", "wStartHour", "wStartMinute", "wStartSecond"):
    gx.w8(n, 0)                         # game time = the RTC from here on
gx.set_rtc(0, 22, 0)
gx.wait_until(lambda: gx.r8("wTimeOfDay") == gx.const("NITE_F"), 300)
gx.tick(4)
check("22:00: the night table", wild_data.loaded_table(gx) == (rec["rates"][2], rec["grass"][2]) and gx.r8("wTimeOfDay") == gx.const("NITE_F"))
cnt = Counter()
gx.w8("wGrassRate", 255)
for _ in range(120):
    gx.w8("wRepelRemainingSteps", 0)
    if gx.call("TryDoWildEncounter")["F"] & 0x80:
        cnt[gx.species.get(gx.r8("wCurPartySpecies"))] += 1
check("encounters work: Zubat, never Pidgey, at night", cnt["ZUBAT"] > 10 and cnt["PIDGEY"] == 0 and sum(cnt.values()) > 100, dict(cnt))
gx.close()

# ------------------------------------------------------------------ 2. a save made on Route 1 by the old engine
work = pathlib.Path(__import__("os").environ["GX_WORKDIR"]) if "GX_WORKDIR" in __import__("os").environ else pathlib.Path("/tmp")
patched = work / "save_route1_old_engine.ram"
sym = __import__("harness")._parse_sym(REPO / "pokered.sym")
A = lambda n: sym[n][1]
data = bytearray(FIXTURE.read_bytes())
base = 1 * 0x2000 - 0xA000                       # SRAM bank 1
main_off = lambda n: base + A("sMainData") + (A(n) - A("wMainDataStart"))
data[main_off("wCurMap")] = 12                    # ROUTE_1
data[main_off("wCurMapWidth")], data[main_off("wCurMapHeight")] = 10, 18   # its size: a save always has the size of its map (CONTINUE sends a
                                                  # save whose size is not the map's, in a map without warps, to the last heal point)
data[main_off("wYCoord")], data[main_off("wXCoord")] = cell[1], cell[0]
data[main_off("wGrassRate")] = 25
for i, (lv, sp) in enumerate(OLD_ROUTE_1):
    data[main_off("wGrassMons") + 2 * i], data[main_off("wGrassMons") + 2 * i + 1] = lv, ids[sp]
assert data[main_off("wTimeOfDay")] == 0           # the old engine never kept it
start, end = base + A("sGameData"), base + A("sGameDataEnd")
data[base + A("sMainDataCheckSum")] = (~sum(data[start:end])) & 0xFF
patched.write_bytes(bytes(data))

gx = GX("b58_old_save", debug=False, sav=patched)
boot_continue(gx, 22)
check("Route 1 save: the player is on Route 1 in the grass, 22:30 = night",
      gx.cur_map() == 12 and gx.pos() == cell and gx.r8("wTimeOfDay") == gx.const("NITE_F"), (gx.cur_map(), gx.pos()))
gx.tick(20)
got = wild_data.loaded_table(gx)
check("after CONTINUE the buffer holds the night table, not the saved day one", got == (rec["rates"][2], rec["grass"][2]), got)
for n in ("wStartDay", "wStartHour", "wStartMinute", "wStartSecond"):
    gx.w8(n, 0)
gx.set_rtc(0, 12, 0)
gx.wait_until(lambda: gx.r8("wTimeOfDay") == gx.const("DAY_F"), 300)   # (the release loop is slower: a refresh every ~10 frames)
gx.tick(4)
check("and the day table at noon", wild_data.loaded_table(gx) == (rec["rates"][1], rec["grass"][1]), (gx.clock(), wild_data.loaded_table(gx)))
gx.close()
sys.exit(0 if ok else 1)
