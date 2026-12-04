"""B10.2 follow-up (C1): saves made by OLD releases, in maps the current build moved in ROM, CONTINUE with a fresh header.

CONTINUE used to take the map header copy, the ROM addresses (blocks, texts, script, tileset, connections) and the NPC
tables from the save: a build that moved a map crashed there or drew garbage. LoadMapHeader now reloads all of it from
the ROM (engine/overworld/saved_map.asm, docs/save-v5.md "ROM-derived fields refreshed on load").

The 15 fixtures are real files (make_moved_maps_saves.py: the gx-9.0, gx-8.0 and gx-7.0 release ROMs, START > SAVE): four cells of
the old 5 x 4 gate of Route 22 (the new hall is 10 x 9: the player must land on warp 1), Bill's house (moved behind it),
Route 22 and Route 23 outside the gate, three controls in other banks (one with the GATE tileset), three 8.0 files in
maps that 9.0 had already moved (the Day Care, Saffron's Pokémon Center, Victory Road 1F) and two 7.0 files (Saffron's
Pokémon Center, Pewter's Gym: its blocks alone moved).

For each: CONTINUE reaches the overworld loop; the map, its size, the ROM addresses of its blocks / texts / script and its
bank are the current build's; the blocks in RAM are the .blk file; the cell is the saved one (or warp 1 when the size
changed) and is walkable; the follower is on the player and then one cell behind; an NPC or sign speaks its text; the way
out (a warp) leads where it must. Contact sheet (x3) in ~/Images/pokemon-gx-tests/save-compat-moved-maps/."""
import os
import re
import sys
import pathlib
import shutil

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE))
from harness import GX, REPO  # noqa: E402
from moved_maps_places import PLACES, MAPS  # noqa: E402
from PIL import Image  # noqa: E402
import save_tools as S  # noqa: E402

FIX = HERE / "fixtures"
OUT = pathlib.Path(os.environ.get("GX_OUT", pathlib.Path.home() / "Images/pokemon-gx-tests")) / "save-compat-moved-maps"
OUT.mkdir(parents=True, exist_ok=True)
ok = True
shots = {}


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def map_size(const):
    m = re.search(rf"map_const {const},\s*(\d+),\s*(\d+)", (REPO / "constants/map_constants.asm").read_text())
    return int(m.group(1)), int(m.group(2))


def first_warp(sym):
    m = re.search(r"warp_event\s+(\d+),\s*(\d+)", (REPO / f"data/maps/objects/{sym}.asm").read_text())
    return int(m.group(1)), int(m.group(2))


def le16(g, label):
    return g.r8(label) | g.r8(label, 1) << 8


def text_lines(g):
    if g.screen_text(0, 12, 1) != "┌":
        return None
    return g.screen_text(1, 14, 18).strip(), g.screen_text(1, 16, 18).replace("▼", "").strip()


def read_text(g, max_pages=8):
    seen = []
    for _ in range(max_pages):
        g.wait_until(lambda: text_lines(g) is not None, 120)
        g.tick(40)
        t = text_lines(g)
        if t is None:
            break
        seen.extend(x for x in t if x)
        g.press("a", after=30)
    return " ".join(seen)


def follower_oam(g):
    base = g.addr("wShadowOAM")
    return [e for e in (tuple(g.mem(base + 4 * i + k) for k in range(4)) for i in range(40))
            if e[3] & 0x0F == 0x08 | 6 and 0 < e[0] < 160]


def run(place):
    name = place["name"]
    version = S.version(bytearray((FIX / f"moved_{name}.sav").read_bytes()))
    check(f"{name}: the file is a v{5 if place['ver'] == '90' else 4} save of the {place['ver'][0]}.{place['ver'][1]} release",
          version == (5 if place["ver"] == "90" else 4), version)
    at = place.get("at", place["enter"][0])
    info = MAPS[at]
    g = GX("b102_" + name, debug=False, sav=FIX / f"moved_{name}.sav", rtc=FIX / "moved_maps.rtc", feature="save-compat-moved-maps")
    g.encounters = False
    g.watch("OverworldLoop")
    sym = info["sym"]
    w, h = map_size(at)
    cont = g.continue_game()
    check(f"{name}: CONTINUE reaches the overworld", cont, (g.cur_map(), g.pos()))
    g.settle(stable=20)
    loops = g.hits["OverworldLoop"]
    g.tick(120)
    check(f"{name}: the overworld loop runs", g.hits["OverworldLoop"] - loops > 30, g.hits["OverworldLoop"] - loops)
    check(f"{name}: in {at}", g.cur_map() == g.const(at), hex(g.cur_map()))
    check(f"{name}: size {w} x {h} of the current build", (g.r8("wCurMapWidth"), g.r8("wCurMapHeight")) == (w, h),
          (g.r8("wCurMapWidth"), g.r8("wCurMapHeight")))
    # the ROM addresses of the map: this build's
    for label, var in (("Blocks", "wCurMapDataPtr"), ("TextPointers", "wCurMapTextPtr"), ("Script", "wCurMapScriptPtr")):
        bank, addr = g.sym[f"{sym}_{label}"]
        check(f"{name}: {var} = {sym}_{label} ({addr:#06x})", le16(g, var) == addr, hex(le16(g, var)))
    bank = g.sym[f"{sym}_Blocks"][0]
    check(f"{name}: the map's bank {bank:#04x}", g.r8("hMapROMBank") == bank, hex(g.r8("hMapROMBank")))
    # the blocks drawn are the map's file
    blk = (REPO / f"maps/{info['blk']}.blk").read_bytes()
    stride = w + 6
    ram = bytes(g.r8("wOverworldMap", (by + 3) * stride + bx + 3) for by in range(h) for bx in range(w))
    check(f"{name}: the {w * h} blocks in RAM are maps/{info['blk']}.blk", len(blk) == w * h and ram == blk)
    # the warps and the NPC tables are the ROM's too
    n_warps = len(re.findall(r"^\s*warp_event\s", (REPO / f"data/maps/objects/{sym}.asm").read_text(), re.M))
    check(f"{name}: {n_warps} warps", g.r8("wNumberOfWarps") == n_warps, g.r8("wNumberOfWarps"))
    # the cell
    if place.get("moved"):
        want = first_warp(sym)
        check(f"{name}: the size changed: the player is on warp 1 {want}", g.pos() == want, g.pos())
    else:
        check(f"{name}: the saved cell {place['cell']} is kept", g.pos() == place["cell"], g.pos())
    shots[name] = g.pb.screen.image.convert("RGB").copy()
    # the follower is on the player, then one cell behind
    check(f"{name}: the follower is on the player", (g.r8("wFollowerX"), g.r8("wFollowerY")) == g.pos(),
          ((g.r8("wFollowerX"), g.r8("wFollowerY")), g.pos()))
    start = g.pos()
    stepped = None
    warp_cells = {(g.r8("wWarpEntries", 4 * i + 1), g.r8("wWarpEntries", 4 * i)) for i in range(g.r8("wNumberOfWarps"))}
    grid = g._walk_grid()
    for d, (dx, dy) in (("up", (0, -1)), ("left", (-1, 0)), ("right", (1, 0)), ("down", (0, 1))):
        cell = (start[0] + dx, start[1] + dy)
        if grid.get(cell) and cell not in warp_cells:
            g.step(d)
            g.wait_ready(extra=12)
            stepped = d
            break
    check(f"{name}: the player can walk away from the saved cell", stepped, (g.pos(), start))
    check(f"{name}: the follower walks one cell behind, drawn", (g.r8("wFollowerX"), g.r8("wFollowerY")) == start
          and len(follower_oam(g)) == 4, ((g.r8("wFollowerX"), g.r8("wFollowerY")), start, len(follower_oam(g))))
    last = g.r8("wLastMap")
    # an NPC or a sign speaks
    if info["text"]:
        npc, words = info["text"]
        said, stand = None, None
        for dx, dy, key in ((1, 0, "left"), (-1, 0, "right"), (0, 1, "up"), (0, -1, "down")):
            stand = (npc[0] + dx, npc[1] + dy)
            if g.walk_to(*stand) and g.pos() == stand:
                g.settle()
                g.step(key)
                g.wait_ready(extra=10)
                g.press("a", after=20)
                said = read_text(g)
                g.settle()
                break
        check(f"{name}: next to {npc} (from {stand}), the text has {words}", said and all(x in said for x in words), said)
    # a way out
    if info["out"]:
        stand, key, dest = info["out"]
        want = last if dest == "last" else g.const(dest)
        reached = g.walk_to(*stand)
        g.settle()
        g.step(key)
        changed = g.wait_until(lambda: g.cur_map() != g.const(at), 300)
        g.wait_ready(extra=40)
        g.settle()
        check(f"{name}: the warp from {stand} ({reached}) leads to map {want:#x}", changed and g.cur_map() == want,
              (hex(g.cur_map()), g.pos()))
        shots[name + "_out"] = g.pb.screen.image.convert("RGB").copy()
    g.close()


def sheet(labels, path, cols=4):
    ims = [shots[k].resize((480, 432), Image.NEAREST) for k in labels]
    rows = (len(ims) + cols - 1) // cols
    out = Image.new("RGB", (cols * 480 + (cols - 1) * 6, rows * 432 + (rows - 1) * 6), (255, 0, 255))
    for i, im in enumerate(ims):
        out.paste(im, ((i % cols) * 486, (i // cols) * 438))
    out.save(path)


if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if not a.startswith("-")]
    for place in PLACES:
        if not names or place["name"] in names:
            run(place)
    sheet([p["name"] for p in PLACES if p["name"] in shots], OUT / "loaded_places.png")
    sheet([p["name"] + "_out" for p in PLACES if p["name"] + "_out" in shots], OUT / "after_the_door.png")
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)
