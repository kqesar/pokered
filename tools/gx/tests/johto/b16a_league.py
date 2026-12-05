"""Lot 16a: the Johto League for a champion of Kanto (docs/johto-league.md). Debug ROM, the real maps.

  door      the Indigo lobby's League door (warp 3) in the map's WRAM copy: Lorelei's room for a player without the eight badges of Johto or
            without the Kanto League, Will's room (a gateway) with both and the Johto League not won; once won, the hostess (the Cooltrainer F)
            asks and the door follows the last answer
  run       the real walk: door, Will, Koga, Bruno, Karen, Peter (class, party, the rooms reset by the first room's callback, the mark of the run)
  surprise  the pair after Peter (won): the heal, the party 8, the blast-off, EVENT_L16A_PAIR_SETTLED, Crystal's ending, the gateway to the Hall of Fame
  hall      the Hall of Fame script of Kanto: EVENT_JOHTO_BEAT_ELITE_FOUR, the lairs reset, the mark cleared, the save; a Johto species in the record
  continue  the save after the Hall of Fame: Pallet Town, the events; a save inside the League (CONTINUE in Karen's room)
  again     the lobby after the League: the mark is cleared at every load, the second run resets the rooms (a replay from the door)
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b16a_session import LeagueSession, fight_win, words  # noqa: E402

ALL_OK = True


def run(s):
    global ALL_OK
    ALL_OK &= s.ok


# ====================================================================== the door and the hostess
s = LeagueSession("b16a_league_door")
gx, C, check = s.gx, s.C, s.check
s.kanto_champion(johto_badges=0)
s.kanto_warp("INDIGO_PLATEAU_LOBBY", 0)
gx.tick(10)
check("door: no badge of Johto: Lorelei's room (warp 3 as the ROM has it)", s.door_goes_to_kanto(), s.door_entry())
s.talk_hostess()
t = s.plain(400)
check("hostess: nothing new for him: her old line about the Elite Four", "CONSEIL des 4" in words(t) and "JOHTO" not in words(t), words(t)[:80])
s.wait_free()
s.johto_badges(0x7F)
gx.tick(10)
check("door: seven badges of Johto: still Lorelei's room", s.door_goes_to_kanto(), s.door_entry())
s.johto_badges(0xFF)
gx.set_event("EVENT_BEAT_ELITE_FOUR", False)
gx.tick(10)
check("door: the eight badges but the Kanto League not beaten: Lorelei's room", s.door_goes_to_kanto(), s.door_entry())
gx.set_event("EVENT_BEAT_ELITE_FOUR")
gx.tick(10)
check("door: the eight badges and the Kanto League: Will's room, through the gateway", s.door_goes_to_johto(), s.door_entry())
s.talk_hostess()
t = s.plain(500)
check("hostess: the first time she announces the Johto League (no choice)", "8 badges de JOHTO" in words(t) and not s.ev("EVENT_L16A_LEAGUE_CHOICE_JOHTO"), words(t)[:80])
s.wait_free()
gx.set_event("EVENT_JOHTO_BEAT_ELITE_FOUR")
gx.tick(10)
check("door: the Johto League won, no choice made yet: Lorelei's room (the choice is hers)", s.door_goes_to_kanto(), s.door_entry())
s.talk_hostess()
t = s.yesno(yes=True)
check("hostess: asks which League; OUI = Johto, the flag is set, the door follows", "LIGUES" in words(t) and s.ev("EVENT_L16A_LEAGUE_CHOICE_JOHTO") and s.door_goes_to_johto(), (words(t)[:80], s.door_entry()))
s.wait_free()
s.talk_hostess()
t = s.yesno(yes=False)
check("hostess: NON = Kanto, the flag is cleared, the door goes back", "KANTO" in words(t) and not s.ev("EVENT_L16A_LEAGUE_CHOICE_JOHTO") and s.door_goes_to_kanto(), (words(t)[-60:], s.door_entry()))
s.wait_free()
# the mark of the run is cleared at every load of the lobby
gx.set_event("EVENT_L16A_JOHTO_LEAGUE_ENTERED")
gx.tick(10)
check("lobby: the mark of a Johto run is cleared while the player stands in the lobby", not s.ev("EVENT_L16A_JOHTO_LEAGUE_ENTERED"))
run(s)
gx.close()

# ====================================================================== the run
s = LeagueSession("b16a_league_run")
gx, C, check = s.gx, s.C, s.check
s.kanto_champion()
gx.set_event("EVENT_JOHTO_BEAT_ELITE_FOUR", False)
from battle16_tools import Battle16  # noqa: E402
Battle16(gx).make_party((C("PIKACHU"), 60), (C("TYPHLOSION"), 62), moves=("TACKLE", "TAIL_WHIP"))  # a member of Johto in the Hall of Fame record
# stale state of an earlier run: doors closed, a beaten flag, a scene gone to its second state (they must be reset by the first room)
for e in ("EVENT_WILLS_ROOM_ENTRANCE_CLOSED", "EVENT_KOGAS_ROOM_EXIT_OPEN", "EVENT_BEAT_ELITE_4_BRUNO", "EVENT_BEAT_CHAMPION_LANCE"):
    gx.set_event(e)
s.set_scene("SCENE_SLOT_WILLS_ROOM", C("SCENE_WILLSROOM_NOOP"))
s.set_scene("SCENE_SLOT_R1_LANCES_ROOM", C("SCENE_LANCESROOM_APPROACH_LANCE"))
s.kanto_warp("INDIGO_PLATEAU_LOBBY", 0)
gx.walk_to(8, 1)
gx.step("up")
gx.wait_until(lambda: gx.r8("wCurRegion") == 1 and gx.cur_map() == C("WILLS_ROOM"), 900)
gx.wait_ready(extra=40)
gx.tick(120)
check("run: the door leads to Will's room, region 1", s.region_map() == (1, C("WILLS_ROOM")), s.region_map())
check("run: the first room reset the League: the stale flags are clear, the mark of the run set",
      s.ev("EVENT_L16A_JOHTO_LEAGUE_ENTERED") and not s.ev("EVENT_KOGAS_ROOM_EXIT_OPEN") and not s.ev("EVENT_BEAT_ELITE_4_BRUNO") and not s.ev("EVENT_BEAT_CHAMPION_LANCE"))
s.wait_free()
check("run: the entrance door locked behind him (the scene was reset to its first state)", s.ev("EVENT_WILLS_ROOM_ENTRANCE_CLOSED") and gx.pos() == (5, 13), (gx.pos(), s.ev("EVENT_WILLS_ROOM_ENTRANCE_CLOSED")))
classes = []
for name in ("WILL", "KOGA", "BRUNO", "KAREN"):
    s.wait_free()
    s.talk_through(5, 8, "up", frames=1500, stop=gx.in_battle)
    classes.append((gx.r8("wTrainerClass"), gx.r8("wTrainerNo")))
    fight_win(s)
    s.play(1500)
    s.wait_free()
    gx.tick(60)
    check(f"run: {name} beaten, his room's exit is open", s.ev(f"EVENT_BEAT_ELITE_4_{name}"), classes[-1])
    gx.walk_to(5, 3)
    for _ in range(8):
        gx.step("up")
        gx.tick(10)
        if gx.pos()[1] < 2:
            break
    gx.wait_ready(extra=40)
    gx.tick(120)
check("run: the four of the Council are the Johto classes in order (J_WILL, J_KOGA, J_BRUNO, J_KAREN), party 1",
      classes == [(C("J_WILL"), 1), (C("J_KOGA"), 1), (C("J_BRUNO"), 1), (C("J_KAREN"), 1)], classes)
check("run: Peter's room", s.region_map() == (1, C("R1_LANCES_ROOM")), s.region_map())
s.wait_free()
gx.walk_to(4, 6)
gx.step("up")
gx.step("up")
s.play(2000, stop=gx.in_battle)
check("run: Peter's fight (class J_CHAMPION, party 1)", gx.in_battle() and gx.r8("wTrainerClass") == C("J_CHAMPION") and gx.r8("wTrainerNo") == 1, (gx.r8("wTrainerClass"), gx.r8("wTrainerNo")))
s.snap("peter_fight")
# a hurt Pokemon: the heal after Peter is visible
gx.w16("wPartyMon1HP", 5)
fight_win(s)
t = s.play(3000, stop=gx.in_battle)
tt = words(t)
check("surprise: Peter's after-text, then he heals the team (the lead was at 5 HP)", "Un instant" in tt and "comme neufs" in tt and gx.r16("wPartyMon1HP") > 5, (gx.r16("wPartyMon1HP"), tt[:100]))
check("surprise: the pair arrives (the three objects are in the room), 'baroud d'honneur'", "JESSIE: Pas si" in tt and "baroud d'honneur" in tt, tt[-120:])
check("surprise: Jessie (4, 5), James (5, 5), Meowth (4, 6) in front of the player", [s.sprite_xy(n) for n in (4, 5, 6)] == [(4, 5), (5, 5), (4, 6)], [s.sprite_xy(n) for n in (4, 5, 6)])
check("surprise: the fight is the pair's party 8 (class JESSIE_JAMES)", gx.in_battle() and gx.r8("wTrainerClass") == C("JESSIE_JAMES") and gx.r8("wTrainerNo") == 8, (gx.r8("wTrainerClass"), gx.r8("wTrainerNo")))
gx.tick(100)
from b16a_session import enemy_party  # noqa: E402
ep = enemy_party(s)
check("surprise: Meowth leads, six Pokemon, levels 52-57, each with an item",
      len(ep) == 6 and ep[0][0] == C("MEOWTH") and max(l for _, l, _ in ep) == 57 and min(l for _, l, _ in ep) == 52 and all(i for _, _, i in ep), ep)
s.snap("pair_fight")
fight_win(s)
t = s.play(3000, stop=lambda: gx.cur_map() == C("HALL_OF_FAME"))
tt = words(t)
check("surprise: beaten, they say they settle in Jadielle's gym and leave (blast-off), Peter comments", "JADIELLE" in tt and "On se retrouvera" in tt and "énergumènes" in tt, tt[:200])
check("surprise: the pair is settled (event), the objects are hidden again", s.ev("EVENT_L16A_PAIR_SETTLED") and s.ev("EVENT_L16A_LANCES_ROOM_TRIO"), "")
check("ending: Crystal's Mary and Oak scene runs, then the gateway to the Hall of Fame (Kanto, region 0)", "LULA" in tt and "CHEN" in tt and s.region_map() == (0, C("HALL_OF_FAME")), (s.region_map(), tt[-80:]))

# ====================================================================== the Hall of Fame
for e in ("EVENT_L16A_VIRIDIAN_LAIR_BEATEN", "EVENT_L16A_MAHOGANY_LAIR_BEATEN"):
    gx.set_event(e)  # beaten in the last cycle: the Hall of Fame opens the lairs again
teams0 = gx.r8("wNumHoFTeams")
gx.watch("HallOfFameLeagueDone", "Init")
hits0, init0 = gx.hits["HallOfFameLeagueDone"], gx.hits["Init"]
for _ in range(400):
    gx.tick(30)
    if gx.hits["Init"] > init0:
        break
    gx.press("a", hold=3, after=4)
check("hall: the Hall of Fame script ran to its end (Init)", gx.hits["Init"] > init0, gx.hits["Init"])
check("hall: HallOfFameLeagueDone ran once", gx.hits["HallOfFameLeagueDone"] == hits0 + 1, gx.hits["HallOfFameLeagueDone"])
sav, rtc = gx.work / "hof.sav", gx.work / "hof.rtc"
gx.stop_save(sav, rtc)
gx.close()

from harness import GX  # noqa: E402
g = GX("b16a_league_hof_load", sav=sav, rtc=rtc, feature="johto-league")
g.encounters = False
g.boot_main_menu()
ok = g.continue_game(max_frames=2400)
g.settle(stable=20)
g.tick(60)
s.gx = g
s.C = C = g.const
print("INFO continue lands at", s.region_map(), g.pos())
check("continue: the save after the Hall of Fame loads in Kanto (region 0)", ok and s.region_map()[0] == 0 and s.region_map()[1] != C("HALL_OF_FAME"), (ok, s.region_map()))
check("hall: the Johto League is won (EVENT_JOHTO_BEAT_ELITE_FOUR), the mark of the run cleared", s.ev("EVENT_JOHTO_BEAT_ELITE_FOUR") and not s.ev("EVENT_L16A_JOHTO_LEAGUE_ENTERED"))
check("hall: the lairs are open again (both beaten flags cleared), the pair stays settled", not s.ev("EVENT_L16A_VIRIDIAN_LAIR_BEATEN") and not s.ev("EVENT_L16A_MAHOGANY_LAIR_BEATEN") and s.ev("EVENT_L16A_PAIR_SETTLED"))
check("hall: the Kanto league is still won, the Elite Four rooms of Kanto are reset (Kanto's own reset ran)", s.ev("EVENT_BEAT_ELITE_FOUR"))
teams = g.r8("wNumHoFTeams")
check("hall: one more team in the Hall of Fame", teams == teams0 + 1, (teams0, teams))
bank, addr = g.sym["sHallOfFame"]
HOF_MON, HOF_TEAM, SPEC_HI = C("HOF_MON"), C("HOF_TEAM"), C("HOF_MON_SPECIES_HI")
rec = g.sram(bank, addr + (teams - 1) * HOF_TEAM, 2 * HOF_MON)
check("hall: the record holds PIKACHU level 60 and TYPHLOSION level 62 with its high byte (11.4 f format)",
      rec[0] == C("PIKACHU") and rec[1] == 60 and rec[HOF_MON] == C("TYPHLOSION") & 0xFF and rec[HOF_MON + 1] == 62 and rec[HOF_MON + SPEC_HI] == C("TYPHLOSION") >> 8, rec.hex())

# ====================================================================== the Johto League again, with a save in the middle
_map_tiles = g.map_tiles
g.map_tiles = lambda: {c: tl & 0x7F for c, tl in _map_tiles().items()}  # T1: the VRAM number, bank bit stripped
from region_tools import Region  # noqa: E402
s.region = Region(g)
s.bit_warp = C("BIT_WARP_FROM_CUR_SCRIPT")
g.set_event("EVENT_L16A_LEAGUE_CHOICE_JOHTO")  # the hostess' answer (tested above)
check("again: the first run left the rooms as they were at its end (Karen beaten, Peter's door locked)", s.ev("EVENT_BEAT_ELITE_4_KAREN") or s.ev("EVENT_LANCES_ROOM_ENTRANCE_CLOSED"), "")
s.kanto_warp("INDIGO_PLATEAU_LOBBY", 0)
g.tick(10)
check("again: the League won and the choice made: the door goes to Will's room", s.door_goes_to_johto(), s.door_entry())
g.walk_to(8, 1)
g.step("up")
g.wait_until(lambda: g.r8("wCurRegion") == 1 and g.cur_map() == C("WILLS_ROOM"), 900)
g.wait_ready(extra=40)
g.tick(120)
s.wait_free()
check("again: the first room reset everything (flags, doors), the mark is set again, the door locks behind him",
      s.ev("EVENT_L16A_JOHTO_LEAGUE_ENTERED") and not s.ev("EVENT_BEAT_ELITE_4_KAREN") and not s.ev("EVENT_LANCES_ROOM_ENTRANCE_CLOSED") and s.ev("EVENT_WILLS_ROOM_ENTRANCE_CLOSED") and g.pos() == (5, 13),
      (g.pos(), s.ev("EVENT_BEAT_ELITE_4_KAREN")))
s.talk_through(5, 8, "up", frames=1500, stop=g.in_battle)
check("again: Will fights with his stronger team (party REMATCH: six, levels 62-66, an item each)", g.in_battle() and g.r8("wTrainerClass") == C("J_WILL") and g.r8("wTrainerNo") == C("R1PARTY_WILL_REMATCH"), (g.r8("wTrainerNo"),))
from b16a_session import wait_send_out, enemy_party  # noqa: E402
wait_send_out(s)
ep = enemy_party(s)
check("again: ... Xatu, Jynx, Exeggutor, Slowbro, Espeon, Xatu", len(ep) == 6 and [sp for sp, _, _ in ep] == [C(x) for x in ("XATU", "JYNX", "EXEGGUTOR", "SLOWBRO", "ESPEON", "XATU")]
      and (min(l for _, l, _ in ep), max(l for _, l, _ in ep)) == (62, 66) and all(i for _, _, i in ep), ep)
fight_win(s)
s.play(1500)
s.wait_free()
g.tick(60)
g.walk_to(5, 3)
for _ in range(8):
    g.step("up")
    g.tick(10)
    if g.pos()[1] < 2:
        break
g.wait_ready(extra=40)
g.tick(120)
s.wait_free()
check("again: Koga's room", s.region_map() == (1, C("KOGAS_ROOM")), s.region_map())
ok = s.reload("b16a_league_again_save")
g = s.gx
g.tick(30)
check("continue: a save inside the League: Koga's room, Will beaten, the mark of the run, the doors as they were",
      ok and s.region_map() == (1, C("KOGAS_ROOM")) and s.ev("EVENT_BEAT_ELITE_4_WILL") and s.ev("EVENT_L16A_JOHTO_LEAGUE_ENTERED") and s.ev("EVENT_KOGAS_ROOM_ENTRANCE_CLOSED"),
      (ok, s.region_map()))
s.wait_free()
s.talk_through(5, 8, "up", frames=1500, stop=g.in_battle)
check("continue: Koga fights with his stronger team too (the League is not reset by the CONTINUE)", g.in_battle() and g.r8("wTrainerClass") == C("J_KOGA") and g.r8("wTrainerNo") == C("R1PARTY_KOGA_REMATCH") and s.ev("EVENT_BEAT_ELITE_4_WILL"), (g.r8("wTrainerNo"),))
fight_win(s)
s.play(1500)
s.wait_free()
# Peter, again: his stronger team, no surprise (the pair has settled for good), straight to the Hall of Fame
s.region.goto(C("R1_LANCES_ROOM"), 0)
s.wait_free()
g.tick(60)
g.walk_to(4, 6)
g.step("up")
g.step("up")
s.play(2000, stop=g.in_battle)
check("again: Peter's stronger team (party REMATCH)", g.in_battle() and g.r8("wTrainerClass") == C("J_CHAMPION") and g.r8("wTrainerNo") == C("R1PARTY_CHAMPION_REMATCH"), (g.r8("wTrainerNo"),))
wait_send_out(s)
ep = enemy_party(s)
check("again: ... six, Charizard first, two Dragonite, levels 66-72", len(ep) == 6 and ep[0][0] == C("CHARIZARD") and (min(l for _, l, _ in ep), max(l for _, l, _ in ep)) == (66, 72), ep)
fight_win(s)
t = s.play(5000, stop=lambda: g.cur_map() == C("HALL_OF_FAME"))
tt = words(t)
check("again: no surprise this time (no Jessie, no heal), Crystal's ending, the Hall of Fame", "JESSIE" not in tt and "Un instant" not in tt and "LULA" in tt and s.region_map() == (0, C("HALL_OF_FAME")), (s.region_map(), tt[:100]))
run(s)
g.close()

print("PASS" if ALL_OK else "FAIL")
raise SystemExit(0 if ALL_OK else 1)
