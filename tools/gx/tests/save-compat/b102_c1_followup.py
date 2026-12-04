"""B10.2 follow-up (C1 review): what a load from a save keeps, and where it sends the player when it cannot.

Saves made by the CURRENT build, then CONTINUE (engine/overworld/saved_map.asm, docs/save-v5.md):

  A. Victory Road 1F, the boulder switch pressed, the player on (9, 12), a cell the map script opens (the static blocks
     have a barrier there) and a boulder pushed: the cell and the boulder are kept (the header is the saved one:
     nothing moved). Same with a cell a script opens in Pallet Town (a cut tree's, in the same way).
  B. A save while surfing keeps the cell and the surf state.
  C. The same files with their saved header made different (what a build that moved the map sees): a cell the
     blocks do not allow goes to warp 1 (the documented price: a script-opened cell of a MOVED map), a surfing
     player stays, the NPCs start from the ROM.
  D. The guard: an unknown map id, a map without warps whose size changed, or whose saved cell is outside it, go to
     the last heal point at its warp 1 (REDS_HOUSE_2F if that is not a map either), the script step back to 0; a map
     without warps with the right size is kept.
  E. The four sfx sound channels (wChannel5-8), saved with ROM addresses, are off right after the load.

The scenarios C and D patch the saved values in WRAM when LoadMapHeader starts (what the file would hold)."""
import os
import re
import sys
import shutil
import pathlib
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from harness import GX, REPO  # noqa: E402
import save_tools as S  # noqa: E402

FIX = HERE / "fixtures"
BASE, RTC = FIX / "v4_gx80.sav", FIX / "v4_gx80.rtc"
FEATURE = "save-compat-moved-maps"
WORK = pathlib.Path(os.environ.get("GX_WORKDIR") or tempfile.mkdtemp(prefix="b102_c1f_")) / "c1f"
WORK.mkdir(parents=True, exist_ok=True)
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def first_warp(sym):
    m = re.search(r"warp_event\s+(\d+),\s*(\d+)", (REPO / f"data/maps/objects/{sym}.asm").read_text())
    return int(m.group(1)), int(m.group(2))


def npcs(g):
    return [(g.r8("wSpriteStateData2", 16 * n + 5) - 4, g.r8("wSpriteStateData2", 16 * n + 4) - 4)
            for n in range(1, 1 + g.r8("wNumSprites"))]


def new_game(name, sav, rtc):
    g = GX("b102c1f_" + name, debug=False, sav=sav, rtc=rtc, feature=FEATURE, workdir=WORK / name)
    g.encounters = False
    return g


def finish(g, name):
    g.close()
    shutil.rmtree(WORK / name, ignore_errors=True)


def make(name, setup):
    """CONTINUE the base file with this build, `setup(g)` puts the player where the file is saved, START > SAVE.
    Returns (sav path, what setup returned)."""
    g = new_game("mk_" + name, BASE, RTC)
    assert g.continue_game(), "CONTINUE of the base save"
    g.settle(stable=20)
    g.w8("wObtainedBadges", 0xFF)
    info = setup(g)
    assert g.save_game(), "START > SAVE"
    sav = WORK / f"{name}.sav"
    g.stop_save(sav, WORK / f"{name}.rtc")
    finish(g, "mk_" + name)
    return sav, info


def patch_at_header(g, patches):
    """When LoadMapHeader starts, write the saved values `patches` {label: [bytes]} (the file's, as the load read them)."""
    bank, addr = g.sym["LoadMapHeader"]
    done = []

    def cb(_):
        if not done:
            done.append(1)
            for label, vals in patches.items():
                for i, v in enumerate(vals):
                    g.pb.memory[g.addr(label) + i] = v
    g.pb.hook_register(bank, addr, cb, None)
    return lambda: g.pb.hook_deregister(bank, addr)


def load(name, sav, patches=None):
    g = new_game("ld_" + name, sav, sav.with_suffix(".rtc"))
    undo = patch_at_header(g, patches) if patches else None
    cont = g.continue_game(max_frames=2400)
    if undo:
        undo()
    g.watch("OverworldLoop")
    g.settle(stable=20)
    n = g.hits["OverworldLoop"]
    g.tick(120)
    alive = g.hits["OverworldLoop"] - n > 30
    check(f"{name}: CONTINUE reaches a running overworld", cont and alive, (cont, g.hits["OverworldLoop"] - n))
    return g


def follower_on_player(g, name):
    check(f"{name}: the follower is on the player", (g.r8("wFollowerX"), g.r8("wFollowerY")) == g.pos(),
          ((g.r8("wFollowerX"), g.r8("wFollowerY")), g.pos()))


# ------------------------------------------------------------------------------------------------ A. same build
def setup_vr1(g):
    g.set_event("EVENT_VICTORY_ROAD_1_BOULDER_ON_SWITCH")
    x, y = g.warp_door(0, "VICTORY_ROAD_1F", 1)
    g.walk_to(x, y)
    g.wait_ready(extra=30)
    g.settle()
    rom = npcs(g)
    ok_walk = g.walk_to(9, 12)
    g.settle()
    check("A: the player stands on (9, 12), opened by the map script", ok_walk and g.pos() == (9, 12), g.pos())
    boulder = next(n for n in range(1, 1 + g.r8("wNumSprites"))
                   if g.r8("wSpriteStateData1", 16 * n) == g.const("SPRITE_BOULDER"))
    g.w8("wSpriteStateData2", g.r8("wSpriteStateData2", 16 * boulder + 5) - 1, 16 * boulder + 5)  # one cell left
    return rom, npcs(g)


vr_sav, (vr_rom_npcs, vr_npcs) = make("vr1", setup_vr1)
check("A: a boulder was pushed (the NPCs differ from the ROM's)", vr_rom_npcs != vr_npcs, (vr_rom_npcs, vr_npcs))
g = load("vr1", vr_sav)
check("A: Victory Road 1F: the cell (9, 12) is kept", g.cur_map() == g.const("VICTORY_ROAD_1F") and g.pos() == (9, 12),
       (hex(g.cur_map()), g.pos()))
check("A: Victory Road 1F: the pushed boulder stays where it was", npcs(g) == vr_npcs, (npcs(g), vr_npcs))
follower_on_player(g, "A vr1")
finish(g, "ld_vr1")

# a header made different: the blocks decide (a script-opened cell is lost; the NPCs start from the ROM)
tp = {"wCurMapDataPtr": [0x34, 0x12]}
g = load("vr1_moved", vr_sav, tp)
check("C: a moved Victory Road 1F: the cell the blocks do not allow goes to warp 1", g.pos() == first_warp("VictoryRoad1F"),
       (g.pos(), first_warp("VictoryRoad1F")))
check("C: ... and the NPCs start from the ROM", npcs(g) == vr_rom_npcs, (npcs(g), vr_rom_npcs))
finish(g, "ld_vr1_moved")


def setup_script_cell(g):
    """Pallet Town: a cell next to the player's region that the blocks do not allow, made walkable by replacing its
    block in RAM, as a script does (a cut tree, a boulder's switch); the player walks onto it."""
    w = g.r8("wCurMapWidth")
    stride = w + 6
    grid = g._walk_grid()
    src = g.pos()
    seen, todo = {src}, [src]
    while todo:
        c = todo.pop()
        for d in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            n = (c[0] + d[0], c[1] + d[1])
            if n not in seen and grid.get(n):
                seen.add(n)
                todo.append(n)
    warps = {(g.r8("wWarpEntries", 4 * i + 1), g.r8("wWarpEntries", 4 * i)) for i in range(g.r8("wNumberOfWarps"))}
    sprites = g._sprite_cells()
    for c in sorted(grid):
        if grid[c] or c in warps or c in sprites or c[1] < 4:  # (y < 4: Oak's walk starts in Pallet Town)
            continue
        for d in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            n = (c[0] + d[0], c[1] + d[1])
            if n in seen and n != src:
                donor = g.r8("wOverworldMap", (n[1] // 2 + 3) * stride + n[0] // 2 + 3)
                mine = (c[1] // 2 + 3) * stride + c[0] // 2 + 3
                was = g.r8("wOverworldMap", mine)
                g.w8("wOverworldMap", donor, mine)
                if g._walk_grid().get(c):
                    reached = g.walk_to(*c)
                    g.settle()
                    if reached and g.pos() == c:
                        return c
                g.w8("wOverworldMap", was, mine)
    raise AssertionError("no cell found")


cell_sav, cell = make("cell", setup_script_cell)
g = load("cell", cell_sav)
check(f"A: Pallet Town: the cell {cell} a script opened is kept", g.cur_map() == 0 and g.pos() == cell, (g.cur_map(), g.pos()))
finish(g, "ld_cell")
g = load("cell_moved", cell_sav, tp)
check(f"C: a moved Pallet Town (not a dungeon tileset): the cell {cell} the blocks do not allow goes to warp 1",
      g.pos() == first_warp("PalletTown"), (g.pos(), first_warp("PalletTown")))
g.step("down")
g.wait_ready(extra=12)
check("C: ... and the player walks away from it", g.pos() != first_warp("PalletTown"), g.pos())
finish(g, "ld_cell_moved")


# ------------------------------------------------------------------------------------------------ B. surfing
def setup_surf(g):
    x, y, d = g.find_water_spot()
    assert g.walk_to(x, y)
    g.w8("wWalkBikeSurfState", 2)
    g.step(d)
    g.step(d)
    g.settle()
    return g.pos()


surf_sav, surf_cell = make("surf", setup_surf)
g = load("surf", surf_sav)
check(f"B: a save while surfing keeps the cell {surf_cell} and the surf state", g.pos() == surf_cell
      and g.r8("wWalkBikeSurfState") == 2, (g.pos(), g.r8("wWalkBikeSurfState")))
finish(g, "ld_surf")
g = load("surf_moved", surf_sav, tp)
check("C: a moved map: a surfing player stays on the water cell", g.pos() == surf_cell and g.r8("wWalkBikeSurfState") == 2,
      (g.pos(), g.r8("wWalkBikeSurfState")))
finish(g, "ld_surf_moved")

# ------------------------------------------------------------------------------------------------ D. the guard
plain_sav, _ = make("plain", lambda g: g.settle())
r1_w, r1_h = (int(v) for v in re.search(r"map_const ROUTE_1,\s*(\d+),\s*(\d+)", (REPO / "constants/map_constants.asm").read_text()).groups())
probe = new_game("probe", BASE, RTC)
ROUTE_1, PEWTER_PC, REDS_2F = probe.const("ROUTE_1"), probe.const("PEWTER_POKECENTER"), probe.const("REDS_HOUSE_2F")
finish(probe, "probe")


def heal_case(label, patches, want_map, sym):
    g = load(label, plain_sav, patches)
    check(f"D: {label}: the player is in {sym} (the heal point)", g.cur_map() == want_map, hex(g.cur_map()))
    check(f"D: {label}: at its warp 1 {first_warp(sym)}", g.pos() == first_warp(sym), g.pos())
    check(f"D: {label}: the script step is 0", g.r8("wCurMapScript") == 0, g.r8("wCurMapScript"))
    follower_on_player(g, "D " + label)
    finish(g, "ld_" + label)


heal_case("unknown map id", {"wCurMap": [0xFB], "wLastBlackoutMap": [PEWTER_PC]}, PEWTER_PC, "PewterPokecenter")
heal_case("unknown map id, no heal point", {"wCurMap": [0xFB], "wLastBlackoutMap": [0xFB]}, REDS_2F, "RedsHouse2F")
heal_case("Route 1 with another size", {"wCurMap": [ROUTE_1], "wLastBlackoutMap": [PEWTER_PC]}, PEWTER_PC, "PewterPokecenter")
heal_case("Route 1, cell outside the map", {"wCurMap": [ROUTE_1], "wCurMapWidth": [r1_w], "wCurMapHeight": [r1_h],
                                            "wYCoord": [2 * r1_h + 4], "wXCoord": [3], "wLastBlackoutMap": [PEWTER_PC]},
          PEWTER_PC, "PewterPokecenter")
g = load("Route 1, right size, cell inside", plain_sav,
         {"wCurMap": [ROUTE_1], "wCurMapWidth": [r1_w], "wCurMapHeight": [r1_h], "wYCoord": [10], "wXCoord": [5],
          "wLastBlackoutMap": [PEWTER_PC]})
check("D: Route 1 with the right size and a cell inside is kept (no warp to send it to)", g.cur_map() == ROUTE_1
      and g.pos() == (5, 10), (hex(g.cur_map()), g.pos()))
finish(g, "ld_Route 1, right size, cell inside")

# ------------------------------------------------------------------------------------------------ E. sound channels
sav = bytearray(plain_sav.read_bytes())
chans = [("wChannel5", 0), ("wChannel6", 0), ("wChannel7", 0), ("wChannel8", 0)]
for lab, _ in chans:
    base = S.fpos(1, S.A("sMainData")) + S.A(lab + "Flags1") - S.A("wMainDataStart")
    sav[base] = 0x09                  # on, sfx
    for off, v in ((S.A(lab + "MusicAddress") - S.A(lab + "Flags1"), 0x34), (S.A(lab + "MusicAddress") - S.A(lab + "Flags1") + 1, 0x12)):
        sav[base + off] = v           # a ROM address (garbage here)
S.fix_main_sum(sav, keyed=S.main_sum_kind(plain_sav.read_bytes()) == "keyed")
dirty = WORK / "audio.sav"
dirty.write_bytes(sav)
g = new_game("ld_audio", dirty, plain_sav.with_suffix(".rtc"))
flags = {}


def peek(_):
    for lab, _x in chans:
        flags.setdefault(lab, g.r8(lab + "Flags1"))


bank, addr = g.sym["LoadCurrentBoxData"]
g.pb.hook_register(bank, addr, peek, None)
g.continue_game(max_frames=2400)
g.pb.hook_deregister(bank, addr)
check("E: the saved file has the four sfx channels on", all(sav[S.fpos(1, S.A("sMainData")) + S.A(l + "Flags1") - S.A("wMainDataStart")] & 1
                                                           for l, _x in chans), "")
check("E: right after LoadMainData the four channels are off", flags and all(not v & 1 for v in flags.values()), flags)
g.watch("OverworldLoop")
g.settle(stable=20)
check("E: the game runs", g.hits.get("OverworldLoop", 0) > 0, g.hits.get("OverworldLoop"))
finish(g, "ld_audio")

print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
