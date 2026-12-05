"""Lot 14s: the pictures of Johto maps (docs/johto-sprites.md): VRAM read-back per map, in both VRAM banks.

On a warp the loader copies the whole list of the map (its own pictures and its neighbours') to the region-wide slots; this test warps to
real maps (towns, routes, caves, houses) and, for every picture of the map's list, compares the VRAM slot (bank 0 or 1, the standing
and walking halves of a walking picture, the 4 tiles of a still one) with the sheet in the ROM. Every object of the map must carry
the slot (SPRITESTATEDATA2_IMAGEBASEOFFSET), the OAM attribute (palette, bank bit) and the picture of its Crystal object. A text box
(the font overwrites the walking half of bank 0) and a connection are checked too."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX  # noqa: E402
from region_tools import Region  # noqa: E402

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


gx = GX("b14s_sprites", feature="johto-sprites")
R = Region(gx)
R.boot()
C = gx.const
mem = gx.pb.memory
FIRST = C("FIRST_R1_SPRITE")
NUM = C("NUM_R1_SPRITES")
S1, S2 = gx.addr("wSpriteStateData1"), gx.addr("wSpriteStateData2")


def rom(label, off=0):
    bank, addr = gx.sym[label]
    return mem[bank, addr + off]


def rom_bytes(bank, addr, n):
    return bytes(mem[bank, addr + i] for i in range(n))


def sheet(idx):
    """(ROM bytes of the picture's sheet, tiles)"""
    e = [rom("Region1SpriteSheets", idx * 4 + k) for k in range(4)]
    n = e[3] * 16 * (2 if e[3] == 12 else 1)
    return rom_bytes(e[2], e[0] | e[1] << 8, n), e[3]


def slot_of(idx):
    return rom("Region1SpriteSlots", idx)


def vram(bank, addr, n):
    return bytes(mem[bank, addr + i] for i in range(n))


def where(slot, tiles):
    """VRAM (bank, standing address, walking address or None)"""
    bank, nyb = slot >> 7, slot & 0xF
    if tiles == 4:
        s = nyb - 0xA
        base = 0x8780 + s * 0x40 + (0x780 if s >= 2 else 0)
        return bank, base, None
    return bank, 0x8000 + nyb * 0xC0, 0x8800 + nyb * 0xC0


def list_of(map_const):
    mid = C(map_const)
    lst = rom("Region1MapAttributes", mid * 4 + 3)
    bank, ptr = gx.sym["Region1SpriteListPtrs"]
    a = mem[bank, ptr + lst * 2] | mem[bank, ptr + lst * 2 + 1] << 8
    n = mem[bank, a]
    return lst, [mem[bank, a + 1 + i] for i in range(n)]


def vram_matches(pics, halves=("stand", "walk")):
    bad = []
    for p in pics:
        idx = p - FIRST
        data, tiles = sheet(idx)
        bank, a0, a1 = where(slot_of(idx), tiles)
        if "stand" in halves and vram(bank, a0, 192 if tiles == 12 else 64) != data[:192 if tiles == 12 else 64]:
            bad.append((p, "stand"))
        if a1 is not None and "walk" in halves and vram(bank, a1, 192) != data[192:384]:
            bad.append((p, "walk"))
    return bad


def objects():
    out = []
    n = gx.r8("wNumSprites")
    for i in range(1, n + 1):
        s1, s2 = S1 + i * 16, S2 + i * 16
        out.append(dict(i=i, pic=mem[s1], base=mem[s2 + 0xE], attr=mem[s2 + 0xC], flags=mem[s2 + 0xA]))
    return out


def check_map(const, label=None):
    label = label or const
    R.goto(C(const), 0)
    gx.tick(30)
    lst, pics = list_of(const)
    bad = vram_matches(pics)
    check(f"{label}: {len(pics)} pictures of list {lst} are in VRAM", not bad, str(bad[:4]))
    wrong = []
    for o in objects():
        if o["pic"] < FIRST:
            wrong.append(("kanto picture", o))
            continue
        s = slot_of(o["pic"] - FIRST)
        pal = rom("Region1SpritePals", o["pic"] - FIRST)
        nib = o["flags"] & 0xF
        if nib:
            pal = nib & 7
        if o["base"] != (s & 0xF) + 1 or o["attr"] != (pal | (8 if s & 0x80 else 0)):
            wrong.append(("slot/attr", o, s, pal))
        if o["pic"] not in pics:
            wrong.append(("not in list", o))
    check(f"{label}: {len(objects())} objects know their slot and attribute", not wrong, str(wrong[:2]))
    return pics


assert R.enter_johto(), "enter Johto"
maps = ["NEW_BARK_TOWN", "ROUTE_29", "CHERRYGROVE_CITY", "ROUTE_30", "VIOLET_CITY", "ECRUTEAK_CITY", "GOLDENROD_CITY", "ROUTE_44",
        "ELMS_LAB", "VIOLET_GYM", "ICE_PATH_1F", "OLIVINE_CITY", "AZALEA_TOWN", "ROUTE_36"]
seen = set()
for m in maps:
    try:
        C(m)
    except Exception:
        print("SKIP", m)
        continue
    seen |= set(check_map(m))
check("the pictures of those maps use both VRAM banks", {slot_of(p - FIRST) >> 7 for p in seen} == {0, 1})

# ---------------------------------------------------------------- a connection loads only what the old list did not hold
loads = []
_lb, _la = gx.sym["Region1LoadPicture"]
gx.pb.hook_register(_lb, _la, lambda _: loads.append(gx.pb.register_file.A), None)
R.goto(C("ROUTE_29"), 0)
lst_a, pics_a = list_of("ROUTE_29")
loads.clear()
for y in range(0, 12):
    gx.walk_to(0, y)
    if gx.pos() == (0, y):
        break
gx.step("left")
gx.tick(40)
new_map = gx.cur_map()
check("a connection: Route 29's west edge leads to another map", new_map != C("ROUTE_29"), new_map)
names = {C(n): n for n in ("NEW_BARK_TOWN", "CHERRYGROVE_CITY", "ROUTE_30", "ROUTE_46", "ROUTE_45")}
lst_b = gx.r8("wSpriteSetID") - 0x40
bank, ptr = gx.sym["Region1SpriteListPtrs"]
a_ = mem[bank, ptr + lst_b * 2] | mem[bank, ptr + lst_b * 2 + 1] << 8
pics_b = [mem[bank, a_ + 1 + i] for i in range(mem[bank, a_])]
check("a connection: wSpriteSetID is the new map's list", lst_b == rom("Region1MapAttributes", new_map * 4 + 3), lst_b)
check("a connection: only the pictures the old list did not hold were copied", sorted(loads) == sorted(set(pics_b) - set(pics_a)),
      (sorted(loads), sorted(set(pics_b) - set(pics_a))))
check("a connection: every picture of the new list is in VRAM", not vram_matches(pics_b))
objs = objects()
check("a connection: the objects of the new map know their slot", all(o["base"] == (slot_of(o["pic"] - FIRST) & 0xF) + 1 for o in objs if o["pic"] >= FIRST),
      objs[:2])

# ---------------------------------------------------------------- a text box: the font overwrites the walking half of bank 0, the loader restores it
R.set_arrival("NewBarkTown", 8, 9, 0, const="NEW_BARK_TOWN")
R.goto(C("NEW_BARK_TOWN"), 0)
gx.tick(20)
_, pics = list_of("NEW_BARK_TOWN")
walk0 = [p for p in pics if slot_of(p - FIRST) < 0x80 and (slot_of(p - FIRST) & 0xF) < 0xA]
gx.w8("wSpritePlayerStateData1FacingDirection", C("SPRITE_FACING_UP"))
gx.tick(10)
gx.press("a", after=50)
fonted = vram_matches(walk0, halves=("walk",))
check("text: the box is open and the font took the walking halves of bank 0", gx.r8("wFontLoaded") & 1 and len(fonted) == len(walk0) > 0, (len(fonted), len(walk0)))
check("text: bank 1 and the standing halves are untouched", not vram_matches(pics, halves=("stand",)))
for _ in range(8):
    if not gx.r8("wFontLoaded") & 1:
        break
    gx.press("a", after=40)
gx.tick(30)
check("text: closed, the walking halves are back", not gx.r8("wFontLoaded") & 1 and not vram_matches(pics), vram_matches(pics)[:3])

# ---------------------------------------------------------------- a menu or battle reloads everything (wSpriteSetID = 0)
for p in pics:
    b, a0, a1 = where(slot_of(p - FIRST), sheet(p - FIRST)[1])
    gx.pb.memory[b, a0] = gx.pb.memory[b, a0] ^ 0xFF
gx.w8("wSpriteSetID", 0)
gx.call("ReloadMapSpriteTilePatterns")
bad = vram_matches(pics)
# (ReloadMapSpriteTilePatterns ends with the font loaded again, as in pokered: the walking halves of bank 0 are the text close's job)
check("reload: ReloadMapSpriteTilePatterns puts the list back (the walking halves of bank 0 are under the font again)",
      all(w == "walk" and slot_of(p - FIRST) < 0x80 for p, w in bad), bad[:3])
gx.w8("wFontLoaded", gx.r8("wFontLoaded") | 1)
gx.call("InitMapSprites")
gx.w8("wFontLoaded", gx.r8("wFontLoaded") & ~1)  # the text close's own `res`
check("reload: the text-close path (font loaded) restores the walking halves too", not vram_matches(pics), vram_matches(pics)[:3])

# ---------------------------------------------------------------- back in Kanto: its own loader, no Johto state left
R.goto(C("ROUTE_29"), 0)
check("Kanto: leaving Johto", R.leave_johto(), R.state())
gx.tick(30)
check("Kanto: the follower flag is cleared and wSpriteSetID is a Kanto set id again",
      not gx.r8("wFollowerFlags") & 1 << C("BIT_FOLLOWER_PAL7") and gx.r8("wSpriteSetID") < 0x40, gx.r8("wSpriteSetID"))
gx.snap("johto_last_map")
gx.close()
sys.exit(0 if ok else 1)
