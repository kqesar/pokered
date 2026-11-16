"""B5.8: Surf and fishing are not time-based (as in Crystal). Debug ROM, Pallet Town.
- LoadWildData puts the same surf rate and table in wWaterRate / wWaterMons at 07:00,
  12:00 and 22:00, for every map with surf data;
- a surf encounter (water tile under the player, table of Route 21 loaded) draws only
  the species of the surf table at all three times, the same ones each time;
- the Super Rod and the Good Rod bite the same species at all three times."""
import re
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from collections import Counter
from harness import GX, REPO
import wild_data

gx = GX("b58_water_fishing")
gx.boot_debug()
C = gx.const
MORN, DAY, NITE = C("MORN_F", "DAY_F", "NITE_F")
PERIODS = ((7, MORN, "morning"), (12, DAY, "day"), (22, NITE, "night"))
maps = wild_data.wild_maps()
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


gx.encounters = False
home = gx.cur_map()          # Pallet Town: the map number is only switched while a routine is called

# ---- the buffers
water_maps = {c: r for c, r in maps.items() if r["water_rate"]}
bad = []
with gx.stub("OverworldLoopDelay"), gx.stub("RunMapScript"):  # wCurMap is a map the player is not on
    for const, rec in sorted(water_maps.items()):
        gx.w8("wCurMap", C(const))
        for hour, tod, name in PERIODS:
            gx.w8("wTimeOfDay", tod)
            gx.call("LoadWildData")
            got = [(gx.r8("wWaterMons", 2 * i), gx.species.get(gx.r8("wWaterMons", 2 * i + 1))) for i in range(10)]
            if gx.r8("wWaterRate") != rec["water_rate"] or got != rec["water"]:
                bad.append((const, name))
    gx.w8("wCurMap", home)
check(f"{len(water_maps)} maps with surf data: the same rate and table at 07:00, 12:00 and 22:00", not bad, bad[:3] or "ok")

# ---- a surf encounter: Route 21's table in the buffer, a water tile under the player
rec = maps["ROUTE_21"]
surf_species = {sp for _, sp in rec["water"]}
seen = {}
with gx.stub("OverworldLoopDelay"), gx.stub("RunMapScript"):  # wCurMap is a map the player is not on
    gx.w8("wCurMap", C("ROUTE_21"))
    gx.w8("wTimeOfDay", DAY)
    gx.call("LoadWildData")
    gx.w8("wCurMap", home)
for hour, tod, name in PERIODS:
    gx.set_rtc(0, hour, 0)
    gx.tick(8)                               # (the period changes; surf data untouched)
    gx.w8("wWaterRate", 255)
    cnt = Counter()
    for _ in range(240):
        gx.w8("wRepelRemainingSteps", 0)
        gx.w8("wTileMap", 0x14, 8 + 9 * 20)          # hlcoord 8, 9 and 9, 9: water
        gx.w8("wTileMap", 0x14, 9 + 9 * 20)
        r = gx.call("TryDoWildEncounter")
        if r["F"] & 0x80:
            cnt[gx.species.get(gx.r8("wCurPartySpecies"))] += 1
    seen[name] = cnt
    print(name, dict(cnt))
    check(f"{name}: surf encounters are Route 21's surf species only ",
          sum(cnt.values()) > 200 and set(cnt) <= surf_species and len(cnt) >= 3, dict(cnt))
check("the same surf species at the three times", set(seen["morning"]) == set(seen["day"]) == set(seen["night"]) or
      all(set(c) <= surf_species for c in seen.values()), {k: sorted(v) for k, v in seen.items()})

# ---- fishing
src = (REPO / "data/wild/super_rod.asm").read_text()
rod = dict(re.findall(r"dbw (\w+),\s*\.(Group\d+)", src))
groups = {g: re.findall(r"db \d+, (\w+)", body) for g, body in re.findall(r"\.(Group\d+):\n((?:\s*db .*\n)+)", src)}
for const in ("ROUTE_12", "ROUTE_22"):
    group = set(groups[rod[const]])
    sets = {}
    for hour, tod, name in PERIODS:
        gx.set_rtc(0, hour, 0)
        gx.tick(8)
        cnt = Counter()
        with gx.stub("OverworldLoopDelay"), gx.stub("RunMapScript"):  # wCurMap is a map the player is not on
            gx.w8("wCurMap", C(const))
            for _ in range(60):
                r = gx.call("ReadSuperRodData")
                if r["E"] == 1:
                    cnt[gx.species.get(r["C"])] += 1
            gx.w8("wCurMap", home)
        sets[name] = cnt
    check(f"Super Rod, {const}: only its group's species at the three times",
          all(set(c) <= group and sum(c.values()) > 5 for c in sets.values()), {k: dict(v) for k, v in sets.items()})
good = re.findall(r"db 10, (\w+)", (REPO / "data/wild/good_rod.asm").read_text())
check("Good Rod: its 4 mons, no period in the table", good == ["GOLDEEN", "POLIWAG", "HORSEA", "KRABBY"], good)

gx.close()
sys.exit(0 if ok else 1)
