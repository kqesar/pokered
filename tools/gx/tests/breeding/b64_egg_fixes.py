"""B6.4 review fixes (the review of 31879e23): the places that read the lead of the party or
a list entry and that an egg lead used to get wrong.

  - Fan Club rater: with [egg, Pikachu 255] the text names the Pikachu (the mon it rates),
    not the egg of slot 0;
  - Repel: the threshold is the level of the first mon that is not an egg and has HP
    (TryDoWildEncounter itself, with a fixed grass slot): an egg lead (struct level 50) or a
    fainted lead no longer blocks a level 30 wild mon, a real lead of 50 still does;
  - LoadMonData on an egg (party and box): wMonHeader is the header of the struct's real
    species (same bytes as for a mon of that species), never BaseStats[EGG]; the list entry
    stays EGG in wCurPartySpecies;
  - HealParty: an egg whose moves carry PP Up bits keeps its PP (the PP Up pass skipped it);
  - follower: a shiny egg lead is not shiny for the follower (EGG has no shiny palette);
    a shiny mon lead still is.

GX_ROM_DIR (another build, e.g. the commit before the fixes) runs it against that ROM: the
checks that the fixes changed then fail, and the captures are named "before"."""
import os, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

TAG = "before" if os.environ.get("GX_ROM_DIR") else "after"
gx = GX("b64fix", video=False, feature="breeding")
gx.boot_debug()
gx.encounters = False
C = gx.const
EGG = C("EGG")
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def carry(r):
    return bool(r["F"] & 0x10)


def species(i):
    return gx.mem(gx.addr("wPartySpecies") + i)


def set_mon(field, i, v):
    gx.w8("wPartyMon1" + field, v, i * 44)


def mon(field, i):
    return gx.r8("wPartyMon1" + field, i * 44)


def set_hp(i, v):
    gx.w16("wPartyMon1HP", v, i * 44)


# ---------------------------------------------------------------- Repel (TryDoWildEncounter)
GRASS_TILE = gx.r8("wGrassTile")


def wild(level, steps=50):
    """TryDoWildEncounter in the grass, every grass slot a level-`level` Rattata: True if
    a wild mon comes (z), False if the Repel stops it."""
    for k in range(10):
        gx.w8("wGrassMons", level, 2 * k)
        gx.w8("wGrassMons", C("RATTATA"), 2 * k + 1)
    gx.w8("wGrassRate", 255)
    gx.w8("wRepelRemainingSteps", steps)
    gx.w8("hRandomAdd", 0)
    gx.w8("hRandomSub", 0)
    gx.set_mem(gx.addr("wTileMap") + 9 * 20 + 9, GRASS_TILE)
    gx.w8("wNPCMovementScriptPointerTableNum", 0)
    gx.w8("wMovementFlags", 0)
    r = gx.call("TryDoWildEncounter")
    return r["A"] == 0, r


def lead(egg0, level0, hp0, level1=20):
    """party: slot 0 an egg or a mon of `level0` with `hp0`, slot 1 a mon of `level1` with HP."""
    if egg0:
        gx.make_egg(0, cycles=3, species="PIKACHU")
    else:
        gx.set_mem(gx.addr("wPartySpecies"), C("MEWTWO"))
    set_mon("Level", 0, level0)
    set_hp(0, hp0)
    gx.set_mem(gx.addr("wPartySpecies") + 1, C("KADABRA"))
    set_mon("Level", 1, level1)
    set_hp(1, 30)


lead(True, 50, 0)  # an egg of struct level 50 leads, a level 20 mon behind
enc, r = wild(30)
check("Repel, egg lead (level 50), then a level 20 mon: a level 30 wild mon comes", enc, r["A"])
lead(False, 50, 0)  # a fainted level 50 lead
enc, r = wild(30)
check("Repel, fainted lead (level 50), then a level 20 mon: a level 30 wild mon comes", enc, r["A"])
lead(False, 50, 80)  # a level 50 lead with HP
enc, r = wild(30)
check("Repel, lead level 50 with HP: a level 30 wild mon is stopped", not enc, r["A"])
enc, r = wild(50)
check("Repel, lead level 50: a level 50 wild mon comes", enc, r["A"])
enc, r = wild(30, steps=0)
check("no Repel: a level 30 wild mon comes", enc, r["A"])
if "GetRepelLevel" in gx.sym:
    lead(True, 50, 0)
    r = gx.call("GetRepelLevel")
    check("GetRepelLevel: the first mon that is not an egg and has HP (20)", r["E"] == 20, r["E"])
    set_hp(1, 0)
    set_mon("Level", 2, 33)
    set_hp(2, 10)
    r = gx.call("GetRepelLevel")
    check("GetRepelLevel: an egg, a fainted mon, then a mon with HP (33)", r["E"] == 33, r["E"])
    for i in range(6):
        set_hp(i, 0)
    r = gx.call("GetRepelLevel")
    check("GetRepelLevel: nobody can fight: 0", r["E"] == 0, r["E"])
gx.settle()

# ---------------------------------------------------------------- LoadMonData on an egg
BASE = C("BASE_DATA_SIZE")
HEADER = gx.addr("wMonHeader")


def header():
    return bytes(gx.mem(HEADER + k) for k in range(BASE))


def load(where, i):
    for k in range(BASE):
        gx.set_mem(HEADER + k, 0xEE)
    gx.w8("wMonDataLocation", where)
    gx.w8("wWhichPokemon", i)
    gx.call("LoadMonData")
    return header()


PIKA = C("PIKACHU")
gx.set_mem(gx.addr("wPartySpecies") + 3, PIKA)  # slot 3: a real Pikachu, the reference
set_mon("", 3, PIKA)
for i in range(6):
    set_hp(i, 20)
gx.make_egg(1, cycles=10, species="PIKACHU")
ref = load(0, 3)
check("LoadMonData, a Pikachu: its header (index = Pikachu)", ref[0] == PIKA and ref != bytes([0xEE]) * BASE, ref.hex())
egg = load(0, 1)
check("LoadMonData, party egg of Pikachu: the same header as a Pikachu", egg == ref, f"{egg.hex()} vs {ref.hex()}")
check("... the list entry stays EGG, the struct has the species",
      gx.r8("wCurPartySpecies") == EGG and gx.r8("wLoadedMonSpecies") == PIKA,
      (hex(gx.r8("wCurPartySpecies")), hex(gx.r8("wLoadedMonSpecies"))))
gx.w8("wBoxCount", 1)
gx.set_mem(gx.addr("wBoxSpecies") + 1, 0xFF)
gx.make_egg(0, cycles=10, species="PIKACHU", where="box")
egg = load(2, 0)
check("LoadMonData, box egg of Pikachu: the same header as a Pikachu", egg == ref, egg.hex())
check("... the list entry stays EGG", gx.r8("wCurPartySpecies") == EGG)
gx.w8("wBoxCount", 0)
gx.set_mem(gx.addr("wBoxSpecies"), 0xFF)

# ---------------------------------------------------------------- HealParty and PP Up bits
for k, mv in enumerate(("TACKLE", "GROWL", "TAIL_WHIP", "SCRATCH")):
    gx.w8("wPartyMon1Moves", C(mv), 1 * 44 + k)
    gx.w8("wPartyMon1PP", 0x45, 1 * 44 + k)  # 1 PP Up, 5 PP left
before = [gx.r8("wPartyMon1PP", 44 + k) for k in range(4)]
gx.call("HealParty")
after = [gx.r8("wPartyMon1PP", 44 + k) for k in range(4)]
check("HealParty: the egg's PP (PP Up bits and all) are left as they were", after == before == [0x45] * 4,
      f"{[hex(v) for v in before]} -> {[hex(v) for v in after]}")
gx.w8("wPartyMon1PP", 0x40 | 1, 3 * 44)
gx.call("HealParty")
pp = gx.r8("wPartyMon1PP", 3 * 44)
check("HealParty: a mon with a PP Up bit still gets its PP back (more than 5, the bit kept)",
      (pp & 0x3F) > 5 and pp >> 6 == 1, hex(pp))

# ---------------------------------------------------------------- shiny egg lead and the follower
SHINY_DVS = (0x2A, 0xAA)  # Defense, Speed, Special 10, Attack 2: shiny
gx.w8("wFollowerFlags", 0)
gx.set_mem(gx.addr("wPartySpecies"), C("MEWTWO"))
set_mon("", 0, C("MEWTWO"))
for k, v in enumerate(SHINY_DVS):
    gx.w8("wPartyMon1DVs", v, k)
r = gx.call("IsLeadShiny")
check("IsLeadShiny: a shiny mon lead", carry(r))
gx.w8("wFollowerTilesSpecies", 0)
gx.call("FollowerLoadIcon")
check("FollowerLoadIcon: the shiny mon lead sets BIT_FOLLOWER_SHINY",
      gx.r8("wFollowerFlags") & (1 << C("BIT_FOLLOWER_SHINY")), hex(gx.r8("wFollowerFlags")))
gx.make_egg(0, cycles=3, species="MEWTWO")
for k, v in enumerate(SHINY_DVS):
    gx.w8("wPartyMon1DVs", v, k)
r = gx.call("IsLeadShiny")
check("IsLeadShiny: a shiny egg is not shiny (no shiny palette for EGG)", not carry(r))
gx.w8("wFollowerFlags", 1 << C("BIT_FOLLOWER_SHINY"))
gx.w8("wFollowerTilesSpecies", 0)
gx.call("FollowerLoadIcon")
check("FollowerLoadIcon: the egg lead clears BIT_FOLLOWER_SHINY",
      not gx.r8("wFollowerFlags") & (1 << C("BIT_FOLLOWER_SHINY")), hex(gx.r8("wFollowerFlags")))

gx.close()

# ---------------------------------------------------------------- Fan Club rater (the real scene)
import happiness_tools as H
gx = GX("b64fix", video=False, feature="breeding")
gx.boot_debug()
gx.encounters = False
C = gx.const
gx.make_egg(0, cycles=3, species="PIKACHU")  # slot 0: the egg
nick1 = "".join(chr(ord("A") + b - 0x80) if 0x80 <= b < 0x9A else "?" for b in
                [gx.mem(gx.addr("wPartyMonNicks") + 11 + k) for k in range(11)]).strip("?")
set_mon("Happiness", 1, 255)
check("the Fan Club is one door from Vermilion", H.enter(gx, "POKEMON_FAN_CLUB", 1), gx.cur_map())
gx.walk_to(4, 6)
gx.press("up", after=8)
gx.press("a", after=30)
seen, since = [], 0
for _ in range(1500):
    gx.tick()
    line = " ".join(gx.screen_text(1, r, 18).strip() for r in range(13, 17)).strip()
    if line:
        since += 1
        if line not in seen:
            seen.append(line)
            if "Voyons" in line and "..." in line:
                gx.tick(10)
                gx.snap(f"rater_{TAG}")
        if since % 40 == 0:
            gx.press("a", after=0)
    if any("content" in t for t in seen) and since > 200:
        break
text = " | ".join(seen)
check(f"rater, party [egg, {nick1}]: names the mon it rates, not the egg",
      nick1 in text and "OEUF" not in text, text[-160:])
check("rater: the rating is that of the mon (255 = très content)", "content" in text, text[-80:])
gx.close()
print("all OK" if ok else "FAILURES")
raise SystemExit(0 if ok else 1)
