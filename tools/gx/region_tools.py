"""Helpers of the region tests (tools/gx/tests/johto/b121_*.py, Lot 12.1, docs/regions.md), on the DEBUG ROM.

Region 1 (Johto) maps of the debug ROM: New Bark Town (a town, connected to itself west and east), Elm's lab and the
player's house (indoor). `region_tools.Region(gx)` wraps the harness with the moves the tests share. Nothing here touches
the game's code: it writes the same RAM a script or a warp tile would.
"""
KANTO, JOHTO = 0, 1
Z_FLAG, C_FLAG = 0x80, 0x10


class Region:
    def __init__(self, gx):
        self.gx = gx
        C = self.C = gx.const
        self.NEW_BARK, self.LAB = C("NEW_BARK_TOWN"), C("ELMS_HOUSE")  # (12.4: Elm's lab runs a scene on arrival; its neighbour house has no scene and no fly warp)
        self.HOUSE1, self.HOUSE2 = C("PLAYERS_HOUSE_1F"), C("PLAYERS_HOUSE_2F")
        self.HUB = C("ROUTE_22_GATE")
        self.PALLET = C("PALLET_TOWN")
        self.BIT_WARP = C("BIT_WARP_FROM_CUR_SCRIPT")
        self.NUM_R1 = C("NUM_R1_MAPS")
        self.NO_KANTO_MAP = C("NO_KANTO_MAP")
        self.ENV = {n: C("R1_ENV_" + n) for n in ("TOWN", "ROUTE", "INDOOR", "CAVE", "GATE", "DUNGEON")}

    # ------------------------------------------------------------------------------------------ moves
    def boot(self):
        gx = self.gx
        gx.boot_debug()
        _map_tiles = gx.map_tiles  # a Johto (T1) map holds VRAM numbers: the bank bit is not part of the tile the engine tests
        gx.map_tiles = lambda: {c: t & 0x7F for c, t in _map_tiles().items()}
        gx.set_rtc(1, 12, 0)  # noon: no dusk tint
        gx.tick(30)
        gx.encounters = False

    def goto(self, map_id, warp, region=None):
        """Appear on a warp of a map (a script warp). `region` is written first: only for an id of the CURRENT region
        (the byte changes inside a warp, never before it, or the old map's script runs from the wrong tables)."""
        gx = self.gx
        if region is not None:
            gx.w8("wCurRegion", region)
        gx.w8("hWarpDestinationMap", map_id)
        gx.w8("wDestinationWarpID", warp)
        gx.set_bit("wStatusFlags3", self.BIT_WARP)
        gx.wait_until(lambda: not gx.r8("wStatusFlags3") & 1 << self.BIT_WARP, 900)
        done = gx.wait_until(lambda: gx.cur_map() == map_id, 900)
        gx.wait_ready(extra=40)
        gx.tick(60)
        return done

    def enter_johto(self):
        """From a Kanto map: the gateway of the Route 22 hub's east door (Route 26), then a script warp to New Bark Town."""
        gx = self.gx
        gx.w8("hWarpDestinationMap", self.C("GATEWAY"))
        gx.w8("wDestinationWarpID", self.C("GATEWAY_TO_ROUTE_26"))
        gx.set_bit("wStatusFlags3", self.BIT_WARP)
        done = gx.wait_until(lambda: gx.r8("wCurRegion") == JOHTO and gx.cur_map() == self.C("ROUTE_26"), 900)
        gx.wait_ready(extra=40)
        gx.tick(60)
        return done and self.goto(self.NEW_BARK, 0)

    def leave_johto(self):
        """From Route 26: walk onto the door that leads back to the Route 22 hub (region 0)."""
        gx = self.gx
        self.goto(self.C("ROUTE_26"), 0)
        gx.walk_to(7, 6)
        gx.step("up")
        return self.wait_state(KANTO, self.HUB)

    def state(self):
        gx = self.gx
        return gx.r8("wCurRegion"), gx.cur_map(), gx.pos()

    def wait_state(self, region, map_id, frames=1800):
        gx = self.gx
        ok = gx.wait_until(lambda: gx.r8("wCurRegion") == region and gx.cur_map() == map_id, frames)
        gx.wait_ready(extra=40)
        gx.settle(stable=20)
        return ok

    # ------------------------------------------------------------------------------------------ ROM
    def rom_byte(self, label, off=0):
        bank, addr = self.gx.sym[label]
        return self.gx.pb.memory[bank, addr + off]

    def set_rom_byte(self, label, off, val):
        """Rewrite a byte of the ROM image (PyBoy lets a test do it): a map's environment, for the maps the debug ROM has."""
        bank, addr = self.gx.sym[label]
        self.gx.pb.memory[bank, addr + off] = val

    def set_arrival(self, map_label, x, y, warp=0, const=None):
        """Rewrite the cell a script warp to a converted map arrives on, in the ROM image. Two copies hold it: the warp_event entry (y, x, ...,
        what the map's own door checks read) and the arrival table that follows the objects (4 B a warp: the block pointer, y, x; what
        LoadDestinationWarpPosition reads, docs/johto-map-header-v2.md O1). A test can then appear anywhere (the 12.2 debug maps had an
        arrival cell next to every connection; the real ones have the doors of Crystal). `const` is the map's constant (ROUTE_32): it
        gives the width the block pointer needs."""
        gx = self.gx
        bank, addr = gx.sym[f"{map_label}_Object"]
        mem = gx.pb.memory
        nw = mem[bank, addr + 1]
        mem[bank, addr + 2 + 4 * warp] = y
        mem[bank, addr + 2 + 4 * warp + 1] = x
        n_obj = mem[bank, addr + 3 + 4 * nw]
        table = addr + 4 + 4 * nw + 6 * n_obj + 4 * warp
        width = gx.const(const + "_WIDTH")
        ptr = gx.addr("wOverworldMap") + 7 + width + (width + 6) * (y >> 1) + (x >> 1)
        mem[bank, table], mem[bank, table + 1] = ptr & 0xFF, ptr >> 8
        mem[bank, table + 2], mem[bank, table + 3] = y, x

    def attr(self, map_id, byte):
        return self.rom_byte("Region1MapAttributes", map_id * 4 + byte)

    def set_environment(self, map_id, env):
        old = self.attr(map_id, 0)
        self.set_rom_byte("Region1MapAttributes", map_id * 4, old & ~7 | env)
        return old

    def call(self, label, **regs):
        """Run a ROM routine in place (gx.call): the registers on exit."""
        return self.gx.call(label, regs=regs or None)
