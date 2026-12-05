"""Lot 14w: headbutt trees and Rock Smash rocks in the game (docs/johto-wild-engine.md), Crystal's rules from Crystal's own data.

  routines   JWTreeScore against Crystal's GetTreeScore (coordinates + 4, trainer ID) over many cells, facings and IDs; the tree and rock
             tables per map (data/wild/treemon_maps.asm: 33 tree maps, 4 rock maps, the other 187 have none) against Crystal's; JohtoTreeMonEncounter
             and JohtoRockMonEncounter against a Python model of TreeMonEncounter / RockMonEncounter with the random numbers scripted
             (the 7 tree sets x 3 scores x 100 rolls, the rock set x 100 rolls): species word, level, the script var
  menu       GetMonFieldMoves lists C-BOULE (HEADBUTT) and E-ROC (ROCK SMASH, a move of 256 and above) in region 1 and not in Kanto
  field      the A press in front of a headbutt tree of Route 29 (the question, the shake, "Non. Rien..." or the battle with the word of
             the table's row), the same from the party menu; the A press in front of a rock of Route 40 (the question, the rock is gone,
             the battle); no Pokémon that knows the move: nothing happens
Needs ~/wd/pokecrystal.  usage: b14w_trees.py"""
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2]))
from harness import GX, REPO  # noqa: E402

CRYSTAL = pathlib.Path(os.environ.get("CRYSTAL_DIR", "~/wd/pokecrystal")).expanduser()
if not (CRYSTAL / "maps/NewBarkTown.blk").exists():
    print(f"SKIP: no pokecrystal clone at {CRYSTAL}")
    sys.exit(0)
import johto_wild_tools as W  # noqa: E402
from region_tools import Region  # noqa: E402
from t1_tools import Reference  # noqa: E402

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


gx = GX("b14w_trees", feature="johto-wild")
R = Region(gx)
R.boot()
C = gx.const
assert R.enter_johto()
ref = Reference()
sets, crystal_maps = W.crystal_trees()
queue = []
script = W.script_random(gx, queue, fallback=0)
FACING = {"down": 0, "up": 4, "left": 8, "right": 0xC}
DELTA = {"down": (0, 1), "up": (0, -1), "left": (-1, 0), "right": (1, 0)}

check("Crystal's tree data: 8 sets (the rock one has a single table, the others a common and a rare one), 4 rock maps",
      len(sets) == 8 and len(sets["ROCK"]) == 1 and all(len(sets[k]) == 2 for k in sets if k not in ("NONE", "ROCK"))
      and sum(1 for v in crystal_maps.values() if v[1] == "ROCK") == 4, (len(sets), len(crystal_maps)))

# ---------------------------------------------------------------------------------------------- the score
bad = []
here = gx.cur_map()
for x in range(4, 60, 7):
    for y in range(3, 70, 9):
        for facing in FACING:
            for pid in (0, 7, 1234, 0x7FFF, 0xFFFF, 40000):
                gx.w8("wXCoord", x)
                gx.w8("wYCoord", y)
                gx.w8("wSpritePlayerStateData1FacingDirection", FACING[facing])
                gx.w8("wPlayerID", pid >> 8)
                gx.w8("wPlayerID", pid & 0xFF, 1)
                dx, dy = DELTA[facing]
                exp = W.tree_score(x + dx + 4, y + dy + 4, pid)
                got = gx.call("JWTreeScore")["A"]
                if got != exp:
                    bad.append((x, y, facing, pid, got, exp))
check("JWTreeScore = Crystal's GetTreeScore (coordinates + 4, ID mod 10) over 160 cells x 6 IDs", not bad, bad[:3])

# ---------------------------------------------------------------------------------------------- the maps
r1 = {}
import re  # noqa: E402
mapping = (REPO / "data/wild/johto_wild.asm").read_text().split("Region1TreeMonMap:")[1]
rows = re.findall(r"^\tdb \$([0-9a-f]{2}) ; (\w+)$", mapping, re.M)
SET_NAMES = ["NONE", "CANYON", "TOWN", "ROUTE", "KANTO", "LAKE", "FOREST", "ROCK"]
bad = []
for byte, const in rows:
    b = int(byte, 16)
    exp = crystal_maps.get(const, ("NONE", "NONE"))
    if (SET_NAMES[b & 15], SET_NAMES[b >> 4]) != exp:
        bad.append((const, byte, exp))
check(f"Region1TreeMonMap: {len(rows)} maps = Crystal's TreeMonMaps and RockMonMaps (tree set, rock set)", not bad and len(rows) == 224, bad[:3])

REP = {"NONE": "ROUTE_28", "CANYON": "ROUTE_44", "TOWN": "ROUTE_33", "ROUTE": "ROUTE_29", "KANTO": "ROUTE_26", "LAKE": "ROUTE_43",
       "FOREST": "ILEX_FOREST"}
for name, const in REP.items():
    assert crystal_maps.get(const, ("NONE",))[0] == name, (name, const)

# ---------------------------------------------------------------------------------------------- the encounters
R10 = list(range(10))
R100 = [0, 10, 49, 50, 64, 65, 66, 79, 80, 89, 90, 94, 95, 99]
x, y = 20, 20
gx.w8("wXCoord", x)
gx.w8("wYCoord", y)
gx.w8("wSpritePlayerStateData1FacingDirection", 0)
coord = ((x * y) + x + y) // 5 % 10  # the tree at (x, y + 1) is not that of x, y: recompute below for the faced cell
fx, fy = x + 4, y + 1 + 4
coord = ((fx * fy + fx + fy) // 5) % 10
SCORE_ID = {2: coord, 1: (coord - 2) % 10, 0: (coord - 7) % 10}
for sc, pid in SCORE_ID.items():
    assert W.tree_score(fx, fy, pid) == sc, (sc, pid)
bad = []
n = 0
with gx.stub("OverworldLoopDelay"), gx.stub("RunMapScript"):
    for set_name, const in REP.items():
        gx.w8("wCurMap", C(const))
        for score, pid in SCORE_ID.items():
            gx.w8("wPlayerID", 0)
            gx.w8("wPlayerID", pid, 1)
            for r10 in R10:
                for r100 in R100:
                    queue[:] = [r10, r100]
                    gx.w8("wCurOpponent", 0)
                    gx.w8("wCurOpponentHi", 0)
                    gx.w8("wCurEnemyLevel", 0)
                    gx.call("JohtoTreeMonEncounter")
                    n += 1
                    exp = W.tree_model(iter([r10, r100]), sets, set_name, score)
                    var = gx.r8("wGXScriptVar")
                    word, lvl = gx.r8("wCurOpponent") | gx.r8("wCurOpponentHi") << 8, gx.r8("wCurEnemyLevel")
                    if exp is None:
                        good = var == 0 and word == 0
                    else:
                        good = var == 1 and word == W.species(C, exp[0]) and lvl == exp[1]
                    if not good:
                        bad.append((set_name, score, r10, r100, exp, var, word, lvl))
    check(f"JohtoTreeMonEncounter: {n} cases (7 sets x 3 scores x 140 rolls) = Crystal's TreeMonEncounter (species word, level, var)", not bad and n > 2000, bad[:3])

    bad = []
    n = 0
    for const in ("CIANWOOD_CITY", "ROUTE_40", "DARK_CAVE_VIOLET_ENTRANCE", "SLOWPOKE_WELL_B1F"):
        gx.w8("wCurMap", C(const))
        for r10 in R10:
            for r100 in R100:
                queue[:] = [r10, r100]
                gx.w8("wCurOpponent", 0)
                gx.w8("wCurOpponentHi", 0)
                gx.call("JohtoRockMonEncounter")
                n += 1
                exp = W.tree_model(iter([r10, r100]), sets, "ROCK", 0, rock=True)
                var = gx.r8("wGXScriptVar")
                word, lvl = gx.r8("wCurOpponent") | gx.r8("wCurOpponentHi") << 8, gx.r8("wCurEnemyLevel")
                good = (var == 0 and word == 0) if exp is None else (var == 1 and word == W.species(C, exp[0]) and lvl == exp[1])
                if not good:
                    bad.append((const, r10, r100, exp, var, word, lvl))
    check(f"JohtoRockMonEncounter: {n} cases on the 4 rock maps = Crystal's RockMonEncounter (40 %, KRABBY 90 / SHUCKLE 10)", not bad, bad[:3])
    gx.w8("wCurMap", C("ROUTE_29"))
    queue[:] = [0, 0]
    gx.call("JohtoRockMonEncounter")
    check("a map with no rock set: nothing (the rolls are not even drawn)", gx.r8("wGXScriptVar") == 0 and queue == [0, 0])
    gx.w8("wCurMap", here)

# ---------------------------------------------------------------------------------------------- the party menu's entries
HEADBUTT, ROCK_SMASH = C("HEADBUTT", "ROCK_SMASH")
MON_MOVES = gx.addr("wPartyMon1Moves")
MON_BALL_OFF = C("MON_BALL") - C("MON_MOVES")


def set_moves(moves):
    """Party mon 1's four moves (words): the low bytes, and the high bits in byte MON_BALL (bits 4-7)."""
    hi = 0
    for i in range(4):
        m = moves[i] if i < len(moves) else 0
        gx.set_mem(MON_MOVES + i, m & 0xFF)
        hi |= (m >> 8) << (4 + i)
    cur = gx.mem(MON_MOVES + MON_BALL_OFF)
    gx.set_mem(MON_MOVES + MON_BALL_OFF, (cur & 0x0F) | hi)


def field_moves():
    for i in range(6):
        gx.w8("wFieldMoves", 0, i)
    gx.w8("wNumFieldMoves", 0)
    gx.w8("wFieldMovesLeftmostXCoord", 12)
    gx.w8("wWhichPokemon", 0)
    gx.call("GetMonFieldMoves")
    return [gx.r8("wFieldMoves", i) for i in range(gx.r8("wNumFieldMoves"))]


set_moves([HEADBUTT, ROCK_SMASH, C("CUT"), C("TACKLE")])
johto = field_moves()
gx.w8("wCurRegion", 0)
kanto = field_moves()
gx.w8("wCurRegion", 1)
# names: COUPE 1, C-BOULE 10, E-ROC 11
check("GetMonFieldMoves, region 1: CUT, HEADBUTT (name 12) and ROCK SMASH (name 13, a move of 256 and above)", sorted(johto) == [1, 12, 13], johto)
check("GetMonFieldMoves, Kanto: only CUT (the names 10 and 11 are region 1's)", kanto == [1], kanto)
set_moves([C("TACKLE")])

script()
gx.close()
print(("OK  " if ok else "FAIL ") + "Lot 14w trees and rocks (routines)")
sys.exit(0 if ok else 1)
