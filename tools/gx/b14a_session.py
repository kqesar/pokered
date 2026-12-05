"""Lot 14a tests: a Kanto champion's way into Johto, played on the debug ROM (docs/johto-story-a.md).

    s = Story("b14a_x")          # a post-Giovanni Kanto save, the Route 22 hub's east door walked through: region 1, Route 26
    s.warp("NEW_BARK_TOWN", arrive=(16, 7))
    s.talk_through()             # A through the texts of the running script
    s.say_until("ORME")          # A until that word is on the screen, the screen lines seen on the way are kept in s.seen
"""
import pathlib

from b14v_session import Session  # noqa: F401  (the base: warp, stand, talk, finish, screen, set_scene)
from harness import GX
from region_tools import Region


class Story(Session):
    def __init__(self, name, via_hub=True, giovanni_left=True):
        self.ok = True
        self.giovanni_left = giovanni_left
        gx = self.gx = GX(name, feature="johto")
        gx.boot_debug()
        gx.set_rtc(1, 12, 0)
        gx.tick(30)
        gx.encounters = False
        self.C = gx.const
        _map_tiles = gx.map_tiles
        gx.map_tiles = lambda: {c: t & 0x7F for c, t in _map_tiles().items()}
        self.region = Region(gx)
        self.bit_warp = self.C("BIT_WARP_FROM_CUR_SCRIPT")
        self.seen = []
        self.kanto_champion()
        if via_hub is None:
            return  # a Kanto session
        if via_hub:
            self.through_the_hub()
        else:
            self.raw_warp(self.C("GATEWAY"), self.C("GATEWAY_TO_ROUTE_26"), gateway=True)
            self.check("region 1 entered", gx.r8("wCurRegion") == 1)

    # ---------------------------------------------------------------------------------------------- the Kanto save
    def kanto_champion(self):
        """What a player who beat the Kanto League and Giovanni's rematch has: the eight badges, the League, the gym left empty."""
        gx = self.gx
        gx.w8("wObtainedBadges", 0xFF)
        gx.set_event("EVENT_BEAT_ELITE_FOUR")
        gx.set_event("EVENT_GIOVANNI_LEFT_GYM", self.giovanni_left)
        gx.set_event("EVENT_GOT_CHEN_LETTER", self.giovanni_left)  # (Lot 16: the east guard steps aside for Prof. Oak's letter)

    def through_the_hub(self):
        """Walk through the hub's east door, the real way, and stand in Johto."""
        gx, C = self.gx, self.C
        self.region.goto(C("ROUTE_22_GATE"), 0)
        gx.walk_to(14, 6)
        gx.tick(30)
        gx.walk_to(16, 6)
        for _ in range(5):
            gx.step("right")
        gx.wait_until(lambda: gx.r8("wCurRegion") == 1, 900)
        gx.wait_ready(extra=40)
        gx.tick(30)
        self.check("through the hub's east door: region 1, Route 26", gx.r8("wCurRegion") == 1 and gx.cur_map() == C("ROUTE_26"),
                   (gx.r8("wCurRegion"), gx.cur_map()))

    # ---------------------------------------------------------------------------------------------- the script's texts
    def lines(self):
        return [self.gx.screen_text(0, r, 20).rstrip() for r in (14, 15, 16)]

    def talk_through(self, max_presses=80):
        """A through the texts until no script runs; every new text box is kept in self.seen (one string a box)."""
        for _ in range(max_presses):
            box = " ".join(l.strip() for l in self.lines() if l.strip())
            if box and (not self.seen or self.seen[-1] != box):
                self.seen.append(box)
            if not self.active() and self.gx.ready():
                return True
            self.gx.press("a", hold=3, after=22)
        return not self.active()

    def said(self, word):
        return any(word in box for box in self.seen)

    def say_until(self, word, max_presses=80):
        for _ in range(max_presses):
            box = " ".join(l.strip() for l in self.lines() if l.strip())
            if box and (not self.seen or self.seen[-1] != box):
                self.seen.append(box)
            if word in box:
                return True
            self.gx.press("a", hold=3, after=22)
        return False

    def party(self):
        """The species (16-bit words) of the party, from the structs: the list byte of a Johto species is not the species."""
        gx = self.gx
        S, HI = self.C("PARTYMON_STRUCT_LENGTH"), self.C("MON_SPECIES_HI")
        return [gx.r8("wPartyMon1", i * S) | gx.r8("wPartyMon1", i * S + HI) << 8 for i in range(gx.r8("wPartyCount"))]

    def event(self, name):
        return self.gx.event(name)

    # ---------------------------------------------------------------------------------------------- CONTINUE
    def save_and_continue(self, tag):
        """START > SAVE here, close the game, boot the save and CONTINUE (a new GX in self.gx). True when the overworld runs again."""
        gx = self.gx
        saved = gx.save_game()
        sav, rtc = gx.work / f"{tag}.sav", gx.work / f"{tag}.rtc"
        gx.stop_save(sav, rtc)
        gx.close()
        g = GX(f"{tag}_load", sav=sav, rtc=rtc, feature="johto")
        g.encounters = False
        g.boot_main_menu()
        cont = g.continue_game(max_frames=2400)
        g.settle(stable=20)
        g.tick(60)
        _map_tiles = g.map_tiles
        g.map_tiles = lambda: {c: t & 0x7F for c, t in _map_tiles().items()}
        self.gx = g
        self.region = Region(g)
        return saved and cont

    # ---------------------------------------------------------------------------------------------- battles
    def fight(self, max_presses=60):
        """A through the texts until a battle starts, win it (the enemy party is fainted), then record the texts that follow.
        The harness cannot win a second battle in one session: one fight a Story."""
        gx = self.gx
        for _ in range(max_presses):
            box = " ".join(l.strip() for l in self.lines() if l.strip())
            if box and (not self.seen or self.seen[-1] != box):
                self.seen.append(box)
            if gx.in_battle():
                break
            gx.press("a", hold=3, after=25)
        if not gx.in_battle():
            return False
        gx.a_until(lambda: gx.r8("wEnemyMonSpecies") != 0, 30, gap=20)
        gx.tick(60)
        gx.ko_enemy_party()
        gx.press("up", after=6)
        gx.press("left", after=6)
        ok = gx.a_until(lambda: not gx.in_battle(), 120, gap=20)
        return self.talk_through() and ok
