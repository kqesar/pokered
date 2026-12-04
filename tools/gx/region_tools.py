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
        self.NEW_BARK, self.LAB = C("NEW_BARK_TOWN"), C("ELMS_LAB")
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
        """From a Kanto map: a script warp to the first gateway (New Bark Town, its west edge)."""
        gx = self.gx
        gx.w8("hWarpDestinationMap", self.C("GATEWAY"))
        gx.w8("wDestinationWarpID", self.C("GATEWAY_TO_NEW_BARK"))
        gx.set_bit("wStatusFlags3", self.BIT_WARP)
        done = gx.wait_until(lambda: gx.r8("wCurRegion") == JOHTO and gx.cur_map() == self.NEW_BARK, 900)
        gx.wait_ready(extra=40)
        gx.tick(60)
        return done

    def leave_johto(self):
        """From New Bark Town: walk onto the gateway warps of its west edge, back to the Route 22 hub (region 0)."""
        gx = self.gx
        gx.walk_to(1, 8)
        gx.step("left")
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

    def attr(self, map_id, byte):
        return self.rom_byte("Region1MapAttributes", map_id * 4 + byte)

    def set_environment(self, map_id, env):
        old = self.attr(map_id, 0)
        self.set_rom_byte("Region1MapAttributes", map_id * 4, old & ~7 | env)
        return old

    def call(self, label, **regs):
        """Run a ROM routine in place (gx.call): the registers on exit."""
        return self.gx.call(label, regs=regs or None)
