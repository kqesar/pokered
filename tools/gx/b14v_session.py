"""Lot 14v tests: a session on the real converted Johto maps (the commands of docs/script-vm.md "Lot 14v" in a scripted run).

    s = Session("b14v_menus")      # the debug ROM in region 1 (the gateway of Route 26), time 12:00, no encounters
    s.warp("GOLDENROD_DEPT_STORE_6F", arrive=(9, 2))
    s.talk(9, 2, "up")             # walk to a cell, face a direction, press A
    s.until_text("SODA")           # frames until the text is on screen
"""
import pathlib

from harness import GX
from region_tools import Region

REPO = pathlib.Path(__file__).resolve().parents[2]


class Session:
    def __init__(self, name):
        self.ok = True
        gx = self.gx = GX(name, feature="johto")
        gx.boot_debug()
        gx.set_rtc(1, 12, 0)
        gx.tick(30)
        gx.encounters = False
        self.C = gx.const
        _map_tiles = gx.map_tiles
        gx.map_tiles = lambda: {c: t & 0x7F for c, t in _map_tiles().items()}  # T1: the VRAM number, bank bit stripped
        self.region = Region(gx)
        self.bit_warp = self.C("BIT_WARP_FROM_CUR_SCRIPT")
        self.raw_warp(self.C("GATEWAY"), self.C("GATEWAY_TO_ROUTE_26"), gateway=True)
        self.check("region 1 entered", gx.r8("wCurRegion") == 1)

    # ---------------------------------------------------------------------------------------------- checks
    def check(self, name, cond, detail=""):
        self.ok &= bool(cond)
        print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")

    def done(self):
        self.gx.close()
        print("PASS" if self.ok else "FAIL")
        raise SystemExit(0 if self.ok else 1)

    # ---------------------------------------------------------------------------------------------- moving
    def raw_warp(self, m, warp_id=0, gateway=False):
        gx = self.gx
        gx.w8("hWarpDestinationMap", m)
        gx.w8("wDestinationWarpID", warp_id)
        gx.set_bit("wStatusFlags3", self.bit_warp)
        gx.wait_until(lambda: not gx.r8("wStatusFlags3") & 1 << self.bit_warp, 900)
        if not gateway:
            gx.wait_until(lambda: gx.cur_map() == m, 900)
        gx.wait_ready(extra=40)
        gx.tick(60)

    def warp(self, const, arrive=None, warp_id=0):
        """A script warp to a converted map; `arrive` = (x, y) puts the arrival cell of warp `warp_id` there first."""
        if arrive:
            label = "".join(w if any(ch.isdigit() for ch in w) else w.capitalize() for w in const.split("_"))
            self.region.set_arrival(label, arrive[0], arrive[1], warp_id, const)
        self.raw_warp(self.C(const), warp_id)

    def stand(self, x, y, face):
        gx = self.gx
        ok = gx.walk_to(x, y)
        gx.wait_ready()
        gx.w8("wSpritePlayerStateData1FacingDirection", {"down": 0, "up": 4, "left": 8, "right": 12}[face])
        gx.tick(10)
        return ok and gx.pos() == (x, y)

    def talk(self, x, y, face):
        ok = self.stand(x, y, face)
        self.gx.press("a", hold=3, after=30)
        self.gx.tick(30)
        return ok

    def set_scene(self, slot_const, scene):
        """The scene byte of a map's slot in the Johto block (11.6's play copy in SRAM bank 1), the format byte set."""
        gx = self.gx
        gx.set_sram(1, self.C("GXJOHTO_PLAY"), bytes([1]))
        gx.set_sram(1, self.C("GXJOHTO_PLAY") + 1 + self.C(slot_const), bytes([scene]))

    # ---------------------------------------------------------------------------------------------- script and screen
    def active(self):
        return bool(self.gx.r8("wGXScriptFlags") & 1 << self.C("GXS_ACTIVE"))

    def screen(self, rows=range(0, 18)):
        return " | ".join(self.gx.screen_text(0, r, 20).rstrip() for r in rows)

    def on_screen(self, text, rows=range(0, 18)):
        return text in self.screen(rows)

    def until_text(self, text, frames=300):
        for _ in range(frames):
            if self.on_screen(text):
                return True
            self.gx.tick(2)
        return False

    def press(self, key, n=1):
        for _ in range(n):
            self.gx.press(key, hold=3, after=14)

    def finish(self, max_presses=80):
        """A through the texts until no script runs."""
        for _ in range(max_presses):
            if not self.active() and self.gx.ready():
                return True
            self.gx.press("a", hold=3, after=20)
        return not self.active()

    # ---------------------------------------------------------------------------------------------- state
    def money(self):
        gx = self.gx
        return int("".join(f"{gx.r8('wPlayerMoney', i):02x}" for i in range(3)))

    def set_money(self, n):
        s = f"{n:06d}"
        for i in range(3):
            self.gx.w8("wPlayerMoney", int(s[2 * i:2 * i + 2], 16), i)

    def sprite_xy(self, n):
        g = self.gx
        return (g.r8("wSpriteStateData2", n * 16 + 5) - 4, g.r8("wSpriteStateData2", n * 16 + 4) - 4)

    def bag(self, item):
        gx = self.gx
        i = gx.bag_index(item)
        return 0 if i is None else gx.r8("wBagItems", 2 * i + 1)

    def snap(self, label):
        self.gx.snap(label)
