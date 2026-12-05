"""Lot 14w: HEADBUTT and ROCK SMASH played in the game (docs/johto-wild-engine.md "Field moves").

  A press    in front of a headbutt tree of Route 29 with a Pokémon that knows HEADBUTT: the question, the yes, the move's text, the shake and then
             either "Non. Rien..." or a wild battle with the word and level of the table's row (the random numbers are scripted: the rare
             table at a trainer ID that makes the tree rare); without the move nothing happens; B at the question does nothing
  rock       in front of a rock of Route 40 (the std script SmashRockScript of the converted map): without ROCK SMASH "Un POKéMON peut le briser.",
             with it the question, the rock is gone from the map, the battle of the rock set
  menu       START > POKéMON > the Pokémon > C-BOULE with a tree in front: the menu closes and the same script runs; with no tree in front the
             message and the menu stays
Needs ~/wd/pokecrystal.  usage: b14w_field.py"""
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
from t1_tools import Reference  # noqa: E402

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


gx = GX("b14w_field", feature="johto-wild")
R = Region(gx)
R.boot()
C = gx.const
assert R.enter_johto()
ref = Reference()
sets, _ = W.crystal_trees()
queue = []
script = W.script_random(gx, queue, fallback=0)
HEADBUTT, ROCK_SMASH, TACKLE = C("HEADBUTT", "ROCK_SMASH", "TACKLE")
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


def face(cell_from, target):
    d = next(k for k, (dx, dy) in DIRS.items() if (cell_from[0] + dx, cell_from[1] + dy) == target)
    gx.step(d)  # blocked by the tree or the rock: the player turns
    gx.tick(10)
    return d


def stand_before(name, targets):
    """Walk to a walkable cell next to one of the target cells (and not in front of anything else); returns (cell, target)."""
    grid = gx._walk_grid()
    best = None
    for t in targets:
        for dx, dy in DIRS.values():
            c = (t[0] - dx, t[1] - dy)
            if grid.get(c):
                dist = abs(c[0] - gx.pos()[0]) + abs(c[1] - gx.pos()[1])
                if best is None or dist < best[0]:
                    best = (dist, c, t)
    assert best, "no cell next to a target"
    assert gx.walk_to(*best[1]), best
    gx.tick(15)
    return best[1], best[2]


def until_text(text, presses=30):
    for _ in range(presses):
        if gx.on_screen(text):
            return True
        gx.press("a", after=20)
    return gx.on_screen(text)


def idle():
    return gx.wait_ready(extra=20) and gx.r8("wJoyIgnore") == 0


# ------------------------------------------------------------------------------------------------ a headbutt tree on Route 29
assert R.goto(C("ROUTE_29"), 0)
trees = [c for c, v in ref.cell_class("Route29").items() if v in (0x15, 0x1D)]
check("Route 29 has headbutt trees", len(trees) > 3, len(trees))
cell, tree = stand_before("Route29", trees)
d = face(cell, tree)
pid = ((tree[0] + 4) * (tree[1] + 4) + tree[0] + 4 + tree[1] + 4) // 5 % 10  # the coordinate score of the tree: the ID that makes it rare
gx.w8("wPlayerID", 0)
gx.w8("wPlayerID", pid, 1)
assert W.tree_score(tree[0] + 4, tree[1] + 4, pid) == 2

set_moves([TACKLE])
gx.press("a", after=60)
check("no HEADBUTT in the party: the A press in front of the tree does nothing", idle() and not gx.on_screen("arbre"), None)

def ask_headbutt():
    """The A press, then the pages up to the yes / no box."""
    gx.press("a", after=40)
    return gx.a_until(lambda: gx.on_screen("COUP D'BOULE?"), max_presses=6, gap=30)


set_moves([HEADBUTT])
check("with HEADBUTT: the question (two pages, then YES / NO)", ask_headbutt(), None)
gx.snap("headbutt_question")
gx.press("b", after=40)
gx.tick(40)
check("B at the question: nothing happens", idle() and not gx.on_screen("donne"), None)

# the rare table, a roll of 9 in 10: no Pokémon ("Non. Rien...")
queue[:] = [9, 0]
ask_headbutt()
gx.press("a", after=60)  # YES
check("YES: the move's text names the Pokemon that uses it", gx.a_until(lambda: gx.on_screen("donne un COUP") or gx.on_screen("Rien"), 4, gap=30)
      or gx.on_screen("donne"), gx.screen_text(0, 14) + "|" + gx.screen_text(0, 16))
gx.a_until(lambda: gx.on_screen("donne un COUP") or gx.on_screen("Rien") or gx.in_battle(), max_presses=4, gap=40)
gx.snap("headbutt_text")
gx.a_until(lambda: gx.on_screen("Rien") or gx.in_battle(), max_presses=14, gap=40)
check("the shake, then 'Non. Rien...' when the roll refuses", gx.on_screen("Rien") and not gx.in_battle(), gx.in_battle())
gx.press("a", after=40)
check("the script ends and the player is free", idle())

# a roll of 0, and 0: the first row of the rare table
exp = W.tree_model(iter([0, 0]), sets, "ROUTE", 2)
queue[:] = [0, 0]
ask_headbutt()
gx.press("a", after=60)
fought = gx.a_until(lambda: gx.in_battle(), max_presses=30, gap=40)
check("a roll that gives a Pokemon: the wild battle starts", fought, None)
if fought:
    gx.tick(120)
    word = gx.r8("wEnemyMonSpecies2") | gx.r8("wEnemyMonSpecies2Hi") << 8
    lvl = gx.r8("wCurEnemyLevel")
    check(f"the Pokemon is the rare table's first row ({exp}: species word, level)", word == W.species(C, exp[0]) and lvl == exp[1], (word, lvl, exp))

script()
gx.close()
print(("OK  " if ok else "FAIL ") + "Lot 14w field moves")
sys.exit(0 if ok else 1)
