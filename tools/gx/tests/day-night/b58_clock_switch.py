"""B5.8: standing (and walking) in the grass of Route 1 while the clock crosses the
boundaries, the table in wGrassRate / wGrassMons follows wTimeOfDay without leaving the map:
17:59 -> 18:00 (day -> night: Pidgey becomes Zubat), 3:59 -> 4:00 (night -> morning),
9:59 -> 10:00 (morning -> day, same species but reloaded), 23:59 -> 0:00 (night -> night: no
reload). A marker written in the buffer survives while the period stays and is gone at a
change. Surf data stay as they are. Debug ROM, the clock runs by itself."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import wild_data

gx = GX("b58_clock_switch")
gx.boot_debug()
C = gx.const
MORN, DAY, NITE = C("MORN_F", "DAY_F", "NITE_F")
NAMES = {MORN: "morning", DAY: "day", NITE: "night"}
rec = wild_data.wild_maps()["ROUTE_1"]
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def species():
    return {sp for _, sp in wild_data.loaded_table(gx)[1]}


cell = wild_data.go_to_route1_grass(gx)
route = gx.cur_map()
check("standing in the grass of Route 1", route == C("ROUTE_1") and gx.tile(9, 9) == gx.r8("wGrassTile"), (gx.pos(), cell))
gx.encounters = False

# a marker in the water buffer must never be touched
gx.w8("wWaterRate", 0x42)
gx.w8("wWaterMons", 0x42, 3)

gx.set_rtc(0, 12, 0)
gx.tick(8)
check("12:00: day table", wild_data.loaded_table(gx) == (rec["rates"][1], rec["grass"][1]) and "PIDGEY" in species(), sorted(species()))


def cross(h0, before, after, label, same_table):
    """Clock at h0:59:57, wait for the next hour, return what the table did."""
    gx.set_rtc(0, h0, 59, 57)
    gx.tick(6)
    pos = gx.pos()
    gx.w8("wGrassMons", 0x55, 2)                    # marker: the level of slot 1
    t_before = wild_data.loaded_table(gx)
    tod_before = gx.r8("wTimeOfDay")
    marker_seen_before = gx.r8("wGrassMons", 2) == 0x55
    flipped_at = None
    for i in range(gx.rtc_frames(6)):
        gx.tick()
        if gx.r8("wTimeOfDay") != tod_before and flipped_at is None:
            flipped_at = i
            # in the very frame the period flips the new table is loaded (the same iteration)
            gx.tick(2)
            break
    gx.tick(4)
    marker_after = gx.r8("wGrassMons", 2) == 0x55
    t_after = wild_data.loaded_table(gx)
    exp = (rec["rates"][after], rec["grass"][after])
    check(f"{label}: {NAMES[before]} -> {NAMES[after]}, same map and cell", gx.cur_map() == route and gx.pos() == pos
          and tod_before == before and gx.r8("wTimeOfDay") == after, (NAMES[tod_before], NAMES[gx.r8('wTimeOfDay')]))
    if same_table is None:                          # no period change (night -> night)
        check(f"{label}: no reload (the marker is still there)", marker_seen_before and marker_after, marker_after)
    else:
        check(f"{label}: the table of the new period is loaded, the marker gone",
              marker_seen_before and not marker_after and t_after == exp, (t_after[0], sorted({s for _, s in t_after[1]})))
        check(f"{label}: the table {'is the same species' if same_table else 'changed'}",
              ({x for _, x in t_before[1]} == {x for _, x in t_after[1]}) == same_table, (sorted({s for _, s in t_before[1]}), sorted({s for _, s in t_after[1]})))
    # rate follows too
    return t_after


cross(17, DAY, NITE, "17:59 -> 18:00", False)
check("  Pidgey is gone, Zubat is in", "PIDGEY" not in species() and "ZUBAT" in species(), sorted(species()))
cross(23, NITE, NITE, "23:59 -> 0:00", None)
cross(3, NITE, MORN, "3:59 -> 4:00", False)
check("  Pidgey is back, Zubat is gone", "PIDGEY" in species() and "ZUBAT" not in species(), sorted(species()))
cross(9, MORN, DAY, "9:59 -> 10:00", True)

# walking while it happens: a few steps up and down across 18:00
gx.set_rtc(0, 17, 59, 58)
gx.tick(4)
gx.w8("wGrassMons", 0x55, 2)
before = gx.pos()
for d in ("down", "up", "down", "up", "down", "up"):
    gx.step(d)
    gx.tick(10)
check("walking across 18:00: still Route 1, night table loaded by the steps",
      gx.cur_map() == route and gx.r8("wTimeOfDay") == NITE and gx.r8("wGrassMons", 2) != 0x55 and "ZUBAT" in species(),
      (gx.clock(), sorted(species())))

# the surf buffer was never touched by the period changes
check("wWaterRate / wWaterMons untouched by the period changes", gx.r8("wWaterRate") == 0x42 and gx.r8("wWaterMons", 3) == 0x42,
      (gx.r8("wWaterRate"), gx.r8("wWaterMons", 3)))

gx.close()
sys.exit(0 if ok else 1)
