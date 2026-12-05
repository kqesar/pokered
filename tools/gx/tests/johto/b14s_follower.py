"""Lot 14s: the follower's object palette on Johto maps (docs/johto-sprites.md "The follower and palette 6").

Crystal's fruit trees use object palette 6, which GX gave to the follower: on the 17 maps that have them the follower takes palette 7
(`R1_FOLLOWER_PAL7` of the map attributes -> `BIT_FOLLOWER_PAL7` of wFollowerFlags). Checked on the follower's OAM entries (bank-1 tiles
0-23), on the fruit trees' own attribute, and back in Kanto."""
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


gx = GX("b14s_follower", feature="johto-sprites")
R = Region(gx)
R.boot()
C = gx.const
mem = gx.pb.memory
FIRST = C("FIRST_R1_SPRITE")
S1, S2 = gx.addr("wSpriteStateData1"), gx.addr("wSpriteStateData2")


def objects():
    return [dict(pic=mem[S1 + i * 16], attr=mem[S2 + i * 16 + 0xC]) for i in range(1, gx.r8("wNumSprites") + 1)]


assert R.enter_johto(), "enter Johto"
# ---------------------------------------------------------------- the follower's palette: 7 on a map with fruit trees, 6 elsewhere, Kanto 6
def pal7(const):
    return bool(R.attr(C(const), 0) & 0x80)


trees = [n for n in ("ROUTE_29", "ROUTE_30", "ROUTE_31", "ROUTE_32", "ROUTE_33", "ROUTE_35", "ROUTE_36", "ROUTE_37", "ROUTE_38", "ROUTE_39", "ROUTE_42", "ROUTE_43", "ROUTE_44", "ROUTE_45", "ROUTE_46",
                      "AZALEA_TOWN", "CHERRYGROVE_CITY", "VIOLET_CITY", "ECRUTEAK_CITY", "BLACKTHORN_CITY") if pal7(n)]
plain = [n for n in ("NEW_BARK_TOWN", "ELMS_LAB", "OLIVINE_CITY", "GOLDENROD_CITY") if not pal7(n)]
check("follower palette: Crystal's tree maps carry the flag (R1_FOLLOWER_PAL7), others do not", len(trees) >= 4 and len(plain) >= 3, (trees[:6], plain))
for n in (plain[:1] + trees[:2]):
    R.goto(C(n), 0)
    gx.tick(30)
    flag = bool(gx.r8("wFollowerFlags") & 1 << C("BIT_FOLLOWER_PAL7"))
    check(f"follower palette: {n}: wFollowerFlags says {'7' if n in trees else '6'}", flag == (n in trees), flag)
    oam = gx.addr("wShadowOAM")
    fol = [mem[oam + 4 * i + 3] for i in range(40) if 0 < mem[oam + 4 * i] < 160 and mem[oam + 4 * i + 2] < 24 and mem[oam + 4 * i + 3] & 8]
    for _ in range(3):
        if len(fol) >= 4:
            break
        gx.tick(40)
        fol = [mem[oam + 4 * i + 3] for i in range(40) if 0 < mem[oam + 4 * i] < 160 and mem[oam + 4 * i + 2] < 24 and mem[oam + 4 * i + 3] & 8]
    check(f"follower palette: {n}: the follower's OAM entries use object palette {7 if n in trees else 6}", len(fol) >= 4 and {a & 7 for a in fol} == {7 if n in trees else 6}, fol)
    pal = C("W2_SprPaletteData")
    cur = [bytes(mem[2, pal + 8 * k + j] for j in range(8)) for k in range(8)]
    bank, addr = gx.sym["SpritePalettes"]
    day = [bytes(mem[bank, addr + 8 * k + j] for j in range(8)) for k in range(8)]
    if n in trees:
        check(f"follower palette: {n}: object palette 6 is the tree's, palette 7 the follower's colours", cur[6] == day[6] and cur[7] != day[7], (cur[6].hex(), cur[7].hex()))
    else:
        check(f"follower palette: {n}: object palette 6 is the follower's colours, the rock's 7 stays", cur[6] != day[6] and cur[7] == day[7], (cur[6].hex(), cur[7].hex()))
    fruit = [o for o in objects() if o["pic"] == C("SPRITE_R1_FRUIT_TREE")]
    if fruit and n in trees:
        check(f"follower palette: {n}: its fruit trees keep object palette 6", all(o["attr"] & 7 == 6 for o in fruit), fruit[:1])

R.goto(C("ROUTE_29"), 0)
check("Kanto: leaving Johto", R.leave_johto(), R.state())
gx.tick(40)
check("Kanto: the follower flag is cleared", not gx.r8("wFollowerFlags") & 1 << C("BIT_FOLLOWER_PAL7"))
gx.close()
sys.exit(0 if ok else 1)
