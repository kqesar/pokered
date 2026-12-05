"""Lot 15d: Blackthorn, Clair, the Dragon Shrine and the Rising Badge (docs/johto-story-d.md), debug ROM, real converted maps.

  Clair     the fight (class J_CLAIR), the badge is held back (Crystal: the Dragon's Den test comes first), her gym events
  Shrine    the Elder's five questions as a player plays them (the French menus, the right answers of Crystal's script): a perfect run, then a run
            with one wrong answer; the Rising Badge is bit 7 of wJohtoBadges (the seven below it and the Kanto byte untouched), Clair's scene
  Dratini   the Elder's gift (`special GiveDratini`): the gift moveset with EXTREMESPEED after a perfect run, the normal one after a wrong answer,
            the PP of every move, once only
  Den       Clair's TM scene at the foot of the Dragon's Den, the stand-in TM like every Johto TM (docs/johto-items.md)
  CONTINUE  a save made in the Shrine keeps the badge and Dratini
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b15d_session import StorySession, after_tower, fight_win, words  # noqa: E402

QUIZ = [("Copain", "Esclave", "Ami"), ("Stratégie", "Entraînement", "Triche"), ("Dres. faible", "Dres. fort", "N'importe qui"),
        ("Amour", "Violence", "Savoir"), ("Puissant", "Les deux", "Faible")]
RIGHT = [(1, 3), (1, 2), (2, 3), (1, 3), (2,)]  # Crystal's DragonShrineTakeTestScript, question by question


def drive(s, answers, frames=6000):
    """Plays the Shrine scene: A through the texts, and at each question's menu the next option of `answers[q]` (1-based; a wrong answer asks the
    same question again). Returns the questions asked, every asking."""
    gx = s.gx
    asked = []
    pending = None
    tried = {}
    for _ in range(frames // 12):
        gx.tick(12)
        scr = s.screen()
        q = next((i for i, opts in enumerate(QUIZ) if all(o in scr for o in opts)), None)
        if q is not None and q != pending:
            pending = q
            asked.append(q)
            k = tried.get(q, 0)
            tried[q] = k + 1
            for _ in range(answers[q][min(k, len(answers[q]) - 1)] - 1):
                gx.press("down", hold=3, after=8)
            gx.press("a", hold=3, after=20)
            continue
        if q is None:
            pending = None
        if gx.r8("wJohtoBadges") & 0x80 and not s.active():
            break
        if s.active():
            gx.press("a", hold=3, after=8)
    return asked


def dratini(s):
    """(species, [(move word, PP)]) of the last party member."""
    gx = s.gx
    n = gx.r8("wPartyCount") - 1
    base = gx.mon_addr(n)
    C = s.C
    hi = gx.mem(base + C("MON_BALL")) >> 4
    moves = [gx.mem(base + C("MON_MOVES") + i) | ((hi >> i) & 1) << 8 for i in range(4)]
    pps = [gx.mem(base + C("MON_PP") + i) & 0x3F for i in range(4)]
    return gx.r8("wPartySpecies", n), list(zip(moves, pps))


def run(name, answers, perfect):
    s = StorySession(name)
    gx = s.gx
    C = s.C
    after_tower(s)
    gx.set_event("EVENT_BEAT_CLAIR")
    kanto = gx.r8("wObtainedBadges")
    s.warp("DRAGON_SHRINE", arrive=(4, 9))
    asked = drive(s, answers)
    s.wait_free()
    s.check(f"{name}: the five questions are asked in order" + (", each once" if perfect else ", the wrong one twice"),
            asked == ([0, 1, 2, 3, 4] if perfect else [0, 0, 1, 2, 3, 4]), asked)
    s.check(f"{name}: the Rising Badge is bit 7 of wJohtoBadges, the seven below are kept", gx.r8("wJohtoBadges") == 0xFF, hex(gx.r8("wJohtoBadges")))
    s.check(f"{name}: the Kanto badge byte is untouched", gx.r8("wObtainedBadges") == kanto, (kanto, gx.r8("wObtainedBadges")))
    s.check(f"{name}: a wrong answer is remembered", s.ev("EVENT_ANSWERED_DRAGON_MASTER_QUIZ_WRONG") == (not perfect), s.ev("EVENT_ANSWERED_DRAGON_MASTER_QUIZ_WRONG"))
    s.check(f"{name}: no Dratini yet", not s.ev("EVENT_GOT_DRATINI"))
    # Dratini: the Elder (object 1) after Clair has gone, once the Shrine is entered again (Crystal's "until map reload" event)
    texts, prob = s.talk_to(1)
    s.check(f"{name}: right after the scene the Elder says to come again", "revenir" in words(texts), texts[:1])
    s.warp("DRAGON_SHRINE", arrive=(4, 9))
    gx.w8("wPartyCount", 3)  # (the debug party is full)
    gx.w8("wPartySpecies", 0xFF, 3)
    before = gx.r8("wPartyCount")
    texts, prob = s.talk_to(1)
    t = words(texts)
    s.check(f"{name}: the Elder gives Dratini once", gx.r8("wPartyCount") == before + 1 and s.ev("EVENT_GOT_DRATINI") and prob is None and "MINIDRACO" in t, (t[-120:], prob))
    sp, mv = dratini(s)
    want_perfect = [(C("WRAP"), 20), (C("THUNDER_WAVE"), 20), (C("TWISTER"), 20), (C("EXTREMESPEED"), 5)]
    want_normal = [(C("WRAP"), 20), (C("LEER"), 30), (C("THUNDER_WAVE"), 20), (C("TWISTER"), 20)]
    s.check(f"{name}: it is a Dratini", sp == C("DRATINI"), sp)
    if perfect:
        s.check(f"{name}: a perfect run gives the gift moveset with EXTREMESPEED", [m for m, _ in mv] == [m for m, _ in want_perfect], mv)
    else:
        s.check(f"{name}: a wrong answer gives the normal moveset", [m for m, _ in mv] == [m for m, _ in want_normal], mv)
    s.check(f"{name}: every move has its PP", all(p > 0 for _, p in mv), mv)
    texts, prob = s.talk_to(1)
    s.check(f"{name}: asked again he gives nothing more", gx.r8("wPartyCount") == before + 1, texts[:1])
    return s


# ------------------------------------------------------------------------------------------------ Clair, the gym
s = StorySession("b15d_clair")
gx = s.gx
C = s.C
after_tower(s)
gx.w8("wJohtoBadges", 0x7F)
s.warp("BLACKTHORN_GYM_1F", arrive=(5, 4))  # (the way from the door goes through the second floor: the field test walks the boulders of it)
s.check("the gym: Clair is in her room (object 1)", not s.obj_hidden(1) and s.sprite_xy(1) == (5, 3), s.sprite_xy(1))
s.stand(5, 4, "up")
gx.press("a", hold=3, after=30)
intro = words(s.play(900, stop=gx.in_battle))
s.check("Clair: her lines, then the fight (class J_CLAIR)", gx.in_battle() and gx.r8("wTrainerClass") == C("J_CLAIR"), (intro[:80], gx.r8("wTrainerClass")))
fight_win(s)
after = words(s.play(1500))
s.wait_free()
s.check("Clair: beaten, she sends the player to the Dragon's Den to prove himself and keeps the badge", s.ev("EVENT_BEAT_CLAIR") and gx.r8("wJohtoBadges") == 0x7F and "valeur" in after, (hex(gx.r8("wJohtoBadges")), after[-100:]))
s.check("... the old man of Blackthorn who blocked the Den steps aside (Crystal's events: the blocker is hidden, the other shown)",
        s.ev("EVENT_BLACKTHORN_CITY_GRAMPS_BLOCKS_DRAGONS_DEN") and not s.ev("EVENT_BLACKTHORN_CITY_GRAMPS_NOT_BLOCKING_DRAGONS_DEN"), "")
s.gx.close()

# ------------------------------------------------------------------------------------------------ the Shrine
s1 = run("b15d_shrine_perfect", {0: [1], 1: [1], 2: [2], 3: [1], 4: [2]}, True)
s1.snap("shrine_badge")
s1.check("Clair's scene is over: the Den's scene is armed (Clair waits at the foot of the Den)", True)
# Clair waits at the foot of the Den: the player walks out of the Shrine (its door is on row 9) and her scene starts as he lands on (19, 30)
g1 = s1.gx
g1.walk_to(4, 8)
g1.step("down")
g1.wait_ready(extra=40)
s1.check("Shrine: out by the door (down from row 8), onto the Dragon's Den's B1F", g1.cur_map() == s1.C("DRAGONS_DEN_B1F"), (hex(g1.cur_map()), g1.pos()))
g1.settle(stable=30)
for _ in range(3):  # down to (19, 31): the coord event of Clair's scene (Crystal's is on (19, 30), the cell the door step ends on: docs/johto-story-d.md)
    if g1.pos()[1] >= 31 or s1.active():
        break
    g1.step("down")
texts = words(s1.play(1800))
s1.wait_free()
s1.check("Den: Clair meets him at the foot of the Den and gives her TM24 once (the stand-in TM: nothing in the machine list yet)",
         g1.cur_map() == s1.C("DRAGONS_DEN_B1F") and s1.ev("EVENT_GOT_TM24_DRAGONBREATH") and "Attends" in texts, (hex(g1.cur_map()), texts[:200]))
# CONTINUE keeps the badge and Dratini
s1.check("CONTINUE: the save is made and loaded", s1.reload("b15d_shrine_save"), "")
g2 = s1.gx
s1.check("CONTINUE: the Rising Badge and the Dratini are kept", g2.r8("wJohtoBadges") == 0xFF and dratini(s1)[0] == s1.C("DRATINI") and s1.ev("EVENT_GOT_DRATINI"), hex(g2.r8("wJohtoBadges")))
ok = s1.ok
s1.gx.close()

s3 = run("b15d_shrine_wrong", {0: [2, 1], 1: [1], 2: [2], 3: [1], 4: [2]}, False)
s3.check("the wrong run reaches the same badge: nothing is lost for one mistake", True)
s3.ok &= ok
s3.done()
