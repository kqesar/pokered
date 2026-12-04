"""Helpers shared by the hatching tests of tools/gx/tests/breeding/b67_*.py (B6.7, docs/breeding.md):

  - add_egg: a real egg in the party, made by `CreateEgg` from a Ditto and a mother kept in the slots;
  - expected_hatch: what the egg's struct must become, written again in Python from the egg's own bytes
    and the base stats of the ROM (nothing is read back from the code under test);
  - walk: real steps on Pallet Town with the step counter checked;
  - Hatch: drives the scene (texts, the nickname question, the naming screen) and records what it did."""
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import breeding_tools as B
import nature_tools as N
from harness import PROMPT

HATCH_HAPPINESS = 120
EGG_LEVEL = 5


def party_names(gx):
    n = gx.r8("wPartyCount")
    return [gx.r8("wPartySpecies", i) for i in range(n)]


def nick(gx, slot):
    """The nickname of a party mon as a string of letters (the game's codes 0x80+ for A-Z)."""
    raw = bytes(gx.mem(gx.addr("wPartyMonNicks") + slot * 11 + i) for i in range(11))
    return decode(raw)


def decode(raw):
    out = ""
    for b in raw:
        if b == 0x50:
            break
        out += chr(b - 0x80 + 65) if 0x80 <= b <= 0x99 else {0xE3: "-", 0x7F: " "}.get(b, f"<{b:02x}>")
    return out


def add_egg(gx, mother, cycles=None, dvs=(0x00, 0x00)):
    """Appends a real egg of `mother`'s lowest stage to the party (the party must have room);
    returns its slot. The parents are a Ditto and `mother`, so the mother is `mother` whatever its DVs."""
    slot = gx.r8("wPartyCount")
    assert slot < 6
    B.clear_slots(gx)
    B.put_slot(gx, 1, mother, dvs=dvs, otid=0x1111)
    B.put_slot(gx, 2, "DITTO", dvs=(0, 0), otid=0x2222)
    gx.call("CreateEgg")
    B.clear_slots(gx)
    assert gx.r8("wPartyCount") == slot + 1 and gx.r8("wPartySpecies", slot) == gx.const("EGG")
    if cycles is not None:
        gx.set_mem(gx.addr("wPartyMon1") + slot * 44 + gx.const("MON_HAPPINESS"), cycles)
    return slot


def struct(gx, slot):
    return B.party_mon(gx, slot)


def set_dvs(gx, slot, dvs):
    """Gives the egg these DVs and the stats that go with them (what CreateEgg did for its own DVs)."""
    c = gx.const
    base = gx.addr("wPartyMon1") + slot * 44
    gx.set_mem(base + c("MON_DVS"), dvs[0])
    gx.set_mem(base + c("MON_DVS") + 1, dvs[1])


def stat(base, dv, level, hp=False):
    v = (base + dv) * 2 * level // 100
    return v + level + 10 if hp else v + 5


def expected_hatch(rom, egg):
    """The struct a hatched egg must have: the egg's bytes, with the stats recalculated from its DVs at its level
    (no stat experience), full HP, no status, happiness 120. Returns bytes."""
    c = rom.c
    out = bytearray(egg)
    sp = egg[c("MON_SPECIES")]
    lvl = egg[c("MON_LEVEL")]
    d = egg[c("MON_DVS"):c("MON_DVS") + 2]
    atk, df, spd, spc = d[0] >> 4, d[0] & 15, d[1] >> 4, d[1] & 15
    hp_dv = (atk & 1) << 3 | (df & 1) << 2 | (spd & 1) << 1 | (spc & 1)
    b = rom.base_stats(sp)
    nat = egg[c("MON_NATURE")]  # B7.4: the egg's nature (kept by the hatchling) applies to its stats
    vals = [stat(b[0], hp_dv, lvl, True)] + [N.apply_nature(stat(b[1 + i], dv, lvl), nat, i) for i, dv in enumerate((atk, df, spd, spc))]
    vals.append(N.apply_nature(stat(b[4], spc, lvl), nat, 4))
    o = c("MON_MAXHP")
    for i, v in enumerate(vals[:5]):
        out[o + 2 * i], out[o + 2 * i + 1] = v >> 8, v & 255
    out[c("MON_HP")], out[c("MON_HP") + 1] = vals[0] >> 8, vals[0] & 255
    out[c("MON_STATUS")] = 0
    out[c("MON_HAPPINESS")] = HATCH_HAPPINESS
    return bytes(out), vals[0]


def phase(gx):
    return gx.r8("wHappinessStepCount")


def steps_to_boundary(p):
    """Steps until wHappinessStepCount reaches $80 again (the counter is p now)."""
    n = (0x80 - p) % 256
    return n or 256


class Hatch:
    """Watches the scene: HatchOne called (per egg), the sounds played, the nickname question and
    the naming screen. start() before the step that hatches; run(answer) plays it to the end."""

    def __init__(self, gx):
        self.gx = gx
        gx.watch("HatchOne", "HandleMenuInput", "DisplayNamingScreen", "PlayDefaultMusic")
        self.sounds = []      # every PlaySound (SFX and the stop-all-music id)
        self.music = []       # every PlayMusic
        self.cries = []       # the species of every PlayCry
        self.cries_hi = []    # and the high byte it was called with (wCurSpeciesHi, 11.4 b)
        self.log = []         # (frame, kind, value)
        for label, store, kind in (("PlaySound", self.sounds, "sound"), ("PlayMusic", self.music, "music"), ("PlayCry", self.cries, "cry")):
            bank, addr = gx.sym[label]

            def hook(_, store=store, kind=kind):
                v = gx.pb.register_file.A
                store.append(v)
                if kind == "cry":
                    self.cries_hi.append(gx.r8("wCurSpeciesHi"))
                self.log.append((gx._frame, kind, v))
            gx.pb.hook_register(bank, addr, hook, None)
        self.scenes = gx.hits["HatchOne"]

    def started(self):
        return self.gx.hits["HatchOne"] > self.scenes

    def run(self, answers=("no",), name=None, max_frames=9000, on_frame=None, on_prompt=None, on_ask=None):
        """The scene of each egg, answering the nickname question with the next of `answers`
        ("no" or "yes"; with "yes" `name` is typed on the naming screen, a string of A-Z)."""
        gx = self.gx
        answers = list(answers)
        for _ in range(max_frames):
            if on_frame:
                on_frame()
            if gx.on_screen("surnom") and gx.on_screen("OUI") and gx.on_screen("NON"):
                gx.tick(10)
                if on_ask:
                    on_ask()
                a = answers.pop(0) if answers else "no"
                if a == "yes":
                    gx.press("a", after=40)
                    self.type_name(name or "X")
                else:
                    gx.press("down", after=6)
                    gx.press("a", after=20)
                continue
            if self.finished():
                return True
            if gx.hits[PROMPT] > gx._prompts_done:
                gx.tick(6)
                if on_prompt:
                    on_prompt()
                gx.press("a", after=0)
            gx.tick()
        return False

    def finished(self):
        gx = self.gx
        return self.started() and gx.r8("wUpdateSpritesEnabled") == 1 and gx.ready() and gx.r8("hWY") >= 0x90 and not gx.on_screen("surnom")

    def type_name(self, name):
        gx = self.gx
        # the naming screen: the letters are in a grid of 9 columns from A
        gx.until(lambda: gx.hits["DisplayNamingScreen"] > 0, button=None, max_frames=300)
        gx.tick(30)
        col = row = 0
        for ch in name:
            i = ord(ch) - 65
            r, c = divmod(i, 9)
            while row < r:
                gx.press("down", after=4)
                row += 1
            while row > r:
                gx.press("up", after=4)
                row -= 1
            while col < c:
                gx.press("right", after=4)
                col += 1
            while col > c:
                gx.press("left", after=4)
                col -= 1
            gx.press("a", after=6)
        gx.press("start", after=10)
        gx.press("a", after=30)



class Walker:
    """One step at a time on Pallet Town, left or right on the row in front of the house (x 4-6), with the number of tiles really walked counted
    from the position, frame by frame, independently of the game's own step counting. At 60 fps the harness's `step` can
    overshoot by a tile: the tests compare the game's counters with `tiles`. The overshooting step is still running when
    `hop` returns: call `stand` before poking the FPS option or the bike flag (poked mid-step, the bike flag at an odd
    walk counter makes the counter skip 0, the player walk off the map, and the game crash ~1300 frames later)."""

    def __init__(self, gx):
        self.gx = gx
        self.tiles = 0
        self.stuck = 0
        self.last = gx.pos()
        self.dir = "right"
        orig = gx.tick

        def tick(n=1):
            for _ in range(n):
                orig(1)
                rf = gx.pb.register_file
                assert 0xC000 <= rf.SP < 0xE000 or rf.SP >= 0xFF80, ("the game crashed: the stack pointer left WRAM", hex(rf.PC), hex(rf.SP), "frame", gx._frame)
                assert gx.r8("wWalkCounter") <= 16, ("the walk counter skipped 0 (a state poked mid-step?)", gx.r8("wWalkCounter"), "frame", gx._frame)
                p = gx.pos()
                if p != self.last:
                    self.tiles += 1
                    self.last = p
        gx.tick = tick

    def hop(self, settle=8):
        x, y = self.gx.pos()
        if x <= 4:
            self.dir = "right"
        elif x >= 6:
            self.dir = "left"
        before = self.tiles
        if not self.gx.step(self.dir):      # an NPC stands on that tile (they wander at random, and where they are depends on the frames the boot took): the other way
            self.dir = "left" if self.dir == "right" else "right"
            self.gx.step(self.dir)
        self.gx.tick(settle)
        self.stuck = 0 if self.tiles != before else self.stuck + 1
        if os.environ.get("GX_WALKER_TRACE"):
            print("hop", self.gx._frame, self.gx.pos(), self.tiles, self.stuck, flush=True)
        assert self.stuck < 30, ("the player does not move", self.gx.pos(), self.dir, hex(self.gx.r8("wStatusFlags5")), self.gx.r8("wJoyIgnore"),
                                 self.gx.r8("wFontLoaded"), self.gx.r8("wWalkBikeSurfState"), self.gx.r8("wIsInBattle"))

    def hop_until(self, done, tries=8, settle=1):
        """`hop` until done() is true: a step can be blocked (an NPC walked onto the tile in front of the player, they move at random), and
        the tests that start a scene with a step must not depend on where the NPCs are."""
        for _ in range(tries):
            self.hop(settle=settle)
            if done():
                return True
            self.dir = "left" if self.dir == "right" else "right"       # blocked: try the other way (hop keeps the direction on column 5)
        return done()

    def stand(self, frames=4):
        """Waits until the player stands (walk counter 0 for `frames` frames in a row): the overshooting step of `hop`
        at 60 fps starts the frame after `step` returns."""
        n = 0
        while n < frames:
            self.gx.tick()
            n = n + 1 if self.gx.r8("wWalkCounter") == 0 else 0
