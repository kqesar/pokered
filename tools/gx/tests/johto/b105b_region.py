"""Lot 10.5b: the region switch (docs/regions.md), on the DEBUG ROM (the release has no region code).

wCurRegion picks the table set a map id is looked up in; region 1 = Johto: New Bark Town, Elm's lab, the player's house.

  gateway    the hub's east door (Route 22 gate, warp 11) leads to New Bark Town: region, map, tileset, bank, blocks, music,
             position, follower; the way back (west edge) leads to the hub's east door
  ids        region 1's ids alias Kanto's (NEW_BARK_TOWN = PALLET_TOWN = 0): a gateway from Pallet Town lands in New Bark Town
             and resets the follower; any wCurRegion other than 1 is Kanto
  warps      inside region 1: the lab, the house and its stairs, back out (door tiles, the edge of the map)
  text       a villager and a sign speak (the official French text)
  save       START > SAVE in New Bark Town, CONTINUE: region, map, cell, blocks, tileset, music, a step works
  guard      CONTINUE with an id region 1 does not have (or a Kanto id in region 1): the heal point of Kanto
  blackout   a blackout in region 1 goes to Kanto's last heal point, wCurRegion = 0
  collision  every cell of the four converted maps, walked by the game's own test (tileset passable list on the tile
             the engine probes) against Crystal's class of the same quadrant: reports the mismatches
Screenshots in ~/Images/pokemon-gx-tests/johto/b105b_region_*.png.

The scripted-walk part needs the read-only clone ~/wd/pokecrystal ($CRYSTAL_DIR); without it that part is skipped."""
import os
import sys
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from harness import GX, REPO  # noqa: E402

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


gx = GX("b105b_region", feature="johto")
C = gx.const
gx.boot_debug()
gx.set_rtc(1, 12, 0)  # noon: no dusk tint
gx.tick(30)
gx.encounters = False

KANTO, JOHTO = 0, 1
NEW_BARK, LAB, HOUSE1, HOUSE2 = C("NEW_BARK_TOWN"), C("ELMS_LAB"), C("PLAYERS_HOUSE_1F"), C("PLAYERS_HOUSE_2F")
HUB = C("ROUTE_22_GATE")
TS_OVERWORLD, TS_LAB, TS_HOUSE, TS_ROOM2F = C("OVERWORLD"), C("LAB"), C("HOUSE"), C("REDS_HOUSE_2")
BIT_WARP = C("BIT_WARP_FROM_CUR_SCRIPT")
SONG_NB, SONG_LAB = C("MUSIC_NEW_BARK_TOWN"), C("MUSIC_ELMS_LAB")


def goto(map_id, warp, region=None):
    """Appear on a warp of a map (a script warp: no door to walk through). `region`: the region the id is read in."""
    if region is not None:
        gx.w8("wCurRegion", region)
    gx.w8("hWarpDestinationMap", map_id)
    gx.w8("wDestinationWarpID", warp)
    gx.set_bit("wStatusFlags3", BIT_WARP)
    gx.wait_until(lambda: not gx.r8("wStatusFlags3") & 1 << BIT_WARP, 900)
    done = gx.wait_until(lambda: gx.cur_map() == map_id, 900)
    gx.wait_ready(extra=40)
    gx.tick(60)
    return done


def enter_johto():
    """From a Kanto map: a script warp to the gateway (the region byte only ever changes inside a warp, never before it:
    the old map's script and texts are read through the tables of the byte)."""
    gx.w8("hWarpDestinationMap", C("GATEWAY"))
    gx.w8("wDestinationWarpID", C("GATEWAY_TO_NEW_BARK"))
    gx.set_bit("wStatusFlags3", BIT_WARP)
    done = gx.wait_until(lambda: gx.r8("wCurRegion") == JOHTO and gx.cur_map() == NEW_BARK, 900)
    gx.wait_ready(extra=40)
    gx.tick(60)
    return done


def state():
    return gx.r8("wCurRegion"), gx.cur_map(), gx.pos(), gx.r8("wCurMapTileset")


def le16(label):
    return gx.r8(label) | gx.r8(label, 1) << 8


def rom_bank_of(label):
    return gx.sym[label][0]


def blocks_in_ram():
    w, h = gx.r8("wCurMapWidth"), gx.r8("wCurMapHeight")
    stride = w + 6
    return [[gx.r8("wOverworldMap", (y + 3) * stride + x + 3) for x in range(w)] for y in range(h)]


def blk_file(name):
    return (REPO / "maps/johto" / f"{name}.blk").read_bytes()


def is_map(name, w, h):
    """The blocks in RAM are the converter's .blk file."""
    data = blk_file(name)
    rows = blocks_in_ram()
    return gx.r8("wCurMapWidth") == w and gx.r8("wCurMapHeight") == h and sum(rows, []) == list(data)


def song():
    return gx.r8("wMapMusicSoundID")


def hide_sprite_at(cell):
    for n in range(1, 16):
        if gx.r8("wSpriteStateData1", n * 16) and (gx.r8("wSpriteStateData2", n * 16 + 5) - 4,
                                                    gx.r8("wSpriteStateData2", n * 16 + 4) - 4) == cell:
            gx.w8("wSpriteStateData2", 6, n * 16 + 4)
            gx.w8("wSpriteStateData2", 6, n * 16 + 5)


def text_lines():
    if gx.screen_text(0, 12, 1) != "┌":
        return None
    return gx.screen_text(1, 14, 18).strip(), gx.screen_text(1, 16, 18).replace("▼", "").strip()


def read_text(max_pages=6):
    seen = []
    for _ in range(max_pages):
        gx.wait_until(lambda: text_lines() is not None, 120)
        gx.tick(40)
        t = text_lines()
        if t is None:
            break
        seen.extend(x for x in t if x)
        gx.press("a", after=30)
    return " | ".join(seen)


def face_and_talk(stand, direction):
    gx.walk_to(*stand)
    gx.step(direction)  # blocked: only turns
    gx.tick(8)
    gx.press("a", after=20)
    t = read_text()
    gx.settle()
    return t


gx.watch("OverworldLoop")


def transition_frames(button):
    """Frames the overworld loop is away: the longest run of frames after the press with no iteration of OverworldLoop
    (which runs every frame while the player walks): the warp's fade out, the tileset and the blocks, the palettes, the
    sprites, the fade in."""
    gx.pb.button_press(button)
    longest = run = 0
    last = gx.hits["OverworldLoop"]
    for i in range(500):
        gx.tick()
        if i == 20:
            gx.pb.button_release(button)
        if gx.hits["OverworldLoop"] == last:
            run += 1
            longest = max(longest, run)
        else:
            run = 0
            last = gx.hits["OverworldLoop"]
    return longest


# --------------------------------------------------------------------------------------------- gateway: in
goto(HUB, 0, KANTO)
check("start: the hub, region 0", state()[:2] == (KANTO, HUB), state())
kanto_bank = gx.r8("wTilesetBank")
w11 = [gx.r8("wWarpEntries", 10 * 4 + k) for k in range(4)]
w12 = [gx.r8("wWarpEntries", 11 * 4 + k) for k in range(4)]
check("the hub's warps 11 and 12 are gateways to New Bark Town (map $fe, gateway 0)",
      w11 == [6, 19, 0, 0xFE] and w12 == [7, 19, 0, 0xFE], (w11, w12))
hide_sprite_at((16, 6))  # the placeholder door sits at the end of a pocket a trainer closes: step aside for the test
gx.walk_to(18, 6)
gx.wait_ready()
t_in = transition_frames("right")
gx.tick(60)
st = state()
check("gateway in: region 1, New Bark Town, on its first gateway warp, the outdoor tileset",
      st == (JOHTO, NEW_BARK, (0, 8), TS_OVERWORLD), st)
check("gateway in: the tileset is region 1's (bank and collision list of the converter's subset)",
      gx.r8("wTilesetBank") == rom_bank_of("JohtoNewBark_GFX") != kanto_bank
      and le16("wTilesetCollisionPtr") == gx.sym["JohtoNewBark_Coll"][1],
      (gx.r8("wTilesetBank"), hex(le16("wTilesetCollisionPtr"))))
check("gateway in: the map header, bank and blocks are region 1's (NewBarkTown.blk, 10 x 9)", is_map("NewBarkTown", 10, 9))
check("gateway in: the song is New Bark Town's", song() == SONG_NB, song())
check("gateway in: the map has its 4 warps and 3 NPC / sign texts' sprites loaded",
      gx.r8("wNumberOfWarps") == 4 and gx.r8("wNumSprites") == 1, (gx.r8("wNumberOfWarps"), gx.r8("wNumSprites")))
check("gateway in: the follower is on the player (and forgot the old map)",
      (gx.r8("wFollowerX"), gx.r8("wFollowerY")) == gx.pos() and gx.r8("wFollowerMap") == NEW_BARK,
      ((gx.r8("wFollowerX"), gx.r8("wFollowerY")), gx.r8("wFollowerMap")))
gx.snap("newbark_arrival")
print(f"INFO tileset / map switch at the gateway: {t_in} frames away from the overworld loop")

# --------------------------------------------------------------------------------------------- texts
t_teacher = face_and_talk((6, 9), "up")
check("the teacher speaks the official French text", "Oh! Ton" in t_teacher and "balèze" in t_teacher, t_teacher)
t_sign = face_and_talk((8, 9), "up")
check("the town sign speaks the official French text", "BOURG GEON" in t_sign and "nouvelle vie" in t_sign, t_sign)
t_lab_sign = face_and_talk((3, 4), "up")
check("the lab sign speaks", "PROF.ORME" in t_lab_sign, t_lab_sign)

# --------------------------------------------------------------------------------------------- warps inside region 1
gx.walk_to(6, 5)
gx.snap("newbark_lab_door")
t_lab = None
gx.walk_to(6, 3)
gx.wait_ready(extra=30)
st = state()
check("lab door: Elm's lab, region 1, its first mat (4, 11), the lab tileset", st == (JOHTO, LAB, (4, 11), TS_LAB), st)
check("lab: header, blocks and bank are region 1's", is_map("ElmsLab", 5, 6)
      and gx.r8("wTilesetBank") == rom_bank_of("LabElm_GFX"), gx.r8("wTilesetBank"))
check("lab: its song", song() == SONG_LAB, song())
gx.tick(40)
gx.snap("lab")
t_aide = face_and_talk((2, 10), "up")
check("lab: the aide speaks", "seulement" in t_aide and "occup" in t_aide, t_aide)
gx.walk_to(4, 10)
gx.step("down")
gx.wait_ready(extra=30)
st = state()
check("lab exit: New Bark Town again at the lab door, region 1", st[:2] == (JOHTO, NEW_BARK) and st[2][0] == 6
      and st[2][1] in (3, 4), st)
check("lab exit: the outdoor tileset and the town's blocks are back", st[3] == TS_OVERWORLD and is_map("NewBarkTown", 10, 9))
check("lab exit: the song is back", song() == SONG_NB, song())

gx.walk_to(13, 5)
gx.wait_ready(extra=30)
st = state()
check("house door: the player's house 1F, region 1, its first mat (6, 7), the house tileset",
      st == (JOHTO, HOUSE1, (6, 7), TS_HOUSE), st)
check("house 1F: blocks and bank are region 1's", is_map("PlayersHouse1F", 5, 4)
      and gx.r8("wTilesetBank") == rom_bank_of("HousePlayers1F_GFX"))
gx.tick(40)
gx.snap("house_1f")
gx.walk_to(9, 0)
gx.wait_ready(extra=30)
st = state()
check("stairs up: the player's room, region 1, on the stairs (7, 0), its tileset", st[:2] == (JOHTO, HOUSE2)
      and st[2] == (7, 0) and st[3] == TS_ROOM2F, st)
check("room 2F: blocks (with the bed and the poster) and bank are region 1's", is_map("PlayersHouse2F", 4, 3)
      and gx.r8("wTilesetBank") == rom_bank_of("RoomPlayers2F_GFX"))
gx.tick(60)
check("stairs up: the player stays on the stairs (7, 0) with no input (a staircase is a warp tile, not a door: no forced "
      "step down), the follower on the player", gx.pos() == (7, 0)
      and (gx.r8("wFollowerX"), gx.r8("wFollowerY")) == (7, 0), (gx.pos(), (gx.r8("wFollowerX"), gx.r8("wFollowerY"))))
gx.snap("room_2f")
gx.walk_to(7, 1)
gx.step("up")
gx.wait_ready(extra=30)
st = state()
gx.tick(60)
check("stairs down: back on 1F on the stairs (9, 0), and it stays there with no input", st[:2] == (JOHTO, HOUSE1)
      and st[2] == (9, 0) and gx.pos() == (9, 0), (st, gx.pos()))
gx.walk_to(6, 6)
gx.step("down")
gx.wait_ready(extra=30)
st = state()
check("house exit: New Bark Town, at the house door (13, 5) or in front of it", st[:2] == (JOHTO, NEW_BARK)
      and st[2][0] == 13 and st[2][1] in (5, 6), st)

# --------------------------------------------------------------------------------------------- gateway: out
gx.walk_to(1, 8)
gx.snap("newbark_west")
t_out = transition_frames("left")
gx.tick(60)
st = state()
check("gateway out: the hub, region 0, on its east door (19, 6)", st[:3] == (KANTO, HUB, (19, 6)), st)
check("gateway out: Kanto's tileset, bank and header are back", gx.r8("wTilesetBank") == kanto_bank
      and gx.r8("wCurMapWidth") == 10 and gx.r8("wCurMapHeight") == 9 and gx.r8("wNumberOfWarps") == 12,
      (gx.r8("wTilesetBank"), gx.r8("wNumberOfWarps")))
check("gateway out: the hub's song", song() == 38, song())
print(f"INFO switch back at the gateway: {t_out} frames")

# --------------------------------------------------------------------------------------------- ids alias, region byte
# New Bark Town = Pallet Town = id 0: a gateway from Pallet Town lands in region 1 and the follower is reset
goto(C("PALLET_TOWN"), 0, KANTO)
pallet_bank = gx.r8("wTilesetBank")
y0, x0 = gx.r8("wWarpEntries", 0), gx.r8("wWarpEntries", 1)
gx.w8("wWarpEntries", 0, 2)  # gateway 0 ...
gx.w8("wWarpEntries", 0xFE, 3)  # ... through a warp of Pallet Town
gx.w8("wFollowerX", 1)
gx.w8("wFollowerY", 1)
gx.walk_to(x0, y0)
gx.wait_ready(extra=30)
st = state()
check("alias: Pallet Town (id 0) -> region 1 id 0 is New Bark Town, not Pallet Town", st[:2] == (JOHTO, NEW_BARK)
      and is_map("NewBarkTown", 10, 9) and gx.r8("wTilesetBank") != pallet_bank, st)
check("alias: the follower was reset although the id did not change", (gx.r8("wFollowerX"), gx.r8("wFollowerY")) == gx.pos(),
      ((gx.r8("wFollowerX"), gx.r8("wFollowerY")), gx.pos()))
gx.walk_to(1, 8)
gx.step("left")
gx.wait_ready(extra=60)
check("alias: ... and the way back goes to the hub", state()[:2] == (KANTO, HUB), state())
# any region byte but 1 is Kanto
goto(C("VIRIDIAN_CITY"), 0, 2)
check("region byte 2: the id is read as a Kanto id", gx.cur_map() == C("VIRIDIAN_CITY") and gx.r8("wTilesetBank") == pallet_bank,
      (gx.cur_map(), gx.r8("wCurRegion")))
goto(C("PALLET_TOWN"), 0, 0xFF)
check("region byte $ff: Kanto too", gx.cur_map() == C("PALLET_TOWN") and gx.r8("wTilesetBank") == pallet_bank
      and gx.r8("wNumberOfWarps") == 3, (gx.cur_map(), gx.r8("wNumberOfWarps")))
gx.w8("wCurRegion", 0)
goto(HUB, 0, KANTO)
goto(C("PALLET_TOWN"), 0, KANTO)  # control for the timings: an ordinary door of Kanto (Red's house), the same way
kpos = gx.pos()
t_kanto = transition_frames("up")
print(f"INFO control: from {kpos} to map {gx.cur_map()} {gx.pos()}")
print(f"INFO control, an ordinary Kanto door: {t_kanto} frames; the gateway: {t_in} in, {t_out} back")

# --------------------------------------------------------------------------------------------- blackout
heal = gx.r8("wLastBlackoutMap")  # (we are in Pallet Town, region 0)
enter_johto()
gx.walk_to(10, 10)
for i in range(gx.r8("wPartyCount")):  # the whole party poisoned with 1 HP: poison damage, every 4th step, faints it
    gx.w16("wPartyMon1HP", 1, i * 44)
    gx.w8("wPartyMon1Status", 8, i * 44)
for _ in range(4):
    gx.step("left")
gx.a_until(lambda: gx.r8("wCurRegion") == 0 and gx.cur_map() == heal and gx.ready(), 60, gap=40)  # ("blacked out": A)
gx.wait_ready(extra=60)
gx.settle()
st = state()
check("blackout in region 1: wCurRegion is Kanto's and the player is at Kanto's last heal point (map %#x)" % heal,
      st[0] == KANTO and st[1] == heal, st)
check("blackout: the heal point is a Kanto map read with Kanto's tables (its blocks are not region 1's)",
      gx.r8("wTilesetBank") != rom_bank_of("JohtoNewBark_GFX") and gx.r8("wCurMapWidth") * gx.r8("wCurMapHeight") > 0)

# --------------------------------------------------------------------------------------------- save, CONTINUE
enter_johto()
gx.walk_to(10, 10)
gx.settle()
saved = gx.save_game()
check("START > SAVE in New Bark Town", saved)
sav = gx.work / "region.sav"
rtc = gx.work / "region.rtc"
gx.stop_save(sav, rtc)
gx.close()


def load(name, patches=None):
    g = GX(f"b105b_{name}", sav=sav, rtc=rtc, feature="johto")
    g.encounters = False
    g.boot_main_menu()
    if patches:
        bank, addr = g.sym["LoadMapHeader"]
        done = []

        def cb(_):
            if not done:
                done.append(1)
                for label, vals in patches.items():
                    for i, v in enumerate(vals):
                        g.pb.memory[g.addr(label) + i] = v
        g.pb.hook_register(bank, addr, cb, None)
    g.watch("OverworldLoop")
    cont = g.continue_game(max_frames=2400)
    g.settle(stable=20)
    n = g.hits["OverworldLoop"]
    g.tick(120)
    alive = g.hits["OverworldLoop"] - n > 30
    check(f"{name}: CONTINUE reaches a running overworld", cont and alive, (cont, g.hits["OverworldLoop"] - n))
    return g


gx = load("continue")
st = state()
check("CONTINUE in region 1: region, map and cell are kept", st[:3] == (JOHTO, NEW_BARK, (10, 10)), st)
check("CONTINUE: the tileset, its bank and the map's blocks are region 1's", st[3] == TS_OVERWORLD
      and gx.r8("wTilesetBank") == rom_bank_of("JohtoNewBark_GFX") and is_map("NewBarkTown", 10, 9))
check("CONTINUE: the map's song is New Bark Town's", song() == SONG_NB, song())
check("CONTINUE: the follower is on the player", (gx.r8("wFollowerX"), gx.r8("wFollowerY")) == gx.pos())
moved = gx.step("left")
check("CONTINUE: the player walks (and the follower follows)", moved and gx.pos() == (9, 10), gx.pos())
gx.snap("after_continue")
heal = gx.r8("wLastBlackoutMap")
gx.close()

# the guard: an id region 1 does not have, or a Kanto id read in region 1, goes to Kanto's last heal point
for label, patch in (("an id region 1 does not have", {"wCurMap": [C("NUM_R1_MAPS")]}),
                     ("an id past the table", {"wCurMap": [0xFB]}),
                     ("region 1, id of the hub", {"wCurMap": [HUB]})):
    gx = load("guard " + label.replace(" ", "_"), patch)
    st = state()
    check(f"guard, {label} (region 1): Kanto's last heal point", st[0] == KANTO and st[1] == heal, (st, hex(heal)))
    gx.close()
gx = load("guard_region_2", {"wCurRegion": [2], "wCurMap": [HUB]})
st = state()
check("guard: a region byte of 2 is Kanto, kept as the hub (id of Kanto) and normalised to 0", st[:2] == (KANTO, HUB), st)
gx.close()
gx = load("guard_known", {"wCurMap": [HOUSE2]})
st = state()
check("guard: a region 1 map the save names is kept (the player's room, id 3)", st[:2] == (JOHTO, HOUSE2), st)
gx.close()

# --------------------------------------------------------------------------------------------- scripted walk vs Crystal
CRYSTAL = pathlib.Path(os.environ.get("CRYSTAL_DIR", "~/wd/pokecrystal")).expanduser()
if not (CRYSTAL / "maps/NewBarkTown.blk").exists():
    print(f"SKIP: no pokecrystal clone at {CRYSTAL}: the collision comparison is not run")
else:
    sys.path.insert(0, str(HERE.parents[1]))
    from crystal_import.collision import Permissions  # noqa: E402
    from crystal_import.crystal import Crystal  # noqa: E402
    from crystal_import.jobs import JOBS  # noqa: E402

    crystal = Crystal(CRYSTAL)
    perms = Permissions(crystal)
    gx = GX("b105b_region_walk", feature="johto")
    gx.boot_debug()
    gx.encounters = False
    enter_johto()
    CASES = [("NewBarkTown", NEW_BARK, "johto_newbark"), ("ElmsLab", LAB, "lab_elm"),
             ("PlayersHouse1F", HOUSE1, "house_players_1f"), ("PlayersHouse2F", HOUSE2, "room_players_2f")]
    jobs = {j.name: j for j in JOBS}
    total_cells = total_bad = 0
    for cname, mid, job_name in CASES:
        goto(mid, 0)
        job = jobs[job_name]
        cmap = crystal.map(cname)
        ts = crystal.tileset(cmap.tileset)
        blocks = bytearray(cmap.blocks)
        # the scripted layer (the bed, the poster of the player's room: blocks the new game's decorations write) is not
        # in the .blk: the game's cells of those blocks are the floor under them, Crystal's are the decoration
        scripted = {(bx * 2 + dx, by * 2 + dy) for (mname, bx, by, _) in (job.scripted or []) if mname == cname
                    for dx in (0, 1) for dy in (0, 1)}
        w, h = cmap.width, cmap.height
        passable = gx._passable_tiles()
        tiles = gx.map_tiles()
        bad = []
        for cy in range(2 * h):
            for cx in range(2 * w):
                game = tiles[(cx, cy)] in passable
                quad = ts.coll[blocks[(cy // 2) * w + cx // 2]][(cy % 2) * 2 + (cx % 2)]
                want = perms.passable(quad)
                if game != want and (cx, cy) not in scripted:
                    bad.append((cx, cy, game, crystal.coll_name(quad)))
        if scripted:
            print(f"INFO {cname}: {len(scripted)} cells of the scripted layer are not compared (the decoration blocks)")
        total_cells += 4 * w * h
        total_bad += len(bad)
        # the scripted walk: every cell the player can reach from the arrival cell is walked to, one by one (warp cells
        # apart: stepping on one leaves the map), in rows, alternating directions
        reach = gx._walk_grid()
        gx.settle()
        warps = {(gx.r8("wWarpEntries", i * 4 + 1), gx.r8("wWarpEntries", i * 4)) for i in range(gx.r8("wNumberOfWarps"))}
        seen, queue = {gx.pos()}, [gx.pos()]  # the cells connected to the arrival cell
        while queue:
            x, y = queue.pop()
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if n not in seen and reach.get(n) and n not in warps:
                    seen.add(n)
                    queue.append(n)
        seen -= warps
        todo = sorted(seen, key=lambda c: (c[1], c[0] if c[1] % 2 == 0 else -c[0]))
        walked = fails = 0
        for c in todo:
            if gx.r8("wCurRegion") != JOHTO or gx.cur_map() != mid:
                enter_johto()
                goto(mid, 0)
            if gx.walk_to(*c) and gx.pos() == c:
                walked += 1
            else:
                fails += 1
                print(f"INFO {cname}: cell {c} not reached (stopped at {gx.pos()})")
        check(f"{cname}: {4 * w * h} cells, the game's walk / wall class equals Crystal's", not bad,
              f"{len(bad)} differ: {bad[:6]}")
        check(f"{cname}: every walkable cell the game's grid reaches was walked to", fails == 0,
              f"{walked} of {len(todo)} cells walked, {fails} not")
    print(f"INFO collision: {total_cells} cells compared, {total_bad} differ")
    gx.close()

print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
