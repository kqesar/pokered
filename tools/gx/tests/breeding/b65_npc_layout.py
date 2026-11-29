"""B6.5: the Day Care room with its two keepers (debug ROM, plus the ROM bytes).

The map object data (Daycare_Object) in the ROM: 2 warps (2,7) / (3,7), no sign, 2 objects: the
gentleman at (2,3) facing right and the old woman at (5,3) facing left (SPRITE_GRANNY, her own text id).
In the room: both sprites are loaded, they sit on chair tiles ($12) either side of the table, neither blocks
the door, the cell in front of each (y = 2) can be reached and A there starts her own dialogue (not the
other's), and the player can walk from the door to both and back."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import daycare_tools as D

gx = GX("b65_npc_layout", video=False, feature="breeding")
gx.boot_debug()
gx.encounters = False
D.watch(gx)
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


# ---------------------------------------------------------------- the object data in the ROM
bank, addr = gx.sym["Daycare_Object"]
rom = gx.rom_path.read_bytes()
o = bank * 0x4000 + (addr - 0x4000 if addr >= 0x4000 else addr)
data = rom[o:o + 40]
n_warps = data[1]
warps = [tuple(data[2 + 4 * i:6 + 4 * i]) for i in range(n_warps)]
p = 2 + 4 * n_warps
n_bg = data[p]
p += 1 + 3 * n_bg
n_obj = data[p]
objs = [tuple(data[p + 1 + 6 * i:p + 7 + 6 * i]) for i in range(n_obj)]
check("2 warps at (2,7) and (3,7), no sign", n_warps == 2 and (warps[0][0], warps[0][1]) == (7, 2)
      and (warps[1][0], warps[1][1]) == (7, 3) and n_bg == 0, (warps, n_bg))
check("2 objects", n_obj == 2, objs)
# object: sprite, y + 4, x + 4, movement, facing / range, text id
gent, gran = objs
check("the gentleman: SPRITE_GENTLEMAN at (2,3), STAY, text 1", gent[0] == C("SPRITE_GENTLEMAN") and (gent[2] - 4, gent[1] - 4) == (2, 3)
      and gent[3] == C("STAY") and gent[5] == 1, gent)
check("the old woman: SPRITE_GRANNY at (5,3), STAY, facing LEFT, text 2",
      gran[0] == C("SPRITE_GRANNY") and (gran[2] - 4, gran[1] - 4) == (5, 3) and gran[3] == C("STAY")
      and gran[4] == C("LEFT") and gran[5] == 2, gran)

# ---------------------------------------------------------------- in the room
D.enter(gx)
check("2 sprites in the room", gx.r8("wNumSprites") == 2, gx.r8("wNumSprites"))
pics = [gx.r8("wSpriteStateData1", 16 * i) for i in (1, 2)]
check("sprite pictures: gentleman, old woman", pics == [C("SPRITE_GENTLEMAN"), C("SPRITE_GRANNY")], pics)
tiles = gx.map_tiles()
check("both stand on chair tiles, either side of the table (3-4, 3-4)", tiles[(2, 3)] == tiles[(5, 3)] == 0x12
      and tiles[(3, 3)] == 0x36 and tiles[(4, 3)] == 0x2F, [tiles[(x, 3)] for x in range(8)])
check("neither blocks the door", (2, 3) not in [(w[1], w[0]) for w in warps] and (5, 3) not in [(w[1], w[0]) for w in warps])

# ---------------------------------------------------------------- reachable, and the right dialogue
for who, intro in (("gentleman", "PENSION"), ("granny", "Moi aussi")):
    (x, y), _ = D.KEEPER[who]
    check(f"{who}: the cell in front ({x},{y}) is reached", gx.walk_to(x, y) and gx.pos() == (x, y), gx.pos())
    t = D.joined(D.converse(gx, who, ["no"]))
    check(f"{who}: A there starts their own dialogue", intro in t and ("Moi aussi" in t) == (who == "granny"), t[:90])
gx.walk_to(2, 7)
check("back to the door", gx.pos() == (2, 7), gx.pos())
gx.close()
print("ALL OK" if ok else "FAILURES")
raise SystemExit(0 if ok else 1)
