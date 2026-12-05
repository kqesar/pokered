"""Lot 12.2b: the Whirlpool (docs/johto-field-moves.md), on Route 41's four whirlpools (class COLL_WHIRLPOOL, Crystal's own data):
  - a surfer cannot enter a whirlpool; the A press says what it is ("C'est un terrible siphon!") unless a party Pokemon knows SIPHON;
  - then it offers the move, YES removes the whirlpool (Crystal's WhirlpoolBlockPointers: block $07 becomes $36 on the Johto tileset)
    and the surfer can go through; the party menu has the entry too (region 1 only, 9-bit move WHIRLPOOL = $145);
  - the block is the map's own copy: leaving and coming back brings the whirlpool back (Crystal's maps reload from ROM);
  - the HM gate (`JohtoFieldMoveGate`, 12.5's hook) is asked by the A press; a buoy beside the whirlpool blocks a surfer too.
Needs ~/wd/pokecrystal ($CRYSTAL_DIR)."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX  # noqa: E402
from field_tools import CRYSTAL, WHIRLPOOL, Field, a_until_text, close_menus, give_party_moves, submenu_words  # noqa: E402

if not (CRYSTAL / "maps/NewBarkTown.blk").exists():
    print(f"SKIP: no pokecrystal clone at {CRYSTAL}")
    sys.exit(0)

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


gx = GX("b122b_whirlpool", feature="johto-field-moves")
f = Field(gx)
gx.boot_debug()
gx.set_rtc(1, 12, 0)
gx.tick(30)
gx.encounters = False
C = gx.const

# ---------------------------------------------------------------- Kanto: WHIRLPOOL is just a move
give_party_moves(gx, [C("WHIRLPOOL"), "TACKLE"])
words = submenu_words(gx)
check("Kanto: a Pokemon that knows WHIRLPOOL has no SIPHON entry", "SIPHON" not in words, words)
close_menus(gx)

_map_tiles = gx.map_tiles
gx.map_tiles = lambda: {c: t & 0x7F for c, t in _map_tiles().items()}
check("enter Johto", f.reg.enter_johto())
gx.give_machine("HM_WHIRLPOOL")  # Lot 16: Crystal's rule asks the HM as well as the badge
gx.w8("wJohtoBadges", 0xFF)  # the Glacier Badge: the gate (JohtoFieldMoveGate, GetFieldBadges) lets the move through; b122b_waterfall tests the gate

NAME, CONST = "Route41", "ROUTE_41"
cls = f.classes(NAME)
wp = f.find_cells(NAME, WHIRLPOOL)
check("Route 41 has 4 whirlpools", len(wp) == 4, wp)
above = [(x, y - 1) for x, y in wp]  # each whirlpool has water above it (the buoys are left and right)
check("water above every whirlpool", all((cls[c] & 0xFF) == 0x29 for c in above), [hex(cls[c]) for c in above])
x, y = wp[0]
gx.watch("DisplayTwoOptionMenu", "JohtoFieldMoveGate")

# ---------------------------------------------------------------- without the move
give_party_moves(gx, ["TACKLE"])
f.appear(NAME, CONST, (x, y - 1), facing="down", surf=True)
f.press("down", 40)
f.settle()
check("a surfer cannot enter a whirlpool", gx.pos() == (x, y - 1), gx.pos())
gx.press("a", after=10)
t = a_until_text(gx, "terrible")
check("A without the move: \"C'est un terrible siphon!\"", t is not None, t)
gx.snap("mighty")
gx.settle()

# ---------------------------------------------------------------- with the move: the prompt, the whirlpool goes
give_party_moves(gx, [C("WHIRLPOOL"), "TACKLE"])
gx.press("a", after=10)
t = a_until_text(gx, "Utiliser SIPHON")
check("A with SIPHON known: the prompt names the move", t is not None, t)
gx.snap("prompt")
asked = gx.hits["DisplayTwoOptionMenu"]
gx.until(lambda: gx.hits["DisplayTwoOptionMenu"] > asked, "a", max_frames=300)
gx.tick(20)
gx.press("a")  # YES
t = a_until_text(gx, "lance SIPHON")
check("\"<mon> lance SIPHON!\"", t is not None, t)
check("the gate was asked", gx.hits["JohtoFieldMoveGate"] >= 1, gx.hits["JohtoFieldMoveGate"])
gx.press("a", after=10)
gx.tick(60)
gx.snap("gone")
f.settle()
f.press("down", 8)
f.settle()
check("the whirlpool is gone: the surfer goes through", gx.pos() == (x, y), gx.pos())
x2, y2 = wp[1]
f.appear(NAME, CONST, (x, y - 1), facing="down", surf=True)
f.press("down", 40)
f.settle()
check("a new visit of the map: the whirlpool is back (the blocks come from ROM)", gx.pos() == (x, y - 1), gx.pos())

# ---------------------------------------------------------------- the party menu
f.appear(NAME, CONST, (x2, y2 - 1), facing="down", surf=True)
words = submenu_words(gx)
check("region 1: the submenu lists SIPHON", words == ["SIPHON"], words)
gx.snap("menu_siphon")
gx.menu_select(0)
gx.press("a")
t = a_until_text(gx, "lance SIPHON")
check("menu: \"<mon> lance SIPHON!\"", t is not None, t)
gx.press("a", after=10)
gx.tick(60)
f.settle()
f.press("down", 8)
f.settle()
check("menu: the whirlpool is gone", gx.pos() == (x2, y2), gx.pos())

# ---------------------------------------------------------------- the menu entry away from a whirlpool
f.appear(NAME, CONST, (x2, y2 - 3), facing="down", surf=True)
submenu_words(gx)
gx.menu_select(0)
gx.press("a")
t = a_until_text(gx, "Impossible")
check("menu entry away from a whirlpool: \"Impossible d'utiliser ça ici\"", t is not None, t)
gx.settle()
check("nothing moved", gx.pos() == (x2, y2 - 3), gx.pos())

# ---------------------------------------------------------------- a surfer stops at the buoys, not through them
f.appear(NAME, CONST, (x + 1, y - 1), facing="down", surf=True)  # right of the whirlpool's column: the cell below is a buoy
buoy = (x + 1, y)
check("the cell beside the whirlpool is a buoy (class 0x27)", (cls[buoy] & 0xFF) == 0x27, hex(cls[buoy]))
f.press("down", 40)
f.settle()
check("a buoy blocks a surfer", gx.pos() == (x + 1, y - 1), gx.pos())

gx.close()
print("RESULT", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
