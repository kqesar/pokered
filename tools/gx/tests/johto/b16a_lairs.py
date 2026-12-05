"""Lot 16a: the pair's two lairs and the Kanto gym leaders' rematch lock (docs/johto-league.md). Debug ROM, the real maps.

  viridian   the gym: the three objects are hidden until the pair has settled (EVENT_L16A_PAIR_SETTLED) AND Giovanni has left; then they stand in
             his corner; the talk is the challenge, the fight is party 9 of JESSIE_JAMES, a win is recorded (and a second talk is only talk), a
             defeat is the blackout and records nothing; CONTINUE keeps them
  mahogany   the Team Rocket HQ's first floor: the pair is back (objects 10-12) once settled AND the HQ cleared; party 10, the Gyarados for the
             Lickitung; the same record; the first scene's objects (7-9) are untouched
  league     the Hall of Fame script's hook opens both lairs again (once per League won)
  rematch    the seven other Kanto leaders: the rematch is locked after the Kanto League alone and opens with the Johto League
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b16a_session import LeagueSession, enemy_party, fight_lose, fight_win, party_hp, words  # noqa: E402

ALL_OK = True


def run(s):
    global ALL_OK
    ALL_OK &= s.ok


def hidden(s, n):
    return s.obj_hidden(n)


def toggled_off(s, n):
    """Kanto: object n of the Viridian gym (12-14: the pair) is hidden by its toggle bit (the sprite keeps its cell)."""
    t = s.C("TOGGLE_VIRIDIAN_GYM_JESSIE") + n - 12
    return bool(s.gx.r8("wToggleableObjectFlags", t // 8) >> (t % 8) & 1)


def giovanni_gone(s):
    """What his departure does (B10.4): his toggle bit set (the sprite is not talkable any more)."""
    t = s.C("TOGGLE_VIRIDIAN_GYM_GIOVANNI")
    s.gx.w8("wToggleableObjectFlags", s.gx.r8("wToggleableObjectFlags", t // 8) | 1 << (t % 8), t // 8)


# ====================================================================== Viridian
s = LeagueSession("b16a_lairs_viridian")
gx, C, check = s.gx, s.C, s.check
s.kanto_champion()
gx.set_event("EVENT_JOHTO_BEAT_ELITE_FOUR")
gx.set_event("EVENT_BEAT_VIRIDIAN_GYM_GIOVANNI")
giovanni_gone(s)
s.kanto_warp("VIRIDIAN_GYM", 0)
gx.tick(20)
check("viridian: the pair has not settled: their three objects (12-14) are hidden (toggles)", all(toggled_off(s, n) for n in (12, 13, 14)), [toggled_off(s, n) for n in (12, 13, 14)])
gx.set_event("EVENT_L16A_PAIR_SETTLED")
gx.set_event("EVENT_GIOVANNI_LEFT_GYM", False)
gx.tick(20)
check("viridian: settled but Giovanni has not left: still hidden", all(toggled_off(s, n) for n in (12, 13, 14)), [toggled_off(s, n) for n in (12, 13, 14)])
gx.set_event("EVENT_GIOVANNI_LEFT_GYM")
gx.w8("wToggleableObjectIndex", C("TOGGLE_VIRIDIAN_GYM_GIOVANNI"))
gx.call("HideObject")  # (the subcase above brought him back: ViridianGymShowGiovanni does it while he has not left)
gx.tick(30)
check("viridian: settled and Giovanni gone: Jessie (2, 1), James (3, 1), Meowth (4, 2) stand in his corner, their toggles are on",
      [s.sprite_xy(n) for n in (12, 13, 14)] == [(2, 1), (3, 1), (4, 2)] and not any(toggled_off(s, n) for n in (12, 13, 14)), [s.sprite_xy(n) for n in (12, 13, 14)])
check("viridian: the gym kept its first 11 objects", s.sprite_xy(2) == (12, 7) and s.sprite_xy(11) == (16, 9), (s.sprite_xy(2), s.sprite_xy(11)))
s.place_kanto("VIRIDIAN_GYM", (2, 2))
gx.step("up")  # face Jessie (no move: the cell is hers)
gx.tick(10)
s.snap("viridian_pair")
gx.press("a", hold=3, after=30)
t = s.plain(900, gap=10)
gx.tick(5)
tt = words(t)
check("viridian: the challenge text (their new QG)", "nouvelle TEAM" in tt or "nouvelle" in tt, tt[:120])
s.play(300, stop=gx.in_battle)
for _ in range(40):
    if gx.in_battle():
        break
    gx.press("a", hold=3, after=20)
check("viridian: the fight is the pair's party 9 (class JESSIE_JAMES)", gx.in_battle() and gx.r8("wTrainerClass") == C("JESSIE_JAMES") and gx.r8("wTrainerNo") == 9, (gx.r8("wTrainerClass"), gx.r8("wTrainerNo")))
from b16a_session import wait_send_out  # noqa: E402
wait_send_out(s)
ep = enemy_party(s)
check("viridian: six Pokemon, Meowth first, levels 76-82, the Lickitung last",
      len(ep) == 6 and ep[0][0] == C("MEOWTH") and ep[-1][0] == C("LICKITUNG") and (min(l for _, l, _ in ep), max(l for _, l, _ in ep)) == (76, 82), ep)
s.snap("viridian_pair_fight")
fight_win(s)
t = s.plain(900, gap=10)
for _ in range(60):
    if gx.ready() and gx.r8("wViridianGymCurScript") == 0:
        break
    gx.press("a", hold=3, after=20)
gx.tick(40)
check("viridian: won: the lair is recorded beaten, the generated-battle flags are clear, the script is back to its default",
      s.ev("EVENT_L16A_VIRIDIAN_LAIR_BEATEN") and gx.r8("wViridianGymCurScript") == 0
      and not gx.r8("wStatusFlags3") >> C("BIT_TALKED_TO_TRAINER") & 1 and not gx.r8("wStatusFlags3") >> C("BIT_PRINT_END_BATTLE_TEXT") & 1,
      (s.ev("EVENT_L16A_VIRIDIAN_LAIR_BEATEN"), gx.r8("wViridianGymCurScript"), hex(gx.r8("wStatusFlags3"))))
check("viridian: the player is free, still on the map", gx.ready() and gx.cur_map() == C("VIRIDIAN_GYM"), (gx.cur_map(),))
gx.step("up")
gx.press("a", hold=3, after=30)
t = s.plain(600, gap=10)
check("viridian: a second talk is only talk (come back after another League), no battle", not gx.in_battle() and "LIGUE" in words(t), words(t)[:100])
# CONTINUE: the pair is there, the record kept
ok = s.reload("b16a_lairs_viridian_save")
gx = s.gx
gx.tick(30)
check("viridian: CONTINUE in the gym: the pair is still there, the record kept",
      ok and gx.cur_map() == C("VIRIDIAN_GYM") and [s.sprite_xy(n) for n in (12, 13, 14)] == [(2, 1), (3, 1), (4, 2)] and s.ev("EVENT_L16A_VIRIDIAN_LAIR_BEATEN"),
      (ok, [s.sprite_xy(n) for n in (12, 13, 14)]))
# a League won opens the lair again (the Hall of Fame script calls this)
gx.set_event("EVENT_L16A_JOHTO_LEAGUE_ENTERED", False)
gx.call("HallOfFameLeagueDone")
check("league: the hook of the Hall of Fame resets both lairs (not the pair, not the Johto League)",
      not s.ev("EVENT_L16A_VIRIDIAN_LAIR_BEATEN") and not s.ev("EVENT_L16A_MAHOGANY_LAIR_BEATEN") and s.ev("EVENT_L16A_PAIR_SETTLED"))
run(s)
gx.close()

# ====================================================================== Viridian: a defeat
s = LeagueSession("b16a_lairs_viridian_lost")
gx, C, check = s.gx, s.C, s.check
s.kanto_champion()
for e in ("EVENT_JOHTO_BEAT_ELITE_FOUR", "EVENT_BEAT_VIRIDIAN_GYM_GIOVANNI", "EVENT_L16A_PAIR_SETTLED"):
    gx.set_event(e)
giovanni_gone(s)
gx.w8("wLastBlackoutMap", C("PALLET_TOWN"))
s.place_kanto("VIRIDIAN_GYM", (2, 2))
gx.step("up")
gx.press("a", hold=3, after=30)
s.plain(900, gap=10)
for _ in range(40):
    if gx.in_battle():
        break
    gx.press("a", hold=3, after=20)
check("viridian lost: the fight starts", gx.in_battle() and gx.r8("wTrainerNo") == 9)
fight_lose(s)
gx.tick(120)
check("viridian lost: the blackout to the last heal point, the party healed, nothing recorded",
      gx.cur_map() != C("VIRIDIAN_GYM") and min(party_hp(s)) > 1 and not s.ev("EVENT_L16A_VIRIDIAN_LAIR_BEATEN"), (hex(gx.cur_map()), party_hp(s)))
check("viridian lost: the gym's script is back to its default", gx.r8("wViridianGymCurScript") == 0, gx.r8("wViridianGymCurScript"))
run(s)
gx.close()

# ====================================================================== Mahogany
s = LeagueSession("b16a_lairs_mahogany")
gx, C, check = s.gx, s.C, s.check
s.kanto_champion()
s.gateway("ROUTE_26")
gx.set_event("EVENT_JOHTO_BEAT_ELITE_FOUR")
gx.set_event("EVENT_TEAM_ROCKET_BASE_B1F_JESSIE_JAMES")  # the first scene (the Johto saga's) is over
s.region.goto(C("TEAM_ROCKET_BASE_B1F"), 0)
gx.tick(20)
check("mahogany: the pair has not settled: the lair's objects (10-12) are hidden", all(hidden(s, n) for n in (10, 11, 12)), [s.obj_hidden(n) for n in (10, 11, 12)])
check("mahogany: the first scene's objects (7-9) are the old ones, hidden by their event (the pair beat the player once)", all(hidden(s, n) for n in (7, 8, 9)), [s.sprite_xy(n) for n in (7, 8, 9)])
gx.set_event("EVENT_L16A_PAIR_SETTLED")
s.region.goto(C("TEAM_ROCKET_BASE_B1F"), 0)
gx.tick(20)
check("mahogany: settled but the HQ not cleared: hidden", all(hidden(s, n) for n in (10, 11, 12)))
gx.set_event("EVENT_CLEARED_ROCKET_HIDEOUT")
s.region.goto(C("TEAM_ROCKET_BASE_B1F"), 0)
gx.tick(20)
check("mahogany: settled and the HQ cleared: Jessie (4, 7), James (4, 8), Meowth (3, 8)", [s.sprite_xy(n) for n in (10, 11, 12)] == [(4, 7), (4, 8), (3, 8)], [s.sprite_xy(n) for n in (10, 11, 12)])
s.snap("mahogany_pair")
s.warp("TEAM_ROCKET_BASE_B1F", arrive=(3, 7))  # next to Jessie, past the grunts' lines of sight
gx.w8("wSpritePlayerStateData1FacingDirection", 12)
gx.tick(10)
gx.press("a", hold=3, after=30)
t = s.play(1500, stop=gx.in_battle)
check("mahogany: the challenge (their old QG), then the fight: party 10 of JESSIE_JAMES", gx.in_battle() and gx.r8("wTrainerClass") == C("JESSIE_JAMES") and gx.r8("wTrainerNo") == 10 and "ruines" in words(t), (gx.r8("wTrainerNo"), words(t)[:100]))
wait_send_out(s)
ep = enemy_party(s)
check("mahogany: Wobbuffet leads, a Gyarados replaces the Lickitung, levels 72-78",
      len(ep) == 6 and ep[0][0] == C("WOBBUFFET") and ep[-1][0] == C("GYARADOS") and (min(l for _, l, _ in ep), max(l for _, l, _ in ep)) == (72, 78), ep)
fight_win(s)
t = s.play(1500)
s.wait_free()
check("mahogany: won: recorded (until the next League won), their closing line", s.ev("EVENT_L16A_MAHOGANY_LAIR_BEATEN") and "croquettes" in words(t), words(t)[-80:])
gx.w8("wSpritePlayerStateData1FacingDirection", 12)
gx.tick(10)
gx.press("a", hold=3, after=30)
t = s.play(600)
check("mahogany: a second talk is only talk", not gx.in_battle() and "LIGUE" in words(t), words(t)[:80])
ok = s.reload("b16a_lairs_mahogany_save")
gx = s.gx
check("mahogany: CONTINUE: the pair is there, the record kept", ok and [s.sprite_xy(n) for n in (10, 11, 12)] == [(4, 7), (4, 8), (3, 8)] and s.ev("EVENT_L16A_MAHOGANY_LAIR_BEATEN"), (ok, [s.sprite_xy(n) for n in (10, 11, 12)]))
run(s)
gx.close()

# ====================================================================== the seven leaders' rematch
GYMS = [("PEWTER_GYM", "EVENT_BEAT_BROCK", "EVENT_GOT_TM34"), ("CERULEAN_GYM", "EVENT_BEAT_MISTY", "EVENT_GOT_TM11"), ("VERMILION_GYM", "EVENT_BEAT_LT_SURGE", "EVENT_GOT_TM24"),
        ("CELADON_GYM", "EVENT_BEAT_ERIKA", "EVENT_GOT_TM21"), ("FUCHSIA_GYM", "EVENT_BEAT_KOGA", "EVENT_GOT_TM06"), ("SAFFRON_GYM", "EVENT_BEAT_SABRINA", "EVENT_GOT_TM46"),
        ("CINNABAR_GYM", "EVENT_BEAT_BLAINE", "EVENT_GOT_TM38")]
s = LeagueSession("b16a_lairs_rematch")
gx, C, check = s.gx, s.C, s.check
s.kanto_champion()
gx.set_event("EVENT_JOHTO_BEAT_ELITE_FOUR", False)
for gym, beat, tm in GYMS:
    gx.set_event(beat)
    gx.set_event(tm)
    gx.fly_to("PALLET_TOWN")
    x, y = gx.warp_door(0, gym, 1)
    gx.walk_to(x, y)
    gx.wait_ready(extra=30)
    gx.w8("wEnemyMonSpecies", 0)
    gx.talk_to_object(1)
    s.plain(600, gap=10)
    check(f"rematch: {gym}: the Kanto League alone: the leader's old advice, no battle", not gx.in_battle() and gx.r8("wCurOpponent") == 0, (gx.r8("wCurOpponent"),))
    s.wait_free()
run(s)
gx.close()

print("PASS" if ALL_OK else "FAIL")
raise SystemExit(0 if ALL_OK else 1)
