"""Lot 14w: HEADBUTT and ROCK SMASH from the party menu (START > POKéMON > the Pokémon > C-BOULE / E-ROC), Route 29 and Route 40.

  - nothing in front: "Ca ne peut pas servir ici." and the menu stays (the Pokémon's menu is still on the screen)
  - a headbutt tree in front: the menu closes and the script runs on the map (no question: the player chose): the move's text, the shake,
    "Non. Rien..." at a roll of 9 in 10 of the rare table; the player is free afterwards
  - a rock in front (Route 40): the same for ROCK SMASH: the rock is gone from the map
Needs ~/wd/pokecrystal.  usage: b14w_menu.py"""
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


gx = GX("b14w_menu", feature="johto-wild")
R = Region(gx)
R.boot()
C = gx.const
assert R.enter_johto()
ref = Reference()
queue = []
script = W.script_random(gx, queue, fallback=0)
HEADBUTT, ROCK_SMASH, TACKLE = C("HEADBUTT", "ROCK_SMASH", "TACKLE")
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


def face(targets, walkable=None):
    grid = gx._walk_grid()
    best = None
    for t in targets:
        for dx, dy in DIRS.values():
            c = (t[0] - dx, t[1] - dy)
            if grid.get(c):
                d = abs(c[0] - gx.pos()[0]) + abs(c[1] - gx.pos()[1])
                if best is None or d < best[0]:
                    best = (d, c, t)
    if best is None or not gx.walk_to(*best[1]):
        return None
    gx.tick(15)
    d = next(k for k, (dx, dy) in DIRS.items() if (best[1][0] + dx, best[1][1] + dy) == best[2])
    gx.step(d)
    gx.tick(10)
    return best[2]


def open_field_menu():
    """START > the Pokémon entry > mon 1: the menu with the field moves."""
    gx.press("start", after=30)
    for row in range(2, 16, 2):  # the START menu's entries are two rows apart
        if "MON" in gx.screen_text(11, row) and "DEX" not in gx.screen_text(11, row):
            index = (row - 2) // 2
            break
    else:
        return False
    gx.menu_select(index)
    gx.press("a", after=40)  # the party menu
    gx.press("a", after=40)  # the first Pokémon: its menu
    return gx.on_screen("C-BOULE") or gx.on_screen("E-ROC")


def close_menus():
    for _ in range(6):
        gx.press("b", after=20)
    gx.wait_ready(extra=20)


assert R.goto(C("ROUTE_29"), 0)
set_moves([HEADBUTT, ROCK_SMASH])
check("nothing in front: the Pokémon's menu lists C-BOULE and E-ROC", open_field_menu(), [gx.screen_text(9, r) for r in range(6, 18, 2)])
gx.press("a", after=40)  # the first entry: C-BOULE
check("no tree in front: 'Ca ne peut pas servir ici.'", gx.on_screen("servir ici") or gx.a_until(lambda: gx.on_screen("servir ici"), 2, gap=20), None)
gx.press("a", after=30)
close_menus()

trees = [c for c, v in ref.cell_class("Route29").items() if v in (0x15, 0x1D)]
tree = face(trees)
check("a tree is in front", tree is not None, tree)
pid = ((tree[0] + 4) * (tree[1] + 4) + tree[0] + 4 + tree[1] + 4) // 5 % 10
gx.w8("wPlayerID", 0)
gx.w8("wPlayerID", pid, 1)
check("the menu again", open_field_menu())
queue[:] = [9, 0]  # the rare table, 9 in 10: no Pokémon
gx.press("a", after=60)  # C-BOULE
check("the menu closes and the move's text is on the map", gx.a_until(lambda: gx.on_screen("donne un COUP") or gx.on_screen("Rien"), 6, gap=40)
      and not gx.on_screen("STATS"), gx.screen_text(0, 14) + gx.screen_text(0, 16))
gx.a_until(lambda: gx.on_screen("Rien"), max_presses=14, gap=40)
check("'Non. Rien...' and the player is free", gx.on_screen("Rien") and not gx.in_battle())
gx.press("a", after=40)
check("the script ended", gx.wait_ready(extra=20) and gx.r8("wJoyIgnore") == 0)

# the rock of Route 40
assert R.goto(C("ROUTE_40"), 0)
gx.tick(30)
rocks = {}
for n in range(1, 16):
    if gx.r8("wSpriteStateData1", n * 16) and gx.r8("wSpriteStateData2", n * 16 + 0x0B) == ROCK_KIND:
        rocks[n] = (gx.r8("wSpriteStateData2", n * 16 + 5) - 4, gx.r8("wSpriteStateData2", n * 16 + 4) - 4)
target = face(list(rocks.values()))
check("a rock is in front", target is not None, rocks)
n = next(k for k, v in rocks.items() if v == target)
queue[:] = [5, 0]  # 5 in 10: no Pokémon
check("the menu", open_field_menu())
# the entries are listed in the order of the moves: HEADBUTT, ROCK SMASH: the second one
gx.press("down", after=10)
gx.press("a", after=60)
gx.a_until(lambda: gx.r8("wSpriteStateData2", n * 16 + 0x0A) & 0x80 != 0, max_presses=20, gap=40)
gx.wait_ready(extra=40)
check("E-ROC: the rock is gone and the player is free", gx.r8("wSpriteStateData2", n * 16 + 0x0A) & 0x80 and gx.r8("wJoyIgnore") == 0 and not gx.in_battle())

script()
gx.close()
print(("OK  " if ok else "FAIL ") + "Lot 14w field moves from the menu")
sys.exit(0 if ok else 1)
