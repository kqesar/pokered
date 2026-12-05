"""Lot 14i: the real Johto items (docs/johto-items.md), release ROM and debug ROM, from the built ROMs and symbols. No emulator.

  ids         the 28 items are $A8-$C3 in the documented order, NUM_ITEMS is $C3 (no id is left before HM01 $C4), TM01 and the HMs keep
              their ids; every item constant of the base build (14b, 0194869f) keeps its value (save-stable ids)
  rows        for each of the 28: the official French name (pokecrystal-mobile-fra), the price (Crystal's), the key-item bit (CLEAR_BELL,
              PASS), the use pointer (LURE_BALL the ball code, MOOMOO_MILK the medicine code, the others none), ItemNames / ItemPrices /
              KeyItemFlags / ItemUsePtrTable end at NUM_ITEMS
  unchanged   the rows of the 167 older items (names, prices, key bits, use routines) are those of the base build: Kanto's items and
              the link item range are as before (only the bound LINK EXT carries, $C3)
  converter   the aliases that stay placeholders (12 + the 34 machines; Lot 15c: no map names BASEMENT_KEY, BLACKBELT_I, RED_SCALE or HM_WHIRLPOOL any more), the stand-ins (the closest GX item), no mail in the marts, the fruit
              trees of Crystal bear the real berries and Apricorns
usage: b14i_data.py   (GX_BASE_DIR = a build of the base 0194869f, default /var/tmp/gx/14i/base)"""
import os
import pathlib
import re
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[4]
BASE = pathlib.Path(os.environ.get("GX_BASE_DIR", "/var/tmp/gx/14i/base"))
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail)[:300] if detail and not cond else ''}")


# id, constant, French name, price, key item, use routine
NEW = [
    (0xA8, "CLEAR_BELL", "GLAS TRANSP.", 0, True, "UnusableItem"),
    (0xA9, "PASS", "PASSE", 0, True, "UnusableItem"),
    (0xAA, "RED_APRICORN", "NOIGRUME RGE", 200, False, "UnusableItem"),
    (0xAB, "BLU_APRICORN", "NOIGRUME BLU", 200, False, "UnusableItem"),
    (0xAC, "YLW_APRICORN", "NOIGRUME JNE", 200, False, "UnusableItem"),
    (0xAD, "GRN_APRICORN", "NOIGRUME VER", 200, False, "UnusableItem"),
    (0xAE, "WHT_APRICORN", "NOIGRUME BLC", 200, False, "UnusableItem"),
    (0xAF, "BLK_APRICORN", "NOIGRUME NOI", 200, False, "UnusableItem"),
    (0xB0, "PNK_APRICORN", "NOIGRUME ROS", 200, False, "UnusableItem"),
    (0xB1, "LURE_BALL", "APPAT BALL", 150, False, "ItemUseBall"),
    (0xB2, "PSNCUREBERRY", "BAIE ANTIDOT", 10, False, "UnusableItem"),
    (0xB3, "PRZCUREBERRY", "BAIE ANTIPAR", 10, False, "UnusableItem"),
    (0xB4, "BURNT_BERRY", "BAIE BRULURE", 10, False, "UnusableItem"),
    (0xB5, "ICE_BERRY", "BAIE GEL", 10, False, "UnusableItem"),
    (0xB6, "MINT_BERRY", "BAIE MENTHE", 10, False, "UnusableItem"),
    (0xB7, "BITTER_BERRY", "BAIE AMERE", 10, False, "UnusableItem"),
    (0xB8, "MOOMOO_MILK", "LAIT MEUMEU", 500, False, "ItemUseMedicine"),
    (0xB9, "CHARCOAL", "CHARBON", 9800, False, "UnusableItem"),
    (0xBA, "HARD_STONE", "PIERRE DURE", 100, False, "UnusableItem"),
    (0xBB, "MAGNET", "AIMANT", 100, False, "UnusableItem"),
    (0xBC, "MIRACLE_SEED", "GRAIN MIRACL", 100, False, "UnusableItem"),
    (0xBD, "MYSTIC_WATER", "EAU MYSTIQUE", 100, False, "UnusableItem"),
    (0xBE, "POISON_BARB", "PIC VENIN", 100, False, "UnusableItem"),
    (0xBF, "SHARP_BEAK", "BEC POINTU", 100, False, "UnusableItem"),
    (0xC0, "SOFT_SAND", "SABLE DOUX", 100, False, "UnusableItem"),
    (0xC1, "PINK_BOW", "RUBAN ROSE", 100, False, "UnusableItem"),
    (0xC2, "STAR_PIECE", "MORC. ETOILE", 9800, False, "UnusableItem"),
    (0xC3, "STARDUST", "POUSS.ETOILE", 2000, False, "UnusableItem"),
]
assert len(NEW) == 28
# the 15 Crystal items the maps still name (the four mails only the marts named are gone with the marts' mail) that GX still has no id for (the machines are the 35 TM_* / HM_* aliases)
# (Lot 15d: the 13 items of $C4-$D0 are real, and the machines are real constants: only the two gift mails are left)
STILL_PLACEHOLDER = {"EON_MAIL", "FLOWER_MAIL"}
STAND_IN = {"THUNDERSTONE": "THUNDER_STONE", "EXP_SHARE": "EXP_ALL", "ENERGYPOWDER": "SUPER_POTION", "ENERGY_ROOT": "HYPER_POTION",
            "HEAL_POWDER": "FULL_HEAL", "REVIVAL_HERB": "MAX_REVIVE", "MYSTERYBERRY": "ETHER", "FAST_BALL": "GREAT_BALL",
            "FRIEND_BALL": "GREAT_BALL", "HEAVY_BALL": "GREAT_BALL", "LEVEL_BALL": "GREAT_BALL", "LOVE_BALL": "GREAT_BALL",
            "MOON_BALL": "GREAT_BALL"}


def consts(root, names, debug=False):
    out = {}
    with tempfile.TemporaryDirectory(dir=os.environ.get("GX_WORKDIR")) as d:
        d = pathlib.Path(d)
        for i in range(0, len(names), 400):
            (d / "c.asm").write_text('INCLUDE "includes.asm"\n' + "".join(f'PRINTLN "{n}=", {n}\n' for n in names[i:i + 400]))
            r = subprocess.run(["rgbasm", *(["-D", "_DEBUG"] if debug else []), "-I", str(root), "-o", str(d / "c.o"), str(d / "c.asm")],
                               capture_output=True, text=True, cwd=root)
            if r.returncode:
                raise SystemExit(f"rgbasm: {r.stderr[:500]}")
            for line in r.stdout.splitlines():
                k, v = line.split("=")
                v = v.strip()
                out[k] = int(v.lstrip("$"), 16) if v.startswith("$") else int(v)
    return out


class Rom:
    def __init__(self, root, name):
        self.data = (root / f"{name}.gbc").read_bytes()
        self.sym = {}
        self.by_addr = {}
        for line in (root / f"{name}.sym").read_text().splitlines():
            m = re.match(r"([0-9a-f]{2}):([0-9a-f]{4}) (\S+)$", line)
            if m:
                self.sym.setdefault(m.group(3), (int(m.group(1), 16), int(m.group(2), 16)))
                self.by_addr.setdefault((int(m.group(1), 16), int(m.group(2), 16)), m.group(3))

    def off(self, label, extra=0):
        bank, a = self.sym[label]
        return (a if bank == 0 else bank * 0x4000 + a - 0x4000) + extra

    def names(self, label, n):
        p = self.off(label)
        out = []
        for _ in range(n):
            q = self.data.index(0x50, p)
            out.append(self.data[p:q])
            p = q + 1
        return out

    def price(self, i):
        b = self.data[self.off("ItemPrices", 3 * (i - 1)):][:3]
        return int("".join(f"{x:02x}" for x in b))

    def key(self, i):
        j = i - 1
        return bool(self.data[self.off("KeyItemFlags", j // 8)] >> (j % 8) & 1)


def text(b):
    out = ""
    for c in b:
        out += chr(ord("A") + c - 0x80) if 0x80 <= c <= 0x99 else {0x7F: " ", 0xE8: "."}.get(c, f"<{c:02x}>")
    return out


def const_names(path):
    """The item constants of an item_constants.asm up to its first FLOOR (the HMs and TMs come by macro)."""
    s = pathlib.Path(path).read_text()
    head = s.split("DEF FIRST_MINT")[0]
    return [m.group(1) for m in re.finditer(r"^\tconst (\w+)", head, re.M) if m.group(1) != "NO_ITEM"] + ["NO_ITEM"]


# ---------------------------------------------------------------- ids
C = consts(REPO, [n for _, n, *_ in NEW] + ["NUM_ITEMS", "ITEM_MACHINE", "MACHINE_BASE", "NUM_TMS", "NUM_HMS", "HM_CUT", "TM_MEGA_PUNCH", "SECRETPOTION", "RAZOR_FANG", "FIRST_STATUS_BERRY",
                                           "LAST_STATUS_BERRY", "FIRST_TYPE_BOOST", "LAST_TYPE_BOOST", "FIRST_APRICORN", "LAST_APRICORN"])
check("the 28 items have the ids $A8-$C3 in order, after SQUIRTBOTTLE / SECRETPOTION ($A6-$A7)",
      [C[n] for _, n, *_ in NEW] == [i for i, *_ in NEW] == list(range(0xA8, 0xC4)) and C["SECRETPOTION"] == 0xA7)
check("NUM_ITEMS is $D0 (Lot 15d took the ids of the machines: $C4-$D0), the machines are no item ids (MACHINE_BASE + their number, the marker ITEM_MACHINE $FD)",
      C["NUM_ITEMS"] == 0xD0 and C["ITEM_MACHINE"] == 0xFD and C["HM_CUT"] == 0x100 + 51 and C["TM_MEGA_PUNCH"] == 0x101, (C["NUM_ITEMS"], C["HM_CUT"], C["TM_MEGA_PUNCH"]))
check("the ranges the code tests: 6 status berries, 9 type boosters, 7 Apricorns, contiguous",
      (C["FIRST_STATUS_BERRY"], C["LAST_STATUS_BERRY"]) == (0xB2, 0xB7) and (C["FIRST_TYPE_BOOST"], C["LAST_TYPE_BOOST"]) == (0xB9, 0xC1)
      and (C["FIRST_APRICORN"], C["LAST_APRICORN"]) == (0xAA, 0xB0))

base_names = const_names(BASE / "constants/item_constants.asm")
old = consts(BASE, base_names + ["NUM_ITEMS"])
new = consts(REPO, base_names + ["NUM_ITEMS"])
check(f"save-stable ids: the {len(old)} item constants of the base build keep their values (but NUM_ITEMS; the machines changed on purpose: Lot 15d)",
      all(old[k] == new[k] for k in old if k != "NUM_ITEMS") and old["NUM_ITEMS"] == 0xA7, [k for k in old if k != "NUM_ITEMS" and old[k] != new[k]])

# ---------------------------------------------------------------- the rows, in the release and the debug ROM
for rom_name in ("pokered", "pokered_debug"):
    R = Rom(REPO, rom_name)
    B = Rom(BASE, rom_name)
    n = C["NUM_ITEMS"]
    names = R.names("ItemNames", n)
    check(f"{rom_name}: ItemNames ends at NUM_ITEMS (the floor names follow)", R.sym["FloorNames"] and R.off("FloorNames") > R.off("ItemNames"))
    got = [text(names[i - 1]) for i, *_ in NEW]
    check(f"{rom_name}: the French names are pokecrystal-mobile-fra's", got == [f for _, _, f, *_ in NEW], [g for g, w in zip(got, (f for _, _, f, *_ in NEW)) if g != w])
    check(f"{rom_name}: no new name is longer than 12 letters", all(len(names[i - 1]) <= 12 for i, *_ in NEW))
    check(f"{rom_name}: the prices are Crystal's", [R.price(i) for i, *_ in NEW] == [p for _, _, _, p, *_ in NEW], [(c, R.price(i)) for i, c, _, p, *_ in NEW if R.price(i) != p])
    check(f"{rom_name}: only CLEAR_BELL and PASS are key items, the 26 others (and the ids between SECRETPOTION and HM01) are not",
          [R.key(i) for i, *_ in NEW] == [k for *_, k, _ in NEW])
    for i, c, f, p, k, use in NEW:
        want = R.sym[use]
        q = R.off("ItemUsePtrTable", 2 * (i - 1))
        got = (R.data[q] | R.data[q + 1] << 8)
        if got != want[1]:
            check(f"{rom_name}: {c} uses {use}", False, (hex(got), hex(want[1])))
            break
    else:
        check(f"{rom_name}: every new item has its use routine: LURE_BALL the ball code, MOOMOO_MILK the medicine, the 26 others UnusableItem", True)
    # the older rows are the base build's
    bn, rn = B.names("ItemNames", 0xA7), names[:0xA7]
    check(f"{rom_name}: the names of the 167 older items are those of the base build", bn == rn)
    check(f"{rom_name}: their prices", B.data[B.off("ItemPrices"):][:3 * 0xA7] == R.data[R.off("ItemPrices"):][:3 * 0xA7])
    check(f"{rom_name}: their key-item bits (Kanto's key items, the 14b pair included)", all(B.key(i) == R.key(i) for i in range(1, 0xA8)))

    def label_of(rom, i):
        q = rom.off("ItemUsePtrTable", 2 * (i - 1))
        a = rom.data[q] | rom.data[q + 1] << 8
        return rom.by_addr.get((0, a)) or rom.by_addr.get((rom.sym["ItemUseBall"][0], a)) or a
    check(f"{rom_name}: their use routines (by label)", all(label_of(B, i) == label_of(R, i) for i in range(1, 0xA8)),
          [i for i in range(1, 0xA8) if label_of(B, i) != label_of(R, i)])
    # the lists the clerks and the bag read
    p = R.off("UsableItems_PartyMenu")
    party = []
    while R.data[p] != 0xFF:
        party.append(R.data[p])
        p += 1
    check(f"{rom_name}: MOOMOO_MILK opens the party menu from the bag, the status berries and the rest do not",
          C["MOOMOO_MILK"] in party and not {C["PSNCUREBERRY"], C["BITTER_BERRY"], C["CHARCOAL"], C["LURE_BALL"]} & set(party))

# ---------------------------------------------------------------- the converter's tables
aliases = (REPO / "constants/johto_aliases.asm").read_text()
placeholders = set(re.findall(r"DEF (\w+) EQU POTION ; placeholder item", aliases))
machines = set(re.findall(r"DEF ((?:TM|HM)_\w+) EQU POTION", aliases))
check("the aliases: 12 items are placeholders (later lots: keys, scales, stones; two mails of gifts), 34 machines have no GX counterpart (Lot 15c turned the Basement Key, the Red Scale, Whirlpool and the Black Belt into events or real items)",
      placeholders == STILL_PLACEHOLDER and len(machines) == 0, (sorted(placeholders ^ STILL_PLACEHOLDER), len(machines)))
stand = dict(re.findall(r"DEF (\w+) EQU (\w+) ; the closest GX item", aliases))
check("the stand-ins: 13 Crystal items are spelled as the closest GX item (the herbs are the Gen 1 healers of the same amount)", stand == STAND_IN, stand)
check("none of the 28 real items is an alias any more", not any(f"DEF {n} EQU" in aliases for _, n, *_ in NEW))
marts = (REPO / "data/johto/marts.asm").read_text()
check("the marts sell no mail (no Mail in GX), CHARCOAL stays on Azalea's shelf",
      "MAIL" not in marts and re.search(r"MartAzaleaItems:\n\tmart_stock CHARCOAL, POKE_BALL", marts))
# the trees' fruit as built
R = Rom(REPO, "pokered_debug")
trees = list(R.data[R.off("JohtoFruitTrees"):][:30])
C2 = consts(REPO, ["BERRY", "PSNCUREBERRY", "BITTER_BERRY", "PRZCUREBERRY", "ETHER", "ICE_BERRY", "MINT_BERRY", "BURNT_BERRY", "RED_APRICORN", "BLU_APRICORN", "BLK_APRICORN",
                   "WHT_APRICORN", "PNK_APRICORN", "GRN_APRICORN", "YLW_APRICORN"])
want = ["BERRY"] * 4 + ["PSNCUREBERRY"] * 2 + ["BITTER_BERRY"] * 2 + ["PRZCUREBERRY"] * 2 + ["ETHER"] * 2 + ["ICE_BERRY"] * 2 + ["MINT_BERRY", "BURNT_BERRY",
        "RED_APRICORN", "BLU_APRICORN", "BLK_APRICORN", "WHT_APRICORN", "PNK_APRICORN", "GRN_APRICORN", "YLW_APRICORN", "BERRY", "PSNCUREBERRY", "BITTER_BERRY",
        "PRZCUREBERRY", "ICE_BERRY", "MINT_BERRY", "BURNT_BERRY"]
check("the 30 fruit trees of Crystal bear the real berries and Apricorns (MYSTERYBERRY is an ETHER)", trees == [C2[n] for n in want], [(i + 1, t) for i, t in enumerate(trees) if t != C2[want[i]]])

print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
