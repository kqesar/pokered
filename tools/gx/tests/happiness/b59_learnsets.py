"""B5.9 learnsets still read right after the evolution data (the evolution entries now have
three sizes: 3 bytes for level / trade / happiness, 4 for item / stat, and the code that
skips them stops at the first 0 byte). Checked in the game, not on the data:
- after a happiness evolution (Rare Candy), the mon learns what the new species learns at
  the new level (Golbat -> Crobat, Chansey -> Blissey, Pichu -> Pikachu, Cleffa ->
  Clefairy, Igglybuff -> Jigglypuff, Munchlax -> Snorlax, Eevee -> Espeon / Umbreon);
- a wild or trainer mon (WriteMonMoves) of every species of these lines, and of Eevee
  and its evolutions, is created with exactly the moves Gen 1 gives (starting moves, then
  each learnset move up to its level)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import happiness_tools as H
import evolution_tools as E

gx = GX("b59_learnsets")
gx.boot_debug()
gx.encounters = False
C = gx.const
check, verdict = H.checker()
gx.watch("DisplayListMenuID", "DisplayPartyMenu", "HandleMenuInput", "DisplayBattleMenu")
src = E.source_evos()
SLOT = 1


def move_ids(slot):
    return [gx.r8("wPartyMon1Moves", slot * E.PARTY_STRUCT + i) for i in range(4)]


# ---------------------------------------------------------------- learned at the evolution level
CASES = (("GOLBAT", "CROBAT", 12), ("CHANSEY", "BLISSEY", 12), ("PICHU", "PIKACHU", 12), ("CLEFFA", "CLEFAIRY", 12),
         ("IGGLYBUFF", "JIGGLYPUFF", 12), ("MUNCHLAX", "SNORLAX", 12), ("EEVEE", "ESPEON", 12),
         ("EEVEE", "UMBREON", 22))
for base, target, hour in CASES:
    learn = [(lv, mv) for lv, mv in src[target][1] if lv >= 2 and mv != "TACKLE"][:3]
    old = {mv for _, mv in src[base][1]}
    for lv, mv in learn:
        gx.caption = f"{base} -> {target} at level {lv}"
        E.make_mon(gx, SLOT, base, lv - 1, 255, moves=["TACKLE"])
        E.at_time(gx, hour)
        E.candy(gx, SLOT)
        evolved = E.species_of(gx, SLOT) == target
        check(f"{base} {lv - 1} + Rare Candy at {hour}:00: {target} at level {lv}", evolved
              and gx.r8("wPartyMon1Level", SLOT * E.PARTY_STRUCT) == lv, (E.species_of(gx, SLOT),))
        check(f"  {target} learns {mv} at level {lv} (and keeps Tackle)",
              C(mv) in move_ids(SLOT) and C("TACKLE") in move_ids(SLOT), move_ids(SLOT))

# ---------------------------------------------------------------- the moves of a created mon
gx.w8("wGameSettings", 0)
SPECIES = ("EEVEE", "ESPEON", "UMBREON", "FLAREON", "SYLVEON", "GOLBAT", "CROBAT", "CHANSEY", "BLISSEY", "PICHU",
           "PIKACHU", "RAICHU", "CLEFFA", "CLEFAIRY", "CLEFABLE", "IGGLYBUFF", "JIGGLYPUFF", "WIGGLYTUFF", "MUNCHLAX",
           "SNORLAX", "TYROGUE", "HITMONLEE", "HITMONCHAN", "KADABRA", "PIDGEY")
for species in SPECIES:
    for level in (10, 50):
        gx.caption = f"wild {species} {level}"
        H.start_wild(gx, species, level)
        got = [gx.r8("wEnemyMonMoves", i) for i in range(4)]
        want = [C(m) for m in E.expected_moves(species, level)]
        want += [0] * (4 - len(want))
        check(f"wild {species} L{level}: moves {[m for m in E.expected_moves(species, level)]}", got == want,
              f"got {got}, expected {want}")
        gx.win_battle()
        gx.settle()

gx.close()
sys.exit(0 if verdict() else 1)
