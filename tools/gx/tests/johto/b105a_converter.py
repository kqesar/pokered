"""Lot 10.5a: tools/gx/crystal_import (docs/crystal-import.md). No emulator.

  budget      tile counts of the four subsets (<= 96, measured values pinned), blocks, bytes, conflicts
  collision   every quadrant of every block of every map: the converted probe tile is in the passable list exactly
              when Crystal's class lets the player walk there, and carries the same class group; a graphic needing
              two hard classes got two slots (conflicts = extra slots)
  formats     .bst = 16 bytes per block, .blk = width x height ids below the block count, edge file = the 3-block strip,
              png -> .2bpp with the Makefile rule decodes to the subset's tiles, the .asm outputs assemble and the
              assembled palette map equals the subset's palette numbers
  pins        water $14 and flower $03 keep their ID (pokered's TILEANIM_WATER_FLOWER hook)
  render      the committed outputs, drawn by crystal_import.render, equal pokecrystal's own render pixel for pixel
              (the same test in the game: b105a_johto_render.py)
  determinism a second run writes the same bytes, and they are the committed ones
  all maps    report-only run over the 388 maps (maps/johto/all_maps_report.json): over-budget list, changeblocks, shared .blk

Needs the read-only clone ~/wd/pokecrystal ($CRYSTAL_DIR), rgbasm / rgblink / rgbgfx and tools/gfx (make tools)."""
import json
import os
import pathlib
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "tools/gx"))
from crystal_import.collision import PROBE_CELLS, Permissions  # noqa: E402
from crystal_import.crystal import Crystal  # noqa: E402
from crystal_import.__main__ import run  # noqa: E402
from crystal_import.jobs import JOBS, VARIANTS  # noqa: E402
from crystal_import.render import compare, converted_grid, crystal_grid, load_palmap, load_png_tiles  # noqa: E402
from crystal_import.subset import MAX_TILES, Job, build_subset  # noqa: E402

CRYSTAL = pathlib.Path(os.environ.get("CRYSTAL_DIR", "~/wd/pokecrystal")).expanduser()
if not (CRYSTAL / "maps/NewBarkTown.blk").exists():
    print(f"SKIP: no pokecrystal clone at {CRYSTAL}")
    sys.exit(0)

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


c = Crystal(CRYSTAL)
perms = Permissions(c)
manifest = json.loads((REPO / "maps/johto/manifest.json").read_text())
subs = manifest["subsets"]
GFX, MAPS = REPO / "gfx/tilesets/johto", REPO / "maps/johto"

# ---------------------------------------------------------------- budget (measured at 10.5a, see the plan)
EXPECT = {  # tiles, blocks, hard conflicts, total bytes
    "johto_newbark": (45, 22, 1, 1365),
    "lab_elm": (67, 14, 0, 1494),
    "house_players_1f": (49, 13, 0, 1162),
    "room_players_2f": (52, 10, 0, 1155),  # 40 raw + 12 for the two decoration blocks the player's items write
}
for name, (tiles, blocks, hard, total) in EXPECT.items():
    r = subs[name]
    check(f"{name}: tiles, blocks, hard conflicts, bytes", (r["tiles"], r["blocks_after_merge"], len(r["conflicts_hard"]),
          r["bytes"]["total"]) == (tiles, blocks, hard, total),
          (r["tiles"], r["blocks_after_merge"], len(r["conflicts_hard"]), r["bytes"]["total"]))
    check(f"{name}: within the {MAX_TILES}-tile budget, none over", r["tiles"] <= MAX_TILES and r["tiles_over_budget"] == 0)
check("16 B per tile: 45 tiles = 720 B", subs["johto_newbark"]["bytes"]["tile_graphics"] == 720)
check("both strips are counted: West (Route 29) and East (Route 27), 3 x 9 blocks = 27 B each",
      [(e["direction"], e["bytes"]) for e in subs["johto_newbark"]["maps"]["NewBarkTown"]["edges"]]
      == [("west", 27), ("east", 27)])
v = manifest["variants"]
check("New Bark: alone / West strip only / both strips (tiles): the east edge costs 7 tiles",
      (v["newbark_alone"]["tiles"], v["newbark_west_strip_only"]["tiles"], subs["johto_newbark"]["tiles"]) == (38, 38, 45),
      (v["newbark_alone"]["tiles"], v["newbark_west_strip_only"]["tiles"]))
check("New Bark + whole Route 29 (both strips): 57 tiles", v["route29_whole_with_newbark"]["tiles"] == 57,
      v["route29_whole_with_newbark"]["tiles"])
r2 = subs["room_players_2f"]
check("2F room: the decoration blocks cost 12 tiles over the raw map (40), 94 with the whole catalogue",
      (v["room_players_2f_raw"]["tiles"], r2["tiles"], v["room_players_2f_all_decorations"]["tiles"]) == (40, 52, 94),
      (v["room_players_2f_raw"]["tiles"], r2["tiles"], v["room_players_2f_all_decorations"]["tiles"]))
check("2F room: the scripted layer is in the manifest (bed block (0,2), poster block (3,0))",
      [(x["x"], x["y"]) for x in r2["maps"]["PlayersHouse2F"]["scripted"]] == [(0, 2), (3, 0)])

# ---------------------------------------------------------------- collision, quadrant by quadrant
fresh = {j.name: build_subset(c, j) for j in JOBS}
for job in JOBS:
    sub = fresh[job.name]
    ts = c.tileset(job.tileset)
    bad = n = 0
    for cb, nb in sub.block_map.items():
        for q, cell in enumerate(PROBE_CELLS):
            value = ts.coll[cb][q]
            slot = sub.blocks[nb][cell]
            n += 1
            cls = sub.slot_class[slot]
            if cls is None or perms.group(cls) != perms.group(value) or perms.passable(cls) != perms.passable(value):
                bad += 1
    check(f"{job.name}: {n} quadrants, same walk / wall / water / grass / counter class as Crystal", bad == 0, f"{bad} differ")
    # the passable list written to the .asm is exactly the slots whose class lets the player walk
    text = (GFX / f"{job.name}_coll.asm").read_text()
    line = [x for x in text.splitlines() if x.startswith("\tcoll_tiles")][0]
    listed = {int(x.strip().lstrip("$"), 16) for x in line.replace("\tcoll_tiles", "").split(",") if x.strip()}
    want = {i for i, k in enumerate(sub.slot_class) if k is not None and perms.passable(k)}
    check(f"{job.name}: passable list = walkable slots", listed == want, f"{len(listed)} tiles")
# conflicts cost slots: one extra slot per extra hard class
for name, sub in fresh.items():
    extra = sum(len(x["groups"]) - 1 for x in sub.report["conflicts_hard"])
    check(f"{name}: duplicated tiles = extra hard classes", sub.report["duplicated_for_collision"] == extra,
          f"{extra} for {len(sub.report['conflicts_hard'])} conflicting graphics")
nb = fresh["johto_newbark"].report["conflicts_hard"][0]
check("New Bark: the one conflict is the tree trunk (HEADBUTT_TREE vs WALL), solved by a duplicate slot",
      nb["groups"] == ["HEADBUTT_TREE", "WALL"], nb)
# a synthetic conflict: the same tile as WALL and as FLOOR probe in two blocks (Route 30 has 3 real ones)
r30 = build_subset(c, Job("x", "X", "johto", [("Route30", None)], "OVERWORLD")).report
check("Route 30 (real data): conflicts found and priced", len(r30["conflicts_hard"]) == 3 and r30["duplicated_for_collision"] >= 3,
      (len(r30["conflicts_hard"]), r30["duplicated_for_collision"]))
# soft = a door / stair / carpet class sharing a graphic with plain FLOOR: one slot, no duplicate (the engine finds
# the warp by coordinates); checked on the lab, whose carpet quadrants sit on floor tiles
lab = c.tileset("lab")
soft_pairs = {(a, b) for row in lab.coll for a in row for b in row if perms.group(a) == perms.group(b) and a != b}
check("soft classes exist in Crystal's lab data (FLOOR with WARP_CARPET_DOWN)", len(soft_pairs) > 0, len(soft_pairs))

# ---------------------------------------------------------------- formats
work = pathlib.Path(tempfile.mkdtemp(prefix="b105a_conv_", dir=os.environ.get("GX_WORKDIR")))
for job in JOBS:
    r = subs[job.name]
    bst = (GFX / f"{job.name}.bst").read_bytes()
    check(f"{job.name}: .bst is 16 bytes per block", len(bst) == 16 * r["blocks_after_merge"], len(bst))
    check(f"{job.name}: every block tile id is a tile of the subset", max(bst) < r["tiles"], max(bst))
    for mname, m in r["maps"].items():
        blk = (MAPS / f"{mname}.blk").read_bytes()
        check(f"{mname}: {m['width']}x{m['height']} ids below {r['blocks_after_merge']}",
              len(blk) == m["width"] * m["height"] and max(blk) < r["blocks_after_merge"] and m["border_block"] < r["blocks_after_merge"])
        for e in m["edges"]:
            edge = (MAPS / e["file"]).read_bytes()
            n = c.map(e["map"])
            side = {"west": n.width - 3, "east": 0}[e["direction"]]  # a west connection shows the neighbour's east columns
            src = max(0, -(e["offset"] + 3))
            want = bytes(fresh[job.name].block_map[n.block(side + k, src + y)] for y in range(e["rows"]) for k in range(3))
            check(f"{e['file']}: the 3 {'east' if side else 'west'} columns of {e['map']}, remapped",
                  edge == want and e["columns"] == 3)
    png = GFX / f"{job.name}.png"
    out = work / f"{job.name}.2bpp"
    subprocess.run(["rgbgfx", "--colors", "dmg", "-o", str(out), str(png)], check=True)
    subprocess.run([str(REPO / "tools/gfx"), "--trim-whitespace", "-o", str(out), str(out)], check=True)
    raw = out.read_bytes()
    tiles = load_png_tiles(png)
    check(f"{job.name}: png -> .2bpp (Makefile rule) = {r['tiles']} tiles x 16 B", len(raw) == 16 * r["tiles"], len(raw))
    dec = []
    for t in range(len(raw) // 16):
        px = []
        for y in range(8):
            lo, hi = raw[t * 16 + y * 2], raw[t * 16 + y * 2 + 1]
            px += [((lo >> (7 - x)) & 1) | (((hi >> (7 - x)) & 1) << 1) for x in range(8)]
        dec.append(tuple(px))
    check(f"{job.name}: the .2bpp decodes to the subset's tiles", dec == [tuple(t) for t in tiles[:len(dec)]])

# the sources assemble with the game's own macros, and the assembled palette map is the subset's
for job in JOBS:
    asm = work / f"{job.name}.asm"
    asm.write_text('INCLUDE "includes.asm"\nSECTION "pal", ROM0[$0]\n'
                   f'INCLUDE "gfx/tilesets/johto/{job.name}_palmap.asm"\n'
                   'SECTION "coll", ROM0[$200]\nINCLUDE "data/tilesets/collision_tile_ids.asm"\n'
                   f'INCLUDE "gfx/tilesets/johto/{job.name}_coll.asm"\n')
    obj, rom = work / f"{job.name}.o", work / f"{job.name}.bin"
    p = subprocess.run(["rgbasm", "-I", str(REPO), "-o", str(obj), str(asm)], capture_output=True, text=True, cwd=REPO)
    check(f"{job.name}: the .asm outputs assemble", p.returncode == 0, p.stderr.strip()[:200])
    if p.returncode == 0:
        subprocess.run(["rgblink", "-o", str(rom), str(obj)], check=True)
        data = rom.read_bytes()
        pal = load_palmap(GFX / f"{job.name}_palmap.asm")
        check(f"{job.name}: assembled palette map = {MAX_TILES} bytes, one palette number per tile",
              list(data[:MAX_TILES]) == pal and len(pal) == MAX_TILES, f"{len(pal)} entries")

# ---------------------------------------------------------------- pins
nbk = fresh["johto_newbark"]
ts = c.tileset("johto")
check("water stays tile $14 and flower tile $03", nbk.tiles[0x14][0] == ts.tiles[0x14] and nbk.tiles[0x03][0] == ts.tiles[0x03]
      and nbk.tiles[0x14][1] == "WATER", nbk.report["pinned"])

# ---------------------------------------------------------------- render: converted outputs = Crystal
for job in JOBS:
    for mname, _ in job.maps:
        a, b = crystal_grid(c, job, mname), converted_grid(REPO, job.name, mname)
        check(f"{mname}: converted render = Crystal render ({a.pixels.shape[1] // 8}x{a.pixels.shape[0] // 8} tiles incl. border)",
              compare(a, b) == (0, 0), compare(a, b))

# ---------------------------------------------------------------- determinism
a, b = pathlib.Path(tempfile.mkdtemp(dir=work)), pathlib.Path(tempfile.mkdtemp(dir=work))
run(c, a)
run(c, b)
files = sorted(p.relative_to(a) for p in a.rglob("*") if p.is_file())
check("two runs write the same files", files == sorted(p.relative_to(b) for p in b.rglob("*") if p.is_file()), len(files))
check("two runs write the same bytes", all((a / f).read_bytes() == (b / f).read_bytes() for f in files))
stale = [str(f) for f in files if (a / f).read_bytes() != (REPO / f).read_bytes()]
check("the committed outputs are what the converter writes now", not stale, stale)

# ---------------------------------------------------------------- every map, report only (12.4 input)
rep = json.loads((MAPS / "all_maps_report.json").read_text())
check("all-maps report: every one of the 388 maps built, none left with an error",
      (rep["maps_built"], rep["maps_failed"], len(c.map_names())) == (388, 0, 388), (rep["maps_built"], rep["errors"]))
check("all-maps report: the over-budget list (the plan counted Ecruteak 124; the group roof makes it 125)",
      [(x["map"], x["tiles"]) for x in rep["over_budget"]] ==
      [("PokecomCenterAdminOfficeMobile", 181), ("EcruteakCity", 125), ("BattleTowerOutside", 123), ("LancesRoom", 106),
       ("IcePath1F", 99), ("NationalPark", 99), ("NationalParkBugContest", 99)], rep["over_budget"])
cbn = [n for n in c.map_names() if c.map(n).changeblocks]
check("changeblock: 22 maps with a literal block (79 blocks); the 23rd, a macro line, is flagged not guessed",
      (len(cbn), sum(len(c.map(n).changeblocks) for n in cbn),
       c.map("GoldenrodUndergroundSwitchRoomEntrances").changeblocks_unresolved) == (22, 79, 1))
shared = c.map("Pokecenter2F").blocks == c.map("PewterPokecenter2FBeta").blocks
check("blocks.asm: maps sharing one .blk resolve to the same data (Pokecenter2F and its 10 Beta copies)",
      shared and len(c._blk_files) == 436 and len(set(c._blk_files.values())) == 302,
      (len(c._blk_files), len(set(c._blk_files.values()))))

# ---------------------------------------------------------------- collision: directional classes
for name, want in (("HOP_DOWN", False), ("HOP_LEFT", False), ("HOP_RIGHT", False), ("HOP_DOWN_LEFT", False),
                   ("UP_WALL", False), ("DOWN_WALL", False), ("WALL", False), ("WARP_CARPET_DOWN", True),
                   ("WARP_CARPET_LEFT", True), ("LONG_GRASS", True), ("TALL_GRASS", True), ("FLOOR", True)):
    check(f"{name}: in the passable list is {want}", perms.passable(c._coll_values[name]) == want)
r29 = build_subset(c, Job("r29", "R29", "johto", [("Route29", None)], "OVERWORLD", roof="new_bark"))
hop = [i for i, k in enumerate(r29.slot_class) if k is not None and c.coll_name(k).startswith("HOP_")]
listed29 = {i for i, k in enumerate(r29.slot_class) if k is not None and perms.passable(k)}
check("Route 29 (real ledges): HOP_ slots exist, each ledge direction has its own slot, none passable",
      len(hop) == 5 and not (listed29 & set(hop)), [c.coll_name(r29.slot_class[i]) for i in hop])
check("Route 29: the ledge graphic's conflict is priced (7 groups, so 6 duplicates)",
      any(len(x["groups"]) == 7 for x in r29.report["conflicts_hard"]), r29.report["conflicts_hard"])
vc = build_subset(c, Job("v", "V", "johto", [("VioletCity", None)], "OVERWORLD", roof="violet")).report
carpet = [x for x in vc["conflicts_hard"] if x["groups"] == ["WARP_CARPET_LEFT", "WARP_CARPET_RIGHT"]]
check("Violet City (real data): one graphic with WARP_CARPET_LEFT and _RIGHT gets one slot per direction", len(carpet) == 1,
      vc["conflicts_hard"])

print("RESULT", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
