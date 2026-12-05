"""Lot 12.2b: the Waterfall (docs/johto-field-moves.md). The surfer faces a waterfall of Tohjo Falls (class COLL_WATERFALL, the cells of
Crystal's own data) and goes up it:
  - without the move the fall blocks the way; the A press says what it is ("Une énorme cascade.");
  - a party Pokemon that knows CASCADE: the A press offers it (only when facing up), YES climbs to the first water cell above the fall
    (Crystal's `Script_UsedWaterfall`: step up until the player's own tile is not a waterfall);
  - the party menu lists CASCADE in region 1 only (in Kanto WATERFALL is a plain attack) and the entry climbs the same way;
  - the HM gate (`JohtoFieldMoveGate`, 12.5's hook) is called by both ways.
Needs ~/wd/pokecrystal ($CRYSTAL_DIR)."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX  # noqa: E402
from field_tools import CRYSTAL, WATER, WATERFALL, Field, a_until_text, box_text, close_menus, give_party_moves, submenu_words  # noqa: E402

if not (CRYSTAL / "maps/NewBarkTown.blk").exists():
    print(f"SKIP: no pokecrystal clone at {CRYSTAL}")
    sys.exit(0)

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


gx = GX("b122b_waterfall", feature="johto-field-moves")
f = Field(gx)
C = gx.const
gx.boot_debug()
gx.set_rtc(1, 12, 0)
gx.tick(30)
gx.encounters = False

# ---------------------------------------------------------------- Kanto: WATERFALL is only a move
give_party_moves(gx, ["WATERFALL", "TACKLE"])
words = submenu_words(gx)
check("Kanto: a Pokemon that knows WATERFALL has no CASCADE entry", "CASCADE" not in words, words)
close_menus(gx)

gx.w8("wStatusFlags5", gx.r8("wStatusFlags5") & ~0x80)
f.reg.boot_done = True
_map_tiles = gx.map_tiles
gx.map_tiles = lambda: {c: t & 0x7F for c, t in _map_tiles().items()}
check("enter Johto", f.reg.enter_johto())
# the gate is 12.5's GetFieldBadges (Crystal's badge per move): Rising Badge = Waterfall, Glacier Badge = Whirlpool, Headbutt and Rock Smash none
C = gx.const
gx.give_machine("HM_WATERFALL")
gx.give_machine("HM_WHIRLPOOL")  # (the badge half of the gate: the HMs are owned)
gate_ok = True
for badges, want in ((0, (1, 1, 0, 0)), (1 << C("BIT_RISINGBADGE"), (0, 1, 0, 0)), (1 << C("BIT_GLACIERBADGE"), (1, 0, 0, 0)), (0xFF, (0, 0, 0, 0))):
    gx.w8("wJohtoBadges", badges)
    got = tuple(int(gx.call("JohtoFieldMoveGate", regs={"E": jfm})["E"] != 0) for jfm in range(4))
    gate_ok &= got == want
    if got != want:
        print("gate", hex(badges), got, "expected", want)
check("JohtoFieldMoveGate: Waterfall needs the Rising Badge, Whirlpool the Glacier Badge, Headbutt and Rock Smash none", gate_ok)
# Lot 16: Crystal's rule is the badge AND the HM (HM07 Waterfall, HM06 Whirlpool) in the TM case: the gate answers 1 for the badge, 2 for the HM
gx.w8("wJohtoBadges", 0xFF)
for n in ("HM_WATERFALL", "HM_WHIRLPOOL"):
    a, bit = gx._machine_bit(n)
    gx.pb.memory[a] = gx.pb.memory[a] & ~(1 << bit)
for jfm in (0, 1):
    got = gx.call("JohtoFieldMoveGate", regs={"E": jfm})["E"]
    check(f"JohtoFieldMoveGate: with every badge and no HM, move {jfm} is refused with 2 (the machine)", got == 2, got)
gx.give_machine("HM_WATERFALL")
gx.give_machine("HM_WHIRLPOOL")
got = tuple(gx.call("JohtoFieldMoveGate", regs={"E": jfm})["E"] for jfm in range(4))
check("JohtoFieldMoveGate: with every badge and both HMs, nothing is refused", got == (0, 0, 0, 0), got)
gx.w8("wJohtoBadges", 0xFF)  # (the climb below is the move's own business)
# Tohjo Falls is a cave: a wild encounter may start on any cell, a waterfall cell included, and the random draw depends on the sub-frame
# phase of the run (a battle at the third cell of the menu climb ended it): no battles while the test climbs
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"))

NAME, CONST = "TohjoFalls", "TOHJO_FALLS"
cls = f.classes(NAME)
# the columns of waterfall cells with water right below (south) and right above (north)
falls = []
for x in sorted({c[0] for c in f.find_cells(NAME, WATERFALL)}):
    ys = sorted(y for (cx, y) in f.find_cells(NAME, WATERFALL) if cx == x)
    if ys and ys == list(range(ys[0], ys[-1] + 1)) and (cls[(x, ys[0] - 1)] & 0xFF) in WATER and (cls[(x, ys[-1] + 1)] & 0xFF) in WATER:
        falls.append((x, ys[0], ys[-1]))
check("Tohjo Falls has waterfall columns with water at both ends", len(falls) >= 4, falls[:6])
x, top, bottom = falls[1]  # a column of the first fall (x 9)
foot, summit = (x, bottom + 1), (x, top - 1)
print("fall column", x, "rows", top, bottom, "foot", foot, "summit", summit)

# ---------------------------------------------------------------- without the move
give_party_moves(gx, ["TACKLE"])
f.appear(NAME, CONST, foot, facing="up", surf=True)
check("surfing at the foot of the fall", gx.pos() == foot and gx.r8("wWalkBikeSurfState") == 2, gx.pos())
f.press("up", 40)
f.settle()
check("the waterfall blocks a surfer without the move", gx.pos() == foot, gx.pos())
gx.press("a", after=10)
t = a_until_text(gx, "énorme")
check("A without the move: \"Une énorme cascade\"", t is not None, t)
gx.snap("huge_waterfall")
gx.settle()

# ---------------------------------------------------------------- facing sideways: nothing to ask
give_party_moves(gx, ["WATERFALL", "TACKLE"])
f.face("left")
gx.press("a", after=10)
gx.tick(40)
check("A facing away from the fall: no text", "cascade" not in box_text(gx), box_text(gx))
gx.settle()

# ---------------------------------------------------------------- with the move: the A press
gx.watch("DisplayTwoOptionMenu", "JohtoFieldMoveGate", "JohtoFieldTick", "JohtoSurfCollision", "JohtoClassOf", "JohtoFrontIsPassable")
f.face("up")
gx.press("a", after=10)
t = a_until_text(gx, "Utiliser CASCADE")
check("A with CASCADE known: the prompt names the move", t is not None, t)
gx.snap("prompt")
asked = gx.hits["DisplayTwoOptionMenu"]
check("a yes / no box", gx.until(lambda: gx.hits["DisplayTwoOptionMenu"] > asked, "a", max_frames=300) or gx.hits["DisplayTwoOptionMenu"] >= 1)
gx.tick(20)
gx.press("a")  # YES
t = a_until_text(gx, "lance CASCADE")
check("\"<mon> lance CASCADE!\"", t is not None, t)
gx.snap("used")
check("the gate was asked", gx.hits["JohtoFieldMoveGate"] >= 1, gx.hits["JohtoFieldMoveGate"])
gx.press("a", after=10)  # the text ends: the overworld loop takes over and keeps pressing up
path = []
for _ in range(900):
    gx.tick()
    p = gx.pos()
    if not path or path[-1] != p:
        path.append(p)
    if p == summit and gx.r8("wWalkCounter") == 0:
        break
f.settle()
climb = [p for p in path if p[0] == x]
check("the climb goes up the column to the first water cell above the fall", gx.pos() == summit, f"{gx.pos()} path {climb}")
check("it passes every waterfall cell", [p[1] for p in climb if top <= p[1] <= bottom] == list(range(bottom, top - 1, -1)), climb)
flag = gx.pb.memory[gx.addr("wSpritePlayerStateData2End") - 1]
check("the climb flag is cleared at the top", flag == 0, flag)
check("still surfing", gx.r8("wWalkBikeSurfState") == 2)
gx.snap("summit")

# ---------------------------------------------------------------- the player stays in control, and can go back down? (a fall blocks the way back too)
f.press("down", 40)
f.settle()
check("no way back down without using the move again", gx.pos() == summit, gx.pos())

# ---------------------------------------------------------------- the party menu
f.appear(NAME, CONST, foot, facing="up", surf=True)
words = submenu_words(gx)
check("region 1: the submenu of the Pokemon lists CASCADE", words == ["CASCADE"], words)
gx.snap("menu_cascade")  # (the submenu)
gx.menu_select(0)
gx.press("a")
t = a_until_text(gx, "lance CASCADE")
check("menu: \"<mon> lance CASCADE!\"", t is not None, t)
gx.press("a", after=10)
for _ in range(900):
    gx.tick()
    if gx.pos() == summit and gx.r8("wWalkCounter") == 0:
        break
f.settle()
check("menu: the same climb", gx.pos() == summit, gx.pos())

# ---------------------------------------------------------------- the menu entry away from a fall: refused politely
f.appear(NAME, CONST, (x, summit[1] - 2), facing="up", surf=True)
words = submenu_words(gx)
gx.menu_select(0)
gx.press("a")
t = a_until_text(gx, "Impossible")
check("menu entry away from a fall: \"Impossible d'utiliser ça ici\"", t is not None, t)
gx.settle()
check("nothing moved", gx.pos() == (x, summit[1] - 2), gx.pos())

gx.close()
print("RESULT", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
