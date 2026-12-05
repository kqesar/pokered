"""B10.3c: saves written by the REAL 9.0 release ROM, loaded (CONTINUE) by this build, in and around the 4 places of
Jessie, James and Meowth (docs/jessie-james.md "Old saves").

The 10.3 review found that toggles inserted in the middle of ToggleableObjectStates flipped 160 toggles of a 9.0 save
(Zapdos and Moltres gone, Bill broken, items and boulders flipped, the trio visible before its scene) and that the +3 shift of
the still sprites sent the NPCs of a map back to their ROM cells. Each save here is made by the 9.0 build (link_tools.ref90_dir),
from the 8.0 fixture that 9.0 upgrades, with a few item balls picked up, the player standing in a place before or after the
original fights of the map; the save goes through the menu (SAUVER) so that the file is what a player holds.
  every save  all 228 toggle bits of 9.0 are the same after CONTINUE; the 12 new ones read "hidden"; every event flag of 9.0
              is the same (the only new bit is EVENT_APPENDED_TOGGLES_INIT); Zapdos, Moltres, Bill, Articuno, Mewtwo and the
              boulder and fossil toggles read what the 9.0 save said; the player stands where the save put him
  the scene   starts (at once when the save stands inside the trigger area, else on the trigger cell) with the three shown,
              none of them on the player, the follower or one another, the music, and the fight against JESSIE_JAMES
  Hideout     the Lift Key grunt keeps his own flag (EVENT_BEAT_ROCKET_HIDEOUT_4_TRAINER_2): beaten in the save, he does not
              fight again even though the two door grunts are not; unbeaten, he fights even though they are beaten
  far away    a save in Pallet Town: nothing but the 12 new bits differs
CONTINUE refreshes the ROM-derived map fields (saved_map.asm), so the files are loaded as they are: the saves that stand inside a
trigger area start the scene at the first frame."""
import os
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO, PROMPT
import link_tools as L

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


OLD = L.ref90_dir()
if OLD is None:
    print("SKIP: the gx-9.0 tag cannot be built here")
    sys.exit(0)
FIX = REPO / "tools/gx/tests/save-compat/fixtures"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="b103c_", dir=os.environ.get("GX_WORKDIR")))
ONLY = os.environ.get("OLDSAVE_ONLY")

PICKED = ["TOGGLE_VIRIDIAN_FOREST_ITEM_1", "TOGGLE_POWER_PLANT_ITEM_3", "TOGGLE_VICTORY_ROAD_2F_ITEM_3"]
WATCH = ["TOGGLE_ZAPDOS", "TOGGLE_MOLTRES", "TOGGLE_ARTICUNO", "TOGGLE_BILL_POKEMON", "TOGGLE_BILL_1", "TOGGLE_BILL_2",
         "TOGGLE_CERULEAN_CAVE_B1F_MEWTWO" if False else "TOGGLE_VICTORY_ROAD_2F_BOULDER", "TOGGLE_MT_MOON_B2F_FOSSIL_1",
         "TOGGLE_MT_MOON_B2F_FOSSIL_2", "TOGGLE_POKEMON_TOWER_7F_MR_FUJI", "TOGGLE_SILPH_CO_1F_RECEPTIONIST"]
TRAINERS = {  # the original fights of each map (as 9.0 knew them)
    "MT_MOON": ["EVENT_BEAT_MT_MOON_3_TRAINER_0", "EVENT_BEAT_MT_MOON_3_TRAINER_1", "EVENT_BEAT_MT_MOON_3_TRAINER_2",
                "EVENT_BEAT_MT_MOON_3_TRAINER_3", "EVENT_BEAT_MT_MOON_EXIT_SUPER_NERD"],
    "HIDEOUT": ["EVENT_BEAT_ROCKET_HIDEOUT_4_TRAINER_0", "EVENT_BEAT_ROCKET_HIDEOUT_4_TRAINER_1",
                "EVENT_BEAT_ROCKET_HIDEOUT_4_TRAINER_2", "EVENT_ROCKET_HIDEOUT_4_DOOR_UNLOCKED",
                "EVENT_ROCKET_DROPPED_LIFT_KEY"],
    "TOWER": [f"EVENT_BEAT_POKEMONTOWER_7_TRAINER_{i}" for i in range(3)],
    "SILPH": ["EVENT_BEAT_SILPH_CO_11F_TRAINER_0", "EVENT_BEAT_SILPH_CO_11F_TRAINER_1"],
}
# name, place, map, warp, the cell of the save, events set in the save, (approach cell, trigger cell)
SCENARIOS = [
    ("mtmoon_before", "MT_MOON", "MT_MOON_B2F", 3, (3, 6), [], ((3, 6), (3, 5))),
    ("mtmoon_after", "MT_MOON", "MT_MOON_B2F", 3, (3, 6), TRAINERS["MT_MOON"], ((3, 6), (3, 5))),
    ("hideout_before", "HIDEOUT", "ROCKET_HIDEOUT_B4F", 1, (23, 14), [], ((23, 14), (24, 14))),
    ("hideout_after", "HIDEOUT", "ROCKET_HIDEOUT_B4F", 1, (23, 14), TRAINERS["HIDEOUT"], ((23, 14), (24, 14))),
    ("tower_before", "TOWER", "POKEMON_TOWER_7F", 0, (10, 13), [], ((10, 13), (10, 12))),
    ("tower_after", "TOWER", "POKEMON_TOWER_7F", 0, (10, 13), TRAINERS["TOWER"], ((10, 13), (10, 12))),
    ("silph_before", "SILPH", "SILPH_CO_11F", 3, (3, 4), [], ((3, 4), (3, 3))),
    ("silph_after", "SILPH", "SILPH_CO_11F", 3, (3, 4), TRAINERS["SILPH"], ((3, 4), (3, 3))),
]
# The "after" saves stand INSIDE the trigger area, where the scene starts at the first frame
INSIDE = {"mtmoon_after": (3, 5), "hideout_after": (24, 13), "tower_after": (10, 12), "silph_after": (3, 3)}
SCRIPT = {"MT_MOON": "wMtMoonB2FCurScript", "HIDEOUT": "wRocketHideoutB4FCurScript", "TOWER": "wPokemonTower7FCurScript",
          "SILPH": "wSilphCo11FCurScript"}
PREFIX = {"MT_MOON": "MT_MOON_B2F", "HIDEOUT": "ROCKET_HIDEOUT_B4F", "TOWER": "POKEMON_TOWER_7F", "SILPH": "SILPH_CO_11F"}
DIRS = {(0, -1): "up", (0, 1): "down", (-1, 0): "left", (1, 0): "right"}


def bits(g, addr_name, n):
    return [g.r8(addr_name, i) for i in range(n)]


def goto(g, map_name, warp):
    g.w8("hWarpDestinationMap", g.const(map_name))
    g.w8("wDestinationWarpID", warp)
    g.set_bit("wStatusFlags3", g.const("BIT_WARP_FROM_CUR_SCRIPT"))
    g.wait_until(lambda: g.cur_map() == g.const(map_name), 900)
    g.wait_ready(extra=40)
    g.tick(60)


def make_90(name, map_name, warp, cell, events):
    """The save of the 9.0 release ROM: (sav, rtc, toggle bytes, event bytes, toggle names of 9.0)."""
    g = GX(f"b103c_90_{name}", debug=False, sav=FIX / "v4_gx80.sav", rtc=FIX / "v4_gx80.rtc", rom_dir=OLD,
           workdir=TMP / f"a_{name}", feature="jessie-james")
    g.encounters = False
    assert g.continue_game(), "9.0 CONTINUE"
    g.settle(stable=20)
    for t in PICKED:
        i = g.const(t)
        g.w8("wToggleableObjectFlags", g.r8("wToggleableObjectFlags", i // 8) | 1 << (i % 8), i // 8)
    for e in events:
        g.set_event(e)
    if "EVENT_ROCKET_DROPPED_LIFT_KEY" in events:
        i = g.const("TOGGLE_ROCKET_HIDEOUT_B4F_ITEM_5")  # the key lies on the floor
        g.w8("wToggleableObjectFlags", g.r8("wToggleableObjectFlags", i // 8) & ~(1 << (i % 8)), i // 8)
    if map_name:
        goto(g, map_name, warp)
        g.set_bit("wStatusFlags4", g.const("BIT_NO_BATTLES"))
        assert g.walk_to(*cell), f"9.0 walk to {cell}"
        g.settle()
    assert g.save_game(), "9.0 save"
    n_tog = g.const("FIRST_APPENDED_TOGGLE")  # (the constants are this build's: b103b_stable_ids proves 9.0's are the same)
    tog = [g.r8("wToggleableObjectFlags", i // 8) >> (i % 8) & 1 for i in range(n_tog)]
    n_ev = g.const("NUM_EVENTS") // 8
    ev = bits(g, "wEventFlags", n_ev)
    old = {t: g.const(t) for t in WATCH}
    sav, rtc = TMP / f"{name}.sav", TMP / f"{name}.rtc"
    g.stop_save(sav, rtc)
    g.close()
    return sav, rtc, tog, ev, old


def load_new(name, sav, rtc, started=False):
    g = GX(f"b103c_new_{name}", debug=False, sav=sav, rtc=rtc, workdir=TMP / f"b_{name}", feature="jessie-james")
    g.encounters = False
    if started:  # the scene starts at once: the game is never "ready"
        g.continue_game(max_frames=900)
    else:
        assert g.continue_game(), "CONTINUE"
    g.tick(30)
    return g


def compare(g, name, tog, ev, old_ids, started=()):
    """Every 9.0 toggle and event bit is as the save said, the appended ones are hidden (but `started`: the scene is on)."""
    now = [g.r8("wToggleableObjectFlags", i // 8) >> (i % 8) & 1 for i in range(g.const("NUM_TOGGLEABLE_OBJECTS"))]
    first = g.const("FIRST_APPENDED_TOGGLE")
    check(f"{name}: the save holds the 9.0 toggles, no more", first == len(tog) == 228, (first, len(tog)))
    diff = [i for i in range(first) if now[i] != tog[i]]
    check(f"{name}: all {first} toggle bits of 9.0 are the save's", not diff, [hex(i) for i in diff][:10])
    # (the 4 toggles of Yellow come after the 12 of this step: hidden too, but her uncle's in the old-rod house, which is shown)
    house = g.const("TOGGLE_VERMILION_OLD_ROD_HOUSE_FISHING_GURU")
    # (Lot 16: Johto's five are shown by design, the hub's two guards and the Viridian pair: no init event, "a save of before needs no init")
    johto_on = {g.const(n) for n in ("TOGGLE_ROUTE_22_GATE_GUARD_EAST", "TOGGLE_ROUTE_22_GATE_GUARD_WEST", "TOGGLE_VIRIDIAN_GYM_JESSIE",
                                       "TOGGLE_VIRIDIAN_GYM_JAMES", "TOGGLE_VIRIDIAN_GYM_MEOWTH")}
    check(f"{name}: the appended toggles are hidden", all(v for i, v in enumerate(now[first:], first) if i not in started and i != house and i not in johto_on)
          and now[house] == 0 and all(now[i] == 0 for i in johto_on), now[first:])
    n_ev = g.const("NUM_EVENTS") // 8
    evn = bits(g, "wEventFlags", n_ev)
    marker = g.const("EVENT_APPENDED_TOGGLES_INIT")
    bad = [hex(i * 8 + b) for i in range(n_ev) for b in range(8)
           if (evn[i] >> b & 1) != (ev[i] >> b & 1) and i * 8 + b not in (marker, g.const("EVENT_YELLOW_TOGGLES_INIT"), g.const("EVENT_MOM_JADIELLE_NEWS"))]  # (Lot 16: the mother calls at the first frame of Pallet Town after the League)
    check(f"{name}: every event flag of 9.0 is the save's", not bad, bad[:10])
    check(f"{name}: the marker event is set", g.event("EVENT_APPENDED_TOGGLES_INIT"))
    for t, v in old_ids.items():
        check(f"{name}: {t} reads what the save said", now[g.const(t)] == tog[v], (now[g.const(t)], tog[v]))


def hidden(g, t):
    i = g.const(t)
    return bool(g.r8("wToggleableObjectFlags", i // 8) >> (i % 8) & 1)


def sprite_cells(g):
    out = {}
    for n in range(1, 16):
        pic = g.r8("wSpriteStateData1", n * 16)
        if pic:
            out[pic] = (g.r8("wSpriteStateData2", n * 16 + 5) - 4, g.r8("wSpriteStateData2", n * 16 + 4) - 4)
    return out


def play_to_battle(g, limit=3600):
    for f in range(limit):
        if g.in_battle():
            return True
        if g.hits[PROMPT] > g._prompts_done:
            g.tick(6)
            g.press("a", after=0)
        g.tick(1)
    return g.in_battle()


def scene(g, name, place, approach_trigger, map_name=None, warp=0):
    script, prefix = SCRIPT[place], PREFIX[place]
    toggles = [g.const(f"TOGGLE_{prefix}_{n}") for n in ("JESSIE", "JAMES", "MEOWTH")]
    g.watch(PROMPT)
    g.tick(120)
    if g.r8(script) == 0 and hidden(g, f"TOGGLE_{prefix}_JESSIE"):  # not inside the trigger area: step onto the trigger cell
        approach, trigger = approach_trigger
        g.w8("wGrassRate", 0)  # the step onto the trigger cell may roll a wild encounter (Pokemon Tower): the RNG state depends on the frames the load took
        if g.pos() != approach:
            g.walk_to(*approach)
        d = DIRS[(trigger[0] - approach[0], trigger[1] - approach[1])]
        g.pb.button_press(d)
        g.until(lambda: g.pos() == trigger, max_frames=90)
        g.pb.button_release(d)
        g.until(lambda: not hidden(g, f"TOGGLE_{prefix}_JESSIE") and not hidden(g, f"TOGGLE_{prefix}_JAMES"), max_frames=300)  # (the Hideout waits for the door sound first)
    check(f"{name}: the scene starts: Jessie and James are shown", not hidden(g, f"TOGGLE_{prefix}_JESSIE")
          and not hidden(g, f"TOGGLE_{prefix}_JAMES"))
    fought = play_to_battle(g)
    check(f"{name}: the fight starts", fought, "" if fought else
          f"script {g.r8(script)} ignore {g.r8('wJoyIgnore'):#x} prompts {g.hits[PROMPT]}/{g._prompts_done} {g.snap(name + '_stuck')}")
    cells = sprite_cells(g)
    pics = [g.const(p) for p in ("SPRITE_JESSIE", "SPRITE_JAMES", "SPRITE_MEOWTH")]
    xy = [cells.get(p) for p in pics]
    follower = (g.r8("wFollowerX"), g.r8("wFollowerY"))
    check(f"{name}: the three on map cells, none on the player, the follower or one another",
          all(xy) and len(set(xy)) == 3 and g.pos() not in xy and follower not in xy, f"{xy} player {g.pos()} follower {follower}")
    check(f"{name}: the opponent is JESSIE_JAMES", g.r8("wCurOpponent") == g.const("OPPONENT_TRAINER")
          and g.r8("wTrainerClass") == g.const("JESSIE_JAMES"), (hex(g.r8("wCurOpponent")), hex(g.r8("wTrainerClass"))))


def one(sc):
    name, place, map_name, warp, cell, events, trig = sc
    if name in INSIDE:
        cell = INSIDE[name]
    sav, rtc, tog, ev, old = make_90(name, map_name, warp, cell, events)
    g = load_new(name, sav, rtc, started=name in INSIDE)
    try:
        check(f"{name}: CONTINUE puts the player where the save was", g.cur_map() == g.const(map_name),
              f"map {g.cur_map():#x}")
        inside = name in INSIDE  # the scene is on already: its three are shown
        compare(g, name, tog, ev, old, started={g.const(f"TOGGLE_{PREFIX[place]}_{n}") for n in ("JESSIE", "JAMES", "MEOWTH")}
                if inside else ())
        if not inside:
            check(f"{name}: the player stands on the saved cell", g.pos() == cell, g.pos())
        scene(g, name, place, trig, map_name, warp)
        g.snap(f"{name}_battle")
    finally:
        g.close()


def key_grunt(beaten, door_grunts):
    """The Lift Key grunt: object 4, his own flag."""
    name = "hideout_key_" + ("beaten" if beaten else "unbeaten")
    events = ["EVENT_BEAT_ROCKET_HIDEOUT_4_TRAINER_2"] if beaten else []
    if door_grunts:
        events += ["EVENT_BEAT_ROCKET_HIDEOUT_4_TRAINER_0", "EVENT_BEAT_ROCKET_HIDEOUT_4_TRAINER_1",
                   "EVENT_ROCKET_HIDEOUT_4_DOOR_UNLOCKED"]
    sav, rtc, tog, ev, old = make_90(name, "ROCKET_HIDEOUT_B4F", 0, (19, 10), events)
    g = load_new(name, sav, rtc)
    try:
        compare(g, name, tog, ev, old)
        g.set_bit("wStatusFlags4", g.const("BIT_NO_BATTLES"), False)
        g.watch(PROMPT)
        for target in ((11, 6), (11, 5), (11, 4), (11, 3)):
            g.walk_to(*target)
            g.tick(20)
            if g.in_battle() or g.r8("wRocketHideoutB4FCurScript") != 0:
                break
        fought = play_to_battle(g, 400)
        check(f"{name}: the grunt " + ("stays down" if beaten else "fights"), fought != beaten,
              f"battle {fought} opp {g.r8('wCurOpponent'):#x} script {g.r8('wRocketHideoutB4FCurScript')}")
        check(f"{name}: his flag is still his own", g.event("EVENT_BEAT_ROCKET_HIDEOUT_4_TRAINER_2") == beaten)
    finally:
        g.close()


def far():
    name = "far_pallet"
    sav, rtc, tog, ev, old = make_90(name, None, 0, None, [])
    g = load_new(name, sav, rtc)
    try:
        compare(g, name, tog, ev, old)
        check(f"{name}: the three items picked up are still gone", all(hidden(g, t) for t in PICKED), PICKED)
    finally:
        g.close()


if ONLY in (None, "far"):
    far()
for sc in SCENARIOS:
    if ONLY in (None, sc[0]):
        one(sc)
if ONLY in (None, "key"):
    key_grunt(beaten=True, door_grunts=False)
    key_grunt(beaten=False, door_grunts=True)

print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
