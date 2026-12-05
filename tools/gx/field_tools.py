"""Helpers of the 12.2b tests (tools/gx/tests/johto/b122b_*.py, docs/johto-field-moves.md): Crystal's rule for a slide on ice as
the reference, and the moves the tests share (appear on a cell of a converted map, hold a direction until the player settles).

Everything is on the DEBUG ROM, region 1. Crystal's collision classes come from the pokecrystal clone through
`t1_tools.Reference.cell_class` (the class of every cell of a map), so the reference never reads the game's own tables."""
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from crystal_import.collision import Permissions  # noqa: E402
from crystal_import.t1 import normal_class  # noqa: E402
from region_tools import JOHTO, Region  # noqa: E402
from t1_tools import Reference  # noqa: E402

CRYSTAL = pathlib.Path(os.environ.get("CRYSTAL_DIR", "~/wd/pokecrystal")).expanduser()
ICE = (0x23, 0x2B)
PIT = (0x60, 0x68)
WATER = (0x29, 0x21)
WATERFALL = (0x33, 0x3B)
WHIRLPOOL = (0x24, 0x2C)
STEP = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}


class Field:
    """A running game on the converted maps plus Crystal's classes of the map the player is on."""

    def __init__(self, gx):
        self.gx = gx
        self.reg = Region(gx)
        self.ref = Reference()
        self.crystal = self.ref.crystal
        self.perms = Permissions(self.crystal)
        self._cls = {}
        self.name = None

    # ------------------------------------------------------------------------------------------ setup
    def boot(self):
        self.reg.boot()
        assert self.reg.enter_johto()
        self.gx.w8("wStatusFlags5", self.gx.r8("wStatusFlags5") & ~0x80)

    def classes(self, name):
        """{(x, y): COLL_*} of the map (Crystal's own data)."""
        if name not in self._cls:
            self._cls[name] = self.ref.cell_class(name)
        return self._cls[name]

    def passable(self, name, cell):
        v = self.classes(name).get(cell)
        return v is not None and self.perms.passable(normal_class(self.crystal, v))

    def appear(self, name, const, cell, warp=0, facing=None, surf=False):
        """Warp to the map and stand on `cell` (the arrival cell of `warp` is rewritten in the ROM image first)."""
        gx, reg = self.gx, self.reg
        reg.set_arrival(name, cell[0], cell[1], warp=warp, const=const)
        if gx.cur_map() == gx.const(const):
            reg.goto(gx.const("NEW_BARK_TOWN"), 0)
        assert reg.goto(gx.const(const), warp), f"could not warp to {const}"
        self.name = name
        gx.settle(stable=20)
        self.settle()
        # no wild encounter during the case: Random adds rDIV, so any timing change of the ROM (a moved routine, P2) would
        # otherwise start a battle at another step and freeze the slide
        gx.w8("wNumberOfNoRandomBattleStepsLeft", 255)
        gx.w8("wStatusFlags2", gx.r8("wStatusFlags2") | (1 << gx.const("BIT_WILD_ENCOUNTER_COOLDOWN")))
        if surf:
            self.start_surf()
        if facing:
            self.face(facing)
        return gx.pos()

    def start_surf(self):
        gx = self.gx
        gx.w8("wWalkBikeSurfState", 2)
        gx.call("LoadSurfingPlayerSpriteGraphics")

    def face(self, direction):
        """Turn the player without moving (a tap on a blocked side is not guaranteed: write the facing)."""
        gx = self.gx
        facing = {"down": 0, "up": 4, "left": 8, "right": 12}[direction]
        gx.w8("wSpritePlayerStateData1FacingDirection", facing)

    # ------------------------------------------------------------------------------------------ motion
    def settle(self, stable=6, max_ticks=600):
        gx = self.gx
        last, same = None, 0
        for _ in range(max_ticks):
            gx.tick()
            cur = (gx.pos(), gx.r8("wWalkCounter"), gx.cur_map(), gx.pb.memory[0xFF42], gx.pb.memory[0xFF43])
            same = same + 1 if cur == last else 0
            last = cur
            if same >= stable:
                return True
        return False

    def press(self, direction, frames=8):
        """Hold a direction for a few frames (one step starts), release it, return."""
        gx = self.gx
        gx.pb.button_press(direction)
        gx.tick(frames)
        gx.pb.button_release(direction)

    def path_after(self, direction, hold=8, max_ticks=1200):
        """Press `direction` once, release, then follow the player's cell until he stops: the list of cells he stood on."""
        gx = self.gx
        cells = [gx.pos()]
        gx.pb.button_press(direction)
        gx.tick(hold)
        gx.pb.button_release(direction)
        quiet = 0
        for _ in range(max_ticks):
            gx.tick()
            p = gx.pos()
            if p != cells[-1]:
                cells.append(p)
                quiet = 0
            elif gx.r8("wWalkCounter") == 0:
                quiet += 1
                if quiet >= 30:
                    break
        return cells

    # ------------------------------------------------------------------------------------------ Crystal's slide
    def slide_end(self, name, start, direction, blocked=()):
        """The cell where Crystal's rule stops a player who presses `direction` on `start`: he steps onto the next cell if it is
        walkable, and while the cell he stands on is ice he goes on in the same direction (`CheckStandingOnIce`) until the next cell
        is not walkable. Returns the list of cells (start included)."""
        dx, dy = STEP[direction]
        cls = self.classes(name)
        pos = start
        cells = [pos]
        nxt = (pos[0] + dx, pos[1] + dy)
        if not self.passable(name, nxt) or nxt in blocked:
            return cells
        pos = nxt
        cells.append(pos)
        while (cls[pos] & 0xFF) in ICE:
            nxt = (pos[0] + dx, pos[1] + dy)
            if not self.passable(name, nxt) or nxt in blocked:
                break
            pos = nxt
            cells.append(pos)
        return cells

    def object_cells(self, name):
        """(balls, others): the cells of the objects a converted map starts with (data/maps/johto/r1/<Map>.asm). An item ball is
        there until it is picked up, so it blocks a slide whether or not it is on screen yet; the others (boulders whose event may hide
        them) are left to the cases that keep away from them."""
        import re
        src = (pathlib.Path(__file__).resolve().parents[2] / f"data/maps/johto/r1/{name}.asm").read_text()
        balls, others = set(), set()
        for x, y, kind in re.findall(r"johto_object_event\s+(\d+),\s+(\d+),.*?(OBJECTTYPE_\w+)", src):
            (balls if kind == "OBJECTTYPE_ITEMBALL" else others).add((int(x), int(y)))
        return balls, others

    def find_cells(self, name, classes):
        return sorted(c for c, v in self.classes(name).items() if (v & 0xFF) in classes)


# ---------------------------------------------------------------------------------------------- party menu and texts
FIELD_WORDS = ["COUPE", "VOL", "SURF", "FORCE", "FLASH", "TUNNEL", "TELEPORT", "E-COQUE", "CASCADE", "SIPHON"]


def submenu_words(gx, slot=0):
    """Open START > POKéMON > party mon `slot`: the field moves of its submenu (top to bottom). The submenu stays open."""
    gx.watch("HandleMenuInput")
    gx.start_menu("POKéMON")
    gx.until(lambda: "Sélectionnez" in gx.screen_text(0, 14), None, max_frames=900)
    gx.tick(20)
    gx.menu_select(slot)
    gx.press("a")
    gx.until_called("HandleMenuInput", None, max_frames=300)
    gx.tick(20)
    import re
    words = []
    for r in range(18):
        for w in re.findall(r"[A-Z\-]+", gx.screen_text(8, r, 12)):
            if w in FIELD_WORDS:
                words.append(w)
    return words


def close_menus(gx):
    gx.press("b", after=20)
    gx.press("b", after=30)
    gx.settle()


def box_text(gx):
    """The two text lines of the dialogue box on screen."""
    return (gx.screen_text(1, 14, 18).rstrip() + " " + gx.screen_text(1, 16, 18).rstrip()).strip()


def give_party_moves(gx, moves, slot=0):
    """Overwrite the moves of a party Pokemon (9-bit ids allowed)."""
    from moves16_tools import Moves16
    Moves16(gx).set_party_moves(slot, [gx.const(m) if isinstance(m, str) else m for m in moves])


def a_until_text(gx, needle, presses=12):
    """Press A until the dialogue box shows `needle`; the box text, or None."""
    for _ in range(presses):
        gx.tick(30)
        t = box_text(gx)
        if needle in t:
            return t
        gx.press("a", after=10)
    return None
