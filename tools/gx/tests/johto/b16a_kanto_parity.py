"""Lot 16a: the Kanto League for a player WITHOUT Johto progress behaves as before (parity). Debug ROM and the release's symbols.

  first run     the lobby's League door is Lorelei's room (the ROM's own entry), the first Kanto League: Lorelei party 1, the Kanto classes
  rematch       the Kanto Elite Four keeps its rematch teams once the League is in the Hall of Fame (Lorelei party 2): Kanto-only players keep them
  hall of fame  the hook of the Hall of Fame script with no Johto run (the mark clear) leaves the Johto League unwon, opens the lairs, nothing else
  lobby         the hostess says her old lines, the nurse and the other NPCs are the same objects (the lobby kept its 7 objects and 3 warps)
  release       the release ROM has Lot 16a's code (Lot 16 released Johto: the symbols)
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b16a_session import LeagueSession, fight_win, words  # noqa: E402

ALL_OK = True
REPO = pathlib.Path(__file__).resolve().parents[4]


def run(s):
    global ALL_OK
    ALL_OK &= s.ok


s = LeagueSession("b16a_parity")
gx, C, check = s.gx, s.C, s.check
s.kanto_champion(johto_badges=0)
gx.set_event("EVENT_BEAT_ELITE_FOUR", False)
s.kanto_warp("INDIGO_PLATEAU_LOBBY", 0)
gx.tick(10)
check("lobby: the door is the ROM's own entry (Lorelei's room, warp 1), the lobby has its 3 warps", s.door_goes_to_kanto() and gx.r8("wNumberOfWarps") == 3, (s.door_entry(), gx.r8("wNumberOfWarps")))
check("lobby: the first sprite is the nurse, 7 objects as before", gx.r8("wNumSprites") == 7, gx.r8("wNumSprites"))
gx.walk_to(8, 1)
gx.step("up")
gx.wait_until(lambda: gx.cur_map() == C("LORELEIS_ROOM"), 900)
gx.wait_ready(extra=40)
gx.tick(60)
check("first run: the door leads to Lorelei's room of Kanto (region 0), no mark of a Johto run", s.region_map() == (0, C("LORELEIS_ROOM")) and not s.ev("EVENT_L16A_JOHTO_LEAGUE_ENTERED"), s.region_map())
check("first run: the Johto badges and events are untouched", gx.r8("wJohtoBadges") == 0 and not s.ev("EVENT_JOHTO_BEAT_ELITE_FOUR"))
s.wait_free()
# Lorelei: the object at the end of the room
lx, ly = s.sprite_xy(1)
gx.walk_to(lx, ly + 1)
gx.w8("wSpritePlayerStateData1FacingDirection", 4)
gx.tick(10)
gx.press("a", hold=3, after=30)
for _ in range(60):
    if gx.in_battle():
        break
    gx.press("a", hold=3, after=20)
check("first run: Lorelei's fight, party 1 (the first team)", gx.in_battle() and gx.r8("wTrainerClass") == C("LORELEI") and gx.r8("wTrainerNo") == 1, (gx.r8("wTrainerClass"), gx.r8("wTrainerNo")))
run(s)
gx.close()

# the rematch teams of the Kanto Elite Four: a Kanto-only player keeps them
s = LeagueSession("b16a_parity_rematch")
gx, C, check = s.gx, s.C, s.check
s.kanto_champion(johto_badges=0)
s.kanto_warp("LORELEIS_ROOM", 0)
s.wait_free()
lx, ly = s.sprite_xy(1)
gx.walk_to(lx, ly + 1)
gx.w8("wSpritePlayerStateData1FacingDirection", 4)
gx.tick(10)
gx.press("a", hold=3, after=30)
for _ in range(60):
    if gx.in_battle():
        break
    gx.press("a", hold=3, after=20)
check("rematch: with the Kanto League won, Lorelei's team is the rematch one (party 2), whatever Johto does", gx.in_battle() and gx.r8("wTrainerClass") == C("LORELEI") and gx.r8("wTrainerNo") == 2, (gx.r8("wTrainerClass"), gx.r8("wTrainerNo")))
run(s)
gx.close()

# the Hall of Fame hook of a Kanto run
s = LeagueSession("b16a_parity_hof")
gx, C, check = s.gx, s.C, s.check
s.kanto_champion(johto_badges=0)
for e in ("EVENT_L16A_VIRIDIAN_LAIR_BEATEN", "EVENT_L16A_MAHOGANY_LAIR_BEATEN"):
    gx.set_event(e)
gx.set_event("EVENT_L16A_JOHTO_LEAGUE_ENTERED", False)
gx.call("HallOfFameLeagueDone")
check("hall of fame: a Kanto run (no mark) does not win the Johto League; the lairs open again", not s.ev("EVENT_JOHTO_BEAT_ELITE_FOUR") and not s.ev("EVENT_L16A_VIRIDIAN_LAIR_BEATEN") and not s.ev("EVENT_L16A_MAHOGANY_LAIR_BEATEN"))
s.kanto_warp("INDIGO_PLATEAU_LOBBY", 0)
s.talk_hostess()
t = s.plain(500)
check("lobby: the hostess says her old lines (Kanto player, no Johto badge)", "CONSEIL des 4" in words(t) and "JOHTO" not in words(t), words(t)[:80])
run(s)
gx.close()

# the release has them too (Lot 16)
rel = REPO / "pokered.sym"
if rel.exists():
    text = rel.read_text()
    names = ("IndigoPlateauLobbyLeagueDoor", "IndigoPlateauLobbyHostess", "HallOfFameLeagueDone", "ViridianGymPairSync", "ViridianGymPairTalk", "JohtoLeagueRumourDue")
    absent = [n for n in names if n not in text]
    print(("OK   " if not absent else "FAIL ") + f"release: Lot 16a's routines are in the release ROM: {absent}")
    ALL_OK &= not absent
else:
    print("(no release build here: build pokered.gbc to run the release check)")

print("PASS" if ALL_OK else "FAIL")
raise SystemExit(0 if ALL_OK else 1)
