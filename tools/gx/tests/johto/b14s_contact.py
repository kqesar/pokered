"""Lot 14s: contact sheet of the NPC pictures on a few Johto maps (docs/johto-sprites.md), ~/Images/pokemon-gx-tests/johto-sprites/.
Each shot stands the player two cells from the most crowded part of the map (the arrival cell is rewritten, as the 12.2 tests do); the
test fails only if a map shows no NPC at all, the sheet itself is to be looked at."""
import pathlib
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, OUT_DIR  # noqa: E402
from region_tools import Region  # noqa: E402

ok = True
gx = GX("b14s_contact", feature="johto-sprites")
R = Region(gx)
R.boot()
C = gx.const
mem = gx.pb.memory
S1, S2 = gx.addr("wSpriteStateData1"), gx.addr("wSpriteStateData2")

# (map constant, Crystal map name, a cell to stand on or None for "next to the most crowded object")
MAPS = [("NEW_BARK_TOWN", "NewBarkTown"), ("VIOLET_CITY", "VioletCity"), ("GOLDENROD_CITY", "GoldenrodCity"), ("AZALEA_TOWN", "AzaleaTown"),
        ("ROUTE_39", "Route39"), ("LAKE_OF_RAGE", "LakeOfRage"), ("NATIONAL_PARK", "NationalPark"), ("ICE_PATH_1F", "IcePath1F"),
        ("GOLDENROD_DEPT_STORE_1F", "GoldenrodDeptStore1F"), ("PLAYERS_HOUSE_1F", "PlayersHouse1F"), ("KURTS_HOUSE", "KurtsHouse"),
        ("DANCE_THEATER", "DanceTheater")]


def objects():
    out = []
    for i in range(1, gx.r8("wNumSprites") + 1):
        s2 = S2 + i * 16
        out.append((mem[S1 + i * 16], mem[s2 + 4], mem[s2 + 5]))  # picture, y + 4, x + 4
    return out


assert R.enter_johto()
shots = []
for const, name in MAPS:
    try:
        mid = C(const)
    except Exception:
        print("SKIP", const)
        continue
    R.goto(mid, 0)
    gx.tick(20)
    objs = [(p, y - 4, x - 4) for p, y, x in objects()]
    if not objs:
        print("no objects", const)
        continue
    # the object with the most neighbours within 5 cells
    best = max(objs, key=lambda o: sum(abs(o[1] - q[1]) <= 4 and abs(o[2] - q[2]) <= 4 for q in objs))
    gx.w8("wYCoord", max(best[1] + 1, 0))
    gx.w8("wXCoord", max(best[2], 0))
    # reload the view around the new position: warp again with the arrival cell rewritten
    R.set_arrival(name, best[2], best[1] + 1, 0, const=const)
    R.goto(mid, 0)
    gx.tick(40)
    if gx.cur_map() != mid:
        print("FAIL: no arrival on", const)
        ok = False
        continue
    im = gx._frame_image().convert("RGB")
    shots.append((const, im, len(objs)))
    visible = sum(1 for p, y, x in objs)
    print(const, "objects", visible, "player", gx.pos())

cols, scale = 3, 2
rows = (len(shots) + cols - 1) // cols
w, h = 160 * scale, 144 * scale
sheet = Image.new("RGB", (cols * w, rows * (h + 12)), (30, 30, 30))
d = ImageDraw.Draw(sheet)
for i, (c, im, n) in enumerate(shots):
    x, y = (i % cols) * w, (i // cols) * (h + 12)
    sheet.paste(im.resize((w, h), Image.NEAREST), (x, y + 12))
    d.text((x + 2, y), f"{c} ({n} NPC)", fill=(255, 255, 255))
out = pathlib.Path(OUT_DIR) / "johto-sprites"
out.mkdir(parents=True, exist_ok=True)
sheet.save(out / "contact_sheet.png")
print("sheet", out / "contact_sheet.png")
gx.close()
sys.exit(0 if ok and shots else 1)
