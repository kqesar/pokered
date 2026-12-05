"""What the b123_* tests share (Lot 12.3): a debug ROM booted in Pallet Town (the script VM runs micro-scripts written in WRAM,
as in b105c_script_vm), `check` that counts failures, and the helpers to write a script, run it and read the var.

    s = VMSession("b123_data"); ... s.check(name, cond, detail) ...; s.done()
"""
import sys

import gxvm_tools as T
from harness import GX


class VMSession:
    def __init__(self, name, boot=True):
        self.gx = gx = GX(name, video=False)
        if boot:
            gx.boot_debug()
        gx.encounters = False
        self.ok = True
        self.C = gx.const
        self.SCR = gx.addr("wOverworldMap") + 1000  # a script in WRAM, past the blocks of any map
        self.TXT = self.SCR + 200
        self.MOV = self.SCR + 400
        self.EV = ["EVENT_GXVM_%d" % i for i in range(8)]

    def check(self, name, cond, detail=""):
        self.ok &= bool(cond)
        print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")

    def done(self):
        print("ALL OK" if self.ok else "SOME FAILED")
        self.gx.close()
        sys.exit(0 if self.ok else 1)

    def asm(self):
        return T.Asm(self.gx, self.SCR)

    def put(self, addr, data):
        for i, b in enumerate(data):
            self.gx.set_mem(addr + i, b)

    def flags(self):
        return self.gx.r8("wGXScriptFlags")

    def active(self):
        return bool(self.flags() & 1)

    def var(self):
        return self.gx.r8("wGXScriptVar")

    def clear_state(self):
        gx = self.gx
        for n in range(39):
            gx.w8("wGXScriptState", 0, n)
        for e in self.EV:
            gx.set_event(e, False)
        gx.w8("wJoyIgnore", 0)

    def start(self, a, bank=1):
        self.put(self.SCR, a.out + bytes(32))  # zeros after it: gxs_end
        self.gx.call("GXScriptBegin", regs={"A": bank, "HL": self.SCR})

    def finish(self, max_frames=1500):
        done = self.gx.until(lambda: not self.active(), max_frames=max_frames)
        self.gx.tick(10)
        return done

    def run(self, a, max_frames=1500):
        self.start(a)
        return self.finish(max_frames)

    def ev(self, name):
        return T.ev(self.gx, name)

    def on_screen(self, text):
        return self.gx.on_screen(text)

    def sram_johto(self, off, n=1):
        return self.gx.sram(1, self.C("GXJOHTO_PLAY") + off, n)

    def set_sram_johto(self, off, data):
        self.gx.set_sram(1, self.C("GXJOHTO_PLAY") + off, bytes(data))

    def init_johto_block(self):
        """A new game's Johto block: format byte 1, all else 0 (11.6 does this at New Game)."""
        self.gx.set_sram(1, self.C("GXJOHTO_PLAY"), bytes([1]) + bytes(255))

    def buf(self, label, n=12, off=0):
        a = self.gx.addr(label) + off
        return bytes(self.gx.mem(a + i) for i in range(n))

    # ------------------------------------------------------------------------------- the Johto debug maps
    def enter_johto(self):
        """From Pallet Town: the script warp to the gateway (the region byte only changes inside a warp)."""
        gx = self.gx
        gx.set_rtc(1, 12, 0)
        gx.tick(30)
        self.init_johto_block()
        gx.w8("hWarpDestinationMap", self.C("GATEWAY"))
        gx.w8("wDestinationWarpID", self.C("GATEWAY_TO_ROUTE_26"))
        gx.set_bit("wStatusFlags3", self.C("BIT_WARP_FROM_CUR_SCRIPT"))
        done = gx.wait_until(lambda: gx.r8("wCurRegion") == 1 and gx.cur_map() == self.C("ROUTE_26"), 900)
        gx.wait_ready(extra=40)
        gx.tick(60)
        return done

    def goto(self, map_name, warp=0):
        """A script warp inside region 1 to a map (by constant name) and warp (0-based arrival)."""
        gx = self.gx
        map_id = self.C(map_name)
        gx.w8("hWarpDestinationMap", map_id)
        gx.w8("wDestinationWarpID", warp)
        gx.set_bit("wStatusFlags3", self.C("BIT_WARP_FROM_CUR_SCRIPT"))
        gx.wait_until(lambda: not gx.r8("wStatusFlags3") & 1 << self.C("BIT_WARP_FROM_CUR_SCRIPT"), 900)
        done = gx.wait_until(lambda: gx.cur_map() == map_id and gx.r8("wJoyIgnore") == 0, 900)
        gx.wait_ready(extra=40)
        gx.tick(20)
        return done

    def sprite_xy(self, n):
        g = self.gx
        return (g.r8("wSpriteStateData2", n * 16 + 5) - 4, g.r8("wSpriteStateData2", n * 16 + 4) - 4)

    def obj_flags(self, n):
        return self.gx.r8("wSpriteStateData2", n * 16 + 10)

    def facing(self, n):
        return self.gx.r8("wSpriteStateData1", n * 16 + 9) >> 2

    def hold(self, objs):
        """These objects stand still: a walker that is ready to move is put back to waiting before each frame (as b105c does)."""
        gx = self.gx
        tick = gx.__class__.tick

        def held_tick(n=1):
            for _ in range(n):
                for o in objs:
                    if gx.r8("wSpriteStateData1", o * 16 + 1) == 1 and gx.r8("wSpriteStateData2", o * 16 + 6) >= 0xFE:
                        gx.w8("wSpriteStateData1", 2, o * 16 + 1)
                        gx.w8("wSpriteStateData2", 0xFF, o * 16 + 8)
                tick(gx, 1)

        gx.tick = held_tick

    def stand(self, x, y, face):
        """Walk to the cell and face a direction ('up', 'down', 'left', 'right') without moving off it."""
        gx = self.gx
        ok = gx.walk_to(x, y)
        gx.wait_ready()
        # a direction press would walk when the cell ahead is free: the facing is set where the game reads it
        gx.w8("wSpritePlayerStateData1FacingDirection", {"down": 0, "up": 4, "left": 8, "right": 12}[face])
        gx.tick(10)
        return ok and gx.pos() == (x, y)

    def press_a(self, until=None, frames=240):
        gx = self.gx
        gx.press("a", hold=8, after=4)
        if until is None:
            return True
        for _ in range(frames):
            if until():
                return True
            gx.tick()
        return False

    def finish_text(self, presses=40):
        gx = self.gx
        for _ in range(presses):
            if not self.active() and gx.ready():
                return True
            gx.press("a", hold=8, after=12)
        return not self.active() and gx.ready()

    def text_of(self, raw):
        """A string of the game's encoding up to its '@' ($50)."""
        cm = {}
        for k, v in T.charmap().items():  # the ASCII spelling wins over the Japanese one for the same byte
            if len(k) == 1 and (v not in cm or ord(k) < 128):
                cm[v] = k
        out = ""
        for x in raw:
            if x == 0x50:
                break
            out += cm.get(x, "?")
        return out
