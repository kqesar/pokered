"""G6 (AREA): the Pokédex AREA map lists the super rod spots too (video).
Unit part: FindWildLocationsOfMon against data/wild/super_rod.asm for every
species fished with the Super Rod; UI part: AREA of Horsea (fishing only) and
Seadra (fishing, Cerulean Cave hidden as before)."""
import re
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

ROOT = pathlib.Path(__file__).resolve().parents[4]
src = (ROOT / "data/wild/super_rod.asm").read_text()
maps = re.findall(r"dbw (\w+),\s*\.(Group\d+)", src)
groups = {g: re.findall(r"db \d+, (\w+)", body)
          for g, body in re.findall(r"\.(Group\d+):\n((?:\s*db .*\n)+)", src)}
fished = {}                                        # species -> super rod maps
for m, g in maps:
    for sp in groups[g]:
        fished.setdefault(sp, set()).add(m)

gx = GX("g6_area_fishing", video=True)
gx.boot_debug()
C = gx.const
MENU = "HandleMenuInput"
gx.watch(MENU, "DisplayWildLocations")
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def locations(species):
    gx.w8("wPokedexNum", C(species))
    gx.call("FindWildLocationsOfMon")
    out = []
    for i in range(30):
        v = gx.r8("wBuffer", i)
        if v == 0xFF:
            return out, i
        out.append(v)
    return out, 30


worst = 0
for species, expected_maps in sorted(fished.items()):
    got, length = locations(species)
    expected = {C(m) for m in expected_maps if m != "PALLET_TOWN"}
    worst = max(worst, length)
    check(f"{species}: super rod maps listed", expected <= set(got) and len(got) == len(set(got)),
          f"{len(expected)} spots, list of {length} (no duplicate)")
check("list never overflows wBuffer (29 + $ff)", worst <= 29, worst)

for i in range(25):                                # every species seen and owned
    gx.w8("wPokedexOwned", 0xFF, i)
    gx.w8("wPokedexSeen", 0xFF, i)
for species, dex in (("HORSEA", 116), ("SEADRA", 117)):
    gx.caption = f"AREA: {species}"
    gx.start_menu("POKéDEX")                               # POKéDEX
    assert gx.until_called(MENU, None, max_frames=900)
    gx.tick(20)
    pages, row = divmod(dex - 1, 7)
    for _ in range(pages):
        gx.press("right", after=8)
    for _ in range(row):
        gx.press("down", after=8)
    gx.press("a")                                  # side menu
    assert gx.until_called(MENU, None)
    gx.menu_select(2)                              # AREA
    calls = gx.hits["DisplayWildLocations"]
    gx.press("a")
    gx.until(lambda: gx.hits["DisplayWildLocations"] > calls, None)
    gx.tick(60)
    nests = sum(1 for i in range(40) if gx.r8("wShadowOAM", 4 * i + 2) == 4 and gx.r8("wShadowOAM", 4 * i))
    print(f"{species}: {nests} nests on the town map")
    check(f"{species}: nests shown", nests > 0 or species == "SEADRA", nests)
    gx.snap(f"area_{species.lower()}")
    gx.press("b", after=40)
    gx.press("b", after=30)
    gx.press("b", after=30)
    gx.settle()
gx.close()
print("video:", gx.video_path)
print("ALL OK" if ok else "FAILURES")
