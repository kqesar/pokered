"""Lot 15d: Strength and the holes of Johto (docs/johto-story-d.md "Strength and stone tables"), debug ROM, real converted maps.

  Boulder    the std script of a boulder object (Crystal's AskStrengthScript, the official French texts): without a Pokémon that knows
             FORCE, without the Plain Badge (bit 2 of wJohtoBadges), with both (the question, B / no, yes: the cry text and the flag), again
  Push       on Ice Path B1F, in the game's own push (two tries), a boulder moves one cell at a time as Crystal's rules say
  Fall       a reference search (Crystal's classes of the map, the boulders as obstacles) finds a push sequence that puts a boulder on a hole;
             played in the game, the stone table (CMDQUEUE_STONETABLE of the map's callback) hides it, clears the event of its twin below and the
             text "Le rocher a traversé." comes; the twin is on the floor below; a CONTINUE keeps both
  Table      the stone table is kept for maps that have one only (Blackthorn's gym 2F yes, the road no)
Needs ~/wd/pokecrystal."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b15d_session import StorySession, after_tower, boulder_solution, play_pushes, words  # noqa: E402
from field_tools import Field  # noqa: E402

PLAIN = 1 << 2

s = StorySession("b15d_field")
gx = s.gx
C = s.C
after_tower(s)
f = Field(gx)
f.reg = s.region


def set_move(move):
    """The first party member knows only `move` (a Kanto move: its low byte, no high bit)."""
    gx.w8("wPartyMon1Moves", C(move), 0)
    for i in range(1, 4):
        gx.w8("wPartyMon1Moves", 0, i)
    gx.w8("wPartyMon1PP", 15, 0)
    mb = gx.addr("wPartyMon1Moves") + C("MON_BALL") - C("MON_MOVES")
    gx.set_mem(mb, gx.mem(mb) & 0x0F)


def strength_on():
    return bool(gx.r8("wStatusFlags1") & (1 << C("BIT_STRENGTH_ACTIVE")))


def talk_boulder(cell, face):
    gx.set_bit("wStatusFlags1", C("BIT_STRENGTH_ACTIVE"), False)
    s.warp("ICE_PATH_B1F", arrive=(11, 9))
    s.stand(*cell, face)
    gx.press("a", hold=3, after=30)
    texts = s.play(300)
    s.wait_free()
    return words(texts)


# ------------------------------------------------------------------------------------------------ the boulder's script
gx.w8("wPartyCount", 1)  # (the debug party has Pokémon that know FORCE)
gx.w8("wPartySpecies", 0xFF, 1)
set_move("TACKLE")
gx.w8("wJohtoBadges", 0x7F)
bag0 = [gx.r8("wBagItems", i) for i in range(2)]  # (the debug bag holds the HM items: a Pokémon that can learn FORCE counts, as in Kanto)
gx.w8("wBagItems", 0xFF, 0)  # an empty bag: nothing teaches FORCE
t = talk_boulder((11, 8), "up")
s.check("no Pokémon that knows FORCE: 'a Pokémon may move this', Strength stays off", "peut" in t and "déplacer ceci" in t and not strength_on(), t)
gx.w8("wBagItems", bag0[0], 0)
set_move("STRENGTH")
gx.w8("wJohtoBadges", 0x7F & ~PLAIN)
t = talk_boulder((11, 8), "up")
s.check("FORCE known but no Plain Badge: the same line, Strength stays off", "déplacer ceci" in t and not strength_on(), t)
gx.w8("wJohtoBadges", 0x7F)
s.warp("ICE_PATH_B1F", arrive=(11, 9))
s.stand(11, 8, "up")
gx.press("a", hold=3, after=30)
s.play(40, stop=lambda: s.on_screen("Voulez-vous"))
gx.tick(20)
s.check("both: the question is asked", s.on_screen("ser FORCE") or s.on_screen("Voulez-vous"), s.screen()[-120:])
gx.press("b", hold=3, after=20)  # B answers no
s.play(200)
s.wait_free()
s.check("... B: Strength stays off", not strength_on(), "")
gx.press("a", hold=3, after=30)
t = words(s.play(400))
s.wait_free()
s.check("... A, yes: 'lance FORCE!', 'peut déplacer les rochers.', and Strength is on", "lance FORCE" in t and "rochers" in t and strength_on(), t)
gx.press("a", hold=3, after=30)
t = words(s.play(300))
s.wait_free()
s.check("... asked again: the boulders may be moved now", "nant déplacés" in t, t)
s.snap("strength_boulder")

# ------------------------------------------------------------------------------------------------ a push, one cell at a time (Crystal's rule)
cls = f.classes("IcePathB1F")
walk = {c for c, v in cls.items() if (v & 0xFF) == 0x00}
pits = {c for c, v in cls.items() if (v & 0xFF) in (0x60, 0x68)}
boulders = [s.sprite_xy(n) for n in range(1, 5)]
s.check("Ice Path B1F: the four boulders and the four holes (the map's warps 3-6)", len(boulders) == 4 and len(pits) == 4, (boulders, sorted(pits)))
gx.walk_to(11, 8)
s.stand(11, 8, "up")
seen = [s.sprite_xy(1)]
for _ in range(3):
    gx.step("up", timeout=100)
    gx.wait_until(lambda: gx.r8("wWalkCounter") == 0, 120)
    gx.tick(20)
    seen.append(s.sprite_xy(1))
s.check("a boulder moves up two cells and stops under the wall (11, 4): (11, 7) -> (11, 5), the player follows", seen[0] == (11, 7) and seen[-1] == (11, 5) and gx.pos() == (11, 6), (seen, gx.pos()))

# ------------------------------------------------------------------------------------------------ the fall
s.warp("ICE_PATH_B1F", arrive=(11, 9))
gx.walk_to(11, 8)
boulders = [s.sprite_xy(n) for n in range(1, 5)]
sols = [(boulder_solution(walk, pits, boulders, i, gx.pos()), i) for i in range(4)]
sols = [(sol, i) for sol, i in sols if sol]
sol, which = min(sols, key=lambda p: len(p[0]))
s.check("the reference search finds a push sequence for a boulder", sol is not None, [(len(a), i) for a, i in sols])
s.stand(11, 8, "up")
gx.press("a", hold=3, after=30)
s.play(400)
s.wait_free()
gx.walk_to(11, 8)
sol = boulder_solution(walk, pits, boulders, which, gx.pos())
n_push = sum(1 for a in sol if a[1] != "step")
tab = [hex(b) for b in gx.sram(1, C("GXJOHTO_PLAY") + 252, 3)]
s.check("the map's CMDQUEUE callback registered its stone table (bank, address in the Johto block)", gx.sram(1, C("GXJOHTO_PLAY") + 252, 1)[0] != 0, tab)
ok = play_pushes(s, sol)
texts = words(s.play(500))
s.wait_free()
obj = which + 1
s.check(f"the boulder {obj} was pushed onto the hole: {len(sol)} actions, {n_push} pushes", ok, (gx.pos(), s.sprite_xy(obj)))
s.check("... it is gone from the floor and 'Le rocher a traversé.' is said", s.obj_hidden(obj) and "rocher a traversé" in texts, (s.obj_hidden(obj), texts))
ev_a = f"EVENT_BOULDER_IN_ICE_PATH_{obj}A"
ev_b = f"EVENT_BOULDER_IN_ICE_PATH_{obj}"
s.check("... Crystal's events: the boulder's own is set (hidden), its twin's cleared (shown below)", s.ev(ev_b) and not s.ev(ev_a), (s.ev(ev_b), s.ev(ev_a)))
s.snap("boulder_fell")
s.warp("ICE_PATH_B2F_MAHOGANY_SIDE", arrive=(12, 5))
twin = {1: (11, 3), 2: (4, 7), 3: (3, 12), 4: (12, 13)}[obj]
objs = {s.sprite_xy(n): n for n in range(1, 7) if not s.obj_hidden(n)}
s.check("the floor below: the twin boulder stands where the hole is", twin in objs, (twin, objs))
# CONTINUE keeps the fall
s.check("CONTINUE: save and load", s.reload("b15d_field_save"), "")
gx = s.gx
s.check("... the twin is still below", twin in {s.sprite_xy(n) for n in range(1, 7) if not s.obj_hidden(n)}, "")
s.warp("ICE_PATH_B1F", arrive=(11, 9))
s.check("... and the boulder stays fallen on B1F", s.obj_hidden(obj) and s.ev(ev_b), "")

# ------------------------------------------------------------------------------------------------ the table is the map's
s.warp("BLACKTHORN_GYM_2F", arrive=(4, 3))
b = gx.sram(1, C("GXJOHTO_PLAY") + 252, 3)
s.check("Blackthorn's gym 2F has a stone table (its callback runs at the map load)", b[0] != 0, [hex(x) for x in b])
s.warp("ROUTE_44", arrive=(6, 8))
b = gx.sram(1, C("GXJOHTO_PLAY") + 252, 1)[0]
s.check("a road has none: the table is cleared at the load", b == 0, b)
s.done()
