"""10.6b: the data of Crystal's nights. color/data/period_palettes.asm is what tools/gx/gen_period_palettes.py writes from
pokecrystal's bg_tiles.pal, and the night pair of each Kanto roof (and New Bark's) is pokecrystal's roofs.pal group of the same
town (skipped without ~/wd/pokecrystal or $CRYSTAL_DIR); the ROM holds exactly the source files' colours (palette rows, roofs, object
palettes); the day is unchanged: GX's day colours equal Crystal's day rows for the 6 palettes the overworld set shares, and the
town roofs' day pairs are the 9.0 values (compared with a build of the gx-9.0.1 tag when $GX_WORKDIR/old-gx-9.0.1 exists)."""
import os, subprocess, sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
from tint import *
from tint import _rgb_words as tint_rgb_words

gx = GX("b106b_crystal_data")
gx.boot_debug()
ok = True
CRYSTAL = pathlib.Path(os.environ.get("CRYSTAL_DIR", "~/wd/pokecrystal")).expanduser()


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def rom_words(label, n):
    bank, addr = gx.sym[label]
    m = gx.pb.memory
    return [m[bank, addr + 2 * i] | m[bank, addr + 2 * i + 1] << 8 for i in range(n)]


if (CRYSTAL / "gfx/tilesets/bg_tiles.pal").exists():
    r = subprocess.run([sys.executable, str(REPO / "tools/gx/gen_period_palettes.py"), "--check", str(CRYSTAL)],
                       capture_output=True, text=True)
    check("the generator reproduces period_palettes.asm and the night roofs from pokecrystal", r.returncode == 0,
          r.stdout.strip() or "ok")
else:
    print("SKIP: no pokecrystal clone, generator check not run")

rows = period_rows()
for label, key in (("PeriodRowsMorn", "Morn"), ("PeriodRowsNite", "Nite"), ("PeriodRowsMornForest", "MornForest"),
                   ("PeriodRowsNiteForest", "NiteForest")):
    check(f"ROM {label} = the source file", rom_words(label, 28) == rows[key])
bank, addr = gx.sym["PeriodRowsTable"]
ptrs = [gx.pb.memory[bank, addr + i] | gx.pb.memory[bank, addr + i + 1] << 8 for i in range(0, 8, 2)]
check("ROM PeriodRowsTable: morning, night, morning forest, night forest",
      ptrs == [gx.sym[n][1] for n in ("PeriodRowsMorn", "PeriodRowsNite", "PeriodRowsMornForest", "PeriodRowsNiteForest")],
      [hex(p) for p in ptrs])
labels, roofs = roof_labels()
for label, words in roofs.items():
    if label in gx.sym:
        check(f"ROM {label}: day pair, then night pair", rom_words(label, 4) == words, [split(w) for w in rom_words(label, 4)])
day, nite = sprite_lists()
check("ROM SpritePalettesNite = the source file (Crystal's npc_sprites.pal night rows)", rom_words("SpritePalettesNite", 32) == nite)
check("ROM SpritePalettes = the source file", rom_words("SpritePalettes", 32) == day)

# the day is Crystal's day row: GX's overworld palette set equals bg_tiles.pal's day rows (gray, red, green, yellow, brown) and
# the overworld water row; the roof is the town's
if (CRYSTAL / "gfx/tilesets/bg_tiles.pal").exists():
    import re
    text = (CRYSTAL / "gfx/tilesets/bg_tiles.pal").read_text()
    day_block = text.split("; day")[1].split("; nite")[0]
    cry = tint_rgb_words(day_block)
    gx_day = day_rows("OverworldPalSet")
    same = [i for i in (0, 1, 2, 4, 5) if cry[4 * i:4 * i + 4] == gx_day[4 * i:4 * i + 4]]
    check("GX's day rows of the overworld set = Crystal's day rows (gray, red, green, yellow, brown)", same == [0, 1, 2, 4, 5], same)
    water = tint_rgb_words(text.split("; overworld water")[1])[:4]
    check("GX's water row = Crystal's overworld water (morning / day) row", gx_day[12:16] == water, [split(w) for w in gx_day[12:16]])

# the day of the 9.0.1 build is the day of this one: BG palette data of each outdoor map at noon, same ROM bytes
ref = pathlib.Path(os.environ.get("GX_REF901_DIR", pathlib.Path(os.environ.get("GX_WORKDIR", "/var/tmp")) / "old-gx-9.0.1"))
if (ref / "pokered_debug.gbc").exists():
    g2 = GX("b106b_ref901", rom_dir=ref)
    g2.boot_debug()
    g2.encounters = False
    P1, P2 = Pal(gx), Pal(g2)
    bad = []
    for name in ("PALLET_TOWN", "VIRIDIAN_CITY", "PEWTER_CITY", "CERULEAN_CITY", "LAVENDER_TOWN", "VERMILION_CITY", "CELADON_CITY",
                 "FUCHSIA_CITY", "SAFFRON_CITY", "CINNABAR_ISLAND", "INDIGO_PLATEAU", "ROUTE_1", "ROUTE_11", "ROUTE_16", "ROUTE_23"):
        got = []
        for g, p in ((gx, P1), (g2, P2)):
            go_time(g, 12)
            g.fly_to(name)
            g.settle(stable=10)
            g.tick(20)
            got.append((p.bg_data(), p.spr_data()))
        if got[0] != got[1]:
            bad.append(name)
    check("at noon the palette data of 15 outdoor maps = the 9.0.1 build's", not bad, bad or "all 15")
    g2.close()
else:
    print("SKIP: no 9.0.1 build in", ref)

gx.close()
print("ALL OK" if ok else "FAILURES")
