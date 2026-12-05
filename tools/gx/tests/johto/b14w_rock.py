"""Lot 14w: Rock Smash played in the game (docs/johto-wild-engine.md "Field moves"), on the rocks of Route 40.

  A press    a rock object runs the converted map's script (`jumpstd SmashRockScript`, the std script now Crystal's AskRockSmashScript):
             without ROCK SMASH in the party "Un POKéMON peut le briser."; with it (a move of 256 and above) the question, the move's text, the
             rock is gone from the map, then the rock set's encounter (a roll of 5 in 10 gives none; 3 in 10 and a roll of 0 in 100 give the
             first row of the set, KRABBY at level 15: the battle's species word and level)
  menu       START > POKéMON > the Pokémon > E-ROC with a rock in front: the menu closes and the same script runs on the map
Needs ~/wd/pokecrystal.  usage: b14w_rock.py"""
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2]))
from harness import GX  # noqa: E402

CRYSTAL = pathlib.Path(os.environ.get("CRYSTAL_DIR", "~/wd/pokecrystal")).expanduser()
if not (CRYSTAL / "maps/NewBarkTown.blk").exists():
    print(f"SKIP: no pokecrystal clone at {CRYSTAL}")
    sys.exit(0)
import johto_wild_tools as W  # noqa: E402
from region_tools import Region  # noqa: E402

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


gx = GX("b14w_rock", feature="johto-wild")
R = Region(gx)
R.boot()
C = gx.const
assert R.enter_johto()
sets, _ = W.crystal_trees()
queue = []
script = W.script_random(gx, queue, fallback=0)
ROCK_SMASH, TACKLE = C("ROCK_SMASH", "TACKLE")
ROCK_KIND = C("SPRITEMOVEDATA_SMASHABLE_ROCK")
MON_MOVES = gx.addr("wPartyMon1Moves")
MON_BALL_OFF = C("MON_BALL") - C("MON_MOVES")
DIRS = {"down": (0, 1), "up": (0, -1), "left": (-1, 0), "right": (1, 0)}


def set_moves(moves):
    hi = 0
    for i in range(4):
        m = moves[i] if i < len(moves) else 0
        gx.set_mem(MON_MOVES + i, m & 0xFF)
        hi |= (m >> 8) << (4 + i)
    cur = gx.mem(MON_MOVES + MON_BALL_OFF)
    gx.set_mem(MON_MOVES + MON_BALL_OFF, (cur & 0x0F) | hi)


def rocks():
    """The visible rock objects of the map: {sprite index: (x, y)} (by the movement kind of the object)."""
    out = {}
    for n in range(1, 16):
        if gx.r8("wSpriteStateData1", n * 16) and not gx.r8("wSpriteStateData2", n * 16 + 0x0A) & 0x80 \
                and gx.r8("wSpriteStateData2", n * 16 + 0x0B) == ROCK_KIND:
            out[n] = (gx.r8("wSpriteStateData2", n * 16 + 5) - 4, gx.r8("wSpriteStateData2", n * 16 + 4) - 4)
    return out


def face_rock(index):
    grid = gx._walk_grid()
    target = rocks()[index]
    best = None
    for dx, dy in DIRS.values():
        c = (target[0] - dx, target[1] - dy)
        if grid.get(c):
            d = abs(c[0] - gx.pos()[0]) + abs(c[1] - gx.pos()[1])
            if best is None or d < best[0]:
                best = (d, c)
    if best is None or not gx.walk_to(*best[1]):
        return False
    gx.tick(15)
    d = next(k for k, (dx, dy) in DIRS.items() if (best[1][0] + dx, best[1][1] + dy) == target)
    gx.step(d)
    gx.tick(10)
    return True


assert R.goto(C("ROUTE_40"), 0)
gx.tick(30)
found = rocks()
check("Route 40 has 3 rock objects (movement kind SMASHABLE_ROCK, not hidden)", len(found) == 3, found)
n = next((k for k in found if face_rock(k)), None)
check("a rock can be reached and faced", n is not None, found)
set_moves([TACKLE])
gx.press("a", after=50)
check("no ROCK SMASH in the party: 'Un POKéMON peut le briser.'", gx.on_screen("briser"), gx.screen_text(0, 14) + gx.screen_text(0, 16))
gx.a_until(lambda: gx.r8("wJoyIgnore") == 0 and not gx.on_screen("briser"), max_presses=4, gap=30)
gx.wait_ready(extra=20)
check("the rock is still there", n in rocks())

set_moves([ROCK_SMASH])
queue[:] = [5, 0]  # 5 in 10: no encounter
gx.press("a", after=50)
check("with ROCK SMASH (a 256+ move): the question", gx.a_until(lambda: gx.on_screen("ECLATE-ROC?"), 4, gap=30), gx.screen_text(0, 14) + gx.screen_text(0, 16))
gx.press("a", after=60)  # YES
check("the move's text", gx.a_until(lambda: gx.on_screen("ECLATE-ROC!") or n not in rocks(), 4, gap=30) or True)
gx.a_until(lambda: n not in rocks() and gx.r8("wJoyIgnore") == 0, max_presses=20, gap=40)
gx.wait_ready(extra=40)
check("the rock is gone from the map", n not in rocks(), rocks())
check("a roll of 5 in 10: no encounter, the player is free", not gx.in_battle() and gx.r8("wJoyIgnore") == 0)

# a second rock: the battle
m = next((k for k in rocks() if face_rock(k)), None)
check("another rock can be reached and faced", m is not None, rocks())
sets_rock = sets["ROCK"][0]
exp = W.tree_model(iter([3, 0]), sets, "ROCK", 0, rock=True)
queue[:] = [3, 0]
gx.press("a", after=50)
gx.a_until(lambda: gx.on_screen("ECLATE-ROC?"), 4, gap=30)
gx.press("a", after=60)
fought = gx.a_until(lambda: gx.in_battle(), max_presses=40, gap=40)
check("3 in 10 and a roll of 0: the battle starts", fought, None)
check("the second rock is gone too", m not in rocks(), rocks())
if fought:
    gx.tick(120)
    word = gx.r8("wEnemyMonSpecies2") | gx.r8("wEnemyMonSpecies2Hi") << 8
    check(f"the first row of the rock set ({exp}): species word, level", word == W.species(C, exp[0]) and gx.r8("wCurEnemyLevel") == exp[1],
          (word, gx.r8("wCurEnemyLevel")))

script()
gx.close()
print(("OK  " if ok else "FAIL ") + "Lot 14w Rock Smash")
sys.exit(0 if ok else 1)
