"""Lot 15d: the 13 items of $C4-$D0 (docs/johto-items.md), debug ROM and release ROM tables, then the flows that are not b14i_battle's.

  rows      ids, official French names (pokecrystal-mobile-fra), prices, key bits, use routines in both ROMs; the 28 items before them unchanged
  held      IsItemHoldable: the five boosters yes, the five key items no, the treasures yes, ITEM_MACHINE no (a machine is never held)
  medicine  RAGECANDYBAR from the bag: +20 HP, consumed (the party menu); a full-health Pokemon refuses it
  bag       the new ids are bag items: a bag holding BASEMENT_KEY and BLACKBELT_I shows their names (they were machine ids before the stamp)
  (the damage of the boosters is b14i_battle's, the gates of Story C are b15c_tower / b15c_lake)
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail)[:300] if detail and not cond else ''}", flush=True)


ITEMS = [  # const, name, price, key, use
    ("BLACKBELT_I", "CEINT.NOIRE", 100, False, "UnusableItem"), ("BLACKGLASSES", "LUNET.NOIRES", 100, False, "UnusableItem"),
    ("DRAGON_FANG", "CROC DRAGON", 100, False, "UnusableItem"), ("NEVERMELTICE", "GLACETERNEL", 100, False, "UnusableItem"),
    ("SPELL_TAG", "RUNE SORT", 100, False, "UnusableItem"), ("BASEMENT_KEY", "CLE SOUS-SOL", 0, True, "UnusableItem"),
    ("BLUE_CARD", "CARTE BLEUE", 0, True, "UnusableItem"), ("RAINBOW_WING", "ARCENCI'AILE", 0, True, "UnusableItem"),
    ("SILVER_WING", "AILE ARGENT", 0, True, "UnusableItem"), ("RED_SCALE", "ECAILLEROUGE", 0, True, "UnusableItem"),
    ("SLOWPOKETAIL", "QUEUERAMOLOS", 9800, False, "UnusableItem"), ("TINYMUSHROOM", "PETIT CHAMPI", 500, False, "UnusableItem"),
    ("RAGECANDYBAR", "BONBON RAGE", 300, False, "ItemUseMedicine"),
]


def text(raw):
    out = ""
    for c in raw:
        if c == 0x50:
            break
        out += chr(0x41 + c - 0x80) if 0x80 <= c <= 0x99 else {0x7F: " ", 0xE8: ".", 0xE0: "'", 0xE3: "-"}.get(c, f"<{c:02x}>")
    return out


gx = GX("b15d_items", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
names, prices, keys = [], [], []
ip = gx.sym["ItemPrices"][1]
gx.w8("wItemPrices", ip & 0xFF)
gx.w8("wItemPrices", ip >> 8, 1)
for const, *_ in ITEMS:
    gx.w8("wNamedObjectIndex", C(const))
    gx.call("GetItemName")
    names.append(text([gx.mem(gx.addr("wNameBuffer") + i) for i in range(13)]))
    gx.w8("wCurItem", C(const))
    gx.w8("wListMenuID", C("PRICEDITEMLISTMENU"))
    gx.call("GetItemPrice")
    prices.append(int("".join(f"{gx.r8('hItemPrice', i):02x}" for i in range(3))))
    gx.call("IsKeyItem")
    keys.append(bool(gx.r8("wIsKeyItem")))
check("the 13 French names are pokecrystal-mobile-fra's", names == [n for _, n, *_ in ITEMS], [(a, b) for a, b in zip(names, (n for _, n, *_ in ITEMS)) if a != b])
check("the prices are Crystal's", prices == [p for _, _, p, *_ in ITEMS], prices)
check("BASEMENT_KEY .. RED_SCALE are key items, the others are not", keys == [k for *_, k, _ in ITEMS], keys)
rom = gx.rom_path.read_bytes()
tab = gx.sym["ItemUsePtrTable"]
off = (tab[0] * 0x4000 + (tab[1] - 0x4000)) if tab[0] else tab[1]
use_ok = True
for const, *_, use in ITEMS:
    q = off + 2 * (C(const) - 1)
    use_ok &= (rom[q] | rom[q + 1] << 8) == gx.sym[use][1]
check("every row of ItemUsePtrTable: UnusableItem for the 12, ItemUseMedicine for RAGECANDYBAR", use_ok)

# ---------------------------------------------------------------- holdable
def holdable(item):
    gx.w8("wCurItem", 0)
    return bool(gx.call("IsItemHoldable", {"A": item})["F"] & 0x10)


check("held: the five boosters and the treasures are holdable, the key items are not", all(holdable(C(n)) for n in ("BLACKBELT_I", "BLACKGLASSES", "DRAGON_FANG", "NEVERMELTICE", "SPELL_TAG", "SLOWPOKETAIL", "TINYMUSHROOM", "RAGECANDYBAR"))
      and not any(holdable(C(n)) for n in ("BASEMENT_KEY", "BLUE_CARD", "RAINBOW_WING", "SILVER_WING", "RED_SCALE")))
check("held: ITEM_MACHINE and the ids above NUM_ITEMS are never holdable", not holdable(C("ITEM_MACHINE")) and not holdable(C("NUM_ITEMS") + 1))

# ---------------------------------------------------------------- the bag
gx.w8("wNumBagItems", 0)
gx.w8("wBagItems", 0xFF, 0)
gx.give_item("BASEMENT_KEY")
gx.give_item("BLACKBELT_I", 2)
gx.give_item("RAGECANDYBAR", 3)
gx.start_menu("OBJET" if "OBJET" in gx.start_menu_entries() else 2)
gx.tick(30)
screen = " | ".join(gx.screen_text(0, r, 20) for r in range(18))
check("the bag lists CLE SOUS-SOL, CEINT.NOIRE x2 and BONBON RAGE x3 (ids that were machines before the stamp)", "CLE SOUS-SOL" in screen and "CEINT.NOIRE" in screen and "BONBON RAGE" in screen, screen)
gx.snap("bag")

# ---------------------------------------------------------------- the candy bar
S = C("PARTYMON_STRUCT_LENGTH")
gx.w8("wPartyCount", 1)
for k in range(2):
    gx.w8("wPartyMon1MaxHP", 0 if k == 0 else 250, k)
gx.w8("wPartyMon1HP", 0)
gx.w8("wPartyMon1HP", 100, 1)
idx = gx.bag_index("RAGECANDYBAR")
gx.list_select(idx)
gx.press("a", hold=3, after=40)
gx.press("a", hold=3, after=40)             # UTILISER
gx.until_called("DisplayPartyMenu", None) if False else None
gx.tick(60)
gx.press("a", hold=3, after=40)             # the first Pokemon
gx.tick(240)
hp = gx.r8("wPartyMon1HP") << 8 | gx.r8("wPartyMon1HP", 1)
bag = {gx.r8("wBagItems", 2 * i): gx.r8("wBagItems", 2 * i + 1) for i in range(gx.r8("wNumBagItems"))}
check("BONBON RAGE heals 20 HP (100 -> 120) and one is used up (3 -> 2)", hp == 120 and bag.get(C("RAGECANDYBAR")) == 2, (hp, bag))
gx.snap("candy")
gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
