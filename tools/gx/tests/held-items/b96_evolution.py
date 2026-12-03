"""B9.6: the PIERRE STASE stops evolution; the GRELOT ZEN raises the happiness gains by half (docs/held-items-ui.md).

  - level evolution (Pidgey 17 + Rare Candy), happiness evolution (Golbat at 219 + Rare Candy) and the Tyrogue-type
    evolution (Tyrogue 20, Attack > Defense) all stop with an EVERSTONE held, and happen the same without it;
  - a stone used from the bag still works on a mon that holds the PIERRE STASE (Pikachu + Thunder Stone), and
    another held item (a BERRY) blocks nothing;
  - the GRELOT ZEN: every positive delta of the happiness table x1.5 (rounded down on the half), the negative and zero
    deltas unchanged, a mon without it exactly as before, the other mons untouched."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import happiness_tools as H
import evolution_tools as E
import held_tools as T

gx = GX("b96_evolution", feature="held-items")
gx.boot_debug()
gx.encounters = False
C = gx.const
check, verdict = H.checker()
gx.watch("DisplayListMenuID", "DisplayPartyMenu", "HandleMenuInput")
SLOT = 1
E.at_time(gx, 12)


def mon(species, level, happy, item):
    H.set_all_happy(gx, 33)
    E.make_mon(gx, SLOT, species, level, happy)
    T.set_item(gx, SLOT, item)


# ---------------------------------------------------------------- level
for item, evolves in ((None, True), ("EVERSTONE", False), ("BERRY", True)):
    gx.caption = f"Pidgey 17, {item}"
    mon("PIDGEY", 17, 0, item)
    E.candy(gx, SLOT)
    want = "PIDGEOTTO" if evolves else "PIDGEY"
    check(f"Pidgey 17 + Rare Candy holding {item}: {want}", E.species_of(gx, SLOT) == want,
          (E.species_of(gx, SLOT), gx.r8("wPartyMon1Level", SLOT * 44)))
    check(f"  ... the level was gained (18) and the held item kept", gx.r8("wPartyMon1Level", SLOT * 44) == 18
          and T.item_of(gx, SLOT) == (C(item) if item else 0), (T.item_of(gx, SLOT),))

# ---------------------------------------------------------------- happiness (219 + the candy's 2 = 221)
for item, evolves in ((None, True), ("EVERSTONE", False)):
    gx.caption = f"Golbat 219, {item}"
    mon("GOLBAT", 30, 219, item)
    E.candy(gx, SLOT)
    want = "CROBAT" if evolves else "GOLBAT"
    check(f"Golbat 219 + Rare Candy holding {item}: {want}", E.species_of(gx, SLOT) == want, E.species_of(gx, SLOT))

# ---------------------------------------------------------------- Tyrogue (Attack > Defense: Hitmonlee)
for item, evolves in ((None, True), ("EVERSTONE", False)):
    gx.caption = f"Tyrogue 19, {item}"
    mon("TYROGUE", 19, 0, item)
    gx.w8("wPartyMon1DVs", 0xF0, SLOT * 44)   # Attack 15, Defense 0: the level up recalculates the stats
    gx.w8("wPartyMon1DVs", 0x00, SLOT * 44 + 1)
    E.candy(gx, SLOT)
    want = "HITMONLEE" if evolves else "TYROGUE"
    check(f"Tyrogue 19 (Attack > Defense) + Rare Candy holding {item}: {want}", E.species_of(gx, SLOT) == want,
          E.species_of(gx, SLOT))

# ---------------------------------------------------------------- stones from the bag
for item in ("EVERSTONE", None):
    gx.caption = f"Thunder Stone, {item}"
    mon("PIKACHU", 20, 0, item)
    E.use_item_on(gx, "THUNDER_STONE", SLOT)
    check(f"Pikachu holding {item} + Thunder Stone from the bag: Raichu", E.species_of(gx, SLOT) == "RAICHU", E.species_of(gx, SLOT))
    check("  ... the held item is kept", T.item_of(gx, SLOT) == (C(item) if item else 0), T.item_of(gx, SLOT))

# ---------------------------------------------------------------- GRELOT ZEN
SOOTHE = C("SOOTHE_BELL")
ok_all = True
for event in H.HAPPINESS:
    for value in H.BANDS:
        H.set_all_happy(gx, 33)
        base = H.expected(event, value)
        delta = base - value
        want = min(255, value + (delta + delta // 2 if delta > 0 else delta))
        for item, exp in ((None, base), ("SOOTHE_BELL", want), ("BERRY", base)):
            H.set_happy(gx, SLOT, value)
            T.set_item(gx, SLOT, item)
            H.change(gx, SLOT, event)
            got = H.happy(gx, SLOT)
            if got != exp or any(H.happy(gx, i) != 33 for i in range(6) if i != SLOT):
                ok_all = False
                print(f"  {event} {value} holding {item}: {got}, expected {exp}")
check("every happiness event at 50 / 150 / 220: x1.5 on gains with the SOOTHE_BELL, unchanged without it, with another item,"
      " or on a loss; the other mons untouched", ok_all)
for value, exp in ((254, 255), (253, 255), (255, 255)):
    H.set_happy(gx, SLOT, value)
    T.set_item(gx, SLOT, "SOOTHE_BELL")
    H.change(gx, SLOT, "HAPPINESS_GAINLEVEL")
    check(f"saturates: {value} -> {exp}", H.happy(gx, SLOT) == exp, H.happy(gx, SLOT))
# the whole level-up flow: a Rare Candy at 50 gives +5 -> +7 with the bell
H.set_all_happy(gx, 33)
E.make_mon(gx, SLOT, "KADABRA", 30, 50)
T.set_item(gx, SLOT, "SOOTHE_BELL")
E.candy(gx, SLOT)
check("Rare Candy on a Kadabra at 50 holding the bell: 57", H.happy(gx, SLOT) == 57, H.happy(gx, SLOT))
gx.close()
sys.exit(0 if verdict() else 1)
