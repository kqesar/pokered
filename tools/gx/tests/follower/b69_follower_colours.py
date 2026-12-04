"""B6.9: the follower's and the party menu icons' colours, per species (data/pokemon/follower_palettes.asm).

The icon's two shades (light, dark) take colours 1-2 of the palette, which are the species' own
(generated from the upstream overworld art, tools/gx/gen_follower_palettes.py) instead of the
battle palette's; colours 0 and 3 (transparent, black outline) stay the PAL_* ones.

Checks: the ROM table byte for byte (196 internal indexes, 4 colours each); the follower's palette 6
for all 193 species, normal and shiny (colours 0-3); no species has a shiny pair (nearly) equal to the
normal one, and a shiny MEWTWO lead really shows other colours than a normal one;
day / morning / night: the filter applies on the species' colours (and the screen shows them);
the RED and YELLOW styles keep the classic palette; palette 6 is right again after the START menu,
the party menu, a battle, a map change (fly) and a new lead; the party menu icons: palette N holds
the colours of party mon N (an egg keeps its own)."""
import os
import re
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO
from tint import *
import happiness_tools as H

GIF = os.environ.get("GX_VIDEO", "1") != "0"
gx = GX("b69_follower_colours", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
P = Pal(gx)
ok = True
FOLLOWER_PALETTE = 6


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def oam():
    base = gx.addr("wShadowOAM")
    return [tuple(gx.mem(base + 4 * i + k) for k in range(4)) for i in range(40)]


def follower_oam():
    return [e for e in oam() if e[3] & 0x0F == 0x08 | FOLLOWER_PALETTE and 0 < e[0] < 160]


def pal(words, n):
    return words[4 * n:4 * n + 4]


def walk_a_bit():
    for d in ("right", "left"):
        gx.step(d)
    gx.tick(10)


# ---------------------------------------------------------------- the data
sgb = {m[1]: [int(v) for v in m[0].replace(" ", "").split(",")]
       for m in re.findall(r"RGB ([\d, ]+) ; (PAL_\w+)", (REPO / "data/sgb/sgb_palettes.asm").read_text())}
pal_names = re.findall(r"^\s*const (PAL_\w+)", (REPO / "constants/palette_constants.asm").read_text(), re.M)
rows = [[int(v) for v in m.replace(" ", "").split(",")]
        for m in re.findall(r"RGB ([\d, ]+) ;", (REPO / "data/pokemon/follower_palettes.asm").read_text())]
rows = rows[:C("NUM_POKEMON_INDEXES")]  # 11.4: the EGG row and the debug ROM's test species rows follow
names = re.findall(r"; \$[0-9A-F]+ (\w+|\(no species\))$", (REPO / "data/pokemon/follower_palettes.asm").read_text(), re.M)
species = [(i + 1, n) for i, n in enumerate(names) if n != "(no species)"]
NUM_INDEXES = C("NUM_POKEMON_INDEXES")


def colors(row, shiny):
    f = row[6:12] if shiny else row[0:6]
    return [pack(*f[0:3]), pack(*f[3:6])]


def expected(pal_id, idx, shiny=False):
    v = sgb[pal_names[pal_id]]
    return [pack(*v[0:3]), *colors(rows[idx - 1], shiny), pack(*v[9:12])]


gx.settle()
rom = gx.rom_path.read_bytes()
bank, addr = gx.sym["FollowerPalettes"]
off = addr if bank == 0 else bank * 0x4000 + addr - 0x4000
want = b"".join(pack(*row[3 * k:3 * k + 3]).to_bytes(2, "little") for row in rows for k in range(4))
check("the ROM table is the generated one: 196 internal indexes x 4 colours (light, dark, shiny light, shiny dark)",
      len(rows) == NUM_INDEXES and rom[off:off + len(want)] == want and bank >= 1, (len(rows), NUM_INDEXES, bank))
check("193 species in the table", len(species) == 193, len(species))
dark_ones = [n for (i, n) in species if any(luminance(pack(*c)) < 8 for c in (rows[i - 1][0:3], rows[i - 1][3:6], rows[i - 1][6:9], rows[i - 1][9:12]))]
check("every species has body colours that stay readable on the black outline (luminance >= 8 of 31)", not dark_ones, dark_ones)
# species whose real shiny is (nearly) the same as the normal one: name -> why. None so far:
# gen_follower_palettes.py takes the shiny colour from the part that changes when the sample does not.
SAME_SHINY = {}
SHINY_GAP = 7  # as in the generator: sum of |d| over the 6 channels of both shades must reach it
gap = lambda row: sum(abs(a - b) for a, b in zip(row[0:6], row[6:12]))
close = sorted((gap(rows[i - 1]), n) for (i, n) in species if gap(rows[i - 1]) < SHINY_GAP and n not in SAME_SHINY)
check(f"every species has a visibly different shiny pair (sum of |d| >= {SHINY_GAP} of 31, or whitelisted)", not close, close)
check("the whitelist holds only existing species", set(SAME_SHINY) <= {n for _, n in species}, sorted(SAME_SHINY))

# ---------------------------------------------------------------- the follower, every species
gx.caption = "Every species"
gx.set_bit("wOptions3", C("BIT_FOLLOWER_OFF"), False)
walk_a_bit()
assert follower_oam(), "no follower"


def lead_palette(idx, shiny):
    gx.w8("wPartySpecies", idx)
    dv = 0xAA if shiny else 0x00
    gx.w8("wPartyMon1DVs", dv)
    gx.w8("wPartyMon1DVs", dv, 1)
    gx.tick(8)
    return pal(P.spr_data(), FOLLOWER_PALETTE)


bad = []
for idx, name in species:
    for shiny in (False, True):
        got = lead_palette(idx, shiny)
        if got != expected(gx.r8("wFollowerPalette"), idx, shiny) or gx.r8("wFollowerTilesSpecies") != idx:
            bad.append((name, shiny, [hex(w) for w in got]))
check("palette 6 = [PAL_* transparent, light, dark, PAL_* black] for the 193 species, normal and shiny", not bad, bad[:3])
check("the shiny flag follows the DVs", bool(gx.r8("wFollowerFlags") >> C("BIT_FOLLOWER_SHINY") & 1))

# MEWTWO: the body does not change in the shiny, its tail does: the follower must still look shiny
plain, shiny_pal = lead_palette(C("MEWTWO"), False), lead_palette(C("MEWTWO"), True)
check("MEWTWO: a shiny lead's follower palette differs from a normal one's", plain[1:3] != shiny_pal[1:3],
      ([hex(w) for w in plain], [hex(w) for w in shiny_pal]))

# a few the user named: green Bulbasaur, green Caterpie, brown Pidgey, yellow Pikachu
def hue_name(w):
    r, g, b = split(w)
    return "green" if g > r and g >= b else "red" if r > g and r > b else "blue" if b > r and b >= g else "other"


for nm, want_hue in (("BULBASAUR", "green"), ("CATERPIE", "green"), ("SQUIRTLE", "blue")):
    lead_palette(C(nm), False)
    body = pal(P.spr_data(), FOLLOWER_PALETTE)[1:3]
    check(f"{nm}: both body colours are {want_hue} (not the battle palette's)", all(hue_name(w) == want_hue for w in body),
          [hue_name(w) for w in body])
lead_palette(C("IVYSAUR"), False)
body = pal(P.spr_data(), FOLLOWER_PALETTE)[1:3]
check("IVYSAUR: a green body (dark shade) with the pink bud (light shade)", hue_name(body[1]) == "green" and hue_name(body[0]) == "red",
      [hue_name(w) for w in body])
lead_palette(C("PIDGEY"), False)
r, g, b = [split(w) for w in pal(P.spr_data(), FOLLOWER_PALETTE)[1:3]][0]
check("PIDGEY: brown / beige (red >= green > blue)", r >= g > b, (r, g, b))
lead_palette(C("PIKACHU"), False)
r, g, b = split(pal(P.spr_data(), FOLLOWER_PALETTE)[1])
check("PIKACHU: yellow (red and green high, blue low)", r >= 20 and g >= 18 and b <= 12, (r, g, b))

# ---------------------------------------------------------------- day, morning, night
gx.caption = "Day and night"
lead_palette(C("BULBASAUR"), False)
walk_a_bit()
for hour, tod in ((12, DAY), (7, MORN), (22, NITE)):
    go_time(gx, hour)
    walk_a_bit()
    data, buf = pal(P.spr_data(), FOLLOWER_PALETTE), pal(P.spr(), FOLLOWER_PALETTE)
    check(f"{NAMES[tod]}: the data holds the species' colours", data == expected(gx.r8("wFollowerPalette"), C("BULBASAUR")), [hex(w) for w in data])
    check(f"{NAMES[tod]}: the buffer is the filter on them", buf == [tint(w, FILTERS[tod]) for w in data] and (tod == DAY) == (buf == data),
          [hex(w) for w in buf])
    check(f"{NAMES[tod]}: the follower is drawn", len(follower_oam()) == 4)
    if tod == NITE:
        f = follower_oam()
        x0, y0 = min(e[1] for e in f) - 8, min(e[0] for e in f) - 16
        img = gx.pb.screen.image.convert("RGB").crop((x0, y0, x0 + 16, y0 + 16))
        shown = {c for _, c in img.getcolors(maxcolors=1 << 16)}
        check("night: the screen shows the tinted body colours, not the day ones",
              {rgb(w) for w in buf[1:3]} & shown and not ({rgb(w) for w in data[1:3]} - {rgb(w) for w in buf[1:3]}) & shown,
              sorted(shown))
        gx.snap("bulbasaur_night")
    else:
        gx.snap(f"bulbasaur_{NAMES[tod]}")
go_time(gx, 22)
lead_palette(C("PIKACHU"), True)
walk_a_bit()
buf, data = pal(P.spr(), FOLLOWER_PALETTE), pal(P.spr_data(), FOLLOWER_PALETTE)
check("night, shiny Pikachu: the filter on its shiny colours", data == expected(gx.r8("wFollowerPalette"), C("PIKACHU"), True)
      and buf == [tint(w, FILTERS[NITE]) for w in data] and data[1:3] != expected(gx.r8("wFollowerPalette"), C("PIKACHU"))[1:3])
go_time(gx, 12)

# ---------------------------------------------------------------- the classic palette styles
gx.caption = "RED / YELLOW styles"
lead_palette(C("BULBASAUR"), False)
for style, sname in ((1, "RED"), (2, "YELLOW")):
    set_palette_style(gx, style)
    walk_a_bit()
    data = pal(P.spr_data(), FOLLOWER_PALETTE)
    check(f"{sname}: palette 6 is the classic one, not the species' colours", data[1:3] != expected(gx.r8("wFollowerPalette"), C("BULBASAUR"))[1:3],
          [hex(w) for w in data])
set_palette_style(gx, 0)
walk_a_bit()
check("back to GBC: the species' colours", pal(P.spr_data(), FOLLOWER_PALETTE) == expected(gx.r8("wFollowerPalette"), C("BULBASAUR")))

# ---------------------------------------------------------------- reloaded after menus, battle, map change
gx.caption = "Reloaded"
want_now = lambda: expected(gx.r8("wFollowerPalette"), C("BULBASAUR"))
now = lambda: pal(P.spr_data(), FOLLOWER_PALETTE)


def close_all():
    for _ in range(6):
        gx.press("b", after=10)
    gx.settle()


for label, entry in (("the bag", "OBJET"), ("the party menu", "POKéMON"), ("OPTION", "OPTION")):
    gx.start_menu(entry)
    gx.tick(40)
    if label == "the party menu":
        for i in range(gx.r8("wPartyCount")):
            idx = gx.r8("wPartySpecies", i)
            got = pal(P.spr_data(), i)
            if idx <= NUM_INDEXES:
                check(f"party menu: icon palette {i} has the colours of {gx.species.get(idx, idx)}",
                      got[1:3] == colors(rows[idx - 1], False), [hex(w) for w in got])
    close_all()
    walk_a_bit()
    check(f"after {label}: palette 6 again", now() == want_now() and len(follower_oam()) == 4, [hex(w) for w in now()])

gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.w8("wCurEnemyLevel", 3)
gx.w8("wCurOpponent", C("RATTATA"))
assert gx.battle_menu(), "no battle"
gx.run_away()
gx.settle()
gx.tick(20)
check("after a battle: palette 6 again", now() == want_now() and len(follower_oam()) == 4, [hex(w) for w in now()])

gx.fly_to("VIRIDIAN_CITY")
gx.settle()
walk_a_bit()
check("after a map change (fly): palette 6 again", now() == want_now(), [hex(w) for w in now()])
gx.fly_to("PALLET_TOWN")
gx.settle()
gx.w8("wPartySpecies", C("PIKACHU"))
walk_a_bit()
check("a new lead: its colours", now() == expected(gx.r8("wFollowerPalette"), C("PIKACHU")), [hex(w) for w in now()])

# ---------------------------------------------------------------- two mons of one species, shiny and plain
gx.caption = "Same species lead"
cache = lambda: gx.r8("wFollowerTilesSpecies")
shiny_now = lambda: bool(gx.r8("wFollowerFlags") >> C("BIT_FOLLOWER_SHINY") & 1)
assert gx.r8("wPartyCount") >= 2
for slot, dv in ((0, 0x00), (1, 0xAA)):
    gx.w8("wPartySpecies", C("PIKACHU"), slot)
    gx.w8("wPartyMon1Species", C("PIKACHU"), 44 * slot)
    gx.w8("wPartyMon1DVs", dv, 44 * slot)
    gx.w8("wPartyMon1DVs", dv, 44 * slot + 1)
walk_a_bit()
check("plain Pikachu leads: normal colours", not shiny_now() and now() == expected(gx.r8("wFollowerPalette"), C("PIKACHU")),
      [hex(w) for w in now()])
before = cache()
H.swap_party(gx, 0, 1)            # ORDRE: the shiny one leads; the cached species stays Pikachu, as in the game
walk_a_bit()
check("shiny Pikachu replaces a plain one (no cache reset): shiny colours",
      cache() == before == C("PIKACHU") and shiny_now() and now() == expected(gx.r8("wFollowerPalette"), C("PIKACHU"), True),
      [hex(w) for w in now()])
H.swap_party(gx, 0, 1)
walk_a_bit()
check("plain Pikachu replaces the shiny one: normal colours again", not shiny_now() and now() == expected(gx.r8("wFollowerPalette"), C("PIKACHU")),
      [hex(w) for w in now()])

# ---------------------------------------------------------------- the party menu icons, with an egg
gx.caption = "Party menu icons"
count = gx.r8("wPartyCount")
print("    party size:", count)
lineup = [C("BULBASAUR"), C("CATERPIE"), C("PIDGEY"), C("EGG")][:max(count, 1)]
for i, s in enumerate(lineup):
    gx.w8("wPartySpecies", s, i)
gx.start_menu("POKéMON")
gx.tick(40)
egg = [pack(*sgb["PAL_EGG"][3 * k:3 * k + 3]) for k in range(4)]
for i, s in enumerate(lineup):
    got = pal(P.spr_data(), i)
    if s == C("EGG"):
        check("party menu: an egg icon keeps the egg palette", got == egg, [hex(w) for w in got])
    else:
        check(f"party menu: slot {i} icon = colours of {gx.species.get(s, s)}", got[1:3] == colors(rows[s - 1], False) and got[3] == 0,
              [hex(w) for w in got])
gx.snap("party_menu_icons")
close_all()

gx.close()
print("ALL OK" if ok else "FAILURES")
