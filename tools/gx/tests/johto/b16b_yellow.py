"""Lot 16b: Yellow in Mahogany and her last fight (docs/johto-postgame.md). Debug ROM, the real maps.

  scene    the gym of Mahogany: she is absent before the Johto League and beside Pryce after it (6, 3); the first talk tells the secret if the
           player never heard it, then the old man's and her decision and the question; NO leaves everything as it was
  fight    class YELLOW party 2: the six of her Kanto team evolved, level 68-72, Pikachu last; the win sets EVENT_L16A_YELLOW_FINAL_DONE (the
           invitation rumours of Kanto stop: b16a_rumours) and her farewell; later talks are the short ones; CONTINUE keeps her and the event
  lost     a defeat is not a blackout (BATTLETYPE_CANLOSE): she heals the team, the event stays clear, the question can be answered again
  kanto    the Kanto party 1 of the class is untouched (levels 55-60)
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from PIL import Image  # noqa: E402
from gen_yellow_feathers import build  # noqa: E402
from b16a_session import LeagueSession, enemy_party, fight_lose, fight_win, party_hp, wait_send_out, words  # noqa: E402

ALL_OK = True


def run(s):
    global ALL_OK
    ALL_OK &= s.ok


def to_gym(name, league=True, revealed=False):
    s = LeagueSession(name)
    s.kanto_champion()
    s.gx.set_event("EVENT_JOHTO_BEAT_ELITE_FOUR", league)
    s.gx.set_event("EVENT_YELLOW_REVEALED", revealed)
    s.gateway("ROUTE_26")
    s.warp("MAHOGANY_GYM", arrive=(6, 4))
    s.gx.tick(30)
    return s


def talk_below(s):
    """Stand under Yellow's cell (6, 3), face her, press A."""
    s.stand(6, 4, "up")
    s.gx.press("a", hold=3, after=30)


YELLOW = 8  # the gym's eighth object

# ====================================================================== before the League
s = to_gym("b16b_yellow_early", league=False)
gx, C, check = s.gx, s.C, s.check
check("before the Johto League: she is not there", s.obj_hidden(YELLOW), s.obj_hidden(YELLOW))
run(s)
gx.close()

# ====================================================================== the scene and the fight
s = to_gym("b16b_yellow_win")
gx, C, check = s.gx, s.C, s.check
check("after the League: she stands at Pryce's side, (6, 3), visible", s.sprite_xy(YELLOW) == (6, 3) and not s.obj_hidden(YELLOW) and s.sprite_xy(1) == (5, 3), (s.sprite_xy(YELLOW), s.obj_hidden(YELLOW)))
s.snap("yellow_gym")
check("her sprite is the feathered one (SPRITE_R1_YELLOW_FEATHERS)", C("SPRITE_R1_YELLOW_FEATHERS") > 0, hex(C("SPRITE_R1_YELLOW_FEATHERS")))
talk_below(s)
t = s.play(1500, stop=lambda: s.on_screen("OUI") or s.on_screen("NON"))
w = words(t)
check("the first talk: the secret (she is a girl), Pryce and her decision, then the question", "une fille" in w and "FREDO" in w and "dernier combat" in w and s.ev("EVENT_YELLOW_REVEALED"), w[:200])
check("the question is on screen (OUI / NON)", s.on_screen("OUI") and s.on_screen("NON"))
gx.press("down", hold=3, after=6)
gx.press("a", hold=3, after=20)
t = s.play(400)
s.wait_free()
check("NO: 'Prends ton temps', no battle, the event stays clear", "Prends ton temps" in words(t) and not gx.in_battle() and not s.ev("EVENT_L16A_YELLOW_FINAL_DONE"), words(t)[:80])
talk_below(s)
t = s.play(1500, stop=gx.in_battle)
w = words(t)
check("the second talk skips the secret (already told) and goes to the fight: class YELLOW, party 2", "une fille" not in w and gx.in_battle() and gx.r8("wTrainerClass") == C("YELLOW") and gx.r8("wTrainerNo") == 2,
      (gx.r8("wTrainerClass"), gx.r8("wTrainerNo"), w[:120]))
wait_send_out(s)
s.snap("yellow_battle")
ep = enemy_party(s)
want = [C(n) for n in ("BUTTERFREE", "RATICATE", "OMASTAR", "GOLEM", "DODRIO", "PIKACHU")]
check("her six, evolved, Chuchu last, levels 68-72, an item each", [e[0] for e in ep] == want and (min(l for _, l, _ in ep), max(l for _, l, _ in ep)) == (68, 72) and all(e[2] for e in ep), ep)
gx.w16("wPartyMon1HP", 1)
fight_win(s)
t = s.play(1500)
s.wait_free()
w = words(t)
check("won: her thanks and Pryce's farewell, EVENT_L16A_YELLOW_FINAL_DONE set", "sans regret" in w and "Va." in w and s.ev("EVENT_L16A_YELLOW_FINAL_DONE"), w[-160:])
check("she and Pryce are still there", s.sprite_xy(YELLOW) == (6, 3) and not s.obj_hidden(YELLOW))
s.snap("yellow_after")
talk_below(s)
t = s.play(600)
s.wait_free()
check("a later talk: the short farewell about the feathers, no battle", "LUGIA" in words(t) and not gx.in_battle(), words(t)[:100])
ok = s.reload("b16b_yellow_win_save")
gx = s.gx
gx.tick(30)
check("CONTINUE: she is there and the event is kept", ok and s.ev("EVENT_L16A_YELLOW_FINAL_DONE") and not s.obj_hidden(YELLOW) and s.sprite_xy(YELLOW) == (6, 3), (ok, s.obj_hidden(YELLOW)))
run(s)
gx.close()

# ====================================================================== a defeat
s = to_gym("b16b_yellow_lose", revealed=True)
gx, C, check = s.gx, s.C, s.check
talk_below(s)
t = s.play(1500, stop=gx.in_battle)
check("lost: (the secret was told already) the fight starts", gx.in_battle() and "une fille" not in words(t), words(t)[:80])
wait_send_out(s)
# the player's Pokemon is sent out after the enemy's (her Butterfree "fait appel"): the edits below must come once the move menu is up, or the
# send-out copies the party's data over them (the player's Psychic then won the fight)
for _ in range(60):
    if s.on_screen("ATTAQ"):
        break
    gx.press("a", hold=3, after=20)
# a real defeat: one Pokemon with 1 HP (a party forced to 0 HP would skip the faint that sets the result, as in b16a_surprise)
gx.w8("wPartyCount", 1)
gx.w8("wPartySpecies", gx.r8("wPartySpecies"), 0)
gx.w8("wPartySpecies", 0xFF, 1)
gx.w16("wPartyMon1HP", 1)
gx.w16("wBattleMonHP", 1)
gx.w16("wBattleMonSpeed", 1)  # (the enemy moves first and the faint sets the result)
gx.w8("wBattleMonMoves", C("GROWL"))  # the only move it can use harms nobody: the enemy decides how the fight ends
for i in (1, 2, 3):
    gx.w8("wBattleMonMoves", 0, i)
gx.w8("wBattleMonPP", 35)
gx.a_until(lambda: not gx.in_battle(), 200, gap=20)
gx.tick(60)
t = s.play(1500)
s.wait_free()
check("lost: no blackout, still in the gym, the team healed, her kind words", gx.cur_map() == C("MAHOGANY_GYM") and min(party_hp(s)) > 1 and "soignés" in words(t),
      (hex(gx.cur_map()), party_hp(s), words(t)[:100]))
check("lost: the event stays clear", not s.ev("EVENT_L16A_YELLOW_FINAL_DONE"))
gx.w8("wEnemyMonSpecies", 0)
talk_below(s)
t = s.play(1500, stop=gx.in_battle)
check("lost: she can be asked again (the question, then the fight)", gx.in_battle() and gx.r8("wTrainerNo") == 2, words(t)[:80])
run(s)
gx.close()

# ====================================================================== Kanto's party 1 is untouched
s = LeagueSession("b16b_yellow_kanto")
gx, C, check = s.gx, s.C, s.check
s.kanto_champion()
gx.set_event("EVENT_YELLOW_REVEALED")
root = pathlib.Path(__file__).resolve().parents[4]
src = (root / "data/trainers/parties.asm").read_text()
yd = src.split("YellowData:")[1].split("; Lot 16b")[0]  # (party 1 only: party 2, the Johto fight, follows)
check("kanto: party 1 of YellowData is the 55-60 team, six mons", yd.count("party_mon") == 6 and "party_mon 55, BUTTERFREE" in yd and "party_mon 60, PIKACHU" in yd)
check("the feathered sheet is the generator's output (gen_yellow_feathers.py)",
      list(Image.open(root / "gfx/sprites/yellow_feathers.png").convert("L").getdata()) == list(build().convert("L").getdata()))
run(s)
gx.close()

print("PASS" if ALL_OK else "FAIL")
raise SystemExit(0 if ALL_OK else 1)
