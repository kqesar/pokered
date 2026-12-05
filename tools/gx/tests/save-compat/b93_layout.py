"""B9.3: the save version 5 layout and the item tables, read from the build (no emulator, both ROMs; docs/save-v5.md).

  - the struct: the item at 24, the ball at 25, the spare byte at 26 (MON_ITEM, MON_BALL, MON_SPECIES_HI and the
    *Item / *Ball / *Reserved labels), 33 / 44 bytes as before; the masks: nature bits 0-4, the ability slot bits 5-6
    (ABILITY_SLOT_MASK of constants/ability_constants.asm, defined once), the v4 marker bit 7, the ball bits 0-3;
    the 5 ball codes; GX_SAVE_VERSION 5 with the v4 key;
  - SRAM: nothing moved (the same addresses as the 8.0 build when it can be had, else the values of b73_layout.py);
  - WRAM: the 14 bytes 8.0 kept free after wLinkSharedLastMove are declared (11 named with wBattleWeather of the
    abilities addendum; the 3 others went to wGXScriptState in Lot 10.1b, which moved the labels of the transient WRAM
    section, so wLinkSharedLastMove and wListPointer are no longer at the addresses of 8.0 but are 12 bytes apart);
  - the items: LEFTOVERS $8E .. SOOTHE_BELL $A1 = NUM_ITEMS, the floors $A2-$AF, 20 numbers free before the HMs
    ($B0-$C3); names (13 tiles at most), prices, key item flags (EVERSTONE and the 20 are not key items),
    ItemUsePtrTable (one entry per item: the 3 berries ItemUseMedicine, the 17 others UnusableItem: nothing after the
    mints reaches .useVitamin), the party menu list holds the berries, KeyItemFlags has the 22 bytes IsKeyItem_ copies
    (the floors' bits included, all 0);
  - the B9.3 hooks are in the table, in the B9.3 block ($10-$17)."""
import re
import subprocess
import sys
import pathlib
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import REPO
import link_tools as L
import nature_tools as N

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def read_sym(path):
    syms = {}
    for line in open(path):
        m = re.match(r"([0-9a-f]+):([0-9a-f]+) (\S+)", line)
        if m:
            syms[m[3]] = (int(m[1], 16), int(m[2], 16))
    return syms


NAMES = ["MON_ITEM", "MON_BALL", "MON_SPECIES_HI", "MON_NATURE", "MON_DVS", "BOXMON_STRUCT_LENGTH", "PARTYMON_STRUCT_LENGTH",
         "NATURE_MASK", "BIT_NATURE_V4", "ABILITY_SLOT_MASK", "ABILITY_SLOT_SHIFT", "BALL_MASK", "BALL_CODE_POKE", "BALL_CODE_GREAT",
         "BALL_CODE_ULTRA", "BALL_CODE_MASTER", "BALL_CODE_SAFARI", "NUM_BALL_CODES", "GX_SAVE_VERSION", "GX_V4_CHECKSUM_KEY",
         "GX_LAST_PLAIN_SAVE_VERSION", "NUM_ITEMS", "NUM_FLOORS", "FLOOR_B2F", "FLOOR_B4F", "ITEM_MACHINE", "MINT_CAREFUL", "LEFTOVERS",
         "SOOTHE_BELL", "EVERSTONE", "BERRY", "GOLD_BERRY", "MIRACLEBERRY", "FIRST_GX_HELD_ITEM", "LAST_GX_HELD_ITEM",
         "HOOK_INIT_MON_GX_BYTES", "HOOK_NEW_MON_ABILITY_SLOT", "HOOK_MIGRATE_TO_V5", "NEW_MON_CAUGHT", "NEW_MON_LINK",
         "ABILITY_ORIGIN_TRADE", "DUSK_STONE", "PEAT_BLOCK", "RAZOR_CLAW", "RAZOR_FANG", "SQUIRTBOTTLE", "SECRETPOTION", "CLEAR_BELL", "PASS", "STARDUST"]
ITEMS = ["LEFTOVERS", "BERRY", "GOLD_BERRY", "MIRACLEBERRY", "FOCUS_BAND", "QUICK_CLAW", "SCOPE_LENS", "BRIGHTPOWDER", "EXPERT_BELT",
         "LIFE_ORB", "SHELL_BELL", "LIGHT_BALL", "LUCKY_PUNCH", "STICK", "THICK_CLUB", "METAL_POWDER", "LUCKY_EGG", "AMULET_COIN",
         "SMOKE_BALL", "SOOTHE_BELL"]
FRENCH = ["RESTES", "BAIE", "BAIE DOREE", "BAIE MIRACLE", "BANDEAU", "VIVE GRIFFE", "LENTILSCOPE", "POUDRE CLAIRE", "CEINTURE PRO",
          "ORBE VIE", "GRELOT COQUE", "BALLE LUMIERE", "POING CHANCE", "BATON", "MASSE OS", "POUDRE METAL", "OEUF CHANCE",
          "PIECE RUNE", "BOULE FUMEE", "GRELOT ZEN"]
PRICES = [4000, 100, 400, 800, 4000, 4000, 4000, 4000, 10000, 10000, 10000, 1000, 1000, 1000, 1000, 1000, 10000, 10000, 4000, 4000]


def consts(names):
    with tempfile.TemporaryDirectory() as t:
        src = pathlib.Path(t) / "c.asm"
        src.write_text('INCLUDE "includes.asm"\n' + "".join(f'PRINTLN "{n}=", {n}\n' for n in names))
        out = subprocess.run(["rgbasm", "-I", str(REPO), "-o", str(pathlib.Path(t) / "c.o"), str(src)],
                             capture_output=True, text=True, check=True).stdout
    return {k: (int(v.strip().lstrip("$"), 16) if v.strip().startswith("$") else int(v)) for k, v in (l.split("=") for l in out.splitlines())}


C = consts(NAMES + ITEMS)
check("struct: item 24, ball 25, spare 26, after the nature byte 23 and before the DVs 27; 33 / 44 bytes",
      (C["MON_NATURE"], C["MON_ITEM"], C["MON_BALL"], C["MON_SPECIES_HI"], C["MON_DVS"], C["BOXMON_STRUCT_LENGTH"], C["PARTYMON_STRUCT_LENGTH"])
      == (23, 24, 25, 26, 27, 33, 44), C)
check("masks: nature $1F, marker bit 7, ability slot $60 (shift 5), ball $0F: disjoint, and the nature byte is all used",
      (C["NATURE_MASK"], C["BIT_NATURE_V4"], C["ABILITY_SLOT_MASK"], C["ABILITY_SLOT_SHIFT"], C["BALL_MASK"]) == (0x1F, 7, 0x60, 5, 0x0F)
      and C["NATURE_MASK"] | C["ABILITY_SLOT_MASK"] | 0x80 == 0xFF and not C["NATURE_MASK"] & C["ABILITY_SLOT_MASK"])
check("ball codes: POKe 0, GREAT 1, ULTRA 2, MASTER 3, SAFARI 4 (5-15 kept for Johto)",
      [C[f"BALL_CODE_{b}"] for b in ("POKE", "GREAT", "ULTRA", "MASTER", "SAFARI")] == [0, 1, 2, 3, 4] and C["NUM_BALL_CODES"] == 5)
check("GX_SAVE_VERSION 7 (6 until Lot 15d, 5 until Lot 11.1), the v4 checksum key $a5 kept, the last plain version 3",
      (C["GX_SAVE_VERSION"], C["GX_V4_CHECKSUM_KEY"], C["GX_LAST_PLAIN_SAVE_VERSION"]) == (7, 0xA5, 3), C["GX_SAVE_VERSION"])
mask_defs = [p for p in REPO.glob("constants/*.asm") if re.search(r"DEF ABILITY_SLOT_MASK\b", p.read_text())]
check("ABILITY_SLOT_MASK is defined once (constants/ability_constants.asm)", [p.name for p in mask_defs] == ["ability_constants.asm"], mask_defs)
# Lot 13a appended DUSK_STONE, PEAT_BLOCK, RAZOR_CLAW, RAZOR_FANG at $A2-$A5, Lot 14b SQUIRTBOTTLE, SECRETPOTION at $A6-$A7, Lot 14i the 28 items $A8-$C3 (NUM_ITEMS $C3): the 9.0 ids keep their values
check("items: LEFTOVERS $8E .. SOOTHE_BELL $A1 in the plan's order, NUM_ITEMS $C3 (the 4 items of 13a, the 2 of 14b and the 28 of 14i after them), after MINT_CAREFUL $8D",
      [C[n] for n in ITEMS] == list(range(0x8E, 0xA2)) and C["NUM_ITEMS"] == 0xD0 and C["MINT_CAREFUL"] == 0x8D
      and [C[n] for n in ("DUSK_STONE", "PEAT_BLOCK", "RAZOR_CLAW", "RAZOR_FANG")] == [0xA2, 0xA3, 0xA4, 0xA5]
      and [C[n] for n in ("SQUIRTBOTTLE", "SECRETPOTION")] == [0xA6, 0xA7] and [C[n] for n in ("CLEAR_BELL", "PASS", "STARDUST")] == [0xA8, 0xA9, 0xC3]
      and (C["FIRST_GX_HELD_ITEM"], C["LAST_GX_HELD_ITEM"]) == (0x8E, 0xA1))
check("nature_tools: EVERSTONE, the v5 item limit (the last 9.0 item), BALL_MASK and ABILITY_SLOT_MASK as the ROM's (the migration model, IsV5BoxMon)",
      (N.EVERSTONE, N.NUM_ITEMS, N.BALL_MASK, N.ABILITY_SLOT_MASK) == (C["EVERSTONE"], C["LAST_GX_HELD_ITEM"], C["BALL_MASK"], C["ABILITY_SLOT_MASK"]))
check("floors: 14, their own numbers 1-14 since I1 (11.5), no item; the machines left the item ids in Lot 15d (ITEM_MACHINE $FD, 44 ids free below it)",
      (C["FLOOR_B2F"], C["FLOOR_B4F"], C["NUM_FLOORS"], C["ITEM_MACHINE"]) == (1, 14, 14, 0xFD) and C["ITEM_MACHINE"] - (C["NUM_ITEMS"] + 1) == 44)
check("hooks of B9.3 in its block $10-$17", (C["HOOK_INIT_MON_GX_BYTES"], C["HOOK_NEW_MON_ABILITY_SLOT"], C["HOOK_MIGRATE_TO_V5"]) == (0x10, 0x11, 0x12))
check("NEW_MON_* origins: the ability origins, then CAUGHT and LINK", (C["NEW_MON_CAUGHT"], C["NEW_MON_LINK"]) == (C["ABILITY_ORIGIN_TRADE"] + 1, C["ABILITY_ORIGIN_TRADE"] + 2))

charmap = {}
for line in open(REPO / "constants/charmap.asm"):
    m = re.match(r'\s*charmap "([^"<]+)",\s*\$([0-9a-f]{2})\s', line)
    if m and ord(m.group(1)[0]) < 0x3000:
        charmap.setdefault(int(m.group(2), 16), m.group(1))
ref80 = L.ref80_dir() if "GX_WORKDIR" in __import__("os").environ or "GX_REF80_DIR" in __import__("os").environ else None
sym80 = read_sym(ref80 / "pokered.sym") if ref80 else None

for rom in ("pokered", "pokered_debug"):
    sym = read_sym(REPO / f"{rom}.sym")
    data = (REPO / f"{rom}.gbc").read_bytes()
    A = lambda n: sym[n][1]
    off = lambda n, k=0: sym[n][0] * 0x4000 + (sym[n][1] - 0x4000 if sym[n][0] else sym[n][1]) + k
    base = "wPartyMon1"
    fo = {n: A(base + n) - A(base) for n in ("Nature", "Item", "Ball", "Reserved", "DVs")}
    check(f"{rom}: labels wPartyMon1Nature / Item / Ball / Reserved / DVs at 23 / 24 / 25 / 26 / 27",
          [fo[n] for n in ("Nature", "Item", "Ball", "Reserved", "DVs")] == [23, 24, 25, 26, 27], fo)
    check(f"{rom}: wDayCareMonItem, wBoxMon1Item, wEnemyMon1Item exist at struct + 24",
          all(A(f"{s}Item") - A(s) == 24 for s in ("wDayCareMon", "wBoxMon1", "wEnemyMon1")))
    # names
    p = off("ItemNames")
    names = []
    for _ in range(C["NUM_ITEMS"]):
        s = ""
        while data[p] != 0x50:
            s += charmap.get(data[p], "?")
            p += 1
        p += 1
        names.append(s)
    check(f"{rom}: ItemNames: the 20 French names at $8E-$A1, 13 tiles at most", names[0x8D:0xA1] == FRENCH
          and all(len(n) <= 13 for n in names[:C["NUM_ITEMS"]]), names[0x8D:0xA1])
    check(f"{rom}: ItemNames: PIERRE STASE at $78, nothing after the items (the floors have FloorNames since I1)",
          names[0x77] == "PIERRE STASE" and len(names) == C["NUM_ITEMS"], (names[0x77], len(names)))
    bcd = lambda k: int(data[off("ItemPrices", 3 * (k - 1)):off("ItemPrices", 3 * k)].hex())
    check(f"{rom}: prices of the 20 (the plan's), EVERSTONE 3 000",
          [bcd(k) for k in range(0x8E, 0xA2)] == PRICES and bcd(0x78) == 3000,
          [bcd(k) for k in range(0x8E, 0xA2)])
    flags = data[off("KeyItemFlags"):off("KeyItemFlags") + (C["NUM_ITEMS"] + 7) // 8]
    key = lambda k: flags[(k - 1) // 8] >> ((k - 1) % 8) & 1
    check(f"{rom}: key items: EVERSTONE and the 20 are not; the Mega stones, TM_CASE and KEY_STONE still are",
          not key(0x78) and not any(key(k) for k in range(0x8E, 0xA2)) and all(key(k) for k in range(0x62, 0x77)) and key(0x61),
          flags.hex())
    check(f"{rom}: KeyItemFlags has a bit for every item id ((NUM_ITEMS + 7) / 8 bytes, ASSERTed, B9.3 review N3)",
          not any(key(k) for k in range(0xA2, 0xA6)) and key(0xA6) and key(0xA7) and key(0xA8) and key(0xA9) and not any(key(k) for k in range(0xAA, 0xC4))
          and not any(key(k) for k in range(0xC4, 0xC9)) and all(key(k) for k in range(0xC9, 0xCE)) and not any(key(k) for k in range(0xCE, 0xD1)),
          flags[20:].hex())  # 14b: SQUIRTBOTTLE, SECRETPOTION, 14i: CLEAR_BELL, PASS, 15d: BASEMENT_KEY .. RED_SCALE are key items
    use = [data[off("ItemUsePtrTable", 2 * i)] | data[off("ItemUsePtrTable", 2 * i + 1)] << 8 for i in range(C["NUM_ITEMS"])]
    med, unusable, vit = A("ItemUseMedicine"), A("UnusableItem"), A("ItemUseVitamin")
    check(f"{rom}: ItemUsePtrTable: the berries ItemUseMedicine, the 17 others UnusableItem, the table ends at NUM_ITEMS",
          [use[k - 1] for k in (0x8F, 0x90, 0x91)] == [med] * 3
          and all(use[k - 1] == unusable for k in range(0x8E, 0xA2) if k not in (0x8F, 0x90, 0x91))
          and off("ItemUseBall") == off("ItemUsePtrTable", 2 * C["NUM_ITEMS"]))
    check(f"{rom}: nothing after the mints reaches .useVitamin (it takes every item from FIRST_MINT up for a mint)",
          not any(use[k - 1] == vit for k in range(0x8E, C["NUM_ITEMS"] + 1)))
    p = off("UsableItems_PartyMenu")
    party_menu = []
    while data[p] != 0xFF:
        party_menu.append(data[p])
        p += 1
    check(f"{rom}: the berries open the party menu (UsableItems_PartyMenu)", {0x8F, 0x90, 0x91} <= set(party_menu))
    # WRAM: the 14 bytes
    named = ["wBattleMonItem", "wEnemyMonItem", "wPlayerAbility", "wEnemyAbility", "wBattleGXFlags", "wBattleGXFlags2",
             "wLinkSharedLastItem", "wCaptureBall", "wBattleWeather", "wBattleGXFlags3", "wBattleGXFlags4"]
    first = A("wLinkSharedLastMove") + 1
    check(f"{rom}: WRAM: the 11 named bytes follow wLinkSharedLastMove, then wListPointer (the 3 free bytes are in wGXScriptState)",
          [A(n) for n in named] == list(range(first, first + 11)) and A("wListPointer") == first + 11,
          [hex(A(n)) for n in named] + [hex(A("wListPointer"))])
    if sym80:
        check(f"{rom}: WRAM: wListPointer is 3 bytes closer to wLinkSharedLastMove than in 8.0 (the free bytes moved to wGXScriptState)",
              A("wListPointer") - A("wLinkSharedLastMove") == sym80["wListPointer"][1] - sym80["wLinkSharedLastMove"][1] - 3)
        same = [n for n in ("sGameData", "sMainDataCheckSum", "sGXExtPlay", "sGXExtSaved", "sGXExtChecksum", "sGXBreedFlags",
                            "sGXDayCare2Mon", "sBox1", "sBox7", "sBank2AllBoxesChecksum", "sHallOfFame", "sPartyData", "sCurBoxData",
                            "sGXSaveVersion", "wGXSaveVersion", "wDayCareMon", "wMainDataEnd", "wPartyDataEnd", "wBoxDataEnd")
                if sym[n] != sym80[n]]
        check(f"{rom}: SRAM and the saved WRAM blocks at the addresses of 8.0", not same, same)
    else:
        print("SKIP the 8.0 build is not available: the addresses are only compared with b73_layout.py's")
    # hooks
    tab = off("GXHookTable")
    for hid, target in ((0x10, "InitMonGXBytes"), (0x11, "GetNewMonAbilitySlot"), (0x12, "MigrateToV5")):
        e = data[tab + 3 * hid:tab + 3 * hid + 3]
        check(f"{rom}: hook ${hid:02x} -> {target}", (e[0], e[1] | e[2] << 8) == sym[target], (e.hex(), sym[target]))
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
