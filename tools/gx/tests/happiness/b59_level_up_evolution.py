"""B5.9 happiness evolution on level up. Crystal order: the level-up gives its happiness
(GAINLEVEL: +5 below 100, +3 below 200, +2 from 200) and the evolution check comes after,
so a Golbat at 218 or 219 reaches 220 / 221 with the level and evolves, one at 217 gets 219
and does not. Played for real: Rare Candy in the bag, and a won battle; plus the engine
check alone (TryEvolvingMon) at exactly 219 / 220 where no gain is involved. Each of the
restored lines (Golbat, Chansey, Pichu, Cleffa, Igglybuff, Munchlax) and the unaffected
ones (a level evolution, a mon with no evolution)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import happiness_tools as H
import evolution_tools as E

gx = GX("b59_level_up_evolution")
gx.boot_debug()
gx.encounters = False
C = gx.const
check, verdict = H.checker()
gx.watch("DisplayListMenuID", "DisplayPartyMenu", "HandleMenuInput", "DisplayBattleMenu")
SLOT = 1
LINES = (("GOLBAT", "CROBAT", 30), ("CHANSEY", "BLISSEY", 20), ("PICHU", "PIKACHU", 5),
         ("CLEFFA", "CLEFAIRY", 5), ("IGGLYBUFF", "JIGGLYPUFF", 5), ("MUNCHLAX", "SNORLAX", 20))
E.at_time(gx, 12)


def gain(value):
    return H.expected("HAPPINESS_GAINLEVEL", value)


# ---------------------------------------------------------------- Rare Candy: the threshold
for value in (0, 99, 150, 199, 200, 215, 216, 217, 218, 219, 220, 221, 255):
    gx.caption = f"Golbat at {value}, Rare Candy"
    H.set_all_happy(gx, 33)
    E.make_mon(gx, SLOT, "GOLBAT", 30, value)
    E.candy(gx, SLOT)
    after = gain(value)
    evolves = after >= E.HAPPINESS_TO_EVOLVE
    check(f"Golbat {value} + Rare Candy: happiness {after}, {'Crobat' if evolves else 'still Golbat'}",
          E.species_of(gx, SLOT) == ("CROBAT" if evolves else "GOLBAT") and H.happy(gx, SLOT) == after
          and gx.r8("wPartyMon1Level", SLOT * E.PARTY_STRUCT) == 31,
          (E.species_of(gx, SLOT), H.happy(gx, SLOT), gx.r8("wPartyMon1Level", SLOT * E.PARTY_STRUCT)))
    check(f"Golbat {value}: the other mons untouched", all(H.happy(gx, i) == 33 for i in range(6) if i != SLOT),
          H.all_happy(gx))

# a forced evolution (stone) never takes the happiness path
gx.caption = "stone on a happy mon"
for species in ("GOLBAT", "PICHU", "CHANSEY"):
    E.make_mon(gx, SLOT, species, 30, 255)
    E.use_item_on(gx, "FIRE_STONE", SLOT)
    check(f"{species} at 255 with a Fire Stone: nothing happens, the stone is kept",
          E.species_of(gx, SLOT) == species and gx.bag_index("FIRE_STONE") is not None, E.species_of(gx, SLOT))

# ---------------------------------------------------------------- every restored line
for base, target, level in LINES:
    for value, evolves in ((150, False), (217, False), (218, True), (255, True)):
        gx.caption = f"{base} at {value}, Rare Candy"
        E.make_mon(gx, SLOT, base, level, value)
        E.candy(gx, SLOT)
        want = target if evolves else base
        check(f"{base} {value} + Rare Candy: {want}", E.species_of(gx, SLOT) == want,
              (E.species_of(gx, SLOT), H.happy(gx, SLOT)))

# not happiness: a level evolution and a mon with none work as before
gx.caption = "level evolution unchanged"
E.make_mon(gx, SLOT, "PIDGEY", 17, 0)
E.candy(gx, SLOT)
check("Pidgey 17 + Rare Candy still evolves by level (happiness 0)", E.species_of(gx, SLOT) == "PIDGEOTTO",
      E.species_of(gx, SLOT))
E.make_mon(gx, SLOT, "CROBAT", 30, 255)
E.candy(gx, SLOT)
check("Crobat (no evolution) at 255 + Rare Candy: stays Crobat, level 31",
      E.species_of(gx, SLOT) == "CROBAT" and gx.r8("wPartyMon1Level", SLOT * E.PARTY_STRUCT) == 31)

# ---------------------------------------------------------------- a won battle
gx.w8("wGameSettings", 0)
H.swap_party(gx, 0, 5)


def battle_level_up(species, level, value):
    """Lead `species` one exp point below its next level, wins against a Rattata."""
    E.make_mon(gx, 0, species, level, value)
    H.set_exp(gx, 0, E.exp_at(species, level + 1) - 1)
    H.set_all_happy(gx, 33)
    H.set_happy(gx, 0, value)
    H.start_wild(gx, "RATTATA", 3)
    gx.w8("wPartyGainExpFlags", 1)
    gx.win_battle()
    gx.settle(stable=30, button="a")


for value in (150, 217, 218, 219, 255):
    gx.caption = f"Golbat at {value}, battle"
    battle_level_up("GOLBAT", 30, value)
    after = gain(value)
    evolves = after >= E.HAPPINESS_TO_EVOLVE
    check(f"battle: Golbat {value} levels up to {after}: {'Crobat' if evolves else 'still Golbat'}",
          E.species_of(gx, 0) == ("CROBAT" if evolves else "GOLBAT") and H.happy(gx, 0) == after,
          (E.species_of(gx, 0), H.happy(gx, 0), gx.r8("wPartyMon1Level")))
    check(f"battle: Golbat {value}: level 31", gx.r8("wPartyMon1Level") == 31, gx.r8("wPartyMon1Level"))

for base, target, level in LINES[1:]:
    gx.caption = f"{base}, battle"
    battle_level_up(base, level, 218)
    check(f"battle: {base} 218 -> {target}", E.species_of(gx, 0) == target, (E.species_of(gx, 0), H.happy(gx, 0)))

# the check alone, no gain involved: the evolution flag raised by hand (what a level up
# does) with no level gained, so the happiness is read exactly as it is
for value, evolves in ((219, False), (220, True), (221, True), (0, False), (255, True)):
    gx.caption = f"flag only, Golbat at {value}"
    E.make_mon(gx, 0, "GOLBAT", 30, value)
    H.set_exp(gx, 0, E.exp_at("GOLBAT", 30))
    H.set_all_happy(gx, 33)
    H.set_happy(gx, 0, value)
    H.start_wild(gx, "RATTATA", 2)
    gx.w8("wCanEvolveFlags", 1)
    gx.win_battle()
    gx.settle(stable=30, button="a")
    check(f"threshold, Golbat at {value} (no level up, no gain): {'Crobat' if evolves else 'still Golbat'}",
          E.species_of(gx, 0) == ("CROBAT" if evolves else "GOLBAT") and H.happy(gx, 0) == value
          and gx.r8("wPartyMon1Level") == 30, (E.species_of(gx, 0), H.happy(gx, 0), gx.r8("wPartyMon1Level")))

gx.caption = "no level up in battle"
E.make_mon(gx, 0, "GOLBAT", 30, 255)
H.set_exp(gx, 0, E.exp_at("GOLBAT", 30))
H.start_wild(gx, "RATTATA", 2)
gx.w8("wPartyGainExpFlags", 1)
gx.win_battle()
gx.settle(stable=30, button="a")
check("battle: Golbat at 255 gains exp without a level: no evolution (needs a level up)",
      E.species_of(gx, 0) == "GOLBAT" and H.happy(gx, 0) == 255, (E.species_of(gx, 0), H.happy(gx, 0)))

gx.close()
sys.exit(0 if verdict() else 1)
