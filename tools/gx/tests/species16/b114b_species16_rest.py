"""11.4 (a), review follow-up: the scratch high bytes of a species (wCurSpeciesHi, wPokedexNumHi = wNamedObjectIndexHi) are 0 at
rest (docs/species16.md). A debug-only guard (GX.guard_species_hi) looks at them every time the game reaches the overworld loop, a
text box, a menu or the battle loop; this test drives the main flows with a test species ($0101, TEST_MON_1) in the party and
asserts that no leak was recorded:
  overworld    a few steps with the test species as the lead (the follower loads its views)
  party        START > POKéMON > the status screen of the test species and back
  Pokédex      the data page of the test species (name ESSAI1 on screen, number 194, the page leaves no byte set)
  battle       a wild battle with the test species leading, then RUN
  PC           the test species moved party -> box (struct byte 26 follows) and back
  evolution    a Rare Candy on a Kanto Pokémon that evolves
and the consume rule on every early return: with wCurSpeciesHi set, an EGG argument leaves it 0 in PlayCry, both palette id
routines and the icon pointer.
"""
import os
import sys
import pathlib

os.environ["GX_HI_GUARD"] = "0"  # this test turns the guard on itself, after the setup
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import happiness_tools as H
import evolution_tools as E

gx = GX("b114b_species16_rest")
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


S = C("PARTYMON_STRUCT_LENGTH")
TEST1 = C("TEST_MON_1")
HI = C("MON_SPECIES_HI")


def rest(label):
    bad = [(n, gx.r8(n)) for n in gx.HI_GUARD_BYTES if gx.r8(n)]
    check(f"{label}: wCurSpeciesHi and wPokedexNumHi are 0 now", not bad, bad)
    check(f"{label}: and were 0 at every overworld loop, text box and menu on the way", not gx.hi_violations, gx.hi_violations[:4])


# the test species leads the party: low byte in the list and the struct, high byte in struct byte 26
gx.w8("wPartySpecies", TEST1 & 0xFF, 0)
gx.w8("wPartyMon1Species", TEST1 & 0xFF)
gx.w8("wPartyMon1", TEST1 >> 8, HI)
gx.settle(stable=20)
gx.guard_species_hi()
rest("setup")

# ---------------------------------------------------------------- overworld
for d in ("right", "left", "right", "left"):
    gx.step(d)
gx.tick(30)
rest("overworld")

# ---------------------------------------------------------------- party menu and status screen
gx.watch("DisplayPartyMenu", "HandleMenuInput")
gx.start_menu("POKéMON")
check("the party menu opens", gx.until_called("DisplayPartyMenu", None))
gx.until_called("HandleMenuInput", None, max_frames=120)
gx.press("a")
gx.tick(20)
gx.press("a")  # the submenu: STATS
gx.tick(60)
gx.press("a")
gx.tick(40)
gx.press("b")
gx.tick(20)
gx.press("b")
gx.tick(20)
gx.settle(stable=30, button="b")
rest("party menu and status screen")

# ---------------------------------------------------------------- the Pokédex data page of a new species
dex = C("FIRST_NEW_DEX")
for flags in ("wPokedexOwned", "wPokedexSeen"):
    gx.w8(flags, gx.r8(flags, (dex - 1) // 8) | 1 << ((dex - 1) % 8), (dex - 1) // 8)
gx.w8("wPokedexNum", TEST1 & 0xFF)
gx.w8("wPokedexNumHi", TEST1 >> 8)
done = gx.call_async("ShowPokedexData")
name = number = ""
for _ in range(400):
    gx.tick()
    t = gx.screen_text(9, 2, 10).strip()
    if t and "?" not in t:
        name, number = t, gx.screen_text(2, 8, 8)
    if done():
        break
    if _ % 40 == 39:
        gx.press("b", after=4)
check("the Pokédex page of $0101 returns", done())
check("its name line is ESSAI1 (GetMonName read the high byte), its number 194", name.startswith("ESSAI1") and "194" in number, (name, number))
check("the page leaves wCurPartySpeciesHi and wPokedexNumHi at 0", gx.r8("wCurPartySpeciesHi") == 0 and gx.r8("wPokedexNumHi") == 0,
      (gx.r8("wCurPartySpeciesHi"), gx.r8("wPokedexNumHi")))
gx.settle(stable=30, button="b")
rest("Pokédex page")

# ---------------------------------------------------------------- battle
H.start_wild(gx, "RATTATA", 3)
gx.tick(30)
check("in battle", gx.in_battle())
gx.run_away()
gx.settle(stable=30, button="b")
rest("wild battle")

# ---------------------------------------------------------------- PC: party -> box -> party keeps byte 26
gx.w8("wBoxCount", 0)
gx.w8("wMoveMonType", C("PARTY_TO_BOX"))
gx.w8("wWhichPokemon", 0)
if gx.r8("wPartyCount") < 2:
    gx.w8("wPartyCount", 2)
    gx.w8("wPartySpecies", C("PIDGEY"), 1)
    gx.w8("wPartySpecies", 0xFF, 2)
gx.call("MoveMon")
check("PC: the box holds the test species' struct (byte 0 and byte 26)",
      gx.r8("wBoxMons", 0) == (TEST1 & 0xFF) and gx.r8("wBoxMons", HI) == TEST1 >> 8,
      (gx.r8("wBoxMons", 0), gx.r8("wBoxMons", HI)))
rest("PC (MoveMon)")

# ---------------------------------------------------------------- evolution
E.at_time(gx, 12)
E.make_mon(gx, 1, "MAGNEMITE", 29, 100)
gx.w8("wPartyMon1", 0, 1 * S + HI)
E.candy(gx, 1)
check("a Rare Candy evolves a Kanto Pokémon with the test species in the party", E.species_of(gx, 1) in ("MAGNETON", "MAGNEMITE"))
rest("evolution")

# ---------------------------------------------------------------- the consume rule on the early returns (review I2)
for label, regs in (("PlayCry", {"A": C("EGG")}), ("DeterminePaletteID", {"A": C("EGG")}),
                    ("DetermineBackSpritePaletteID", {"A": C("EGG")}), ("GetMonIconPointer", {"A": C("EGG")}),
                    ("GetFollowerViewPointer", {"A": C("EGG")})):
    gx.w8("wCurSpeciesHi", 1)
    gx.call(label, regs=regs, max_frames=3000)
    check(f"{label}(EGG) consumes wCurSpeciesHi", gx.r8("wCurSpeciesHi") == 0, gx.r8("wCurSpeciesHi"))
# the guard itself: a byte left set is seen the next time the game is idle
gx.hi_violations.clear()
gx.w8("wPokedexNumHi", 1)
gx.tick(40)
check("the guard sees a byte left set at an overworld loop", gx.hi_violations and gx.hi_violations[0][1] == "wPokedexNumHi", gx.hi_violations[:2])
gx.hi_violations.clear()
gx.w8("wPokedexNumHi", 0)

gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
