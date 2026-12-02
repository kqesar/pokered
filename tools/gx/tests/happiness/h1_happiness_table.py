"""B5.5 unit tests of ChangeHappiness: every event of Crystal's table at the three
bands (50, 150, 220) and at the thresholds (99 / 100, 199 / 200), the saturation at
0 and 255, the other party mons left alone, the battle mon's copy, and the
HappinessPlayerMonFainted / HappinessGymBattle events (levels, trainer classes)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import happiness_tools as H

gx = GX("h1_happiness_table")
gx.boot_debug()
gx.encounters = False
C = gx.const
check, verdict = H.checker()

# ---------------------------------------------------------------- constants
check("BASE_HAPPINESS 70", C("BASE_HAPPINESS") == 70, C("BASE_HAPPINESS"))
check("thresholds 100 / 200, evolution at 220",
      (C("HAPPINESS_THRESHOLD_1"), C("HAPPINESS_THRESHOLD_2"), C("HAPPINESS_TO_EVOLVE")) == (100, 200, 220))
check("the struct byte is called Happiness (offset 7, as the catch rate was)",
      C("MON_HAPPINESS") == 7, C("MON_HAPPINESS"))
check("one table row per event", C("NUM_HAPPINESS_CHANGES") == len(H.HAPPINESS), C("NUM_HAPPINESS_CHANGES"))
check("events numbered from 1 in Crystal's order",
      [C(e) for e in H.HAPPINESS] == list(range(1, len(H.HAPPINESS) + 1)))

# ---------------------------------------------------------------- the table
n = gx.r8("wPartyCount")
for event in H.HAPPINESS:
    row = []
    for value in H.BANDS:
        H.set_all_happy(gx, 33)            # a sentinel on the other mons
        H.set_happy(gx, 2, value)
        H.change(gx, 2, event)
        got = H.happy(gx, 2)
        row.append(got - value)
        check(f"{event} at {value}", got == H.expected(event, value), f"{value} -> {got}")
        check(f"{event} at {value}: the others untouched",
              all(H.happy(gx, i) == 33 for i in range(n) if i != 2), H.all_happy(gx))
    print("   deltas", row)

# ---------------------------------------------------------------- thresholds
for event in ("HAPPINESS_GAINLEVEL", "HAPPINESS_GYMBATTLE", "HAPPINESS_POISONFAINT"):
    for value in (0, 99, 100, 101, 199, 200, 201, 254):
        H.set_happy(gx, 0, value)
        H.change(gx, 0, event)
        check(f"{event} at {value}", H.happy(gx, 0) == H.expected(event, value), f"{value} -> {H.happy(gx, 0)}")

# ---------------------------------------------------------------- saturation
for event, start, want in (("HAPPINESS_GAINLEVEL", 255, 255), ("HAPPINESS_GAINLEVEL", 254, 255),
                           ("HAPPINESS_YOUNGCUT3", 254, 255), ("HAPPINESS_FAINTED", 0, 0),
                           ("HAPPINESS_POISONFAINT", 0, 0), ("HAPPINESS_BEATENBYSTRONGFOE", 3, 0),
                           ("HAPPINESS_POISONFAINT", 4, 0)):
    H.set_happy(gx, 5, start)
    H.change(gx, 5, event)
    check(f"saturation: {event} from {start}", H.happy(gx, 5) == want, H.happy(gx, 5))
for start in (255, 254):
    H.set_happy(gx, 0, start)
    H.change(gx, 0, "HAPPINESS_GYMBATTLE")
    check(f"saturation: GYMBATTLE from {start} (+1)", H.happy(gx, 0) == 255, H.happy(gx, 0))
for event in H.HAPPINESS:
    for value in (0, 255):
        H.set_happy(gx, 3, value)
        H.change(gx, 3, event)
        check(f"{event} at the edge {value}", H.happy(gx, 3) == H.expected(event, value), H.happy(gx, 3))
H.set_happy(gx, 1, 0)
H.change(gx, 1, "HAPPINESS_FAINTED")
check("0 stays 0 (no wrap to 255)", H.happy(gx, 1) == 0, H.happy(gx, 1))

# ---------------------------------------------------------------- each party slot
for i in range(n):
    H.set_all_happy(gx, 60)
    H.change(gx, i, "HAPPINESS_GAINLEVEL")
    want = [60] * n
    want[i] = 65
    check(f"slot {i}: only mon {i} moves", H.all_happy(gx) == want, H.all_happy(gx))

# ---------------------------------------------------------------- the battle copy
gx.caption = "battle mon copy"
H.set_all_happy(gx, 150)
gx.w8("wBattleMonHappiness", 0xEE)
gx.w8("wPlayerMonNumber", 4)
gx.w8("wIsInBattle", 1)
H.change(gx, 4, "HAPPINESS_GAINLEVEL")
check("in battle, mon 4 is out: the copy follows", gx.r8("wBattleMonHappiness") == 153, gx.r8("wBattleMonHappiness"))
gx.w8("wBattleMonHappiness", 0xEE)
H.change(gx, 3, "HAPPINESS_GAINLEVEL")
check("in battle, another mon: the copy is left alone", gx.r8("wBattleMonHappiness") == 0xEE and H.happy(gx, 3) == 153)
gx.w8("wIsInBattle", 0)
H.change(gx, 4, "HAPPINESS_GAINLEVEL")
check("out of battle: the copy is left alone", gx.r8("wBattleMonHappiness") == 0xEE and H.happy(gx, 4) == 156)

# ---------------------------------------------------------------- faint in battle
gx.caption = "HappinessPlayerMonFainted"
for mine, foe, event in ((50, 50, "HAPPINESS_FAINTED"), (50, 79, "HAPPINESS_FAINTED"),
                         (50, 80, "HAPPINESS_BEATENBYSTRONGFOE"), (50, 100, "HAPPINESS_BEATENBYSTRONGFOE"),
                         (1, 31, "HAPPINESS_BEATENBYSTRONGFOE"), (1, 30, "HAPPINESS_FAINTED"),
                         (100, 100, "HAPPINESS_FAINTED"), (100, 1, "HAPPINESS_FAINTED")):
    for value in H.BANDS:
        H.set_all_happy(gx, 33)
        H.set_happy(gx, 3, value)
        gx.w8("wPlayerMonNumber", 3)
        gx.w8("wBattleMonLevel", mine)
        gx.w8("wEnemyMonLevel", foe)
        gx.call("HappinessPlayerMonFainted")
        check(f"faint, level {mine} vs {foe}, happiness {value}: {event[10:]}",
              H.happy(gx, 3) == H.expected(event, value) and all(H.happy(gx, i) == 33 for i in (0, 1, 2, 4, 5)),
              f"{value} -> {H.happy(gx, 3)}")

# ---------------------------------------------------------------- gym leader battle start
gx.caption = "HappinessGymBattle"
# Crystal's GymLeaders list (data/trainers/leaders.asm) has the Elite Four and the Champion too
leaders = ["BROCK", "MISTY", "LT_SURGE", "ERIKA", "KOGA", "BLAINE", "SABRINA",
           "LORELEI", "BRUNO", "AGATHA", "LANCE", "RIVAL3"]
others = ["YOUNGSTER", "LASS", "JR_TRAINER_M", "ROCKET", "PROF_OAK", "RIVAL1", "RIVAL2", "CHIEF",
          "SCIENTIST", "BIRD_KEEPER", "CHANNELER", "GENTLEMAN", "COOLTRAINER_M", "BLACKBELT"]
for name in leaders:
    for value in H.BANDS:
        H.set_all_happy(gx, value)
        gx.w8("wTrainerClass", C(name))
        gx.call("HappinessGymBattle")
        check(f"gym leader / Elite Four / Champion {name} at {value}: every mon", H.all_happy(gx) == [H.expected("HAPPINESS_GYMBATTLE", value)] * n,
              H.all_happy(gx))
for name in others:
    H.set_all_happy(gx, 150)
    gx.w8("wTrainerClass", C(name))
    gx.call("HappinessGymBattle")
    check(f"not a gym leader: {name}", H.all_happy(gx) == [150] * n, H.all_happy(gx))
gx.w8("wTrainerClass", C("GIOVANNI"))
cur_map = gx.r8("wCurMap")
for map_name, gain in (("VIRIDIAN_GYM", True), ("ROCKET_HIDEOUT_B4F", False), ("SILPH_CO_11F", False), ("PALLET_TOWN", False)):
    H.set_all_happy(gx, 150)
    # wCurMap holds the test's map only while the routine runs: the game must not run frames on a map
    # it is not on (it would stall differently with every ROM layout)
    gx.call("HappinessGymBattle", on_start=lambda m=C(map_name): gx.w8("wCurMap", m),
            on_return=lambda: gx.w8("wCurMap", cur_map))
    check(f"Giovanni in {map_name}: {'gain' if gain else 'nothing'}",
          H.all_happy(gx) == [152 if gain else 150] * n, H.all_happy(gx))
gx.w8("wCurMap", 0)
# a fainted mon gains nothing, the others do
H.set_all_happy(gx, 50)
gx.w8("wTrainerClass", C("BROCK"))
gx.w16("wPartyMon1HP", 0, 1 * H.PARTY_STRUCT)
gx.w16("wPartyMon1HP", 0, 4 * H.PARTY_STRUCT)
gx.call("HappinessGymBattle")
check("fainted mons (1, 4) gain nothing", H.all_happy(gx) == [53, 50, 53, 53, 50, 53], H.all_happy(gx))
# a one-mon party
H.set_all_happy(gx, 50)
gx.w8("wPartyCount", 1)
gx.call("HappinessGymBattle")
check("one-mon party: only the first", H.all_happy(gx) == [53], H.all_happy(gx))
check("mon 2 beyond the party count untouched", H.happy(gx, 1) == 50)
gx.w8("wPartyCount", n)

gx.close()
ok = verdict()
