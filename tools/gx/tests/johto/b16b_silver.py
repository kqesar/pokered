"""Lot 16b: the way to Mt. Silver and Gold at its top (docs/johto-postgame.md). Debug ROM, the real maps.

  gate     the west guard of the Route 22 hub (the way to Route 28) steps away with the 16 badges AND the Johto League, not before; the badges
           alone, the League alone, 15 badges and the Kanto-only player all see him
  road     the hub's west door is the gateway to Route 28; Route 28 connects west to Mt. Silver's outside, whose door leads to the first cave room;
           the rooms' warps lead on to the summit (every warp's destination exists)
  gold     the summit: Gold (class J_RED, party 2: the manga's team, levels 75-82), silent; the win hides him for good, heals the team and shows
           the closing line; a defeat is the ordinary blackout and Gold stays; CONTINUE keeps both outcomes
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b16a_session import LeagueSession, enemy_party, fight_lose, fight_win, party_hp, wait_send_out, words  # noqa: E402

ALL_OK = True


def run(s):
    global ALL_OK
    ALL_OK &= s.ok


def west_guard_hidden(s):
    t = s.C("TOGGLE_ROUTE_22_GATE_GUARD_WEST")
    return bool(s.gx.r8("wToggleableObjectFlags", t // 8) >> (t % 8) & 1)


def east_guard_hidden(s):
    t = s.C("TOGGLE_ROUTE_22_GATE_GUARD_EAST")
    return bool(s.gx.r8("wToggleableObjectFlags", t // 8) >> (t % 8) & 1)


# ====================================================================== the gate
s = LeagueSession("b16b_gate")
gx, C, check = s.gx, s.C, s.check
check("ids: the toggle is the next after the Viridian trio ($F8), shown by default", C("TOGGLE_ROUTE_22_GATE_GUARD_WEST") == 0xF8 and C("TOGGLE_VIRIDIAN_GYM_MEOWTH") == 0xF7)
cases = [
    ("a Kanto-only player (7 Kanto badges, none of Johto)", dict(kanto=0x7F, johto=0x00, league=False)),
    ("the sixteen badges but no Johto League", dict(kanto=0xFF, johto=0xFF, league=False)),
    ("the League but only 15 badges (one Johto badge short)", dict(kanto=0xFF, johto=0x7F, league=True)),
    ("the League but only 15 badges (one Kanto badge short)", dict(kanto=0x7F, johto=0xFF, league=True)),
]
s.kanto_champion()
for label, c in cases:
    gx.w8("wObtainedBadges", c["kanto"])
    gx.w8("wJohtoBadges", c["johto"])
    gx.set_event("EVENT_JOHTO_BEAT_ELITE_FOUR", c["league"])
    s.kanto_warp("ROUTE_22_GATE", 0)
    gx.tick(40)
    check(f"gate: {label}: the west guard stays", not west_guard_hidden(s), gx.r8("wToggleableObjectFlags", C("TOGGLE_ROUTE_22_GATE_GUARD_WEST") // 8))
s.kanto_champion()
gx.set_event("EVENT_JOHTO_BEAT_ELITE_FOUR")
gx.set_event("EVENT_GIOVANNI_LEFT_GYM", False)
s.kanto_warp("ROUTE_22_GATE", 0)
gx.tick(40)
check("gate: the sixteen badges and the Johto League: the west guard steps away", west_guard_hidden(s))
s.snap("hub_west_open")
gx.walk_to(1, 6)
gx.wait_ready()
gx.step("left")
gx.wait_until(lambda: gx.r8("wCurRegion") == 1, 900)
gx.wait_ready(extra=40)
gx.tick(60)
check("gate: the west mat is the gateway to Route 28 (region 1)", s.region_map() == (1, C("ROUTE_28")), s.region_map())

# ====================================================================== the road
check("road: Route 28's arrival is on the east side of the map", gx.pos()[0] >= 28, gx.pos())
rc = (root := pathlib.Path(__file__).resolve().parents[4]) / "data/maps/johto/r1"
r28, outside = (rc / "Route28.asm").read_text(), (rc / "SilverCaveOutside.asm").read_text()
check("road: Route 28 and Mt. Silver's outside are connected to each other (offsets -9 and 9)",
      "connection west, SilverCaveOutside, SILVER_CAVE_OUTSIDE, -9" in r28 and "connection east, Route28, ROUTE_28, 9" in outside)
s.warp("SILVER_CAVE_OUTSIDE", arrive=(18, 12))
check("road: Mt. Silver's outside, region 1", s.region_map() == (1, C("SILVER_CAVE_OUTSIDE")), s.region_map())
ok = gx.walk_to(18, 12)
gx.wait_ready()
gx.step("up")
gx.wait_until(lambda: gx.cur_map() == C("SILVER_CAVE_ROOM_1"), 900)
gx.wait_ready(extra=40)
check("road: the cave's door leads to the first room", s.region_map() == (1, C("SILVER_CAVE_ROOM_1")), (ok, s.region_map(), gx.pos()))
run(s)
gx.close()

# ====================================================================== every warp of the mountain leads somewhere
import re  # noqa: E402

maps = {p.stem: p.read_text() for p in rc.glob("SilverCave*.asm")}
maps["Route28"] = r28
const_of = {}
for stem, t in maps.items():
    m = re.search(r"johto_map_header \w+, (\w+),", t)
    const_of[m.group(1)] = stem
bad = []
for stem, t in maps.items():
    for dest, wid in re.findall(r"^\s*warp_event\s+\d+,\s*\d+,\s*(\w+),\s*(\d+)", t, re.M):
        if dest in const_of:
            n = len(re.findall(r"^\s*warp_event", maps[const_of[dest]], re.M)) + len(re.findall(r"^\s*gateway_warp", maps[const_of[dest]], re.M))
            if int(wid) > n:
                bad.append((stem, dest, wid))
print("OK  " if not bad else "FAIL", "road: every warp of Route 28 and the Silver Cave maps names an existing warp", bad)
ALL_OK &= not bad
room3 = maps["SilverCaveRoom3"]
print("OK  " if "SPRITE_R1_GOLD" in room3 and "R1PARTY_RED_GOLD" in room3 else "FAIL", "road: the summit's object is Gold's")

# ====================================================================== Gold
GOLD_CELL = (9, 10)


def to_summit(name, hp_low=False):
    s = LeagueSession(name)
    s.kanto_champion()
    s.gx.set_event("EVENT_JOHTO_BEAT_ELITE_FOUR")
    s.gateway("ROUTE_26")
    s.warp("SILVER_CAVE_ROOM_3", arrive=(9, 12))
    s.gx.tick(30)
    return s


s = LeagueSession("b16b_gold_early")
gx, C, check = s.gx, s.C, s.check
s.kanto_champion()
gx.set_event("EVENT_JOHTO_BEAT_ELITE_FOUR", False)
s.gateway("ROUTE_26")
s.warp("SILVER_CAVE_ROOM_3", arrive=(9, 12))
gx.tick(30)
check("gold: before the Johto League the summit is empty", s.obj_hidden(1), s.obj_hidden(1))
run(s)
gx.close()

s = to_summit("b16b_gold_win")
gx, C, check = s.gx, s.C, s.check
check("gold: the summit's object stands at (9, 10), facing up, visible", s.sprite_xy(1) == GOLD_CELL and not s.obj_hidden(1), (s.sprite_xy(1), s.obj_hidden(1)))
s.stand(9, 11, "up")
s.snap("gold_before")
gx.press("a", hold=3, after=30)
t = s.play(1500, stop=gx.in_battle)
check("gold: silent ('...'), then the fight: class J_RED, party 2", gx.in_battle() and gx.r8("wTrainerClass") == C("J_RED") and gx.r8("wTrainerNo") == 2, (gx.r8("wTrainerClass"), gx.r8("wTrainerNo"), t))
seen = False
for _ in range(80):
    seen = seen or s.on_screen("GOLD")
    if seen:
        gx.tick(40)
        s.snap("gold_intro")
        break
    gx.tick(4)
check("gold: the intro names GOLD (the class name)", seen, s.screen())
wait_send_out(s)
s.snap("gold_battle")
ep = enemy_party(s)
want = [C(n) for n in ("SUDOWOODO", "AMBIPOM", "MANTINE", "POLITOED", "TOGEKISS", "TYPHLOSION")]
check("gold: the manga's six, Typhlosion last, levels 75-82", [e[0] for e in ep] == want and (min(l for _, l, _ in ep), max(l for _, l, _ in ep)) == (75, 82), ep)
check("gold: every one holds an item", all(e[2] for e in ep), ep)
gx.w16("wPartyMon1HP", 1)
fight_win(s)
t = s.play(2400)
s.wait_free()
check("gold: won: the farewell, then the closing line", "MONT ARGENT" in words(t) and "DRESSEUR" in words(t), words(t)[-120:])
check("gold: he is gone for good (Crystal's flag) and the win is recorded", s.ev("EVENT_RED_IN_MT_SILVER") and s.ev("EVENT_L16B_GOLD_BEATEN"), (s.ev("EVENT_RED_IN_MT_SILVER"), s.ev("EVENT_L16B_GOLD_BEATEN")))
check("gold: the team is healed (Crystal's script)", min(party_hp(s)) > 1, party_hp(s))
s.snap("gold_after")
ok = s.reload("b16b_gold_win_save")
gx = s.gx
gx.tick(30)
check("gold: CONTINUE: he is still gone", ok and s.ev("EVENT_RED_IN_MT_SILVER") and s.obj_hidden(1), (ok, s.obj_hidden(1)))
run(s)
gx.close()

s = to_summit("b16b_gold_lose")
gx, C, check = s.gx, s.C, s.check
s.stand(9, 11, "up")
gx.press("a", hold=3, after=30)
s.play(1500, stop=gx.in_battle)
check("gold lost: the fight starts", gx.in_battle() and gx.r8("wTrainerNo") == 2)
fight_lose(s)
gx.tick(120)
check("gold lost: the blackout to the last heal point, the party healed, nothing recorded",
      gx.cur_map() != C("SILVER_CAVE_ROOM_3") and min(party_hp(s)) > 1 and not s.ev("EVENT_L16B_GOLD_BEATEN") and not s.ev("EVENT_RED_IN_MT_SILVER"),
      (hex(gx.cur_map()), party_hp(s)))
s.gateway("ROUTE_26")  # the blackout woke the player in Kanto (the heal point)
s.warp("SILVER_CAVE_ROOM_3", arrive=(9, 12))
gx.tick(30)
check("gold lost: back at the summit he is still there", s.sprite_xy(1) == GOLD_CELL and not s.obj_hidden(1), (s.sprite_xy(1), s.obj_hidden(1)))
run(s)
gx.close()

print("PASS" if ALL_OK else "FAIL")
raise SystemExit(0 if ALL_OK else 1)
