"""B5.9 Eevee by time of day (Crystal): with enough happiness (220) it evolves into Espeon in
the morning or the day (04:00-17:59) and into Umbreon at night (18:00-03:59). Played for
real at the boundaries and in between, by Rare Candy and by a won battle, with the clock
set on the MBC3 and the overworld loop refreshing wTimeOfDay. Below the threshold
nothing happens at any hour. The six stone evolutions keep working at any hour and any
happiness, and the stones' other uses are untouched."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import happiness_tools as H
import evolution_tools as E

gx = GX("b59_eevee_time")
gx.boot_debug()
gx.encounters = False
C = gx.const
check, verdict = H.checker()
gx.watch("DisplayListMenuID", "DisplayPartyMenu", "HandleMenuInput", "DisplayBattleMenu")
SLOT = 1
MORN_F, DAY_F, NITE_F = C("MORN_F", "DAY_F", "NITE_F")
PERIOD = {MORN_F: "morning", DAY_F: "day", NITE_F: "night"}


def night(hour):
    return hour < 4 or hour >= 18


def expected_species(hour):
    return "UMBREON" if night(hour) else "ESPEON"


# ---------------------------------------------------------------- Rare Candy, 220 at many hours
HOURS = ((4, 0), (7, 0), (9, 59), (10, 0), (12, 0), (15, 30), (17, 59), (18, 0), (22, 0), (23, 59), (0, 0), (3, 59))
for hour, minute in HOURS:
    gx.caption = f"Eevee 220 at {hour:02d}:{minute:02d}"
    E.make_mon(gx, SLOT, "EEVEE", 20, 220)
    E.at_time(gx, hour, minute)
    period = PERIOD.get(gx.r8("wTimeOfDay"))
    E.candy(gx, SLOT)
    check(f"Eevee 220 + Rare Candy at {hour:02d}:{minute:02d} ({period}): {expected_species(hour)}",
          E.species_of(gx, SLOT) == expected_species(hour) and H.happy(gx, SLOT) == 222
          and gx.r8("wPartyMon1Level", SLOT * E.PARTY_STRUCT) == 21,
          (E.species_of(gx, SLOT), H.happy(gx, SLOT)))

# the happiness is what counts, at both ends of the day
for hour in (12, 22):
    for value, evolves in ((100, False), (150, False), (217, False), (218, True), (255, True)):
        gx.caption = f"Eevee {value} at {hour}h"
        E.make_mon(gx, SLOT, "EEVEE", 20, value)
        E.at_time(gx, hour)
        E.candy(gx, SLOT)
        want = expected_species(hour) if evolves else "EEVEE"
        check(f"Eevee {value} + Rare Candy at {hour}:00: {want}", E.species_of(gx, SLOT) == want,
              (E.species_of(gx, SLOT), H.happy(gx, SLOT)))

# the clock moving while in the bag: the period of the moment of the level up is used
gx.caption = "clock changes between two level ups"
E.make_mon(gx, SLOT, "EEVEE", 20, 150)
E.at_time(gx, 22)
E.candy(gx, SLOT)
check("Eevee 150 at night: not yet", E.species_of(gx, SLOT) == "EEVEE", E.species_of(gx, SLOT))
H.set_happy(gx, SLOT, 218)
E.at_time(gx, 11)
E.candy(gx, SLOT)
check("the same Eevee at 218 the next morning: Espeon, not Umbreon", E.species_of(gx, SLOT) == "ESPEON",
      E.species_of(gx, SLOT))

# ---------------------------------------------------------------- a won battle
gx.w8("wGameSettings", 0)
H.swap_party(gx, 0, 5)
for hour, value, want in ((12, 218, "ESPEON"), (7, 218, "ESPEON"), (22, 218, "UMBREON"), (2, 255, "UMBREON"),
                          (12, 150, "EEVEE"), (22, 217, "EEVEE")):
    gx.caption = f"battle, Eevee {value} at {hour}h"
    E.make_mon(gx, 0, "EEVEE", 20, value)
    H.set_exp(gx, 0, E.exp_at("EEVEE", 21) - 1)
    H.set_all_happy(gx, 33)
    H.set_happy(gx, 0, value)
    E.at_time(gx, hour)
    H.start_wild(gx, "RATTATA", 3)
    gx.w8("wPartyGainExpFlags", 1)
    gx.win_battle()
    gx.settle(stable=30, button="a")
    check(f"battle: Eevee {value} levels up at {hour}:00 -> {want}", E.species_of(gx, 0) == want
          and gx.r8("wPartyMon1Level") == 21, (E.species_of(gx, 0), H.happy(gx, 0), gx.r8("wPartyMon1Level")))
gx.w8("wGameSettings", 0)

# ---------------------------------------------------------------- stones: any hour, any happiness
STONES = (("FIRE_STONE", "FLAREON"), ("THUNDER_STONE", "JOLTEON"), ("WATER_STONE", "VAPOREON"),
          ("LEAF_STONE", "LEAFEON"), ("ICE_STONE", "GLACEON"), ("SHINY_STONE", "SYLVEON"))
for stone, target in STONES:
    for hour, value in ((12, 70), (22, 255)):
        gx.caption = f"{stone} at {hour}h, {value}"
        E.make_mon(gx, SLOT, "EEVEE", 20, value)
        E.at_time(gx, hour)
        E.use_item_on(gx, stone, SLOT)
        check(f"Eevee at {value}, {hour}:00 + {stone}: {target}, happiness kept",
              E.species_of(gx, SLOT) == target and H.happy(gx, SLOT) == value,
              (E.species_of(gx, SLOT), H.happy(gx, SLOT)))

# Sun / Moon Stone: the old Espeon / Umbreon recipe is gone, whatever the happiness and hour
for stone in ("SUN_STONE", "MOON_STONE"):
    for hour, value in ((12, 255), (22, 255), (12, 70)):
        gx.caption = f"{stone} at {hour}h, {value}"
        E.make_mon(gx, SLOT, "EEVEE", 20, value)
        E.at_time(gx, hour)
        E.use_item_on(gx, stone, SLOT)
        check(f"Eevee at {value}, {hour}:00 + {stone}: still Eevee, stone kept",
              E.species_of(gx, SLOT) == "EEVEE" and gx.bag_index(stone) is not None and H.happy(gx, SLOT) == value,
              (E.species_of(gx, SLOT), gx.bag_index(stone)))

# the stones keep their other uses
for stone, base, target in (("MOON_STONE", "NIDORINA", "NIDOQUEEN"), ("MOON_STONE", "CLEFAIRY", "CLEFABLE"),
                            ("MOON_STONE", "JIGGLYPUFF", "WIGGLYTUFF"), ("SUN_STONE", "GLOOM", "BELLOSSOM")):
    gx.caption = f"{stone} on {base}"
    E.make_mon(gx, SLOT, base, 30, 100)
    E.use_item_on(gx, stone, SLOT)
    check(f"{stone} on {base}: {target}", E.species_of(gx, SLOT) == target, E.species_of(gx, SLOT))

gx.close()
sys.exit(0 if verdict() else 1)
