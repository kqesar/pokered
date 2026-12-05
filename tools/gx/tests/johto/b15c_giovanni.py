"""Lot 15c: Giovanni's return to the Goldenrod Radio Tower and the chained fights Silver, then Giovanni, with no healing (docs/johto-story-c.md).

Played on the real converted maps, debug ROM. The scene: the executive of the Tower is beaten (class J_EXECUTIVEM, party 1), the Rocket broadcast
has called Giovanni, he walks in from the stairs, refuses to take the Team Rocket back; Silver walks in after him and confronts him; Silver fights
the player (Crystal's RIVAL1_5 team, the starter that beats the player's), at once Giovanni (party 5 of his class), nothing heals in between;
Giovanni's farewell plants the seed of the "new bosses" (two incompetent people sell Slowpoke tails in his name); Silver leaves, Giovanni leaves,
Crystal's ending goes on (the Director, the Clear Bell).

  win      the whole scene, both fights, the texts, the classes, the parties, the HP carried over, the events, the objects, the Clear Bell
  starters Silver's party follows the player's starter (three sessions up to his battle)
  lose 1   a defeat by Silver: the blackout to the last heal point, the scene replays without the executive's fight, then both fights are won
  lose 2   a defeat by Giovanni after Silver was beaten: the blackout, the scene replays and both fights are fought again (Silver's win does not stand)
  CONTINUE the finished scene and a save made after the blackout
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b15c_session import StorySession, enemy_party, fight_lose, fight_win, party_hp, words  # noqa: E402

ALL_OK = True


def session(name, starter="CYNDAQUIL"):
    """A session standing at the east end of Radio Tower 5F's corridor, the executive's scene armed (the pair and Ariana are done)."""
    s = StorySession(name)
    gx, C = s.gx, s.C
    s.set_scene("SCENE_SLOT_RADIO_TOWER_5F", C("SCENE_RADIOTOWER5F_ROCKET_BOSS"))
    for e in ("EVENT_BEAT_ROCKET_EXECUTIVEF_1", "EVENT_RADIO_TOWER_5F_JESSIE_JAMES", f"EVENT_GOT_{starter}_FROM_ELM"):
        gx.set_event(e)
    gx.set_event("EVENT_RADIO_TOWER_ROCKET_TAKEOVER", False)
    gx.w8("wLastBlackoutRegion", 1)
    gx.w8("wLastBlackoutMap", C("MAHOGANY_TOWN"))
    s.warp("RADIO_TOWER_5F", arrive=(16, 4), warp_id=1)
    return s


def trigger(s):
    s.gx.step("down")
    s.gx.tick(40)


def until_battle(s, frames=3000):
    return s.play(frames, stop=s.gx.in_battle)


def run(s):
    global ALL_OK
    ALL_OK &= s.ok


# ====================================================================== win
s = session("b15c_giovanni_win")
gx, C, check = s.gx, s.C, s.check
check("the Tower's corridor: Giovanni and Silver are not there (objects 9, 10 hidden at the map's entry)", s.obj_hidden(9) and s.obj_hidden(10), (s.obj_flags(9), s.obj_flags(10)))
trigger(s)
t1 = until_battle(s)
check("the executive of the Tower: the broadcast text and his fight (class J_EXECUTIVEM, party 1: Houndour, Koffing, Houndoom)",
      gx.in_battle() and gx.r8("wTrainerClass") == C("J_EXECUTIVEM") and gx.r8("wTrainerNo") == C("R1PARTY_EXECUTIVEM_EXECUTIVEM_1") and "GIOVANNI" in words(t1), (gx.r8("wTrainerClass"), words(t1)[-60:]))
fight_win(s)
t2 = until_battle(s)
tt = words(t2)
check("Giovanni is called by the broadcast and comes: the executive's cry, then Giovanni's refusal", "Le BOSS" in tt and "GIOVANNI: Un" in tt and "reprendrai pas" in tt, tt[:200])
check("... Silver walks in after him and confronts him (his lines), Giovanni answers, Silver challenges the player",
      "SILVER: ..." in tt and "Tu n'es jamais" in tt and "laissé libre" in tt and "SILVER: Libre" in tt, tt[200:520])
check("... both stand in the room (Giovanni beside the player, Silver behind him)", s.sprite_xy(9) == (15, 5) and s.sprite_xy(10) == (15, 6), (s.sprite_xy(9), s.sprite_xy(10)))
check("The first fight is Silver (class J_SILVER, the starter that beats the player's Cyndaquil: Totodile's party 5)",
      gx.in_battle() and gx.r8("wTrainerClass") == C("J_SILVER") and gx.r8("wTrainerNo") == C("R1PARTY_RIVAL1_RIVAL1_5_TOTODILE"), (gx.r8("wTrainerClass"), gx.r8("wTrainerNo")))
gx.tick(100)
silver = enemy_party(s)
check("... his party: Sneasel, Golbat, Magneton, Haunter, Kadabra and the Totodile's evolution, levels 34-38 (above the executive's 35 at the top)",
      len(silver) == 6 and [sp for sp, _, _ in silver][:5] == [C(x) for x in ("SNEASEL", "GOLBAT", "MAGNETON", "HAUNTER", "KADABRA")] and max(lv for _, lv, _ in silver) == 38, silver)
gx.w16("wPartyMon1HP", 200)  # not full: a heal between the two fights would show
hp_before = gx.r16("wPartyMon1HP")
fight_win(s)
t3 = until_battle(s)
tt = words(t3)
check("Silver is beaten (his line), his father speaks: the second fight at once", "Je n'ai pas fini" in tt and "Sans souffler" in tt and gx.in_battle(), tt[:200])
check("... NO healing between the two fights: the hurt Pokemon is as hurt as before", gx.r16("wPartyMon1HP") <= hp_before and gx.r16("wPartyMon1HP") < gx.r16("wPartyMon1MaxHP"), (hp_before, gx.r16("wPartyMon1HP"), gx.r16("wPartyMon1MaxHP")))
check("The second fight is Giovanni (class GIOVANNI, party 5)", gx.r8("wTrainerClass") == C("GIOVANNI") and gx.r8("wTrainerNo") == 5, (gx.r8("wTrainerClass"), gx.r8("wTrainerNo")))
gx.tick(100)
gio = enemy_party(s)
check("... his team: Persian, Dugtrio, Kangaskhan, Nidoqueen, Nidoking, Rhydon, levels 46-51, each holding an item",
      [sp for sp, _, _ in gio] == [C(x) for x in ("PERSIAN", "DUGTRIO", "KANGASKHAN", "NIDOQUEEN", "NIDOKING", "RHYDON")] and [lv for _, lv, _ in gio] == [46, 47, 48, 48, 49, 51] and all(it for _, _, it in gio), gio)
s.snap("giovanni_fight")
fight_win(s)
t4 = s.play(4000)
tt = words(t4)
check("Giovanni is beaten: he ends the Team Rocket, the seed of the new bosses (two incompetents, Slowpoke tails), the farewells",
      "finie" in tt and "QUEUES" in tt and "RAMOLOSS" in tt and "retrouverai" in tt and "rival" in tt, tt[:260])
check("... Crystal's ending: the Director thanks the player and gives the Clear Bell (a real item)", "DIRECTEUR" in tt and s.bag("CLEAR_BELL") == 1 and s.ev("EVENT_GOT_CLEAR_BELL"), (tt[-80:], s.bag("CLEAR_BELL")))
check("... the events: the Tower is cleared, Team Rocket disbanded, the arc recorded, the executive beaten",
      all(s.ev(e) for e in ("EVENT_CLEARED_RADIO_TOWER", "EVENT_TEAM_ROCKET_DISBANDED", "EVENT_RADIO_TOWER_GIOVANNI_ARC_DONE", "EVENT_BEAT_ROCKET_EXECUTIVEM_1", "EVENT_RADIO_TOWER_ROCKET_TAKEOVER", "EVENT_GOLDENROD_CITY_ROCKET_TAKEOVER"))
      and not s.ev("EVENT_MAHOGANY_MART_OWNERS") and not s.ev("EVENT_GOLDENROD_CITY_CIVILIANS"), "")
s.wait_free()
check("... Giovanni and Silver are gone, so are the executives", s.obj_hidden(9) and s.obj_hidden(10) and s.obj_hidden(2) and s.obj_hidden(3), [s.obj_hidden(n) for n in (2, 3, 9, 10)])
s.snap("giovanni_after")
# CONTINUE on the finished scene
ok = s.reload("b15c_giovanni_win_save")
gx = s.gx
check("CONTINUE: the Tower's 5F loads, Giovanni and Silver stay gone, the scene does not replay",
      ok and gx.cur_map() == C("RADIO_TOWER_5F") and s.obj_hidden(9) and s.obj_hidden(10) and s.ev("EVENT_RADIO_TOWER_GIOVANNI_ARC_DONE"), (hex(gx.cur_map()), s.obj_hidden(9)))
gx.walk_to(16, 4)
gx.step("down")
gx.tick(60)
check("CONTINUE: stepping on the old trigger cell starts nothing", not s.active() and not gx.in_battle(), s.active())
run(s)
gx.close()

# ====================================================================== the starters
for starter, party in (("CHIKORITA", "CYNDAQUIL"), ("TOTODILE", "CHIKORITA")):
    s = session(f"b15c_giovanni_{starter.lower()}", starter)
    gx, C = s.gx, s.C
    gx.set_event("EVENT_GOT_CYNDAQUIL_FROM_ELM", False)
    trigger(s)
    until_battle(s)
    fight_win(s)
    until_battle(s)
    s.check(f"Silver's party follows the player's starter: {starter} -> party 5 of {party}'s rival",
            gx.in_battle() and gx.r8("wTrainerClass") == C("J_SILVER") and gx.r8("wTrainerNo") == C(f"R1PARTY_RIVAL1_RIVAL1_5_{party}"), (gx.r8("wTrainerClass"), gx.r8("wTrainerNo")))
    gx.tick(100)
    last = enemy_party(s)[-1]
    s.check(f"... and its last Pokemon is the evolved starter (level 38)", last[1] == 38, last)
    run(s)
    gx.close()

# ====================================================================== lost against Silver
s = session("b15c_giovanni_lose1")
gx, C, check = s.gx, s.C, s.check
trigger(s)
until_battle(s)
fight_win(s)
until_battle(s)
check("lose 1: Silver's fight begins", gx.in_battle() and gx.r8("wTrainerClass") == C("J_SILVER"), gx.r8("wTrainerClass"))
fight_lose(s)
gx.tick(120)
check("lose 1: the blackout lands at the last heal point (Mahogany, region 1), the party is healed", gx.cur_map() == C("MAHOGANY_TOWN") and gx.r8("wCurRegion") == 1 and min(party_hp(s)) > 1, (hex(gx.cur_map()), party_hp(s)))
check("lose 1: the executive is recorded beaten, the arc is not done, the Tower not cleared",
      s.ev("EVENT_RADIO_TOWER_ARCHER_BEATEN") and not s.ev("EVENT_RADIO_TOWER_GIOVANNI_ARC_DONE") and not s.ev("EVENT_CLEARED_RADIO_TOWER") and not s.ev("EVENT_GOT_CLEAR_BELL"), "")
# a save at the heal point and CONTINUE keep all of it
ok = s.reload("b15c_giovanni_lose1_save")
gx = s.gx
check("lose 1: CONTINUE at the heal point: the state is the same", ok and gx.cur_map() == C("MAHOGANY_TOWN") and s.ev("EVENT_RADIO_TOWER_ARCHER_BEATEN") and not s.ev("EVENT_CLEARED_RADIO_TOWER"), hex(gx.cur_map()))
s.warp("RADIO_TOWER_5F", arrive=(16, 4), warp_id=1)
check("lose 1: back in the corridor: Giovanni and Silver are hidden again, the executive waits", s.obj_hidden(9) and s.obj_hidden(10) and not s.obj_hidden(2), [s.obj_hidden(n) for n in (2, 9, 10)])
trigger(s)
t = until_battle(s)
check("lose 1: the scene replays WITHOUT the executive's fight (his 'Oh? Tu es deja la' is not said again): Giovanni comes, the first battle is Silver's",
      gx.in_battle() and gx.r8("wTrainerClass") == C("J_SILVER") and "Oh? Tu es" not in words(t) and "GIOVANNI: Un" in words(t), (gx.r8("wTrainerClass"), words(t)[:80]))
fight_win(s)
until_battle(s)
check("lose 1: then Giovanni", gx.in_battle() and gx.r8("wTrainerClass") == C("GIOVANNI"), gx.r8("wTrainerClass"))
fight_win(s)
s.play(4000)
s.wait_free()
check("lose 1: won this time: the Tower is cleared, the Clear Bell given once", s.ev("EVENT_CLEARED_RADIO_TOWER") and s.bag("CLEAR_BELL") == 1 and s.ev("EVENT_RADIO_TOWER_GIOVANNI_ARC_DONE"), s.bag("CLEAR_BELL"))
run(s)
gx.close()

# ====================================================================== lost against Giovanni after Silver
s = session("b15c_giovanni_lose2")
gx, C, check = s.gx, s.C, s.check
trigger(s)
until_battle(s)
fight_win(s)
until_battle(s)
fight_win(s)
until_battle(s)
check("lose 2: Silver is beaten, Giovanni's fight begins", gx.in_battle() and gx.r8("wTrainerClass") == C("GIOVANNI"), gx.r8("wTrainerClass"))
fight_lose(s)
gx.tick(120)
check("lose 2: the blackout, the party healed, nothing of the scene is final", gx.cur_map() == C("MAHOGANY_TOWN") and min(party_hp(s)) > 1 and not s.ev("EVENT_RADIO_TOWER_GIOVANNI_ARC_DONE") and not s.ev("EVENT_CLEARED_RADIO_TOWER"), (hex(gx.cur_map()), party_hp(s)))
s.warp("RADIO_TOWER_5F", arrive=(16, 4), warp_id=1)
trigger(s)
until_battle(s)
check("lose 2: the scene replays: Silver must be fought again (his win did not stand)", gx.in_battle() and gx.r8("wTrainerClass") == C("J_SILVER"), gx.r8("wTrainerClass"))
fight_win(s)
until_battle(s)
fight_win(s)
s.play(4000)
s.wait_free()
check("lose 2: both won: the Tower is cleared", s.ev("EVENT_CLEARED_RADIO_TOWER") and s.bag("CLEAR_BELL") == 1, s.bag("CLEAR_BELL"))
run(s)
gx.close()

print("PASS" if ALL_OK else "FAIL")
raise SystemExit(0 if ALL_OK else 1)
