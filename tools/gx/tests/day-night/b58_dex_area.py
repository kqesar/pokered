"""B5.8: the Pokédex AREA follows the time of day, as Crystal's does: a grass nest is listed
only where the species lives in the current period (water and fishing spots always).
Unit: FindWildLocationsOfMon for 12 species at 07:00, 12:00 and 22:00 against the tables in
data/wild; UI: the town map of Zubat (more nests at night than by day) and of Pidgey."""
import re
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO
import wild_data

gx = GX("b58_dex_area")
gx.boot_debug()
gx.encounters = False
C = gx.const
MORN, DAY, NITE = C("MORN_F", "DAY_F", "NITE_F")
maps = wild_data.wild_maps()
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


# super rod spots (always listed)
src = (REPO / "data/wild/super_rod.asm").read_text()
rod_maps = re.findall(r"dbw (\w+),\s*\.(Group\d+)", src)
groups = {g: re.findall(r"db \d+, (\w+)", body) for g, body in re.findall(r"\.(Group\d+):\n((?:\s*db .*\n)+)", src)}


def expected(species, tod):
    out = set()
    for const, rec in maps.items():
        if C(const) == 0:
            continue
        if rec["grass"] and rec["rates"][tod] and species in {s for _, s in rec["grass"][tod]}:
            out.add(C(const))
        if rec["water_rate"] and species in {s for _, s in rec["water"]}:
            out.add(C(const))
    for const, g in rod_maps:
        if species in groups[g] and C(const) != 0:
            out.add(C(const))
    return out


def locations(species):
    gx.w8("wPokedexNum", C(species))
    gx.call("FindWildLocationsOfMon")
    out = []
    for i in range(30):
        v = gx.r8("wBuffer", i)
        if v == 0xFF:
            return out
        if v != C("UNUSED_MAP_0B"):  # (the debug ROM's 256+ test map lists Kanto rows too: b114f_wild_fishing.py)
            out.append(v)
    return out


SPECIES = ("PIDGEY", "ZUBAT", "GOLBAT", "VENONAT", "ODDISH", "GLOOM", "MEOWTH", "GASTLY", "HAUNTER", "SPEAROW", "CATERPIE", "KAKUNA")
for hour, tod, name in ((7, MORN, "morning"), (12, DAY, "day"), (22, NITE, "night")):
    gx.set_rtc(0, hour, 0)
    gx.tick(8)
    check(f"{name}: the period", gx.r8("wTimeOfDay") == tod)
    bad = []
    for sp in SPECIES:
        got, exp = locations(sp), expected(sp, tod)
        if len(got) != len(set(got)) or (set(got) != exp if len(exp) <= 29 else not set(got) <= exp):
            bad.append((sp, sorted(got), sorted(exp)))
    check(f"{name}: AREA lists = the grass tables of the period + surf + super rod, {len(SPECIES)} species", not bad, bad[:1] or "ok")

gx.set_rtc(0, 22, 0)
gx.tick(8)
night_zubat, night_pidgey = set(locations("ZUBAT")), set(locations("PIDGEY"))
gx.set_rtc(0, 12, 0)
gx.tick(8)
day_zubat, day_pidgey = set(locations("ZUBAT")), set(locations("PIDGEY"))
r1 = C("ROUTE_1")
check("Route 1: Pidgey's nest by day only, Zubat's by night only", r1 in day_pidgey and r1 not in night_pidgey
      and r1 in night_zubat and r1 not in day_zubat)
check("Zubat has more nests at night than by day", len(night_zubat) > len(day_zubat), (len(night_zubat), len(day_zubat)))
gx.set_rtc(0, 12, 0)
gx.tick(8)
check("a species that does not live there now reads 'area unknown' (empty list): Haunter on Route 8 by day is not listed",
      C("ROUTE_8") not in locations("HAUNTER") or C("ROUTE_8") in expected("HAUNTER", DAY))

# ---- the town map
for i in range(25):
    gx.w8("wPokedexOwned", 0xFF, i)
    gx.w8("wPokedexSeen", 0xFF, i)
MENU = "HandleMenuInput"
gx.watch(MENU, "DisplayWildLocations")


def nests(dex, hour):
    gx.set_rtc(0, hour, 0)
    gx.tick(60)                                        # the period fade (B5.7) must be over
    gx.start_menu("POKéDEX")
    assert gx.until_called(MENU, None, max_frames=900)
    gx.tick(20)
    pages, row = divmod(dex - 1, 7)
    for _ in range(pages):
        gx.press("right", after=8)
    for _ in range(row):
        gx.press("down", after=8)
    gx.press("a")
    assert gx.until_called(MENU, None)
    gx.menu_select(2)                                  # AREA
    calls = gx.hits["DisplayWildLocations"]
    gx.press("a")
    gx.until(lambda: gx.hits["DisplayWildLocations"] > calls, None)
    gx.tick(60)
    n = sum(1 for i in range(40) if gx.r8("wShadowOAM", 4 * i + 2) == 4 and gx.r8("wShadowOAM", 4 * i))
    gx.press("b")
    gx.tick(30)
    return n


# Zubat is #41 in the dex
z_day = nests(41, 12)
gx.settle(button="b")
gx.press("b", after=30)
gx.press("b", after=30)
gx.settle(button="b")
z_night = nests(41, 22)
print(f"Zubat: {z_day} nests by day, {z_night} at night")
check("the town map shows more Zubat nests at night than by day", z_night > z_day, (z_day, z_night))

gx.close()
sys.exit(0 if ok else 1)
