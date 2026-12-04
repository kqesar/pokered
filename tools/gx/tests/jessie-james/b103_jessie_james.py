"""B10.3: Jessie, James and Meowth at the 4 places of Pokémon Yellow (docs/jessie-james.md).

For each of Mt. Moon B2F, Rocket Hideout B4F, Pokémon Tower 7F and Silph Co. 11F, played through the real map script
(the debug ROM, the player stepping onto each trigger cell; the grunts of the map are set as beaten):
  data      4 parties of 3 in data/trainers/parties.asm, a nature record and an item record each (same species)
  trigger   no scene before the trigger cell; on the cell: the map script leaves its default, the music is
            MUSIC_MEET_JESSIE_JAMES, Jessie and James are shown, then Meowth
  scene     for every trigger cell of the place: the three stop on free cells (none on the player, the follower or one
            another), the French lines are on screen in order (the screens are saved), the fight starts against
            JESSIE_JAMES with the party, natures and held items of the tables
  after     won: the blast-off line, the three hidden, the "beaten" event set, the default script back, the map music
            back, the joypad free; the scene does not play again when the player walks back onto the cell
  reload    the save made through the menu, loaded by the release ROM (CONTINUE): the event and the hidden objects are
            kept, and the cell stays quiet
  whiteout  lost (all the party fainted): the three are hidden, the event is not set, the scene plays again afterwards
  gates     Rocket Hideout B4F: the door is shut before the scene and open after (and the scene starts wherever the
            player first stands on x = 24 / 25, y = 12-14); Silph Co. 11F: no scene once Giovanni is beaten
Shots in ~/Images/pokemon-gx-tests/jessie-james/, and one contact sheet (x3, nearest) per place."""
import os
import re
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO, PROMPT
from PIL import Image

gx = GX("b103_jessie_james", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def read(path):
    return (REPO / path).read_text()


# --------------------------------------------------------------------------------------------------- data
PARTIES = read("data/trainers/parties.asm").split("JessieJamesData:")[1]
PARTIES = [[s.strip() for s in l.split(";")[0].strip()[3:].split(",")] for l in PARTIES.split("\n")
           if l.startswith("\tdb ")][:4]
NATURES = {int(m.group(1)): [s.strip() for s in m.group(2).split(",")]
           for m in re.finditer(r"boss_natures JESSIE_JAMES, (\d), ([A-Z, ]+?) ;", read("data/trainers/boss_natures.asm"))}
ITEMS = {int(m.group(1)): [s.strip() for s in m.group(2).split(",")]
         for m in re.finditer(r"boss_items JESSIE_JAMES, (\d), ([A-Z_, ]+?) ;", read("data/trainers/boss_items.asm"))}
check("data: 4 parties of 3, species and levels", len(PARTIES) == 4 and all(len(p) == 5 for p in PARTIES)
      and [int(p[0]) for p in PARTIES] == sorted(int(p[0]) for p in PARTIES), PARTIES)
check("data: 4 nature and 4 item records of 3, same species as the parties",
      sorted(NATURES) == [1, 2, 3, 4] and sorted(ITEMS) == [1, 2, 3, 4]
      and all(len(NATURES[i]) == 3 and len(ITEMS[i]) == 3 for i in NATURES)
      and all(re.search(rf"boss_(natures|items) JESSIE_JAMES, {i}, .*; {', '.join(PARTIES[i - 1][1:4])}$",
                        read("data/trainers/boss_" + k + ".asm"), re.M)
              for i in range(1, 5) for k in ("natures", "items")))

# ------------------------------------------------------------------------------------------------ places
# warp: the warp the player appears on; cells: (trigger cell, the cell it is entered from), the first is the main run;
# say: a piece of the first line, of the challenge, of the line when beaten (shown in the battle) and of the blast-off
PLACES = [
    dict(key="MT_MOON", map="MT_MOON_B2F", warp=3, no=1, cells=[((3, 5), (3, 6))], script="wMtMoonB2FCurScript",
         event="EVENT_BEAT_MT_MOON_3_JESSIE_JAMES", prefix="MT_MOON_B2F",
         beaten=[f"EVENT_BEAT_MT_MOON_3_TRAINER_{i}" for i in range(4)],
         say=["bouge plus", "fossile", "gagn", "lumi"]),
    dict(key="HIDEOUT", map="ROCKET_HIDEOUT_B4F", warp=1, no=2,
         cells=[((24, 14), (23, 14)), ((25, 14), (26, 14)), ((24, 12), (23, 12)),
                ((24, 12), (24, 11)), ((25, 12), (25, 11))],  # the last two: down through the door, open in an older save
         script="wRocketHideoutB4FCurScript", event="EVENT_BEAT_ROCKET_HIDEOUT_4_JESSIE_JAMES",
         prefix="ROCKET_HIDEOUT_B4F", beaten=["EVENT_BEAT_ROCKET_HIDEOUT_4_TRAINER_2"],
         say=["morveux", "SELENITE", "terrible", "son..."]),
    dict(key="TOWER", map="POKEMON_TOWER_7F", warp=0, no=3, cells=[((10, 12), (10, 13)), ((11, 12), (11, 13)), ((10, 12), (10, 11)), ((11, 12), (11, 11)),
                                                                          ((10, 12), (9, 12))],
         script="wPokemonTower7FCurScript", event="EVENT_BEAT_POKEMONTOWER_7_JESSIE_JAMES",
         prefix="POKEMON_TOWER_7F", beaten=[f"EVENT_BEAT_POKEMONTOWER_7_TRAINER_{i}" for i in range(3)],
         say=["Pas bouger", "vieux", "Tu vas voir", "gros"]),
    dict(key="SILPH", map="SILPH_CO_11F", warp=3, no=4,
         cells=[((3, 3), (3, 2)), ((2, 3), (2, 2)), ((1, 3), (1, 2)), ((3, 3), (3, 4)), ((2, 3), (2, 4)), ((1, 3), (1, 4))],
         back=(3, 4), script="wSilphCo11FCurScript",
         event="EVENT_BEAT_SILPH_CO_11F_JESSIE_JAMES", prefix="SILPH_CO_11F",
         beaten=[f"EVENT_BEAT_SILPH_CO_11F_TRAINER_{i}" for i in range(2)],
         say=["minute", "BOSS", "craint", "voiture"]),
]
DOOR_OPEN = {((24, 12), (24, 11)), ((25, 12), (25, 11))}  # a Hideout approach through the open door (an older save)
PICS = ("SPRITE_JESSIE", "SPRITE_JAMES", "SPRITE_MEOWTH")
DIRS = {(0, -1): "up", (0, 1): "down", (-1, 0): "left", (1, 0): "right"}
OPP = C("OPP_JESSIE_JAMES")
MUSIC = C("MUSIC_MEET_JESSIE_JAMES")
BIT_WARP = C("BIT_WARP_FROM_CUR_SCRIPT")


def goto(place, warp=None):
    """Appear on a warp of the map (the way the map scripts of the game warp: no door to walk through)."""
    if gx.cur_map() == C(place["map"]) and warp is None:
        # a warp onto the map the player is on leaves the player where it is: go through another map first
        goto(dict(place, map="REDS_HOUSE_1F", warp=0), warp=0)
    gx.w8("hWarpDestinationMap", C(place["map"]))
    gx.w8("wDestinationWarpID", place["warp"] if warp is None else warp)
    gx.set_bit("wStatusFlags3", BIT_WARP)
    # the warp is taken when the flag has been consumed (the player may already be on this map)
    gx.wait_until(lambda: not gx.r8("wStatusFlags3") & 1 << BIT_WARP, 900)
    done = gx.wait_until(lambda: gx.cur_map() == C(place["map"]), 900)
    gx.wait_ready(extra=40)
    gx.tick(60)
    return done


def music():
    return gx.r8("wMusicID") | gx.r8("wMusicID", 1) << 8


def toggles(place):
    return [C(f"TOGGLE_{place['prefix']}_{n}") for n in ("JESSIE", "JAMES", "MEOWTH")]


def hidden(t):
    return bool(gx.r8("wToggleableObjectFlags", t // 8) >> (t % 8) & 1)


def sprite(pic):
    """(n, x, y) of the map sprite showing picture `pic`, None if there is none."""
    for n in range(1, 16):
        if gx.r8("wSpriteStateData1", n * 16) == C(pic):
            return n, gx.r8("wSpriteStateData2", n * 16 + 5) - 4, gx.r8("wSpriteStateData2", n * 16 + 4) - 4
    return None


def follower():
    return gx.r8("wFollowerX"), gx.r8("wFollowerY")


def prepare(place, done):
    """The scene's event set (`done`) or not, the grunts of the map down (they are not the subject here), the map
    script back to its default."""
    gx.set_event(place["event"], done)
    if place["key"] == "TOWER":
        gx.set_event("EVENT_RESCUED_MR_FUJI", False)  # the pair shut the player in before Mr. Fuji's rescue
    for e in place["beaten"]:
        gx.set_event(e)
    gx.w8(place["script"], 0)
    gx.w8("wCurMapScript", 0)


def screen():
    """The two lines of the text box on screen, "" if there is none."""
    if not gx.box_borders_intact():
        return ""
    return (gx.screen_text(1, 14, 18) + " | " + gx.screen_text(1, 16, 18)).strip()


def play(stop, label, texts, limit=2400, blind=0):
    """Until stop(): press A at each text that waits for it (blind: also every `blind` frames, in a battle), record each
    text box and save a screenshot of it: the boxes that wait for A when they are complete, the ones that stay on screen
    (no wait) when they have been the same for a few frames."""
    last, stable = "", 0

    def note(now):
        if now.replace("|", "").strip() and (not texts or texts[-1] != now):
            texts.append(now)
            gx.snap(f"{label}_text{len(texts)}")

    for f in range(limit):
        if stop():
            return True
        if gx.hits[PROMPT] > gx._prompts_done and not gx.in_battle():
            gx.tick(6)
            note(screen())
            gx.press("a", after=0)
        elif blind and f % blind == blind - 1:
            gx.press("a", after=0)
        gx.tick(1)
        if f % 2 == 0:
            now = screen()
            stable = stable + 1 if now == last else 0
            last = now
            if stable == 3:
                note(now)
    return stop()


def step_onto(cell, texts, label):
    """Press the direction of the cell next to it, until the player is on it (the scene starts as the step ends)."""
    px, py = gx.pos()
    d = DIRS[(cell[0] - px, cell[1] - py)]
    gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"))  # no wild fight on the step (the Tower has ghosts): the harness's step() does this too
    gx.pb.button_press(d)
    play(lambda: gx.pos() == cell, label, texts, 80)
    gx.pb.button_release(d)
    gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)


def win(label, texts):
    """The first send-out, the enemy party fainted, A through the fight and its texts."""
    gx.a_until(lambda: gx.r8("wEnemyMonSpecies") != 0, 30, gap=20)
    gx.tick(60)
    gx.ko_enemy_party()
    gx.press("up", after=6)  # cursor back on FIGHT
    gx.press("left", after=6)
    play(lambda: not gx.in_battle(), label, texts, 1800, blind=30)


def lose():
    """The whole party fainted at the first turn: the map script gets LOST_BATTLE, then the blackout warp."""
    gx.a_until(lambda: gx.r8("wEnemyMonSpecies") != 0, 30, gap=20)
    gx.tick(60)
    for i in range(gx.r8("wPartyCount")):
        gx.w16("wPartyMon1HP", 0, i * 44)
    gx.w16("wBattleMonHP", 0)
    start = (gx.cur_map(), gx.pos())
    gx.until(lambda: not gx.in_battle() and (gx.cur_map(), gx.pos()) != start and gx.ready(), max_frames=3000)
    gx.settle()


def reload_check(p, cell, tag):
    """The cartridge RAM of the running game as a .sav, loaded by the release ROM: the event and the hidden objects
    are kept, and walking onto the trigger cell starts nothing."""
    global gx
    path = gx.work / f"jj_{p['key']}.sav"
    sav = bytearray(b"".join(gx.sram(b, 0xA000, 0x2000) for b in range(4)))
    # (the debug ROM's header of the map in the file: CONTINUE refreshes it from the release ROM's)
    path.write_bytes(sav)
    main = gx
    gx = GX(f"b103_reload_{p['key'].lower()}", debug=False, sav=path, video=False,
            workdir=main.work / f"reload_{p['key'].lower()}")
    gx.encounters = False
    try:
        check(f"{tag}: reload: CONTINUE reaches the map", gx.continue_game() and gx.cur_map() == C(p["map"]),
              f"map {gx.cur_map():#x}")
        check(f"{tag}: reload: event kept, the three hidden",
              gx.event(p["event"]) and all(hidden(t) for t in toggles(p)),
              f"event {gx.event(p['event'])} hidden {[hidden(t) for t in toggles(p)]}")
        gx.walk_to(*p.get("back", cell[1]))
        gx.walk_to(*cell[0])
        gx.tick(120)
        check(f"{tag}: reload: the cell is quiet", gx.r8(p["script"]) == 0 and not gx.in_battle() and music() != MUSIC,
              f"script {gx.r8(p['script'])} pos {gx.pos()}")
    finally:
        gx.close()
        gx = main


def run_scene(p, cell, tag, outcome="win", snaps=True):
    """One whole scene from a fresh map load: the texts shown (screen boxes and battle boxes)."""
    opened = cell in DOOR_OPEN
    if p["key"] == "HIDEOUT":  # the door is drawn from this event when the map loads
        gx.set_event("EVENT_ROCKET_HIDEOUT_4_DOOR_UNLOCKED", opened)
    goto(p)
    prepare(p, True)  # walk to the cell this scene starts from: nothing can start on the way
    for t in toggles(p):
        check(f"{tag}: object hidden at the start", hidden(t), t)
    if p["key"] == "HIDEOUT" and not opened:
        check(f"{tag}: the door (24-25, 10-11) is shut before the scene", gx._walk_grid().get((24, 11)) is False
              and gx._walk_grid().get((25, 11)) is False)
    went = gx.walk_to(*cell[1])
    p0 = gx.pos()
    gx.tick(30)
    check(f"{tag}: walk to {cell[1]}", went and gx.pos() == cell[1], f"pos {p0} then {gx.pos()}, script {gx.r8(p['script'])}, ready {gx.ready()} ignore {gx.r8('wJoyIgnore')} "
          f"walk {gx.r8('wWalkCounter')} font {gx.r8('wFontLoaded')} sim {gx.r8('wSimulatedJoypadStatesIndex')} "
          f"map {gx.cur_map():#x} text {screen()!r} flags6 {gx.r8('wStatusFlags6'):#x} flags5 {gx.r8('wStatusFlags5'):#x}")
    prepare(p, False)
    gx.w8("wEnemyMonSpecies", 0)  # (win() and lose() wait for the first send-out of this fight)
    texts = []
    step_onto(cell[0], texts, tag)
    play(lambda: gx.r8(p["script"]) != 0, tag, texts, 600)  # the first line, then the pair walk in
    check(f"{tag}: scene started at {cell[0]}", gx.r8(p["script"]) != 0 or gx.in_battle(),
          f"script {gx.r8(p['script'])} pos {gx.pos()}")
    check(f"{tag}: music is MUSIC_MEET_JESSIE_JAMES", music() == MUSIC, hex(music()))
    check(f"{tag}: Jessie and James are shown at once", not hidden(toggles(p)[0]) and not hidden(toggles(p)[1]),
          [hidden(t) for t in toggles(p)])
    play(lambda: gx.in_battle(), tag, texts, 3000)
    check(f"{tag}: the fight starts", gx.in_battle(), f"{len(texts)} texts")
    # --- where everybody stands (the follower is drawn by the engine, on the cell the player left)
    c = [sprite(pic) for pic in PICS]
    check(f"{tag}: the three are shown", all(not hidden(t) for t in toggles(p)), [hidden(t) for t in toggles(p)])
    check(f"{tag}: the three are on map cells", all(x is not None for x in c), c)
    xy = [(x[1], x[2]) for x in c if x]
    pl = gx.pos()
    check(f"{tag}: none on the player, the follower or one another",
          len(set(xy)) == 3 and pl not in xy and follower() not in xy, f"{xy} player {pl} follower {follower()}")
    if p["key"] == "SILPH":  # Meowth beside the pair, on the row (y = 4) the text box does not hide
        want = (3 if pl[0] == 2 else 2, 4)
        check(f"{tag}: Meowth at {want}", c[2] is not None and (c[2][1], c[2][2]) == want, c[2])
    check(f"{tag}: opponent class", gx.r8("wCurOpponent") == OPP, hex(gx.r8("wCurOpponent")))
    check(f"{tag}: trainer number {p['no']}", gx.r8("wTrainerNo") == p["no"], gx.r8("wTrainerNo"))
    gx.tick(120)
    want = [(s, int(PARTIES[p["no"] - 1][0])) for s in PARTIES[p["no"] - 1][1:4]]
    check(f"{tag}: party {want}", gx.enemy_party() == want, gx.enemy_party())
    nat = [gx.nature(i, "enemy") for i in range(3)]
    check(f"{tag}: natures", nat == [C(n) for n in NATURES[p["no"]]], nat)
    items = [gx.struct33(i, "enemy")[C("MON_ITEM")] for i in range(3)]
    check(f"{tag}: held items", items == [C(i) for i in ITEMS[p["no"]]], items)
    if snaps:
        gx.snap(f"{tag}_battle")
    if outcome == "lose":
        lose()
        return texts
    win(tag + "_win", texts)
    check(f"{tag}: the battle is over", not gx.in_battle(), gx.snap(f"{tag}_stuck") if gx.in_battle() else "")
    play(lambda: gx.r8(p["script"]) == 0 and gx.ready(), tag + "_after", texts, 3000)
    gx.settle()
    return texts


def sheet(p, tag):
    """The screenshots of the first run of a place: x3 nearest, 3 per row."""
    names = sorted((n for n in gx.out_dir.glob(f"{gx.name}_{tag}_*.png") if "_win_" not in n.name and "stuck" not in n.name),
                   key=lambda f: f.stat().st_mtime)
    if not names:
        return
    ims = [Image.open(n).convert("RGB") for n in names]
    w, h = ims[0].size
    cols = 3
    rows = (len(ims) + cols - 1) // cols
    out = Image.new("RGB", (w * cols, h * rows), (255, 255, 255))
    for i, im in enumerate(ims):
        out.paste(im, ((i % cols) * w, (i // cols) * h))
    out.save(gx.out_dir / f"sheet_{p['key'].lower()}.png")


for p in PLACES:
    if os.environ.get("JJ_ONLY") not in (None, p["key"]):  # a place at a time while working on it
        continue
    key = p["key"].lower()
    for old in gx.out_dir.glob(f"{gx.name}_{key}_*.png"):  # the sheet is this run's shots only
        old.unlink()
    # ---- no scene before the cell: the arrival
    goto(p)
    prepare(p, False)
    gx.tick(60)
    check(f"{key}: quiet at the arrival", gx.r8(p["script"]) == 0 and music() != MUSIC, f"script {gx.r8(p['script'])}")
    for ci, cell in enumerate(p["cells"]):
        tag = f"{key}_{ci}"
        texts = run_scene(p, cell, tag, snaps=ci == 0)
        joined = " ".join(texts)
        pos = [joined.find(s) for s in p["say"]]
        check(f"{tag}: the French lines, in order {p['say']}", all(i >= 0 for i in pos) and pos == sorted(pos), texts)
        check(f"{tag}: after: event set", gx.event(p["event"]))
        check(f"{tag}: after: the three hidden", all(hidden(t) for t in toggles(p)))
        check(f"{tag}: after: default script, joypad free, map music back",
              gx.r8(p["script"]) == 0 and gx.r8("wJoyIgnore") == 0 and music() != MUSIC,
              f"script {gx.r8(p['script'])} ignore {gx.r8('wJoyIgnore')} music {music():#x}")
        if ci == 0:
            sheet(p, tag)
            if p["key"] == "HIDEOUT":
                check("hideout: the door is open after the scene", gx.event("EVENT_ROCKET_HIDEOUT_4_DOOR_UNLOCKED")
                      and gx._walk_grid().get((24, 11)) and gx._walk_grid().get((25, 11)))
            # walking back onto the cell: nothing happens
            gx.walk_to(*p.get("back", cell[1]))
            gx.walk_to(*cell[0])
            gx.tick(120)
            check(f"{tag}: the cell is quiet after the scene", gx.r8(p["script"]) == 0 and not gx.in_battle(),
                  f"flags7 {gx.r8('wStatusFlags7'):#x} sprite {gx.r8('wSpriteIndex'):#x} hdr {gx.r16('wTrainerHeaderPtr'):#x}")
            # ---- save / reload: the save made through the menu, loaded by the release ROM (CONTINUE)
            check(f"{tag}: saved", gx.save_game())
            reload_check(p, cell, tag)
    # ---- whiteout: the scene plays again afterwards
    tag = f"{key}_lost"
    run_scene(p, p["cells"][0], tag, outcome="lose", snaps=False)
    check(f"{tag}: event not set", not gx.event(p["event"]))
    check(f"{tag}: the three hidden", all(hidden(t) for t in toggles(p)))
    check(f"{tag}: the script is the default one", gx.r8(p["script"]) == 0, gx.r8(p["script"]))
    texts = run_scene(p, p["cells"][0], tag + "_again", snaps=False)
    check(f"{tag}: the scene plays again and ends", gx.event(p["event"]) and bool(texts))
    if p["key"] == "SILPH":  # Team Rocket has left once Giovanni is beaten: nobody waits in the hall
        goto(p)
        prepare(p, False)
        gx.set_event("EVENT_BEAT_SILPH_CO_GIOVANNI")
        gx.walk_to(3, 3)
        gx.tick(150)
        check("silph: no scene once Giovanni is beaten", gx.r8(p["script"]) == 0 and not gx.event(p["event"])
              and music() != MUSIC and all(hidden(t) for t in toggles(p)), f"script {gx.r8(p['script'])}")
        gx.set_event("EVENT_BEAT_SILPH_CO_GIOVANNI", False)

    if p["key"] == "TOWER":  # Mr. Fuji is rescued: the pair do not shut the player in (an older save past the Tower)
        goto(p)
        prepare(p, False)
        gx.set_event("EVENT_RESCUED_MR_FUJI")
        gx.walk_to(10, 12)
        gx.tick(150)
        check("tower: no scene once Mr. Fuji is rescued", gx.r8(p["script"]) == 0 and not gx.event(p["event"])
              and music() != MUSIC and all(hidden(t) for t in toggles(p)), f"script {gx.r8(p['script'])}")
        gx.set_event("EVENT_RESCUED_MR_FUJI", False)

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
