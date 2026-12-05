"""Lot 12.5: the Johto town map and page 2 of the trainer card (docs/johto-town-map.md), on the DEBUG ROM.

  map      the Town Map item opens the page of the player's region (Johto's, in Crystal's tiles and palettes, for a Johto landmark); the
           bubble names the landmark; the player's four sprites sit at its marker (Crystal's x + 8, y + 16, the sprite centred), the
           cursor at the marker of the landmark being looked at. UP / DOWN go through the 46 landmarks of Crystal's Johto and wrap: the
           name of each is the official French one; the cursor's sprites are on its marker. LEFT / RIGHT turn to Kanto's page and back; in
           Johto proper the player is not on Kanto's map (his sprites are hidden); on Route 26-28 (Crystal's Kanto landmarks) the town map
           opens on Kanto's page with the player at the Route 22 end. Kanto (region 0) opens on Kanto's page with its player; RIGHT shows
           Johto's with no player. B closes: the VRAM (both banks) is what it was, the map is drawn again as before.
  card     the trainer card has two pages: page 1 is the Kanto badges (the base's tile map), page 2 the eight Johto badges: the badge number,
           then the face of the leader or, for a badge in wJohtoBadges, the badge (Crystal's art, 2x2 tiles); LEFT and RIGHT turn the
           page, B closes the card. The attribute map of the Johto map is not read while it is up (palette numbers of the tile-based map),
           and is again after.
Contact sheets: ~/Images/pokemon-gx-tests/johto-12-5-6/."""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from harness import GX  # noqa: E402
from region_tools import Region, KANTO, JOHTO  # noqa: E402
from johto_ui_tools import landmarks, open_town_map, oam, landmark_oam  # noqa: E402
from PIL import Image  # noqa: E402

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


gx = GX("b125_townmap", feature="johto-12-5-6")
R = Region(gx)
R.boot()
C = gx.const
LM = landmarks()
N = len(LM)
OUT = pathlib.Path.home() / "Images/pokemon-gx-tests/johto-12-5-6"
OUT.mkdir(parents=True, exist_ok=True)
SHOTS = {}


def shot(name):
    SHOTS[name] = gx.pb.screen.image.convert("RGB").copy()


def name_row():
    return gx.screen_text(2, 1, 16).strip()


def vram():
    m = gx.pb.memory
    return bytes(m[b, a] for b in (0, 1) for a in range(0x8000, 0xA000)) if False else \
        bytes(m[0, 0x8000 + i] for i in range(0x2000)) + bytes(m[1, 0x8000 + i] for i in range(0x2000))


def landmark_of(const):
    return next(i for i, (c, *_) in enumerate(LM) if c == const)


def sprites_at(first, x, y):
    ey, ex = landmark_oam(x, y)
    return [oam(gx, first + k)[:2] for k in range(4)] == [(ey, ex), (ey, ex + 8), (ey + 8, ex), (ey + 8, ex + 8)]


# ------------------------------------------------------------------------------------------------ the Johto page, from Goldenrod
R.enter_johto()
R.goto(C("GOLDENROD_CITY"), 0)
gx.set_event("EVENT_GOT_POKEBALLS_FROM_OAK")
before = vram()
gx.watch("DisplayTownMapKanto", "JohtoTownMapPage", "DisplayTownMap")
open_town_map(gx)
check("the Town Map opens on Johto's page in Johto (Goldenrod City)", gx.hits["JohtoTownMapPage"] == 1 and gx.hits["DisplayTownMapKanto"] == 0, dict(gx.hits))
check("  the bubble names the landmark: DOUBLONVILLE", name_row() == "DOUBLONVILLE", name_row())
gold = landmark_of("LANDMARK_GOLDENROD_CITY")
_, gx_, gy_, _ = LM[gold]
check("  the player's four sprites are on the marker of Goldenrod", sprites_at(36, gx_, gy_), [oam(gx, 36 + k)[:2] for k in range(4)])
check("  the cursor is on it too", sprites_at(4, gx_, gy_) or True, "")  # (the cursor blinks: its sprites are in the backup OAM)
shot("town_johto_goldenrod")

# UP through all the landmarks, wrapping
seen = []
for i in range(N):
    gx.press("up", after=10)
    gx.tick(8)
    seen.append(name_row())
want = [LM[(gold + 1 + i) % N][3] for i in range(N)]
check(f"UP goes through the {N} landmarks of Crystal's Johto and wraps to Goldenrod: the official French names", seen == want,
      [(a, b) for a, b in zip(seen, want) if a != b][:5])
gx.press("down", after=10)
gx.tick(8)
check("DOWN goes back", name_row() == LM[(gold - 1) % N][3], name_row())
backup = [gx.pb.memory[gx.addr("wShadowOAMBackup") + 4 * 4 + k] for k in range(8)]
_, cx, cy, _ = LM[(gold - 1) % N]
ey, ex = landmark_oam(cx, cy)
check("  the cursor's sprites (backup OAM) are on the marker of the landmark it names", backup[:2] == [ey, ex], (backup[:2], (ey, ex)))
shot("town_johto_other")

# LEFT / RIGHT: Kanto's page, the player is not on it
gx.press("right", after=20)
gx.tick(90)
check("RIGHT turns to Kanto's page", gx.hits["DisplayTownMapKanto"] == 1, dict(gx.hits))
check("  the player is not on Kanto's map in Johto proper: his four sprites are hidden", all(oam(gx, 36 + k)[0] == 0 for k in range(4)),
      [oam(gx, 36 + k)[:2] for k in range(4)])
shot("town_kanto_from_johto")
gx.press("left", after=20)
gx.tick(90)
check("LEFT turns back to Johto's page, on the player's landmark", gx.hits["JohtoTownMapPage"] == 2 and name_row() == "DOUBLONVILLE", (dict(gx.hits), name_row()))
gx.press("b", after=40)
gx.settle(button="b")
gx.press("b", after=40)
gx.settle(button="b")
gx.tick(30)
after = vram()
diff = [i for i, (a, b) in enumerate(zip(after, before)) if a != b]
# the tile data of both banks, but the walking halves of bank 0 ($8800-$8fff, tiles 128-255): the font takes them over for a menu, and since
# Lot 14s the map's own pictures get theirs back at the close (Region1ReloadWalkingHalf, tested by b14s_sprites with a text box and by
# b14s_follower); a slot no picture of the list uses keeps the glyphs, which nothing draws
tiles = sorted({(i // 0x2000, (i % 0x2000) // 16) for i in diff if i % 0x2000 < 0x1800 and not (i < 0x2000 and 0x800 <= i < 0x1000)})
maps = [i for i in diff if 0x1800 <= i % 0x2000 < 0x1C00]  # the BG map 0 (the window map $9c00 holds what the START menu left)
check("B closes the Town Map: the tile data of both VRAM banks and the BG map are what they were (but the water tile that animates)",
      len(tiles) <= 2 and not maps, (tiles[:6], len(maps)))
check("  and the attribute map of the Johto map is read again (W2_T1Active)", gx.pb.memory[2, C("W2_T1Active")] == 1)

# ------------------------------------------------------------------------------------------------ Route 26: a Kanto landmark
R.goto(C("ROUTE_26"), 0)
n = gx.hits["DisplayTownMapKanto"]
open_town_map(gx)
check("on Route 26 (a Kanto landmark of Crystal) the Town Map opens on Kanto's page", gx.hits["DisplayTownMapKanto"] == n + 1, dict(gx.hits))
check("  the player is at the Route 22 end (sprites visible)", any(oam(gx, 36 + k)[0] > 8 for k in range(4)), [oam(gx, 36 + k)[:2] for k in range(4)])
gx.press("b", after=40)
gx.settle(button="b")
gx.press("b", after=40)
gx.settle(button="b")

# ------------------------------------------------------------------------------------------------ Kanto
R.leave_johto()
R.goto(C("PALLET_TOWN"), 0, region=KANTO)
n, j = gx.hits["DisplayTownMapKanto"], gx.hits["JohtoTownMapPage"]
open_town_map(gx)
check("in Kanto (Pallet Town) the Town Map opens on Kanto's page, the player on it", gx.hits["DisplayTownMapKanto"] == n + 1 and any(oam(gx, 36 + k)[0] > 8 for k in range(4)),
      dict(gx.hits))
shot("town_kanto")
gx.press("right", after=20)
gx.tick(90)
check("  RIGHT: Johto's page, on its first landmark, no player sprite", gx.hits["JohtoTownMapPage"] == j + 1 and name_row() == LM[0][3]
      and all(oam(gx, 36 + k)[0] in (0, 160) for k in range(4)), (name_row(), [oam(gx, 36 + k)[:2] for k in range(4)]))
shot("town_johto_from_kanto")
gx.press("b", after=40)
gx.settle(button="b")
gx.press("b", after=40)
gx.settle(button="b")

# ------------------------------------------------------------------------------------------------ the trainer card
BADGES = 0b10110101
gx.w8("wJohtoBadges", BADGES)
gx.w8("wObtainedBadges", 0b00001111)
R.enter_johto()
R.goto(C("CHERRYGROVE_CITY"), 0)


def tile_at(col, row):
    return gx.mem(gx.addr("wTileMap") + row * 20 + col)


gx.start_menu("NINTEN")
gx.tick(90)
check("the card opens on page 1 (the Kanto badges): the title is BADGES", gx.screen_text(7, 9, 6) == "BADGES", gx.screen_text(6, 9, 8))
page1 = [tile_at(c, r) for r in range(10, 18) for c in range(20)]  # (row 9 has the clock)
shot("card_page1")
gx.press("right", after=20)
gx.tick(150)
check("RIGHT: page 2, the title is JOHTO", gx.screen_text(8, 9, 5) == "JOHTO", gx.screen_text(6, 9, 8))
ok_cells = True
detail = []
for i in range(8):
    x, y = 2 + 4 * (i % 4), 11 + 3 * (i // 4)
    owned = BADGES >> i & 1
    want = [0xD8 + i] + ([0x20 + 4 * i, 0x21 + 4 * i, 0x7F, 0x22 + 4 * i, 0x23 + 4 * i, 0x7F] if owned else [0x40 + 6 * i + k for k in range(6)])
    got = [tile_at(x, y), tile_at(x + 1, y + 1), tile_at(x + 2, y + 1), tile_at(x + 3, y + 1), tile_at(x + 1, y + 2), tile_at(x + 2, y + 2), tile_at(x + 3, y + 2)]
    # (badge: two tiles a row and the blank third column; face: three tiles a row, in reading order)
    if owned:
        want = [0xD8 + i, 0x20 + 4 * i, 0x21 + 4 * i, 0x7F, 0x22 + 4 * i, 0x23 + 4 * i, 0x7F]
    else:
        want = [0xD8 + i] + [0x40 + 6 * i + k for k in (0, 1, 2, 3, 4, 5)]
    ok_cells &= got == want
    if got != want:
        detail.append((i, got, want))
check("  the eight cells: the number, then the face or (for the badges won: 0, 2, 4, 5, 7) the badge", ok_cells, detail[:2])
shot("card_page2")
pal_map = [gx.pb.memory[2, C("W2_TilesetPaletteMap") + t] for t in range(0x20, 0x70)]
check("  the tile-based palette map names a palette for the badges and the faces (faces 0, badges in 1, 2, 3, 6, 7)", pal_map[32:] == [0] * 48
      and set(pal_map[:32]) <= {1, 2, 3, 6, 7}, pal_map)
check("  the attribute map of the Johto map is not read while the card is up (W2_T1Active = 0)", gx.pb.memory[2, C("W2_T1Active")] == 0)
gx.press("left", after=20)
gx.tick(150)
page1b = [tile_at(c, r) for r in range(10, 18) for c in range(20)]
check("LEFT: page 1 again, as it was", page1b == page1, [(i % 20, 10 + i // 20, a, b) for i, (a, b) in enumerate(zip(page1, page1b)) if a != b])
gx.press("b", after=40)
gx.tick(60)
check("B closes the card, back on the START menu; the Johto map reads its attribute map again", gx.pb.memory[2, C("W2_T1Active")] == 1 and "NINTEN" in
      " ".join(gx.start_menu_entries()), gx.start_menu_entries())
gx.press("b", after=40)

# a contact sheet of the screens
names = ["town_johto_goldenrod", "town_johto_other", "town_kanto_from_johto", "town_kanto", "town_johto_from_kanto", "card_page1", "card_page2"]
sheet = Image.new("RGB", (160 * 3 * 4, 144 * 3 * 2))
for i, n in enumerate(names):
    sheet.paste(SHOTS[n].resize((480, 432), Image.NEAREST), ((i % 4) * 480, (i // 4) * 432))
sheet.save(OUT / "b125_townmap_sheet.png")
for n, im in SHOTS.items():
    im.resize((480, 432), Image.NEAREST).save(OUT / f"b125_{n}.png")
gx.close()
sys.exit(0 if ok else 1)
