"""B5.8: the grass table the game loads for the current time of day, for every map with grass
(debug ROM, a routine called as a unit test with wCurMap set to the map). Two paths:
- LoadWildData (a map loads): wGrassRate / wGrassMons = the table of wTimeOfDay;
- UpdateTime (the period changed while the map stays): the table is reloaded from the ROM; the
  same period leaves wGrassRate / wGrassMons alone; a map with no grass is not touched; surf
  data are never touched.
The RTC is set to 07:00 / 12:00 / 22:00 (morning / day / night), 03:00 too (night)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import wild_data

gx = GX("b58_tables")
gx.boot_debug()
gx.encounters = False
C = gx.const
MORN, DAY, NITE = C("MORN_F", "DAY_F", "NITE_F")
maps = wild_data.wild_maps()
grass_maps = {m: r for m, r in maps.items() if any(r["rates"])}
HOURS = ((7, MORN), (12, DAY), (22, NITE), (3, NITE))
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def fill(rate, level, species):
    gx.w8("wGrassRate", rate)
    for i in range(10):
        gx.w8("wGrassMons", level, 2 * i)
        gx.w8("wGrassMons", species, 2 * i + 1)


def junk():
    fill(0xEE, 0xEE, 0xEE)
    gx.w8("wWaterRate", 0xDD)
    for i in range(20):
        gx.w8("wWaterMons", 0xDD, i)


def expected(rec, tod):
    return rec["rates"][tod], [(lv, sp) for lv, sp in rec["grass"][tod]]


home = gx.r8("wCurMap")
bad_load, bad_reload, bad_same, calls = [], [], [], 0
with gx.stub("OverworldLoopDelay"), gx.stub("RunMapScript"):  # wCurMap is a map the player is not on; no automatic UpdateTime: the test calls what it checks
    for const, rec in sorted(grass_maps.items()):
        gx.w8("wCurMap", C(const))
        for hour, tod in HOURS:
            exp = expected(rec, tod)
            # map load: wTimeOfDay is already right
            junk()
            gx.w8("wTimeOfDay", tod)
            gx.call("LoadWildData")
            got = wild_data.loaded_table(gx)
            calls += 1
            if got[0] != exp[0] or got[1] != [(lv, gx_sp) for lv, gx_sp in exp[1]]:
                bad_load.append((const, hour, got, exp))
            water_ok = (gx.r8("wWaterRate") == rec["water_rate"])
            if not water_ok:
                bad_load.append((const, hour, "water rate"))
            # the period changes under the map: UpdateTime reloads
            junk()
            gx.w8("wTimeOfDay", (tod + 1) % 3)
            gx.set_rtc(0, hour, 0)
            gx.call("UpdateTime")
            got = wild_data.loaded_table(gx)
            calls += 1
            if gx.r8("wTimeOfDay") != tod or got[0] != exp[0] or got[1] != exp[1]:
                bad_reload.append((const, hour, got, exp))
            if gx.r8("wWaterRate") != 0xDD or any(gx.r8("wWaterMons", i) != 0xDD for i in range(20)):
                bad_reload.append((const, hour, "water touched"))
            # same period: nothing to do
            junk()
            gx.call("UpdateTime")
            if gx.r8("wGrassRate") != 0xEE or any(gx.r8("wGrassMons", i) != 0xEE for i in range(20)):
                bad_same.append((const, hour))
    gx.w8("wCurMap", home)
print(f"{len(grass_maps)} grass maps, {calls} calls")
check(f"LoadWildData: rate and table of the period, {len(grass_maps)} maps x 4 times of day", not bad_load, bad_load[:2] or "ok")
check("UpdateTime: the period changes -> the table is reloaded, surf data left alone", not bad_reload, bad_reload[:2] or "ok")
check("UpdateTime: same period -> wGrassRate / wGrassMons untouched", not bad_same, bad_same[:3] or "ok")

# named routes, the three tables one by one, written out (the tables of docs/day-night.md)
SPOT = {"ROUTE_1": {"morning": "PIDGEY", "day": "PIDGEY", "night": "ZUBAT"},
        "ROUTE_2": {"morning": "CATERPIE", "day": "PIDGEY", "night": "ZUBAT"},
        "ROUTE_4": {"morning": "PIDGEOTTO", "day": "PIDGEOTTO", "night": "ZUBAT"},
        "ROUTE_7": {"morning": "GROWLITHE", "day": "GROWLITHE", "night": "HAUNTER"},
        "ROUTE_11": {"morning": "SPEAROW", "day": "SPEAROW", "night": "RATTATA"},
        "ROUTE_13": {"morning": "BUTTERFREE", "day": "BUTTERFREE", "night": "GLOOM"},
        "ROUTE_25": {"morning": "METAPOD", "day": "METAPOD", "night": "ODDISH"}}
with gx.stub("OverworldLoopDelay"), gx.stub("RunMapScript"):  # wCurMap is a map the player is not on
    for const, want in SPOT.items():
        gx.w8("wCurMap", C(const))
        seen = {}
        for (hour, tod), name in zip(HOURS[:3], ("morning", "day", "night")):
            gx.w8("wTimeOfDay", (tod + 1) % 3)
            gx.set_rtc(0, hour, 0)
            gx.call("UpdateTime")
            seen[name] = {sp for _, sp in wild_data.loaded_table(gx)[1]}
        check(f"{const}: {want['morning']}/{want['day']}/{want['night']} species per period",
              want["morning"] in seen["morning"] and want["day"] in seen["day"] and want["night"] in seen["night"]
              and (want["night"] not in seen["day"] or want["night"] == want["day"])
              and (want["day"] not in seen["night"] or want["day"] == want["night"]), seen)
    gx.w8("wCurMap", home)

# a map with no grass: a reload does not write wGrassRate (the Old Man's / a link name lives there), a load writes 0
with gx.stub("OverworldLoopDelay"), gx.stub("RunMapScript"):  # wCurMap is a map the player is not on
    gx.w8("wCurMap", C("VIRIDIAN_CITY"))
    junk()
    gx.w8("wTimeOfDay", DAY)
    gx.set_rtc(0, 22, 0)
    gx.call("UpdateTime")
    check("no grass map: UpdateTime leaves wGrassRate (the Old Man's name) alone", gx.r8("wGrassRate") == 0xEE and gx.r8("wGrassMons") == 0xEE)
    gx.call("LoadWildData")
    check("no grass map: LoadWildData writes rate 0", gx.r8("wGrassRate") == 0 and gx.r8("wWaterRate") == 0)
    gx.w8("wCurMap", home)

gx.close()
sys.exit(0 if ok else 1)
