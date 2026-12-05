"""Lot 14b tests: story runs on the real converted maps (Goldenrod to Olivine), on top of the Lot 14v session.

    s = StorySession("b14b_yellow")
    s.warp("OLIVINE_LIGHTHOUSE_6F", arrive=(9, 12))
    boxes = s.talk_through(10, 9, "up")            # stand, face, A through the script; the distinct text boxes seen
    s.until_event("EVENT_JASMINE_RETURNED_TO_GYM")  # A through whatever runs until the event is set
    s2 = s.reload(sav, rtc)                         # CONTINUE from a save (stop_save), the same helpers on the new session
"""
import re

from b14v_session import Session
from region_tools import Region
from harness import GX


class StorySession(Session):
    BOX_ROWS = range(12, 17)

    def boxes(self):
        """The text of the box on screen (its lines joined), '' when no box is open."""
        rows = [self.gx.screen_text(1, r, 18).strip() for r in (14, 16)]
        if not self.on_screen("│", self.BOX_ROWS):
            return ""
        return " ".join(r.replace("▼", "").strip() for r in rows if r.strip("│ ")).strip()

    def play(self, frames=900, stop=None, gap=14, key="a"):
        """Press A through the running script, `gap` frames at a time; returns the distinct box texts in order. `stop()` ends it early."""
        seen = []
        quiet = 0
        for _ in range(frames // gap):
            self.gx.tick(gap)
            b = self.boxes()
            if b and (not seen or seen[-1] != b):
                seen.append(b)
            if stop and stop():
                break
            if self.active():
                quiet = 0
                self.gx.press(key, hold=3, after=6)
            else:
                quiet += 1
                if quiet > 6 and not stop:
                    break
        return seen

    def talk_through(self, x, y, face, frames=900, stop=None):
        """Walk to (x, y), face `face`, press A, and read the whole conversation."""
        self.stand(x, y, face)
        self.gx.press("a", hold=3, after=30)
        return self.play(frames, stop)

    def until_event(self, name, frames=1500):
        texts = self.play(frames, stop=lambda: self.gx.event(name) and not self.active())
        self.gx.tick(30)
        return texts

    def ev(self, name):
        return bool(self.gx.event(name))

    def obj_flags(self, n):
        return self.gx.r8("wSpriteStateData2", n * 16 + 10)

    def obj_hidden(self, n):
        """Object n (1-based): the hidden bit of its sprite state (the object pass sets it from the event flag)."""
        return bool(self.gx.r8("wSpriteStateData2", n * 16 + 0x0A) & 0x80)

    def wait_free(self, frames=900):
        """Until no script runs and the player is free. An A pressed on the frame a script ended talks to the follower ("MEWTWO te suit"),
        and a shop or a menu keeps its script running: B closes both, so the leftover of the test's own key presses never counts as a script's."""
        for i in range(frames // 10):
            if not self.active() and self.gx.ready():
                return True
            if i % 3 == 2 and (not self.active() or i > 10):
                self.gx.press("b", hold=3, after=6)
            else:
                self.gx.tick(10)
        return False

    # ---------------------------------------------------------------------------------------------- talk to everyone
    DIRS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
    OPPOSITE = {"up": "down", "down": "up", "left": "right", "right": "left"}

    def objects(self):
        """[(n, (x, y), type)] of the visible script objects of the map (type 0 script, 1 item ball, 2 trainer)."""
        out = []
        for n in range(1, 16):
            if self.gx.r8("wSpriteStateData1", n * 16) == 0:
                continue
            fl = self.obj_flags(n)
            if fl & 0x80:
                continue
            out.append((n, self.sprite_xy(n), (fl >> 4) & 3))
        return out

    def talk_to(self, n, frames=700, key="a"):
        """Walk next to object n (a neighbour cell, or two away over a counter), face it, press A, press A through the script.
        Returns (texts, problem): problem is None, or why the talk did not end (no free cell, still running, a battle, another map)."""
        for _ in range(4):  # a wandering NPC (14w: a random walk) may step away while the player walks up to him: look again
            texts, problem = self._talk_once(n, frames, key)
            if problem != "moved":
                return texts, problem
        return texts, "kept moving"

    def _talk_once(self, n, frames, key):
        gx = self.gx
        here = gx.cur_map()
        grid = gx._walk_grid()
        tiles = gx.map_tiles()
        x, y = self.sprite_xy(n)
        spots = []
        for face, (dx, dy) in self.DIRS.items():
            cx, cy = x - dx, y - dy  # the cell from which the object is in direction `face`
            if grid.get((cx, cy)):
                spots.append((cx, cy, face))
        for face, (dx, dy) in self.DIRS.items():  # over a counter
            cx, cy = x - 2 * dx, y - 2 * dy
            if grid.get((cx, cy)) and not grid.get((x - dx, y - dy)) and (x - dx, y - dy) in tiles:
                spots.append((cx, cy, face))
        for cx, cy, face in spots:
            if gx.cur_map() != here:
                return [], "left the map"
            if self.stand(cx, cy, face):
                if self.sprite_xy(n) != (x, y):
                    return [], "moved"
                gx.press("a", hold=3, after=30)
                texts = self.play(frames, key=key)
                if gx.in_battle():
                    return texts, "battle"
                if gx.cur_map() != here:
                    return texts, "left the map"
                if not self.wait_free():
                    return texts, "stuck"
                return texts, None
        return [], "no reachable cell"

    def reload(self, name):
        """Save here (START > SAVE), stop, boot the save and CONTINUE: a new session on the same helpers."""
        gx = self.gx
        self.wait_free()
        assert gx.save_game(), "SAVE failed"
        sav, rtc = gx.work / f"{name}.sav", gx.work / f"{name}.rtc"
        gx.stop_save(sav, rtc)
        gx.close()
        g = GX(f"{name}_load", sav=sav, rtc=rtc, feature="johto")
        g.encounters = False
        g.boot_main_menu()
        ok = g.continue_game(max_frames=2400)
        g.settle(stable=20)
        g.tick(120)
        _map_tiles = g.map_tiles
        g.map_tiles = lambda: {c: t & 0x7F for c, t in _map_tiles().items()}  # T1: the VRAM number, bank bit stripped (b14v_session)
        self.gx = g
        self.C = g.const
        self.region = Region(g)  # its ROM patches (arrival cells) go to the new emulator
        return ok


def words(boxes):
    """One string of every box seen, for `in` checks."""
    return " | ".join(boxes)


def normalise(text):
    return re.sub(r"\s+", " ", text)
