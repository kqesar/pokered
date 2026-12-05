"""Lot 16a tests: the Johto League and what follows it (docs/johto-league.md), on the DEBUG ROM, on top of the 15c story session.

A League session starts in KANTO (region 0) with the debug party and badges, like the player who comes back from Johto, not in region 1 as
b14v_session.Session does:

    s = LeagueSession("b16a_league")              # debug boot, Kanto league beaten, no Johto badge yet
    s.johto_badges(0xFF)                          # the eight of Johto
    s.kanto_warp("INDIGO_PLATEAU_LOBBY", 0)       # a script warp to a Kanto map's warp (region 0)
    s.johto_warp("WILLS_ROOM", 0)                 # a gateway or script warp to a region-1 map
    s.stand_on(8, 1); s.gx.step("up")             # walk onto the League door
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from b15c_session import StorySession, fight_lose, fight_win, wait_send_out, enemy_party, party_hp, words, warp_cells, walk_safe  # noqa: F401,E402
from harness import GX  # noqa: E402
from region_tools import Region  # noqa: E402


class LeagueSession(StorySession):
    def __init__(self, name, debug=True):
        self.ok = True
        gx = self.gx = GX(name, feature="johto-league", debug=debug)
        gx.boot_debug()
        gx.set_rtc(1, 12, 0)
        gx.tick(30)
        gx.encounters = False
        self.C = gx.const
        _map_tiles = gx.map_tiles
        gx.map_tiles = lambda: {c: t & 0x7F for c, t in _map_tiles().items()}  # T1: the VRAM number, bank bit stripped
        self.region = Region(gx)
        self.bit_warp = self.C("BIT_WARP_FROM_CUR_SCRIPT")

    # ---------------------------------------------------------------------------------------------- state
    def johto_badges(self, bits=0xFF):
        self.gx.w8("wJohtoBadges", bits)

    def ev(self, name):
        return bool(self.gx.event(name))

    def set_ev(self, name, on=True):
        self.gx.set_event(name, on)

    # ---------------------------------------------------------------------------------------------- moving
    def kanto_warp(self, const, warp_id=0):
        """A script warp to a map of region 0 (the region byte is already 0 when the player stands in Kanto)."""
        gx = self.gx
        gx.w8("hWarpDestinationMap", self.C(const))
        gx.w8("wDestinationWarpID", warp_id)
        gx.set_bit("wStatusFlags3", self.bit_warp)
        gx.wait_until(lambda: not gx.r8("wStatusFlags3") & 1 << self.bit_warp, 900)
        gx.wait_until(lambda: gx.cur_map() == self.C(const) and gx.r8("wCurRegion") == 0, 900)
        gx.wait_ready(extra=40)
        gx.tick(60)

    def gateway(self, name):
        """A script warp to a gateway (GATEWAY_TO_<name>): the region changes inside the warp."""
        gx = self.gx
        gx.w8("hWarpDestinationMap", self.C("GATEWAY"))
        gx.w8("wDestinationWarpID", self.C("GATEWAY_TO_" + name))
        gx.set_bit("wStatusFlags3", self.bit_warp)
        gx.wait_until(lambda: not gx.r8("wStatusFlags3") & 1 << self.bit_warp, 900)
        gx.wait_ready(extra=40)
        gx.tick(90)

    def region_map(self):
        gx = self.gx
        return gx.r8("wCurRegion"), gx.cur_map()

    # ---------------------------------------------------------------------------------------------- what a player has
    def kanto_champion(self, giovanni_left=True, johto_badges=0xFF):
        """A player who beat the Kanto League and Giovanni's rematch, then the eight gyms of Johto."""
        gx = self.gx
        gx.w8("wObtainedBadges", 0xFF)
        gx.set_event("EVENT_BEAT_ELITE_FOUR")
        gx.set_event("EVENT_GIOVANNI_LEFT_GYM", giovanni_left)
        gx.set_event("EVENT_GOT_CHEN_LETTER", giovanni_left)  # (Lot 16: the east guard steps aside for Prof. Oak's letter)
        self.johto_badges(johto_badges)

    def door_entry(self):
        """(destination warp, destination map) of the lobby's League door as the map keeps it in WRAM (wWarpEntries, warp 3)."""
        gx = self.gx
        return gx.r8("wWarpEntries", 10), gx.r8("wWarpEntries", 11)

    def door_goes_to_johto(self):
        return self.door_entry() == (self.C("GATEWAY_TO_WILLS_ROOM"), self.C("GATEWAY"))

    def door_goes_to_kanto(self):
        return self.door_entry() == (0, self.C("LORELEIS_ROOM"))

    def plain(self, frames=900, gap=14):
        """A through the texts of a Kanto script (asm text boxes: the VM is not running, so `play` would not press); the distinct boxes seen."""
        seen, quiet = [], 0
        for _ in range(frames // gap):
            self.gx.tick(gap)
            b = self.boxes()
            if b:
                quiet = 0
                if not seen or seen[-1] != b:
                    seen.append(b)
                self.gx.press("a", hold=3, after=6)
            else:
                quiet += 1
                if quiet > 8:
                    break
        return seen

    def yesno(self, yes=True, frames=600):
        """Press A through the texts until the YES/NO box is up, answer it, A through the rest. Returns the texts seen."""
        gx = self.gx
        seen = []
        for _ in range(frames // 14):
            gx.tick(14)
            b = self.boxes()
            if b and (not seen or seen[-1] != b):
                seen.append(b)
            if self.on_screen("OUI") and self.on_screen("NON"):
                break
            gx.press("a", hold=3, after=6)
        if not yes:
            gx.press("down", hold=3, after=6)
        gx.press("a", hold=3, after=20)
        return seen + self.plain(400)

    def talk_hostess(self):
        """Stand under the woman who keeps the League's door and talk to her."""
        self.stand(5, 2, "up")
        self.gx.press("a", hold=3, after=30)

    def place_kanto(self, const, cell, warp_id=0):
        """Appear on `cell` of a Kanto map (a maze the harness cannot walk through): a first script warp learns the arrival block pointer, the
        second one runs with a hook on LoadDestinationWarpPosition that hands the game a warp row (block pointer, y, x) of that cell, the pointer
        computed from the first one's (the border of 3 blocks makes the stride width + 6). Same trick as post-game-battles/b104."""
        gx = self.gx
        self.kanto_warp(const, warp_id)
        p0 = gx.r8("wCurrentTileBlockMapViewPointer") | gx.r8("wCurrentTileBlockMapViewPointer", 1) << 8
        y0, x0, stride = gx.r8("wYCoord"), gx.r8("wXCoord"), gx.r8("wCurMapWidth") + 6
        x, y = cell
        ptr = p0 + ((y // 2) - (y0 // 2)) * stride + (x // 2) - (x0 // 2)
        rf = gx.pb.register_file
        scratch = gx.sym["wBuffer"][1]

        def hook(_):
            for k, v in enumerate((ptr & 0xFF, ptr >> 8, y, x)):
                gx.pb.memory[scratch + k] = v
            rf.HL = scratch - 4 * rf.A

        bank, addr = gx.sym["LoadDestinationWarpPosition"]
        gx.pb.hook_register(bank, addr, hook, None)
        try:
            gx.w8("hWarpDestinationMap", self.C(const))
            gx.w8("wDestinationWarpID", warp_id)
            gx.set_bit("wStatusFlags3", self.bit_warp)
            gx.wait_until(lambda: not gx.r8("wStatusFlags3") & 1 << self.bit_warp, 900)
            gx.wait_ready(extra=40)
            gx.tick(60)
        finally:
            gx.pb.hook_deregister(bank, addr)
        assert gx.pos() == cell, (gx.pos(), cell)
