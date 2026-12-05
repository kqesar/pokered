"""B10.4: Giovanni leaves his gym for good once the player has won the rematch (docs/johto-engine-plan.md "10.4 as built").

The rematch (B8.5) used to leave him standing there. Now, once it is won: his end text, then a closing line (his son who went
west, without naming anyone), a fade, his object off, EVENT_GIOVANNI_LEFT_GYM set, the gym leaderless (his tile empty, no object
added: the room stays free for Jessie and James), the guide has a new line. A lost rematch changes nothing.
  debug ROM    the whole scene from the real map script: texts in order (nothing of the first speech, no badge nor TM), the
               fade after the last line and not before, the toggle and the event, the script back to 0, the player free,
               the tile free, the guide's line; he does not come back on later frames or after a menu save reloaded by the
               release ROM; a lost rematch leaves him standing (event clear, script 0)
  real 9.0     saves written by the 9.0 release ROM: one in the gym before any rematch, one after a rematch really won in 9.0
               (the save cannot tell: 9.0 sets no flag). CONTINUE here: he stands in the gym in both, talks, fights again; the
               second win makes him leave. That is the documented choice: no retroactive departure (nothing records the win)
  text         no Johto / Silver name in the visible text of the gym; every line fits (check_text, make check)
  ids          the event is the next free one after the last 9.0 event (b103b_stable_ids compares every 9.0 id)
Shots in ~/Images/pokemon-gx-tests/post-game-battles/, one contact sheet (x3, nearest)."""
import os
import pathlib
import re
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from PIL import Image
from harness import GX, REPO
import link_tools as L

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


FAREWELL = ["Tu m'as vaincu", "encore une fois.", "Je n'ai plus rien", "à prouver ici.", "Mon fils...", "Il est parti vers",
            "l'ouest. Il me", "ressemble trop.", "Je ne reviendrai", "pas. Sois digne", "de ton titre,", "NINTEN."]
END_TEXT = ["Tu es bien le", "meilleur dresseur", "que j'aie connu."]
GUIDE_LEFT = ["GIOVANNI a quitté", "JADIELLE pour de", "bon, il paraît!", "Cette ARENE n'a", "plus de CHAMPION.", "Elle est bien",
              "silencieuse..."]
FORBIDDEN = ("BADGE", "reçoit", "CT27", "Votre inventaire")
TMP = pathlib.Path(tempfile.mkdtemp(prefix="b104_", dir=os.environ.get("GX_WORKDIR")))
SHOTS = []


class Scene:
    """One Viridian Gym session: reading the text box, the Giovanni helpers."""

    def __init__(self, gx):
        self.gx = gx
        self.C = gx.const
        self.tog = self.C("TOGGLE_VIRIDIAN_GYM_GIOVANNI")
        self.seen = []        # (line, fade-outs so far, fade-ins so far)
        gx.watch("GBFadeOutToBlack", "GBFadeInFromBlack")

    def fades(self):
        return self.gx.hits["GBFadeOutToBlack"], self.gx.hits["GBFadeInFromBlack"]

    def hidden(self):
        g = self.gx
        return bool(g.r8("wToggleableObjectFlags", self.tog // 8) >> (self.tog % 8) & 1)

    def sprite1(self):
        g = self.gx
        # (visible: a loaded sprite whose image index is not $FF, the value of a hidden object)
        return (g.r8("wSpriteStateData1", 16) != 0 and g.r8("wSpriteStateData1", 16 + 2) != 0xFF,
                g.r8("wSpriteStateData2", 16 + 5) - 4, g.r8("wSpriteStateData2", 16 + 4) - 4)

    def sample(self, shot=None):
        g = self.gx
        for r in (14, 16):
            line = g.screen_text(1, r, 18).replace("▼", "").rstrip()
            if any(c.isalpha() for c in line) and "?" not in line and line not in [s[0] for s in self.seen]:
                self.seen.append((line, *self.fades()))
                if shot and line in shot:
                    g.tick(8)  # (the box is drawn a few frames after the tile map holds the line)
                    SHOTS.append(g.snap(shot[line]))

    def run(self, cond, max_frames=6000, press_every=0, shot=None):
        g = self.gx
        for i in range(max_frames):
            if cond():
                return True
            self.sample(shot)
            if press_every and i % press_every == press_every - 1:
                g.press("a", after=0)
            elif not press_every and g.hits["WaitForTextScrollButtonPress"] > g._prompts_done:
                g.tick(6)
                g.press("a", after=0)
            g.tick()
        return cond()

    def lines(self):
        """The lines read, a line still being printed (a prefix of a later one) dropped: the release ROM prints letter by letter."""
        texts = [s[0] for s in self.seen]
        return [t for i, t in enumerate(texts) if not any(u.startswith(t) and u != t for u in texts[i + 1:])]

    def farewell(self):
        """True if the closing line was shown whole and in order (the last line holds the player's name, then a full stop)."""
        l = self.lines()
        return FAREWELL[0] in l and l[l.index(FAREWELL[0]):][:len(FAREWELL) - 1] == FAREWELL[:-1] \
            and l[l.index(FAREWELL[0]) + len(FAREWELL) - 1].endswith(".")

    def talk(self, sprite):
        g = self.gx
        self.seen.clear()
        g.w8("wEnemyMonSpecies", 0)
        g.w8("hSpriteIndex", sprite)
        return g.call_async("DisplayTextID")

    def start_rematch(self):
        """Talk to him the way the player does: face him, press A. (Injecting DisplayTextID from a DelayFrame, as talk() does, leaves the
        overworld loop at an arbitrary point: the map script step that follows the text could run before the battle is started.)"""
        g = self.gx
        self.seen.clear()
        g.w8("wEnemyMonSpecies", 0)
        g.press("up", after=10)
        g.press("a", after=0)
        return self.run(g.in_battle)

    def win(self, shot=None):
        g = self.gx
        self.seen.clear()  # (a line already read, "NINTEN." of the challenge, would hide the same line of the closing text)
        g.a_until(lambda: g.r8("wEnemyMonSpecies") != 0, 30, gap=20)
        g.tick(60)
        for _ in range(3):
            g.ko_enemy_party()
            self.run(lambda: not g.in_battle(), max_frames=1200, press_every=20)
            if not g.in_battle():
                break
        # A through the end text, the farewell and the fade, until the player is free with the script finished
        self.run(lambda: g.ready() and g.r8("wViridianGymCurScript") == 0, max_frames=2500,
                 press_every=20, shot=shot)
        g.tick(60)

    def lose(self):
        g = self.gx
        g.a_until(lambda: g.r8("wEnemyMonSpecies") != 0, 30, gap=20)
        g.tick(60)
        for i in range(g.r8("wPartyCount")):
            g.w16("wPartyMon1HP", 0, i * 44)
        g.w16("wBattleMonHP", 0)
        start = g.cur_map()
        g.until(lambda: not g.in_battle() and g.cur_map() != start and g.ready(), max_frames=4000)
        g.settle()


def _door(g, leave):
    """Walk into the gym's door, from the town the game stands in (`leave`: the map to fly to first)."""
    g.fly_to(leave)
    x, y = g.warp_door(0, "VIRIDIAN_GYM", 1)
    g.walk_to(x, y)
    g.wait_ready(extra=60)
    assert g.cur_map() == g.const("VIRIDIAN_GYM"), g.cur_map()


def enter_gym(g, cell=(2, 2), leave="PALLET_TOWN"):
    """Enter the gym and stand on `cell` (next to Giovanni's spot (2, 1)), so that he is on the screen: the arrow tiles of the gym
    keep the harness from walking there. A first entry learns the block pointer of the door cell; the second one runs with a hook
    on LoadDestinationWarpPosition that hands the game a warp row (block pointer, y, x) of this cell, the pointer computed from the
    door's one (the border of 3 blocks makes the stride width + 6)."""
    _door(g, leave)
    p0 = g.r8("wCurrentTileBlockMapViewPointer") | g.r8("wCurrentTileBlockMapViewPointer", 1) << 8
    y0, x0, stride = g.r8("wYCoord"), g.r8("wXCoord"), g.r8("wCurMapWidth") + 6
    x, y = cell
    ptr = p0 + ((y // 2) - (y0 // 2)) * stride + (x // 2) - (x0 // 2)
    rf = g.pb.register_file
    scratch = g.sym["wBuffer"][1]

    def hook(_):
        for k, v in enumerate((ptr & 0xFF, ptr >> 8, y, x)):
            g.pb.memory[scratch + k] = v
        rf.HL = scratch - 4 * rf.A

    bank, addr = g.sym["LoadDestinationWarpPosition"]
    g.pb.hook_register(bank, addr, hook, None)
    try:
        _door(g, leave)
    finally:
        g.pb.hook_deregister(bank, addr)
    assert g.pos() == cell, (g.pos(), cell)


def gym_state(g, league=True):
    g.set_event("EVENT_BEAT_ELITE_FOUR", league)
    g.set_event("EVENT_BEAT_VIRIDIAN_GYM_GIOVANNI", True)
    g.set_event("EVENT_GOT_TM27", True)


# ================================================================================================ debug ROM
gx = GX("b104_giovanni_leaves")
gx.boot_debug()
gx.encounters = False
C = gx.const
S = Scene(gx)
tog = S.tog

# ---- ids: the event is appended after the last 9.0 event
check("EVENT_GIOVANNI_LEFT_GYM is the next one after EVENT_APPENDED_TOGGLES_INIT (the last of 9.0 and 10.3)",
      C("EVENT_GIOVANNI_LEFT_GYM") == C("EVENT_APPENDED_TOGGLES_INIT") + 1 and C("EVENT_GIOVANNI_LEFT_GYM") < C("NUM_EVENTS"),
      (C("EVENT_GIOVANNI_LEFT_GYM"), C("EVENT_APPENDED_TOGGLES_INIT"), C("NUM_EVENTS")))
check("the toggle is Giovanni's own, a 9.0 one (no new toggle)", tog < C("FIRST_APPENDED_TOGGLE"), tog)

# ---- the text: no region or rival name in the visible lines of the gym, and the lines are the ones tested here
text = (REPO / "text/ViridianGym.asm").read_text()
check("no Johto / Silver name in the visible text of the gym",
      not re.search(r"johto|silver|argent|sinnoh|kanto", text, re.I), "")

# ---- the scene
gym_state(gx)
gx.set_event("EVENT_GIOVANNI_LEFT_GYM", False)
gx.w8("wToggleableObjectFlags", gx.r8("wToggleableObjectFlags", tog // 8) | 1 << (tog % 8), tog // 8)
enter_gym(gx)
gx.tick(30)
nsprites = gx.r8("wNumSprites")
vis, sx, sy = S.sprite1()
check("before: he is back in the gym at (2, 1) (B8.5)", vis and (sx, sy) == (2, 1) and not S.hidden(), (vis, sx, sy))
SHOTS.append(gx.snap("scene0_before"))
badges = gx.r8("wObtainedBadges")
check("the rematch starts", S.start_rematch(), S.lines())
rematch_lines = S.lines()
S.win(shot={FAREWELL[0]: "scene2_farewell1", FAREWELL[4]: "scene3_farewell2", FAREWELL[8]: "scene4_farewell3"})
lines = S.lines()
# sampling takes the player's name in: <PLAYER> prints NINTEN
check("the end text, then the closing line in order", END_TEXT == lines[lines.index(END_TEXT[0]):][:3]
      and S.farewell() and lines.index(FAREWELL[0]) > lines.index(END_TEXT[2]) and lines[-1] == FAREWELL[-1], lines)
check("no badge nor TM text again, badges unchanged", not any(f in l for l in lines for f in FORBIDDEN)
      and gx.r8("wObtainedBadges") == badges, lines)
by_line = {l: (fo, fi) for l, fo, fi in S.seen}
base = by_line[END_TEXT[0]]
check("the fade-out comes after the last line, not before",
      all(by_line[l][0] == base[0] for l in FAREWELL) and gx.hits["GBFadeOutToBlack"] == base[0] + 1,
      (base, by_line[FAREWELL[-1]], S.fades()))
check("the fade-in follows the fade-out", gx.hits["GBFadeInFromBlack"] >= by_line[FAREWELL[-1]][1] + 1, S.fades())
vis, sx, sy = S.sprite1()
check("after: his toggle is off, the event set, his sprite gone",
      S.hidden() and gx.event("EVENT_GIOVANNI_LEFT_GYM") and not vis, (S.hidden(), gx.event("EVENT_GIOVANNI_LEFT_GYM"), vis))
check("after: default map script, the player free, no battle, no new object", gx.r8("wViridianGymCurScript") == 0
      and gx.r8("wCurMapScript") == 0 and gx.r8("wJoyIgnore") == 0 and gx.ready() and gx.r8("wNumSprites") == nsprites,
      (gx.r8("wViridianGymCurScript"), gx.r8("wJoyIgnore"), gx.r8("wNumSprites"), nsprites))
passable = gx._passable_tiles()
tiles = gx.map_tiles()
check("his spot and the tile he was talked from are free floor", tiles[(2, 1)] in passable and tiles[(2, 2)] in passable,
      (hex(tiles[(2, 1)]), hex(tiles[(2, 2)])))
SHOTS.append(gx.snap("scene5_gone"))
gx.tick(240)
vis, *_ = S.sprite1()
check("he does not come back on the next frames", S.hidden() and not vis, (S.hidden(), vis))
# the room has no object that could stand in the way of a later scene: the sprites in the table are the 11 of the map minus the
# hidden Giovanni and the picked-up ball that the ROM keeps on the map
objs = (REPO / "data/maps/objects/ViridianGym.asm").read_text()
# Lot 16: the pair of Jessie, James and Meowth (Lot 16a) is in the release too: 14 objects, the pair's three shown or hidden by the gym's own script
check("the map has its 11 objects and the pair's three (Lot 16a, in the release since Lot 16)",
      len(re.findall(r"^\s*object_event ", objs, re.M)) == 14, "")
# the guide
done = S.talk(10)
S.run(lambda: done() and gx.ready(), max_frames=1500, press_every=20, shot={GUIDE_LEFT[3]: "scene6_guide"})
check("the guide says he left for good", S.lines() == GUIDE_LEFT, S.lines())
gx.settle()

# ---- the other gym trainers and the plaque are untouched: the trainers were beaten by the first win (event range)
# ---- save with the menu, reload with the release ROM: he stays away
check("menu save", gx.save_game())
sav = bytearray(b"".join(gx.sram(b, 0xA000, 0x2000) for b in range(4)))
(TMP / "after.sav").write_bytes(sav)
gx.close()
rel = GX("b104_reload", debug=False, sav=TMP / "after.sav", video=False, workdir=TMP / "reload")
rel.encounters = False
try:
    R = Scene(rel)
    check("reload: CONTINUE reaches the gym", rel.continue_game() and rel.cur_map() == rel.const("VIRIDIAN_GYM"), rel.cur_map())
    rel.tick(180)
    vis, *_ = R.sprite1()
    check("reload: the event is kept, he stays away", rel.event("EVENT_GIOVANNI_LEFT_GYM") and R.hidden() and not vis,
          (rel.event("EVENT_GIOVANNI_LEFT_GYM"), R.hidden(), vis))
finally:
    rel.close()

# ---- a lost rematch changes nothing
gx = GX("b104_lost")
gx.boot_debug()
gx.encounters = False
S = Scene(gx)
gym_state(gx)
gx.w8("wToggleableObjectFlags", gx.r8("wToggleableObjectFlags", tog // 8) | 1 << (tog % 8), tog // 8)
enter_gym(gx)
gx.tick(30)
check("lost: the rematch starts", S.start_rematch(), S.lines())
S.lose()
check("lost: the event is clear and the gym script is back to 0", not gx.event("EVENT_GIOVANNI_LEFT_GYM")
      and gx.r8("wViridianGymCurScript") == 0, (gx.event("EVENT_GIOVANNI_LEFT_GYM"), gx.r8("wViridianGymCurScript")))
if gx.cur_map() != C("VIRIDIAN_GYM"):
    enter_gym(gx, leave="VIRIDIAN_CITY")
gx.tick(120)
vis, sx, sy = S.sprite1()
check("lost: back in the gym he still stands there, no farewell played", gx.cur_map() == C("VIRIDIAN_GYM") and vis
      and not gx.event("EVENT_GIOVANNI_LEFT_GYM") and gx.r8("wViridianGymCurScript") == 0, (gx.cur_map(), vis, gx.r8("wViridianGymCurScript")))
gx.close()

# ================================================================================================ real 9.0 saves
OLD = L.ref90_dir()
if OLD is None:
    print("SKIP the 9.0 saves: the gx-9.0 tag cannot be built here")
else:
    FIX = REPO / "tools/gx/tests/save-compat/fixtures"

    def make_90(name, won_rematch):
        """A save of the 9.0 release ROM standing at the door of the Viridian Gym, the League beaten, Giovanni back in it (9.0's
        ShowGiovanni), the rematch won in 9.0 or not."""
        g = GX(f"b104_90_{name}", debug=False, sav=FIX / "v4_gx80.sav", rtc=FIX / "v4_gx80.rtc", rom_dir=OLD,
               workdir=TMP / f"a_{name}", feature="post-game-battles", video=False)
        g.encounters = False
        assert g.continue_game(), "9.0 CONTINUE"
        g.settle(stable=20)
        gym_state(g)
        i = g.const("TOGGLE_VIRIDIAN_GYM_GIOVANNI")
        g.w8("wToggleableObjectFlags", g.r8("wToggleableObjectFlags", i // 8) | 1 << (i % 8), i // 8)
        enter_gym(g)
        g.tick(60)
        s = Scene(g)
        vis, sx, sy = s.sprite1()
        check(f"9.0 {name}: Giovanni stands in the gym (9.0 behaviour)", vis and (sx, sy) == (2, 1) and not s.hidden(), (vis, sx, sy))
        if won_rematch:
            check(f"9.0 {name}: the rematch starts", s.start_rematch(), s.lines())
            g.a_until(lambda: g.r8("wEnemyMonSpecies") != 0, 30, gap=20)
            g.tick(60)
            for _ in range(3):
                g.ko_enemy_party()
                s.run(lambda: not g.in_battle(), max_frames=1200, press_every=20)
                if not g.in_battle():
                    break
            s.run(g.ready, max_frames=1500, press_every=20)
            check(f"9.0 {name}: the rematch is won, he stays (9.0)", not g.in_battle() and not s.hidden(), s.lines())
            g.settle()
        assert g.save_game(), "9.0 save"
        sav, rtc = TMP / f"{name}.sav", TMP / f"{name}.rtc"
        g.stop_save(sav, rtc)
        g.close()
        return sav, rtc

    for name, won in (("before", False), ("after", True)):
        sav, rtc = make_90(name, won)
        g = GX(f"b104_new_{name}", debug=False, sav=sav, rtc=rtc, workdir=TMP / f"b_{name}", feature="post-game-battles", video=False)
        g.encounters = False
        try:
            s = Scene(g)
            check(f"9.0 {name}: CONTINUE here puts the player in the gym", g.continue_game() and g.cur_map() == g.const("VIRIDIAN_GYM"),
                  g.cur_map())
            g.tick(60)
            vis, sx, sy = s.sprite1()
            check(f"9.0 {name}: Giovanni stands there, nothing says he left", vis and (sx, sy) == (2, 1) and not s.hidden()
                  and not g.event("EVENT_GIOVANNI_LEFT_GYM") and g.r8("wViridianGymCurScript") == 0,
                  (vis, sx, sy, g.event("EVENT_GIOVANNI_LEFT_GYM")))
            check(f"9.0 {name}: the rematch starts again", s.start_rematch(), s.lines())
            s.win()
            lines = s.lines()
            check(f"9.0 {name}: the win makes him say his line and leave", s.farewell() and s.hidden() and g.event("EVENT_GIOVANNI_LEFT_GYM") and g.ready() and g.r8("wViridianGymCurScript") == 0,
                  (lines, s.hidden(), g.event("EVENT_GIOVANNI_LEFT_GYM")))
            g.tick(120)
            vis, *_ = s.sprite1()
            check(f"9.0 {name}: and he stays away", s.hidden() and not vis, (s.hidden(), vis))
            if name == "before":
                done = s.talk(10)
                s.run(lambda: done() and g.ready(), max_frames=1500, press_every=20)
                check("9.0 save: the guide's new line", s.lines() == GUIDE_LEFT, s.lines())
        finally:
            g.close()

# ---- the contact sheet
ims = [Image.open(p).convert("RGB") for p in SHOTS]
if ims:
    w, h = ims[0].size
    cols = 3
    rows = (len(ims) + cols - 1) // cols
    out = Image.new("RGB", (w * cols, h * rows), (255, 255, 255))
    for i, im in enumerate(ims):
        out.paste(im, ((i % cols) * w, (i // cols) * h))
    sheet = pathlib.Path(SHOTS[0]).parent / "sheet_giovanni_leaves.png"
    out.save(sheet)
    print("sheet:", sheet)

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
