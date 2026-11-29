"""B5.8: wild encounters follow the time of day (debug ROM, Route 1 grass).
Statistics: TryDoWildEncounter (the engine routine; it reads the random bytes, so the bounds
are loose) called hundreds of times standing in the grass at 12:00, 22:00 and 07:00: at night
Zubat appears and Pidgey never, by day the opposite; the share of each species follows the
slot odds of data/wild/probabilities.asm; the encounter rate is the one of the period.
Battles: at night a real encounter is a night species at the table's level, an alpha (forced
roll) is still an alpha at night (ALPHA text, +5 levels, DVs $ffff, alpha mark), and a plain
battle follows."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from collections import Counter
from harness import GX
import wild_data

gx = GX("b58_encounters")
gx.boot_debug()
C = gx.const
MORN, DAY, NITE = C("MORN_F", "DAY_F", "NITE_F")
rec = wild_data.wild_maps()["ROUTE_1"]
N = 360
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


# slot odds (probabilities.asm): 51 51 39 25 25 25 13 13 11 3 of 256
ODDS = [51, 51, 39, 25, 25, 25, 13, 13, 11, 3]


def expected_share(table):
    share = Counter()
    for (lv, sp), p in zip(table, ODDS):
        share[sp] += p / 256
    return share


cell = wild_data.go_to_route1_grass(gx)
gx.encounters = False


def run(hour, rate, n=N):
    """n calls of TryDoWildEncounter in the grass; (counter of species, hits)."""
    gx.set_rtc(0, hour, 0)
    gx.tick(8)
    if rate:
        gx.w8("wGrassRate", rate)
    cnt, hits = Counter(), 0
    for _ in range(n):
        gx.w8("wRepelRemainingSteps", 0)
        r = gx.call("TryDoWildEncounter")
        if r["F"] & 0x80:                              # Z: an encounter
            hits += 1
            cnt[gx.species.get(gx.r8("wCurPartySpecies"))] += 1
    return cnt, hits


results = {}
for name, hour, period in (("night", 22, NITE), ("day", 12, DAY), ("morning", 7, MORN)):
    cnt, hits = run(hour, 255)
    results[name] = cnt
    exp = expected_share(rec["grass"][period])
    worst = max(abs(cnt[sp] / hits - exp[sp]) for sp in set(exp) | set(cnt))
    print(f"{name}: {hits} encounters {dict(cnt)}")
    check(f"{name}: only species of the {name} table, shares within 12 points of the slot odds",
          hits > N * 0.9 and set(cnt) <= set(exp) and worst < 0.12, f"worst gap {worst:.2f}")

night, day, morning = results["night"], results["day"], results["morning"]
check("night: Zubat appears, Pidgey never", night["ZUBAT"] > N * 0.2 and night["PIDGEY"] == 0, (night["ZUBAT"], night["PIDGEY"]))
check("day: Pidgey appears, Zubat never", day["PIDGEY"] > N * 0.2 and day["ZUBAT"] == 0, (day["PIDGEY"], day["ZUBAT"]))
check("morning (Route 1 = the day table): Pidgey, no Zubat", morning["PIDGEY"] > N * 0.2 and morning["ZUBAT"] == 0)
check("Rattata and Eevee in every period", all(c["RATTATA"] > 0 and c["EEVEE"] > 0 for c in (night, day, morning)))

# the encounter rate: 25 / 256 per call whatever the period (Route 1: 25 / 25 / 25), loose bounds
for name, hour in (("night", 22), ("day", 12)):
    gx.set_rtc(0, hour, 0)
    gx.tick(8)                                         # (the table reload restores the real rate)
    check(f"{name}: rate {gx.r8('wGrassRate')} = Route 1's", gx.r8("wGrassRate") == rec["rates"][1])
    hits = 0
    for _ in range(N):
        gx.w8("wRepelRemainingSteps", 0)
        hits += bool(gx.call("TryDoWildEncounter")["F"] & 0x80)
    check(f"{name}: about 1 call in 10 ends in an encounter at rate 25", 8 <= hits <= 70, f"{hits} of {N}")

# ---- real battles at night
gx.set_rtc(0, 22, 0)
gx.tick(8)
gx.watch("BoostExp")
force = {"a": None}


def on_roll(_):
    if force["a"] is not None:
        gx.pb.register_file.A = force["a"]


bank, addr = gx.sym["RollAlphaEncounter.roll"]
gx.pb.hook_register(bank, addr, on_roll, None)
night_species = {sp for _, sp in rec["grass"][NITE]}
night_levels = {(sp, lv) for lv, sp in rec["grass"][NITE]}


def encounter(a_value):
    force["a"] = a_value
    gx.encounters = True
    for i in range(80):
        gx.w8("wGrassRate", 255)
        gx.w8("wRepelRemainingSteps", 0)
        gx.step("down" if i % 2 == 0 else "up")
        if gx.in_battle():
            break
    gx.encounters = False
    assert gx.in_battle(), "no encounter"
    gx.until(lambda: "apparaît" in gx.screen_text(1, 16, 18), None, max_frames=1500)
    gx.tick(10)
    return gx.screen_text(1, 14, 18).rstrip(), gx.screen_text(1, 16, 17).rstrip()


text = encounter(255)
sp = gx.species.get(gx.r8("wEnemyMonSpecies2"))
lv = gx.r8("wEnemyMonLevel")
check("night, plain encounter: 'Un X sauvage apparaît!' with a night species at its table level",
      text[1] == "sauvage apparaît!" and (sp, lv) in night_levels, (text, sp, lv))
gx.a_until(lambda: gx.r8("wEnemyMonSpecies") != 0, 30, gap=20)
gx.battle_menu()
gx.win_battle()
gx.settle()

text = encounter(0)
sp = gx.species.get(gx.r8("wEnemyMonSpecies2"))
lv = gx.r8("wEnemyMonLevel")
dvs = gx.r8("wEnemyMonDVs") << 8 | gx.r8("wEnemyMonDVs", 1)
check("night, alpha (forced roll): ALPHA text, a night species, table level + 5, DVs $ffff or the species' female maximum",
      text[1] == "ALPHA apparaît!" and sp in night_species
      and any(s == sp and lv == min(100, l + 5) for s, l in night_levels)
      and dvs & 0x0FFF == 0x0FFF,  # B6.2: Attack DV 15, or the female maximum (random)
      (text, sp, lv, hex(dvs)))
check("night, alpha: IsAlphaWildMon", gx.call("IsAlphaWildMon")["F"] & 0x10)
gx.a_until(lambda: gx.r8("wEnemyMonSpecies") != 0, 30, gap=20)
gx.battle_menu()
check("night, alpha: α mark in the HUD", gx.tile(10, 1) == 0xDE, hex(gx.tile(10, 1)))
gx.win_battle()
gx.settle()

# day: the alpha is a day species
gx.set_rtc(0, 12, 0)
gx.tick(8)
day_species = {s for _, s in rec["grass"][DAY]}
text = encounter(0)
sp = gx.species.get(gx.r8("wEnemyMonSpecies2"))
check("day, alpha: ALPHA text and a day species", text[1] == "ALPHA apparaît!" and sp in day_species, (text, sp))
gx.a_until(lambda: gx.r8("wEnemyMonSpecies") != 0, 30, gap=20)
gx.battle_menu()
gx.win_battle()

gx.close()
sys.exit(0 if ok else 1)
