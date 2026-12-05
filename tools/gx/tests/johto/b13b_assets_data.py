"""Lot 13b: every one of the 94 Johto species points at its own picture, icon, follower views and cry; no emulator.

Read from the built release and debug ROMs (pokered.gbc, pokered_debug.gbc in the repo, with their .sym). The expected bytes are made from the staging PNGs
by this test's own encoder (tools/gx/johto_assets_tools.py), not by the build's rgbgfx, and the cries from the manifest and pokecrystal's data:

  pictures    BaseStats row of species k: the sprite-dimensions byte is the PNG's size in tiles, the front / back pointers are the species' own
              {Name}PicFront / PicBack labels, the bank byte is their bank, the two share a bank; the ROM holds the built .pic at each label (and its
              first byte is the dimensions); RedMonPics and YellowMonPics (the classic sprite styles fall back to the Gen 2 picture) have the same
              dimensions, pointers and bank
  icons       MonIconPointers row: bank and address of the species' own {Name}Icon label, 128 bytes there equal the 16x32 PNG encoded to 2bpp
  views       FollowerViewPointers row: {Name}Views, 384 bytes equal the 16x96 PNG encoded to 2bpp
  menu icons  the nybble of MonPartyData is one of the ten families, and the species' mapped Polished Crystal family (a relative: its Johto relative's)
  cries       PokemonCries row: the manifest's base cry, pitch and length; the 78 Crystal species' are pokecrystal's data/pokemon/cries.asm byte for byte;
              the 16 relatives' (provisional) keep their relative's base cry and a small, documented shift (baby higher and shorter, evolution lower and longer)
  distinct    no two species share a picture, icon, view or cry-row label; none is a Kanto species' (the 13a stand-ins are gone)
  room        both ROMs are 2 MB (header size byte $06), the floating ROMX free space (bank_space.py) is over 250 KiB (Lot 16: Johto is in the release; 311 KiB measured)
usage: b13b_assets_data.py"""
import os
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2]))
from harness import REPO
import johto_assets_tools as T

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail)[:300] if detail and not cond else ''}")


class Rom:
    def __init__(self, name):
        self.data = (REPO / f"{name}.gbc").read_bytes()
        self.sym = {}
        for line in (REPO / f"{name}.sym").read_text().splitlines():
            m = re.match(r"([0-9a-f]{2}):([0-9a-f]{4}) (\S+)$", line)
            if m:
                self.sym.setdefault(m.group(3), (int(m.group(1), 16), int(m.group(2), 16)))

    def flat(self, bank, addr):
        return addr if bank == 0 else bank * 0x4000 + addr - 0x4000

    def at(self, label, offset, n):
        bank, a = self.sym[label]
        o = self.flat(bank, a) + offset
        return list(self.data[o:o + n])

    def bank_at(self, bank, addr, n):
        o = self.flat(bank, addr)
        return bytes(self.data[o:o + n])


MAN = T.MANIFEST
N = len(MAN)
FIRST_DEX = 194
POKECRYSTAL = pathlib.Path.home() / "wd/pokecrystal/data/pokemon/cries.asm"
CRYSTAL = {}
if POKECRYSTAL.exists():
    for line in POKECRYSTAL.read_text().splitlines():
        m = re.match(r"\s+mon_cry (CRY_\w+),\s*(-?\d+),\s*(-?\d+)\s*; (\w+)", line)
        if m:
            CRYSTAL[m.group(4)] = (m.group(1), int(m.group(2)), int(m.group(3)))
cry_const = {}
text = (REPO / "crysaudio/cry_constants.asm").read_text()
names = re.findall(r"^\s+const (CRY_\w+)", text, re.M)
cry_const = {n: i for i, n in enumerate(names)}
FAMILIES = {"ICON_MON", "ICON_BALL", "ICON_HELIX", "ICON_FAIRY", "ICON_BIRD", "ICON_WATER", "ICON_BUG", "ICON_GRASS", "ICON_SNAKE", "ICON_QUADRUPED"}
icon_value = {n: i for i, n in enumerate(re.findall(r"^\s+const (ICON_\w+)", (REPO / "constants/icon_constants.asm").read_text(), re.M))}
# Polished Crystal's family of the manifest -> GX's (written here from the families' names, not read from wire.py)
MAP = {"ICON_MONSTER": "ICON_MON", "ICON_FOX": "ICON_QUADRUPED", "ICON_BUG": "ICON_BUG", "ICON_ODDISH": "ICON_GRASS", "ICON_BIRD": "ICON_BIRD",
       "ICON_EQUINE": "ICON_QUADRUPED", "ICON_FISH": "ICON_WATER", "ICON_JIGGLYPUFF": "ICON_FAIRY", "ICON_CLEFAIRY": "ICON_FAIRY",
       "ICON_GHOST": "ICON_MON", "ICON_BLOB": "ICON_MON", "ICON_SUDOWOODO": "ICON_GRASS", "ICON_UNOWN": "ICON_MON", "ICON_SERPENT": "ICON_SNAKE",
       "ICON_SHELL": "ICON_HELIX", "ICON_LUGIA": "ICON_BIRD", "ICON_HO_OH": "ICON_BIRD", "ICON_HUMANSHAPE": "ICON_MON"}
RELATIVES = {"AZURILL": "MARILL", "WYNAUT": "WOBBUFFET", "AMBIPOM": "AIPOM", "MISMAGIUS": "MISDREAVUS", "HONCHKROW": "MURKROW", "BONSLY": "SUDOWOODO",
             "MANTYKE": "MANTINE", "WEAVILE": "SNEASEL", "TOGEKISS": "TOGETIC", "YANMEGA": "YANMA", "GLISCOR": "GLIGAR", "MAMOSWINE": "PILOSWINE",
             "WYRDEER": "STANTLER", "URSALUNA": "URSARING", "FARIGIRAF": "GIRAFARIG", "DUDUNSPARCE": "DUNSPARCE"}
BY_NAME = {r["const"]: r for r in MAN}

check("the manifest has 94 species and 16 relatives", N == 94 and len(RELATIVES) == 16 and all(r in BY_NAME for r in RELATIVES), N)

for name in ("pokered", "pokered_debug"):
    rom = Rom(name)
    tag = name.replace("pokered", "release").replace("release_debug", "debug")
    print(f"--- {tag}")
    check(f"{tag}: a 2 MB ROM (header size byte $06)", len(rom.data) == 2 * 1024 * 1024 and rom.data[0x148] == 6, (len(rom.data), rom.data[0x148]))
    bad = {k: [] for k in ("dims", "ptrs", "bank", "pic bytes", "gen1", "icon ptr", "icon bytes", "view ptr", "view bytes", "menu icon", "cry")}
    labels = {k: [] for k in ("pic", "icon", "view")}
    kanto_labels = set()
    for lab in rom.sym:
        if lab.endswith("PicFront") or lab.endswith("Icon") or lab.endswith("Views"):
            kanto_labels.add(lab)
    bsz = 28
    pokemon_cries_row = 6
    family_of = {}
    for k, r in enumerate(MAN):
        s, key, cm = r["const"], r["key"], T.camel(r["const"])
        dex = FIRST_DEX + k
        row = rom.at("BaseStats", (dex - 1) * bsz, bsz)
        dims = T.dims_byte(T.GFX / "gsfront" / f"{key}.png")
        fb, ba = rom.sym[cm + "PicFront"], rom.sym[cm + "PicBack"]
        labels["pic"].append(cm + "PicFront")
        if row[10] != dims:
            bad["dims"].append((s, row[10], dims))
        if (row[11] | row[12] << 8, row[13] | row[14] << 8) != (fb[1], ba[1]):
            bad["ptrs"].append((s, row[11:15], fb, ba))
        if not (row[bsz - 1] == fb[0] == ba[0]):
            bad["bank"].append((s, row[bsz - 1], fb, ba))
        for lab, png, d in (("Front", f"gsfront/{key}.png", dims), ("Back", f"gsback/{key}b.png", T.dims_byte(T.GFX / "gsback" / f"{key}b.png"))):
            pic = (T.GFX / ("gsfront" if lab == "Front" else "gsback") / (key + ("" if lab == "Front" else "b") + ".pic")).read_bytes()
            b = fb if lab == "Front" else ba
            if rom.bank_at(b[0], b[1], len(pic)) != pic or pic[0] != d:
                bad["pic bytes"].append((s, lab))
        for style in ("RedMonPics", "YellowMonPics"):
            g = rom.at(style, (dex - 1) * 6, 6)
            if g[0] != dims or (g[1] | g[2] << 8, g[3] | g[4] << 8, g[5]) != (fb[1], ba[1], fb[0]):
                bad["gen1"].append((s, style, g))
        # icon
        ip = rom.at("MonIconPointers", (dex - 1) * 3, 3)
        ic = rom.sym[cm + "Icon"]
        labels["icon"].append(cm + "Icon")
        if (ip[0], ip[1] | ip[2] << 8) != (ic[0], ic[1]):
            bad["icon ptr"].append((s, ip, ic))
        want = T.to_2bpp(T.GFX / "icons" / f"{key}.png")
        if len(want) != 128 or rom.bank_at(ip[0], ip[1] | ip[2] << 8, 128) != want:
            bad["icon bytes"].append(s)
        # views
        vp = rom.at("FollowerViewPointers", (dex - 1) * 3, 3)
        vl = rom.sym[cm + "Views"]
        labels["view"].append(cm + "Views")
        if (vp[0], vp[1] | vp[2] << 8) != (vl[0], vl[1]):
            bad["view ptr"].append((s, vp, vl))
        want = T.to_2bpp(T.GFX / "follower_views" / f"{key}.png")
        if len(want) != 384 or rom.bank_at(vp[0], vp[1] | vp[2] << 8, 384) != want:
            bad["view bytes"].append(s)
        # menu icon nybble
        byte = rom.at("MonPartyData", (dex - 1) // 2, 1)[0]
        # GetPartyMonSpriteID: the byte is (number - 1) >> 1; its high nybble is used when the number is odd, the low one when it is even
        nyb = byte >> 4 if dex % 2 else byte & 0x0F
        family_of[s] = nyb
        # cry
        cr = rom.at("PokemonCries", (dex - 1) * pokemon_cries_row, pokemon_cries_row)
        base, pitch, length = r["cry"]
        got = (cr[0] | cr[1] << 8, (cr[2] | cr[3] << 8), cr[4] | cr[5] << 8)
        if got != (cry_const[base], pitch & 0xFFFF, length):
            bad["cry"].append((s, got, (cry_const[base], pitch & 0xFFFF, length)))
    for k, v in bad.items():
        if k == "menu icon":
            continue
        check(f"{tag}: {N} species: {k}", not v, v[:3])
    # menu icons
    bad_family = []
    for r in MAN:
        s = r["const"]
        src = r.get("icon_type") or BY_NAME[RELATIVES[s]]["icon_type"]
        if family_of[s] != icon_value[MAP[src]]:
            bad_family.append((s, family_of[s], MAP[src]))
    check(f"{tag}: the menu icon family of each species is its Polished Crystal family mapped to GX's ten (a relative: its relative's)", not bad_family, bad_family[:4])
    # cries
    exact = [r for r in MAN if r["const"] not in RELATIVES]
    check(f"{tag}: 78 Crystal species and 16 relatives", len(exact) == 78, len(exact))
    if CRYSTAL:
        diff = [(r["const"], r["cry"], CRYSTAL.get(r["const"])) for r in exact if CRYSTAL.get(r["const"]) != tuple(r["cry"])]
        check(f"{tag}: the 78 Crystal species' cries are pokecrystal's, byte for byte (base cry, pitch, length)", not diff, diff[:3])
    else:
        print("SKIP the pokecrystal comparison (~/wd/pokecrystal not found)")
    bad_rel = []
    for s, rel_of in RELATIVES.items():
        cb, cp, cl = BY_NAME[s]["cry"]
        rb, rp, rl = BY_NAME[rel_of]["cry"]
        young = s in ("AZURILL", "WYNAUT", "BONSLY", "MANTYKE")
        # the same base cry as the relative, a shift of at most 200 in pitch and 25 % + 80 in length, in the direction of the evolution convention
        if cb != rb or abs(cp - rp) > 200 or abs(cl - rl) > 0.25 * rl + 80 or (young and not (cl < rl)) or (not young and not (cl > rl)):
            bad_rel.append((s, (cb, cp, cl), (rb, rp, rl)))
    check(f"{tag}: the 16 relatives' cries: their relative's base cry, a small shift (babies shorter, evolutions longer)", not bad_rel, bad_rel[:3])
    check(f"{tag}: every length is 16-1023 and no cry has the default row of a missing species (CRY_BULBASAUR 128, 129)",
          all(16 <= r["cry"][2] < 1024 and tuple(r["cry"]) != ("CRY_BULBASAUR", 128, 129) for r in MAN))
    # distinct
    for kind, labs in labels.items():
        check(f"{tag}: {kind}: 94 distinct labels, none a Kanto or GX species' (their own: <Name>{ {'pic': 'PicFront', 'icon': 'Icon', 'view': 'Views'}[kind] })",
              len(set(labs)) == 94 and all(l in rom.sym for l in labs))
    addrs = [rom.sym[l] for l in labels["pic"] + labels["icon"] + labels["view"]]
    check(f"{tag}: no two assets share an address", len(set(addrs)) == len(addrs))

# the Kanto stand-in rows are gone from the source files
for f in ("gen1_pics_red", "gen1_pics_yellow", "icon_pointers", "menu_icons", "follower_view_pointers", "cries"):
    t = (REPO / f"data/pokemon/johto/{f}.asm").read_text()
    check(f"data/pokemon/johto/{f}.asm has no stand-in row", "stand-in" not in t and "PLACEHOLDER" not in t)
check("placeholders.json is gone", not (REPO / "data/pokemon/johto/placeholders.json").exists())

# room: the floating ROMX space
r = subprocess.run([sys.executable, str(REPO / "tools/gx/bank_space.py")], capture_output=True, text=True, cwd=REPO)
m = re.search(r"Floating ROMX sections: (\d+) bytes free", r.stdout)
check("room: the floating ROMX free space is over 250 KiB (the whole of Johto is in the release)", m and int(m.group(1)) > 250 * 1024, r.stdout[-300:])

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
