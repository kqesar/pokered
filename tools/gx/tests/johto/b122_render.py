"""Lot 12.2 (re-pointed at 12.4's converted maps): the T1 renderer (docs/t1-renderer.md), read back from VRAM on every screen that touches the BG map.

Johto's tilesets are Crystal's own 192-tile format, renumbered by tools/gx/crystal_import/t1.py. The six debug maps (Route 32,
Route 33, Azalea, Route 34, Goldenrod, Route 35) are Crystal's blocks. Against Crystal's own data (t1_tools.Reference: its
metatiles, png, palette map, roof; NOT the converter's outputs), after every step and every screen:
  - arrival: each cell's 8x8 pixels (palette indexes) and palette number equal Crystal's, with VRAM bank 1 holding half the tiles;
  - walking in the 4 directions at 30 and at 60 fps, on a johto map and on a johto_modern map;
  - a text box: the box in the text palette, VRAM bank 0, the map above it unchanged, restored afterwards;
  - the START menu, POKEDEX, party, bag, a wild battle (transition and return), an evolution, a hatch, the town map;
  - the VBlank budget (tools/gx/vblank_meter.py): no VRAM write past the end of VBlank, no lag frame at 60 fps.
Kanto: the same walk on Pallet Town (the baseline of the VBlank numbers, which must not get worse).
Needs ~/wd/pokecrystal ($CRYSTAL_DIR)."""
import json
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO  # noqa: E402
import breeding_tools as B  # noqa: E402
import evolution_tools as E  # noqa: E402
import hatch_tools as HT  # noqa: E402
from vblank_meter import VBlankMeter  # noqa: E402

CRYSTAL = pathlib.Path(os.environ.get("CRYSTAL_DIR", "~/wd/pokecrystal")).expanduser()
if not (CRYSTAL / "maps/NewBarkTown.blk").exists():
    print(f"SKIP: no pokecrystal clone at {CRYSTAL}")
    sys.exit(0)
from t1_tools import Reference, Screen, W2_T1_ACTIVE  # noqa: E402

ok = True
MEASURES = {}


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def measure(key, value):
    MEASURES[key] = value
    print(f"MEASURE {key} = {json.dumps(value)}")


ref = Reference()
ROM = (REPO / "pokered_debug.gbc").read_bytes()
gx = GX("b122_render", feature="t1-renderer")
from region_tools import Region  # noqa: E402
from crystal_import.t1 import spawn_cell  # noqa: E402
R = Region(gx)
gx.boot_debug()
gx.set_rtc(1, 12, 0)
gx.tick(30)
gx.encounters = False
scr = Screen(gx)
meter = VBlankMeter(gx, ROM)
_map_tiles = gx.map_tiles
gx.map_tiles = lambda: {c: t & 0x7F for c, t in _map_tiles().items()}  # T1: the game tests the VRAM number
C = gx.const
BIT_WARP = C("BIT_WARP_FROM_CUR_SCRIPT")
FPS60 = 1 << C("BIT_OVERWORLD_60FPS")

# map name (Crystal), game constant, tileset
MAPS = [("Route32", "ROUTE_32", "johto"), ("Route33", "ROUTE_33", "johto_modern"), ("AzaleaTown", "AZALEA_TOWN", "johto_modern"),
        ("Route34", "ROUTE_34", "johto_modern"), ("GoldenrodCity", "GOLDENROD_CITY", "johto_modern"),
        ("Route35", "ROUTE_35", "johto")]


def bank1_half(tileset):
    return (REPO / f"gfx/tilesets/t1/{tileset}.2bpp").read_bytes()[96 * 16:]


def vram1_intact(tileset):
    half = bank1_half(tileset)
    return bytes(gx.pb.memory[1, 0x9000 + i] for i in range(len(half))) == half


def enter_johto():
    gx.w8("hWarpDestinationMap", C("GATEWAY"))
    gx.w8("wDestinationWarpID", C("GATEWAY_TO_ROUTE_26"))
    gx.set_bit("wStatusFlags3", BIT_WARP)
    done = gx.wait_until(lambda: gx.r8("wCurRegion") == 1 and gx.cur_map() == C("ROUTE_26"), 900)
    gx.wait_ready(extra=40)
    gx.tick(60)
    return done


def goto(const, cell=None):
    """A script warp to the arrival warp of a region-1 map, whose cell is rewritten: `cell`, else the debug cell in the middle of the map
    (the real arrival is a door)."""
    m = C(const)
    for name, c, _ in MAPS:
        if c == const:
            R.set_arrival(name, *(cell or spawn_cell(ref.crystal, name)), const=c)
    gx.w8("hWarpDestinationMap", m)
    gx.w8("wDestinationWarpID", 0)
    gx.set_bit("wStatusFlags3", BIT_WARP)
    gx.wait_until(lambda: not gx.r8("wStatusFlags3") & 1 << BIT_WARP, 900)
    done = gx.wait_until(lambda: gx.cur_map() == m, 900)
    gx.wait_ready(extra=40)
    gx.tick(60)
    return done


def settled(max_ticks=40):
    """Tick until the scroll registers and the position stay put for 3 frames (at 60 fps a step ends before the scroll)."""
    last, same = None, 0
    for _ in range(max_ticks):
        gx.tick()
        cur = (gx.pb.memory[0xFF43], gx.pb.memory[0xFF42], gx.pos(), gx.r8("wWalkCounter"))
        same = same + 1 if cur == last else 0
        last = cur
        if same >= 3:
            return True
    return False


def set_fps(fps60):
    gx.w8("wOptions3", FPS60 if fps60 else 0)
    gx.tick(4)


# ---------------------------------------------------------------- 0. Kanto baseline (before leaving Pallet Town)
for fps60 in (0, 1):
    set_fps(fps60)
    meter.start()
    gx.walk("d2 r2 u2 l2")
    meter.stop()
    measure(f"vblank Pallet {'60' if fps60 else '30'}fps walking", meter.summary())
set_fps(0)
check("Kanto: W2_T1Active = 0", gx.pb.memory[2, W2_T1_ACTIVE] == 0)

check("the gateway into Johto", enter_johto(), (gx.cur_map(), gx.r8("wCurRegion")))

# ---------------------------------------------------------------- 1. arrival on each map, VRAM bank 1
for crystal_name, const, tileset in MAPS:
    check(f"{crystal_name}: the arrival warp", goto(const), (gx.cur_map(), gx.pos()))
    check(f"{crystal_name}: W2_T1Active", gx.pb.memory[2, W2_T1_ACTIVE] == 1)
    check(f"{crystal_name}: tileset id >= FIRST_JOHTO_TILESET", gx.r8("wCurMapTileset") >= C("FIRST_JOHTO_TILESET"),
          gx.r8("wCurMapTileset"))
    check(f"{crystal_name}: the 96 tiles of VRAM bank 1 are the second half of the tileset", vram1_intact(tileset))
    dpx, dpal, b1, bad = scr.diff(ref, crystal_name)
    check(f"{crystal_name}: arrival screen = Crystal", dpx == 0 and dpal == 0 and b1 > 0,
          f"{dpx} px, {dpal} palette cells, {b1} cells in bank 1, {bad[:4]}")

# ---------------------------------------------------------------- 2. walking, 30 and 60 fps
WALK = "u1 d1 l1 r1 d2 u2 r2 l2 d1 r3 u3 l3 d3 r1"
for crystal_name, const, tileset in [MAPS[1], MAPS[0], MAPS[4]]:
    goto(const)
    # The converted maps have their NPCs (12.4). Their per-frame cost makes a 60 fps lag frame whatever the renderer does (Kanto's Saffron
    # City lags the same way), so this part parks them (picture id 0: the slot is skipped) to measure the renderer's own budget.
    gx.w8("wNumSprites", 0)
    for n in range(1, 16):
        gx.set_mem(gx.addr("wSpriteStateData1") + n * 16, 0)
    for fps60 in (0, 1):
        set_fps(fps60)
        meter.start()
        bad, steps, dirs, bank1_seen = [], 0, set(), 0
        names = {"u": "up", "d": "down", "l": "left", "r": "right"}
        for tok in WALK.split():
            for _ in range(int(tok[1:])):
                if gx.step(names[tok[0]]):
                    steps += 1
                    dirs.add(tok[0])
                settled()
                dpx, dpal, b1, cells = scr.diff(ref, crystal_name)
                bank1_seen = max(bank1_seen, b1)
                if dpx or dpal:
                    bad.append((gx.pos(), dpx, dpal, cells[:3]))
        meter.stop()
        fps = "60" if fps60 else "30"
        check(f"{crystal_name} {fps} fps: {steps} steps in {len(dirs)} directions, every screen = Crystal",
              not bad and len(dirs) == 4 and steps >= 12, f"{bad[:3]} dirs {sorted(dirs)}; up to {bank1_seen} cells from bank 1")
        s = meter.summary()
        measure(f"vblank {crystal_name} {fps}fps walking", s)
        check(f"{crystal_name} {fps} fps: every VRAM write inside VBlank", s["overruns"] == 0 and s["headroom_min"] > 0,
              f"headroom {s['headroom_min']} of {s['vblank_cycles']} cycles")
        if fps60:
            # A lag frame is a DelayFrame that slept a whole extra frame. Until the flag of DelayFrame was set at the start of
            # DelayFrameHook (home.asm), a loop iteration ending within one hook's length of the VBlank lost it (the step's heavy
            # first iteration, 100-130k cycles, did on Route 32 and Goldenrod): the walk must now show none.
            check(f"{crystal_name} 60 fps: lag frames = 0", s["scroll_stalls"] == 0, s["scroll_stalls"])
    set_fps(0)
    check(f"{crystal_name}: no spurious warp on the arrival cell", gx.cur_map() == C(const), gx.cur_map())


# ---------------------------------------------------------------- 3. a text box over the map
# the signs of the converted maps (their bg events): the player stands on the cell south of one, facing up
SIGN_CELL = {"ROUTE_33": (11, 12), "ROUTE_32": (13, 6)}


def text_box(crystal_name, const, label):
    goto(const, SIGN_CELL[const])
    gx.w8("wSpritePlayerStateData1FacingDirection", C("SPRITE_FACING_UP"))  # the sign is the cell north of the arrival cell (SIGN_CELL)
    gx.tick(10)
    meter.start()
    gx.press("a", after=50)
    dest = gx.mem(gx.addr("hAutoBGTransferDest") + 1) << 8
    pix, pal, bank, tile = scr.read_bg(dest, scroll=False)
    box = [(ty, tx) for ty in range(12, 18) for tx in range(20)]
    check(f"{label}: the text box (rows 12-17) is in the text palette, VRAM bank 0",
          all(pal[c] == 7 and bank[c] == 0 for c in box) and tile[13, 1] >= 0x60,
          f"palettes {sorted(set(pal[c] for c in box))} banks {sorted(set(bank[c] for c in box))}")
    dpx, dpal, b1, bad = scr.diff(ref, crystal_name, rows=range(12), base=dest, scroll=False)
    check(f"{label}: the map above the box (rows 0-11) = Crystal", dpx == 0 and dpal == 0, f"{dpx} px, {dpal} cells, {bad[:3]}")
    gx.tick(60)
    meter.stop()
    s = meter.summary()
    measure(f"vblank {label} text box", s)
    check(f"{label}: text box frames: every VRAM write inside VBlank", s["overruns"] == 0, f"headroom {s['headroom_min']}")
    gx.press("a", after=30)
    gx.settle(stable=30)
    dpx, dpal, b1, bad = scr.diff(ref, crystal_name)
    check(f"{label}: after the text, the map = Crystal", dpx == 0 and dpal == 0, f"{dpx} px, {dpal} cells")


for crystal_name, const, tileset in (MAPS[1], MAPS[0]):
    for fps60 in (0, 1):
        set_fps(fps60)
        text_box(crystal_name, const, f"{crystal_name} sign {60 if fps60 else 30} fps")
set_fps(0)


# ---------------------------------------------------------------- 4. menus, battle, evolution, hatch
def back_on_map(crystal_name, tileset, label):
    gx.settle(stable=30)
    gx.tick(20)
    dpx, dpal, b1, bad = scr.diff(ref, crystal_name)
    check(f"{label}: back on the map, screen = Crystal", dpx == 0 and dpal == 0, f"{dpx} px, {dpal} cells, {b1} in bank 1, {bad[:3]}")
    check(f"{label}: VRAM bank 1 half intact, W2_T1Active still set", vram1_intact(tileset) and gx.pb.memory[2, W2_T1_ACTIVE] == 1)


NAME, CONST, TS = MAPS[4]  # Goldenrod: johto_modern, the roofs of its group
goto(CONST)
gx.watch("DisplayStartMenu", "HandleMenuInput")
gx.press("start")
gx.until_called("HandleMenuInput", None)
gx.tick(20)
dest = gx.mem(gx.addr("hAutoBGTransferDest") + 1) << 8
pix, pal, bank, tile = scr.read_bg(dest, scroll=False)
menu_cells = [(ty, tx) for ty in range(18) for tx in range(20) if tile[ty, tx] >= 0x60]
check("START menu over the map: menu cells in the text palette", menu_cells and all(pal[c] == 7 and bank[c] == 0 for c in menu_cells),
      f"{len(menu_cells)} cells")
rpix, rpal, ranim = ref.grid(NAME)
tx0, ty0 = scr.view_origin()
bad = [(tx, ty) for ty in range(18) for tx in range(20) if tile[ty, tx] < 0x60 and not ranim[ty0 + ty, tx0 + tx]
       and ((pix[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] != rpix[(ty0 + ty) * 8:(ty0 + ty) * 8 + 8, (tx0 + tx) * 8:(tx0 + tx) * 8 + 8]).any()
            or pal[ty, tx] != rpal[ty0 + ty, tx0 + tx])]
check("START menu over the map: map cells keep Crystal's pixels, palette and bank", not bad,
      f"{sum(1 for ty in range(18) for tx in range(20) if tile[ty, tx] < 0x60)} map cells ({int(bank.sum())} in bank 1), differ at {bad[:5]}")
gx.press("b", after=30)
back_on_map(NAME, TS, "START menu")

gx.start_menu("POKéDEX")
gx.tick(90)
gx.press("b", after=60)
gx.press("b", after=60)
back_on_map(NAME, TS, "POKéDEX")

gx.start_menu("POKéMON")
gx.tick(60)
gx.press("b", after=60)
gx.press("b", after=60)
back_on_map(NAME, TS, "party screen")

gx.start_menu("OBJET")
gx.tick(60)
gx.press("b", after=60)
gx.press("b", after=60)
back_on_map(NAME, TS, "bag")

# the town map (the item): its own full screen over the map
gx.give_item("TOWN_MAP", 1)
gx.start_menu("OBJET")
gx.tick(40)
idx = gx.bag_index("TOWN_MAP")
gx.menu_select(idx)
gx.press("a", after=60)  # USE
gx.tick(120)
gx.press("b", after=60)
gx.press("b", after=60)
back_on_map(NAME, TS, "town map")

# wild battle and return
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.w8("wCurEnemyLevel", 2)
gx.w8("wCurOpponent", C("RATTATA"))
check("wild battle from a T1 map", gx.battle_menu())
gx.run_away()
back_on_map(NAME, TS, "battle (run away)")

E.make_mon(gx, 1, "PIDGEY", 17, 0)
gx.watch("EvolveMon")
evo = gx.hits["EvolveMon"]
E.use_item_on(gx, "RARE_CANDY", 1)
check("evolution played on a T1 map", gx.hits["EvolveMon"] > evo and E.species_of(gx, 1) == "PIDGEOTTO", E.species_of(gx, 1))
back_on_map(NAME, TS, "evolution")

B.set_party_size(gx, 3)
slot = HT.add_egg(gx, "PIDGEY", cycles=1)
gx.w8("wHappinessStepCount", 0x7F)
hatcher = HT.Hatch(gx)
for d in ("left", "right") * 6:
    gx.step(d)
    if hatcher.started():
        break
check("an egg hatches on a T1 map", hatcher.started() and hatcher.run(["no"]), gx.r8("wPartySpecies", slot))
back_on_map(NAME, TS, "hatch")

(gx.work / "b122_render_measures.json").write_text(json.dumps(MEASURES, indent=1))
print("measures:", gx.work / "b122_render_measures.json")
gx.close()
print("RESULT", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
