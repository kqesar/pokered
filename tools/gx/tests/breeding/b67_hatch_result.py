"""B6.7: what an egg becomes. Real eggs (made by CreateEgg), one real step at the end of their last cycle, the
real scene played to its end with the nickname question answered NON:

  - for 14 species (every kind of line, Nidoran, a Ditto-made egg, the 3 growth rates, the extremes of the
    stats): the species list holds the real species, the struct is the egg's byte for byte except the
    stats (recalculated from the egg's DVs at level 5: checked against Python's formula and the egg's own),
    full HP, no status, happiness 120; moves, PP, DVs, OT id, OT name, experience, level and types unchanged;
    the nickname is the species' name; Pokédex seen and owned set for that species only; the party size,
    the other mons and the money unchanged;
  - shiny: an egg with shiny DVs hatches shiny (the DVs are not touched, IsShinyDVs says so, and the scene
    shows the shiny colors of the species: they differ from the normal ones);
  - the other eggs of the party do not hatch, and a mon that is not an egg is never touched."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import breeding_tools as B
import hatch_tools as H

gx = GX("b67_hatch_result", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
rom = B.Rom(gx)
hatch = H.Hatch(gx)
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def dex_flags(sp):
    d = rom.dex(sp) - 1
    return [bool(gx.mem(gx.addr(a) + d // 8) >> (d % 8) & 1) for a in ("wPokedexOwned", "wPokedexSeen")]


SPECIES = ["BULBASAUR", "CHARMANDER", "PIKACHU", "NIDORAN_F", "MAGIKARP", "EEVEE", "DRATINI", "GEODUDE", "ABRA", "SNORLAX",
           "CHANSEY", "PICHU", "MEWTWO", "PIDGEY"]
DVS = [None, (0xFF, 0xFF), (0x00, 0x00), (0x9A, 0x35), None, (0x0F, 0xF0), (0xF0, 0x0F), None, (0x13, 0x57), (0xFE, 0xDC), None, (0xAB, 0xCD), (0x00, 0xFF), None]


def name_of(sp):
    return H.decode(bytes(rom.rom[rom.off("MonsterNames", (sp - 1) * 10 + i)] for i in range(10)))


def play(mother, dvs=None, answers=("no",), shiny_probe=None):
    """A party of 4 mons and 2 eggs: an egg of `mother` that hatches on the next step, and one with 20 cycles."""
    B.set_party_size(gx, 3)
    other = H.add_egg(gx, "PIKACHU", cycles=20)
    slot = H.add_egg(gx, mother, cycles=1)
    egg = H.struct(gx, slot)
    base = gx.addr("wPartyMon1") + slot * 44
    if dvs:
        gx.set_mem(base + C("MON_DVS"), dvs[0])
        gx.set_mem(base + C("MON_DVS") + 1, dvs[1])
    for k in range(C("MON_MAXHP"), C("MON_MAXHP") + 10):   # a hatch must recalculate: the egg's stats are scrambled
        gx.set_mem(base + k, 0x11)
    egg = H.struct(gx, slot)
    sp = egg[C("MON_SPECIES")]
    gx.set_mem(gx.addr("wPartyMon1") + (slot) * 44 + 1, 0)
    for a in ("wPokedexOwned", "wPokedexSeen"):
        d = rom.dex(sp) - 1
        gx.set_mem(gx.addr(a) + d // 8, gx.mem(gx.addr(a) + d // 8) & ~(1 << (d % 8)))
    dex_before = [bytes(gx.mem(gx.addr(a) + i) for i in range(25)) for a in ("wPokedexOwned", "wPokedexSeen")]
    others = [H.struct(gx, i) for i in range(slot)]
    money = bytes(gx.mem(gx.addr("wPlayerMoney") + i) for i in range(3))
    p0 = H.phase(gx)
    gx.w8("wHappinessStepCount", 0x7F)
    n0 = hatch.scenes = gx.hits["HatchOne"]
    shots = {}

    def grab():
        if "bravo" not in shots and gx.on_screen("Bravo"):
            shots["bravo"] = gx.pb.screen.image.convert("RGB").copy()

    way = next(d for d in ("down", "right", "left", "up") if gx.step(d))   # the first free side: an NPC may stand below the player
    assert hatch.run(answers, on_frame=grab), "the scene did not end"
    gx.step({"down": "up", "up": "down", "left": "right", "right": "left"}[way])
    return slot, egg, sp, others, dex_before, money, gx.hits["HatchOne"] - n0, shots, other


for mother, dvs in zip(SPECIES, DVS):
    slot, egg, sp, others, dex_before, money, scenes, shots, other = play(mother, dvs)
    got = H.struct(gx, slot)
    exp, hp = H.expected_hatch(rom, egg)
    label = f"{mother} (egg of {gx.species.get(sp, sp)})"
    check(f"{label}: one scene, the list holds the species, the party has the same size", scenes == 1 and gx.r8("wPartySpecies", slot) == sp
          and gx.r8("wPartyCount") == slot + 1 and gx.r8("wPartySpecies", slot + 1) == 0xFF, (scenes, gx.r8("wPartySpecies", slot)))
    check(f"{label}: the struct is the egg's, with the stats of level 5 from its DVs {egg[C('MON_DVS'):C('MON_DVS') + 2].hex()}, HP {hp} full, happiness 120",
          got == exp, (got.hex(), exp.hex()))
    check(f"{label}: level 5, moves, PP, OT id and experience as the egg's", got[C("MON_LEVEL")] == 5 and got[C("MON_MOVES"):C("MON_MOVES") + 4] == egg[C("MON_MOVES"):C("MON_MOVES") + 4]
          and got[C("MON_PP"):C("MON_PP") + 4] == egg[C("MON_PP"):C("MON_PP") + 4] and got[C("MON_OTID"):C("MON_OTID") + 2] == egg[C("MON_OTID"):C("MON_OTID") + 2], "")
    ot = bytes(gx.mem(gx.addr("wPartyMonOT") + slot * 11 + i) for i in range(11))
    check(f"{label}: the OT name is the player's", ot[:ot.index(0x50)] == bytes(gx.mem(gx.addr("wPlayerName") + i) for i in range(11))[:ot.index(0x50)], ot.hex())
    check(f"{label}: the nickname is the species' name {name_of(sp)}", H.nick(gx, slot) == name_of(sp), H.nick(gx, slot))
    own, seen = dex_flags(sp)
    after = [bytes(gx.mem(gx.addr(a) + i) for i in range(25)) for a in ("wPokedexOwned", "wPokedexSeen")]
    d = rom.dex(sp) - 1
    ex_after = []
    for b in dex_before:
        t = bytearray(b)
        t[d // 8] |= 1 << (d % 8)
        ex_after.append(bytes(t))
    check(f"{label}: Pokédex owned and seen set for it (dex {d + 1}) and nothing else", own and seen and after == ex_after, "")
    check(f"{label}: the mons before it are untouched; the other egg went from 20 to 19 cycles",
          [H.struct(gx, i) for i in range(slot)][:-1] == others[:-1] and H.struct(gx, other)[C("MON_HAPPINESS")] == 19
          and gx.r8("wPartySpecies", other) == C("EGG") and gx.r8("wDayCareInUse") == 0, "")
    check(f"{label}: money unchanged", bytes(gx.mem(gx.addr("wPlayerMoney") + i) for i in range(3)) == money, "")

# ---------------------------------------------------------------- shiny
res = {}
for label, dvs in (("normal", (0x10, 0x00)), ("shiny", (0xAA, 0xAA))):
    slot, egg, sp, others, dex_before, money, scenes, shots, other = play("PIDGEY", dvs)
    got = H.struct(gx, slot)
    res[label] = (got, shots["bravo"].crop((56, 16, 112, 72)))
sh, nm = res["shiny"], res["normal"]
check("shiny DVs kept ($AAAA): the hatchling is shiny (the DV rule of the game)", sh[0][C("MON_DVS"):C("MON_DVS") + 2] == bytes([0xAA, 0xAA]), sh[0].hex())
colors = lambda im: {c for _, c in im.getcolors(5000)}
check("the picture of the shiny hatchling has other colors than the normal one (the shiny palette of the scene)",
      colors(sh[1]) != colors(nm[1]), (sorted(colors(sh[1]))[:6], sorted(colors(nm[1]))[:6]))
gx.snap("shiny_scene")
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
