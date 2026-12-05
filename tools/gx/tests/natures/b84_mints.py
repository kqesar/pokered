"""B8.4: the 21 mints, AROM. <NATURE> (docs/natures.md, "Mints"), debug ROM, from the real bag, party menu and shop.

  - data: item IDs $79-$8D (the floors follow, at $A2 since B9.3), the names "AROM. X" (13 tiles at most), the price 20 000, not key
    items, ItemUsePtrTable -> ItemUseVitamin, MintNatures = the 20 natures that change a stat plus SERIEUX, in the order
    of the items; KeyItemFlags long enough for every item (EVERSTONE and the items above $77 are not key items);
  - each of the 21 mints, used from the bag on a party Pokemon: the nature changes to the mint's (bits 5-6 of the byte
    and the marker kept), the four stored stats are the Python model's (nature_tools.stat), HP and max HP unchanged,
    EVs and DVs untouched, one mint used, the French message "La nature de <NOM> est / devenue <NATURE>!";
  - refusals ("Ca ne marche pas.", the mint kept, nothing written): the nature the Pokemon has already; an egg (the party
    menu's "Cela ne s'utilise pas sur un OEUF."); in battle
    ("CHEN: Allô?..."): nothing consumed, nature unchanged;
  - the status screen shows the new nature at once, its labels in the colours of the new nature;
  - the bag shows the 13-letter names whole with the quantity below; the Everstone passes the minted nature (CreateEgg);
    the link side channel carries it (EncodeLinkParty vs link_tools);
  - the shop: the clerk of Celadon 5F before the League (the French text, no menu), after it the 21 mints at 20 000
    (names and prices read from the screen), the purchase takes 20 000, at most 49 at a time (the price
    of 99 would overflow the money), selling 99 pays 990 000 (the unit price is halved first);
  - HP EVs pending at the recalculation: the current HP rise with the max HP (fainted stays 0);
  - contact sheet in ~/Images/pokemon-gx-tests/mints/."""
import sys, pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import numpy as np
from PIL import Image, ImageDraw
from harness import GX, REPO
import breeding_tools as B
import nature_tools as N
import link_tools as L

gx = GX("b84_mints", video=False, feature="mints")
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True
LIST, MENU, PARTY, WAIT = "DisplayListMenuID", "HandleMenuInput", "DisplayPartyMenu", "StatusScreenWaitForButton"
gx.watch(LIST, MENU, PARTY, WAIT, "WaitForTextScrollButtonPress", "DisplayChooseQuantityMenu")
rom = B.Rom(gx)
sheet = []

NATURE_FR = ["HARDI", "SOLO", "BRAVE", "RIGIDE", "MAUVAIS", "ASSURE", "DOCILE", "RELAX", "MALIN", "LACHE",
             "TIMIDE", "PRESSE", "SERIEUX", "JOVIAL", "NAIF", "MODESTE", "DOUX", "DISCRET", "PUDIQUE", "FOUFOU",
             "CALME", "GENTIL", "MALPOLI", "PRUDENT", "BIZARRE"]
NEUTRAL = {0, 6, 12, 18, 24}
EXPECTED = [n for n in range(25) if n not in NEUTRAL or n == 12]     # 20 non-neutral + SERIOUS, by nature index
ENGLISH = ["LONELY", "BRAVE", "ADAMANT", "NAUGHTY", "BOLD", "RELAXED", "IMPISH", "LAX", "TIMID", "HASTY", "SERIOUS",
           "JOLLY", "NAIVE", "MODEST", "MILD", "QUIET", "RASH", "CALM", "GENTLE", "SASSY", "CAREFUL"]
MINTS = [f"MINT_{e}" for e in ENGLISH]
FIRST = 0x79
KADABRA = 3


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def need(cond, what):
    if not cond:
        gx.snap("fail")
        raise SystemExit(f"FAIL {what}")


def shot(label, caption):
    gx.tick(12)
    sheet.append((caption, gx.pb.screen.image.convert("RGB").copy()))
    gx.snap(label)


def make_sheets():
    per = 6
    for n in range(0, len(sheet), per):
        part = sheet[n:n + per]
        cw, ch = 160 * 3, 144 * 3 + 14
        img = Image.new("RGB", (cw * 3, ch * 2), (24, 24, 32))
        for i, (text, frame) in enumerate(part):
            x, y = (i % 3) * cw, (i // 3) * ch
            img.paste(frame.resize((160 * 3, 144 * 3), Image.NEAREST), (x, y + 14))
            ImageDraw.Draw(img).text((x + 4, y + 1), text[:70].replace("é", "e").replace("¥", "P").replace("×", "x").replace("ô", "o"),
                                     fill=(240, 240, 240))
        path = gx.out_dir / f"sheet_{n // per + 1}.png"
        img.save(path)
        print("sheet:", path)


def bag_clear():
    gx.w8("wNumBagItems", 0)
    gx.w8("wBagItems", 0xFF)


def box_text():
    return " ".join(gx.screen_text(1, y, 18).strip() for y in range(13, 17)).strip()


def set_nature_byte(slot, byte):
    gx.set_mem(gx.mon_addr(slot) + C("MON_NATURE"), byte)


def hp(slot):
    return gx.r16("wPartyMon1HP", slot * 44), gx.r16("wPartyMon1MaxHP", slot * 44)


def party_stats(slot):
    return [gx.r16("wPartyMon1MaxHP", slot * 44 + 2 * k) for k in range(5)]


def model_stats(slot):
    sp = gx.r8("wPartyMon1Species", slot * 44)
    base = rom.base_stats(sp)
    a = gx.mon_addr(slot)
    dv = gx.mem(a + 27) << 8 | gx.mem(a + 28)
    atk, de, spd, spc = dv >> 12, dv >> 8 & 15, dv >> 4 & 15, dv & 15
    hpdv = (atk & 1) << 3 | (de & 1) << 2 | (spd & 1) << 1 | (spc & 1)
    ev, lv, nat = gx.evs(slot), gx.r8("wPartyMon1Level", slot * 44), gx.nature_byte(slot)
    return [N.stat(base[0], hpdv, ev[0], lv, True), N.stat(base[1], atk, ev[1], lv, False, nat, 0), N.stat(base[2], de, ev[2], lv, False, nat, 1),
            N.stat(base[3], spd, ev[3], lv, False, nat, 2), N.stat(base[4], spc, ev[4], lv, False, nat, 3)]


def open_bag():
    gx.start_menu("OBJET")
    need(gx.until_called(LIST, None), "bag")


def use(item, slot, keep_screen=False):
    """USE the item (in the bag, quantity 2) on party mon `slot` from the real menus: returns (the pages of the message,
    the quantity left in the bag)."""
    bag_clear()
    index = gx.give_item(item, 2)
    gx.w8("wBagItems", 2, 2 * index + 1)
    open_bag()
    gx.list_select(index)
    gx.press("a")
    need(gx.until_called(MENU, None), "USE / TOSS")
    gx.press("a")
    need(gx.until_called(PARTY, None), "party menu")
    gx.until_called(MENU, None, max_frames=120)
    gx.menu_select(slot)
    gx.tick(6)
    if keep_screen:
        shot("party_" + item.lower(), "party menu: choose the Pokemon")
    gx.press("a")
    pages = []
    for _ in range(500):
        gx.tick(2)
        t = box_text()
        if t and t != "▼" and (not pages or pages[-1] != t):
            pages.append(t)
        if gx.screen_text(18, 16, 1) == "▼":
            if keep_screen and any("devenue" in p for p in pages):
                shot("text2_" + item.lower(), "use: second page")
            elif keep_screen:
                shot("text1_" + item.lower(), "use: first page")
            gx.press("a", after=4)
            if any("marche" in p or "moment" in p for p in pages) or any("devenue" in p for p in pages):
                break
    gx.settle(stable=30, button="b")
    qty = gx.r8("wBagItems", 2 * index + 1) if gx.r8("wNumBagItems") else 0
    return [p for p in pages], qty


# ---------------------------------------------------------------- data
src = {n: (REPO / n).read_text() for n in ("data/items/names.asm", "data/items/prices.asm")}
ids = [C(m) for m in MINTS]
check("item IDs $79-$8D, in the order of the natures", ids == list(range(FIRST, FIRST + 21)), [hex(i) for i in ids])
check("FIRST_MINT / LAST_MINT / NUM_MINTS", C("FIRST_MINT", "LAST_MINT", "NUM_MINTS") == [0x79, 0x8D, 21], C("FIRST_MINT", "LAST_MINT", "NUM_MINTS"))
check("the floors are not items any more (I1, 11.5: indexes 1-14 of FloorNames); the items stop at $C3 (B9.3 stopped at $A1, 13a appended four, 14b two, 14i 28)", C("FLOOR_B2F") == 1 and C("FLOOR_B4F") == 14 and C("NUM_ITEMS") == 0xD0,
      (C("FLOOR_B2F"), C("FLOOR_B4F")))
check("MintNatures = the 20 natures that change a stat + SERIEUX, by nature index",
      [rom.byte("MintNatures", i) for i in range(21)] == EXPECTED and len(EXPECTED) == 21 and len(set(EXPECTED)) == 21,
      [rom.byte("MintNatures", i) for i in range(21)])
def decode(raw):
    out = ""
    for b in raw:
        if b == 0x50:
            break
        out += chr(b - 0x80 + 65) if 0x80 <= b <= 0x99 else "." if b == 0xE8 else " " if b == 0x7F else str(b - 0xF6) if b >= 0xF6 else "?"
    return out


def item_name(item_id):
    """ItemNames is a list of "@"-terminated names (li): walk to the one of `item_id`."""
    off = rom.off("ItemNames")
    for _ in range(item_id - 1):
        while rom.rom[off] != 0x50:
            off += 1
        off += 1
    return decode(rom.rom[off:off + 16])


names = [item_name(FIRST + i) for i in range(21)]
check("names 'AROM. <NATURE>' with the official French nature of the mint (13 tiles at most)",
      names == [f"AROM. {NATURE_FR[n]}" for n in EXPECTED] and max(map(len, names)) <= 13, names)
prices = {rom.rom[rom.off("ItemPrices", 3 * (FIRST - 1 + i)):rom.off("ItemPrices", 3 * (FIRST - 1 + i)) + 3].hex() for i in range(21)}
check("price 20 000 for each", prices == {"020000"}, prices)
flags = rom.rom[rom.off("KeyItemFlags"):rom.off("KeyItemFlags") + 21]
check("no mint is a key item (KeyItemFlags, 21 bytes since B9.3)", all(not (flags[(i - 1) // 8] >> ((i - 1) % 8)) & 1 for i in range(FIRST, FIRST + 21)), flags.hex())
check("EVERSTONE ($78) is not a key item since B9.3 (a held item)", (flags[(0x78 - 1) // 8] >> ((0x78 - 1) % 8)) & 1 == 0, flags.hex())
bank, addr = gx.sym["ItemUsePtrTable"]
base = bank * 0x4000 + (addr - 0x4000 if bank else addr)
ptrs = {rom.rom[base + 2 * (i - 1)] | rom.rom[base + 2 * (i - 1) + 1] << 8 for i in range(FIRST, FIRST + 21)}
check("ItemUsePtrTable: every mint -> ItemUseVitamin", ptrs == {gx.sym["ItemUseVitamin"][1]}, [hex(p) for p in ptrs])
check("every mint is in UsableItems_PartyMenu", all(f"db {m}" in (REPO / "data/items/use_party.asm").read_text() for m in MINTS))
def floor_name(i):
    """FloorNames (I1): a list of "@"-terminated names indexed by FLOOR_* - 1."""
    off = rom.off("FloorNames")
    for _ in range(i - 1):
        while rom.rom[off] != 0x50:
            off += 1
        off += 1
    return decode(rom.rom[off:off + 16])


floors = [floor_name(C(f)) for f in ("FLOOR_B2F", "FLOOR_1F", "FLOOR_B4F")]
check("the floor names moved to FloorNames (I1)", floors == ["2EME SS", "RDC", "4EME SS"], floors)

# ---------------------------------------------------------------- each mint, from the bag
name = gx.species[gx.r8("wPartySpecies", KADABRA)]
gx.set_evs(KADABRA, [5, 40, 90, 17, 200, 33])
set_nature_byte(KADABRA, 0x80)
use("MINT_BOLD", KADABRA)                               # the debug party's stored stats are not the formula's: one recalculation first
bad = []
for k, (mint, n) in enumerate(zip(MINTS, EXPECTED)):
    old = (n + 3) % 25                                  # another nature
    old_byte = 0x80 | (0x20 if k % 2 == 0 else 0x40) | old       # a stray bit 5 or 6 stays
    set_nature_byte(KADABRA, old_byte)
    # the stored stats of the old nature, with the current HP below the maximum
    gx.w16("wPartyMon1HP", 17, KADABRA * 44)
    evs, dvs = gx.evs(KADABRA), bytes(gx.mem(gx.mon_addr(KADABRA) + 27 + i) for i in range(2))
    maxhp = gx.r16("wPartyMon1MaxHP", KADABRA * 44)
    pages, qty = use(mint, KADABRA, keep_screen=(k in (13, 10)))
    want_byte = (old_byte & 0xE0) | n
    got_byte = gx.nature_byte(KADABRA)
    text = " ".join(pages)
    problems = []
    if got_byte != want_byte:
        problems.append(f"byte {got_byte:#x} != {want_byte:#x}")
    if party_stats(KADABRA) != model_stats(KADABRA):
        problems.append(f"stats {party_stats(KADABRA)} != {model_stats(KADABRA)}")
    if hp(KADABRA) != (17, maxhp):
        problems.append(f"hp {hp(KADABRA)}")
    if gx.evs(KADABRA) != evs or bytes(gx.mem(gx.mon_addr(KADABRA) + 27 + i) for i in range(2)) != dvs:
        problems.append("EVs / DVs changed")
    if qty != 1:
        problems.append(f"quantity {qty}")
    if not ("La nature de" in text and name in text and "devenue" in text and f"{NATURE_FR[n]}!" in text):
        problems.append(f"text {pages}")
    if problems:
        bad.append((mint, problems))
    if k == 13:
        modest_pages = pages
set_nature_byte(KADABRA, 0x80 | 3)
use("MINT_BOLD", KADABRA)
check("a clean struct stays a v4 struct (marker, nature, 3 reserved zeros)", gx.assert_v4_structs() and gx.nature_byte(KADABRA) == 0x80 | 5, hex(gx.nature_byte(KADABRA)))
check("all 21 mints: nature byte (bits 5-6 kept), the model's stats, HP kept, EVs / DVs, one used, French text", not bad, bad[:3])
check("the message of AROM. MODESTE", any("MODESTE!" in p for p in modest_pages) and any("La nature de" in p for p in modest_pages), modest_pages)

# HP EVs gained since the last recalculation: the max HP rises with the mint, and the current HP rise with it
# (as a level-up does): full stays full, a hurt one gains the same amount, a fainted one stays at 0
for label, cur in (("full HP", None), ("hurt (17 HP)", 17), ("fainted", 0)):
    set_nature_byte(KADABRA, 0x80)
    use("MINT_BOLD", KADABRA)                           # recalculate once: the stored stats follow the EVs
    gx.set_evs(KADABRA, [min(252, gx.evs(KADABRA)[0] + 100)] + list(gx.evs(KADABRA)[1:]))
    set_nature_byte(KADABRA, 0x80 | 3)
    m0 = gx.r16("wPartyMon1MaxHP", KADABRA * 44)
    gx.w16("wPartyMon1HP", m0 if cur is None else cur, KADABRA * 44)
    use("MINT_MODEST", KADABRA)
    h1, m1 = hp(KADABRA)
    want = 0 if cur == 0 else (m1 if cur is None else cur + m1 - m0)
    check(f"a mint with pending HP EVs, {label}: max HP {m0} -> {m1}, current HP follows ({h1})", m1 > m0 and h1 == want and h1 <= m1, (m0, m1, h1, want))
    gx.set_evs(KADABRA, [5, 40, 90, 17, 200, 33])

# ---------------------------------------------------------------- the stats really change with the nature
set_nature_byte(KADABRA, 0x80)
use("MINT_ADAMANT", KADABRA)                            # +FOR, -A.SP
adamant = party_stats(KADABRA)
use("MINT_MODEST", KADABRA)                             # +A.SP, -FOR
modest = party_stats(KADABRA)
check("ADAMANT raises the Attack and lowers the Special, MODEST the opposite", adamant[1] > modest[1] and adamant[4] < modest[4], (adamant, modest))

# ---------------------------------------------------------------- refusals
set_nature_byte(KADABRA, 0x80 | 15)
stats = party_stats(KADABRA)
pages, qty = use("MINT_MODEST", KADABRA)
check("same nature: 'Ca ne marche pas.', mint kept, nothing changed", "marche" in " ".join(pages) and qty == 2 and gx.nature_byte(KADABRA) == 0x80 | 15
      and party_stats(KADABRA) == stats, (pages, qty))
set_nature_byte(KADABRA, 0xA0 | 15)                     # bit 5 set: still the same nature
pages, qty = use("MINT_MODEST", KADABRA)
check("same nature with a stray bit 5: refused", "marche" in " ".join(pages) and qty == 2 and gx.nature_byte(KADABRA) == 0xA0 | 15, (pages, qty))

EGG_SLOT = 4
before = gx.struct33(EGG_SLOT)
gx.make_egg(EGG_SLOT, species="PIKACHU")
set_nature_byte(EGG_SLOT, 0x80 | 3)
egg_struct = gx.struct33(EGG_SLOT)
bag_clear()
index = gx.give_item("MINT_BOLD", 2)
open_bag()
gx.list_select(index)
gx.press("a")
need(gx.until_called(MENU, None), "USE / TOSS")
gx.press("a")
need(gx.until_called(PARTY, None), "party menu")
gx.until_called(MENU, None, max_frames=120)
gx.menu_select(EGG_SLOT)
gx.press("a")
seen = ""
for _ in range(300):
    gx.tick(2)
    seen = box_text()
    if "OEUF" in seen or "devenue" in seen:
        break
shot("egg_refused", "an egg: refused")
gx.press("a", after=30)
gx.settle(stable=30, button="b")
check("an egg: the party menu refuses ('Cela ne s'utilise pas sur un OEUF.'), struct unchanged, mint kept", "OEUF" in seen and gx.struct33(EGG_SLOT) == egg_struct and gx.r8("wBagItems", 2 * index + 1) == 2, seen)

# in battle: the bag refuses, with the standard text
set_nature_byte(KADABRA, 0x80 | 7)
bag_clear()
index = gx.give_item("MINT_BOLD", 2)
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.w8("wCurEnemyLevel", 5)
gx.w8("wCurOpponent", C("RATTATA"))
need(gx.battle_menu(), "battle")
gx.press("down", after=10)                               # ITEM
gx.press("a", after=20)
need(gx.until_called(LIST, None, max_frames=600), "battle bag")
gx.list_select(index)
gx.press("a")                                            # in battle an item is used at once: no USE / TOSS
seen = []
for _ in range(300):
    gx.tick(2)
    t = box_text()
    if t and t not in seen:
        seen.append(t)
        if len(seen) == 1:
            shot("in_battle", "in battle: 'pas l'moment'")
    if gx.screen_text(18, 16, 1) == "▼":
        gx.press("a", after=4)
    if any("moment" in s for s in seen) and any("faire" in s for s in seen):
        break
check("in battle: refused ('pas l'moment'), mint kept, nature unchanged", any("moment" in s for s in seen) and gx.nature_byte(KADABRA) == 0x80 | 7
      and gx.r8("wBagItems", 2 * index + 1) == 2, seen)
gx.press("a", after=20)
for _ in range(4):
    gx.press("b", after=20)
if gx.in_battle():
    gx.run_away()
gx.settle()
gx.wait_ready(extra=20)

# ---------------------------------------------------------------- the status screen
def ink(row):
    img = np.array(gx.pb.screen.image.convert("RGB")).astype(int)
    area = img[row * 8:row * 8 + 8, 8:40].reshape(-1, 3)
    r, g, b = area[area.sum(axis=1).argmin()]
    if r > g + 60 and r > b + 60:
        return "red"
    if b > r + 60 and b > g + 60:
        return "blue"
    return "plain" if abs(r - g) < 40 and abs(r - b) < 40 else f"?{r, g, b}"


def classes(n):
    up, down = divmod(n, 5)
    cls = ["plain"] * 5
    if up != down:
        cls[up], cls[down] = "red", "blue"
    return cls


def open_status(slot):
    gx.start_menu("POKéMON")
    gx.until_called(MENU, None)
    gx.tick(30)
    gx.menu_select(slot)
    gx.press("a")
    gx.until_called(MENU, None)
    gx.press("a")
    need(gx.until_called(WAIT, None), "status screen")
    gx.tick(40)


for mint, n in (("MINT_QUIET", 17), ("MINT_SERIOUS", 12)):
    set_nature_byte(0, 0x80)
    use(mint, 0)
    open_status(0)
    got = gx.screen_text(1, 16, 8).strip()
    colours = [ink(10 + i) for i in range(5)]
    check(f"status screen after {mint}: nature {NATURE_FR[n]}, label colours of the new nature",
          got == NATURE_FR[n] and colours == classes(n), (got, colours, classes(n)))
    shot("status_" + mint.lower(), f"status screen: {NATURE_FR[n]}")
    gx.press("b", after=30)
    gx.settle()

# ---------------------------------------------------------------- the bag
bag_clear()
for m in MINTS:
    gx.give_item(m, 3)
open_bag()
gx.tick(20)
bad = []
for i, (m, n) in enumerate(zip(MINTS, EXPECTED)):
    gx.list_select(i)
    gx.tick(8)
    row = 4 + 2 * gx.r8("wCurrentMenuItem")
    line, below = gx.screen_text(6, row, 13), gx.screen_text(5, row + 1, 14)
    want = f"AROM. {NATURE_FR[n]}"
    if not (line.rstrip() == want and gx.screen_text(5, row, 1) == "▶" and gx.screen_text(19, row, 1) == "│" and "×" in below):
        bad.append((line, below))
    if m in ("MINT_LONELY", "MINT_SASSY", "MINT_CAREFUL"):
        shot("bag_" + m.lower(), f"bag: {want}")
check("bag: the 21 names whole at columns 6-18, the quantity on the line below, the frame intact", not bad, bad[:3])
gx.press("b", after=20)
gx.settle(stable=10)

# ---------------------------------------------------------------- the Everstone passes the minted nature
set_nature_byte(KADABRA, 0x80 | 2)
use("MINT_CALM", KADABRA)
minted = gx.nature_byte(KADABRA)
NAT = C("MON_NATURE")
SLOT_NATURE = 1 + 11 + 11 + NAT
male, female = (0xFF, 0xFF), (0x00, 0x00)
B.clear_slots(gx)
B.put_slot(gx, 1, "PIDGEOTTO", dvs=male, otid=0x1111)
B.put_slot(gx, 2, "PIDGEY", dvs=female, otid=0x2222)
gx.set_mem(gx.addr("wDayCareInUse") + SLOT_NATURE, minted)       # the parent that holds the stone is the minted Pokemon
gx.set_mem(gx.addr("wDayCareInUse") + 1 + 11 + 11 + C("MON_ITEM"), C("EVERSTONE"))  # (B9.6: a held item since byte 24)
eggs = set()
for _ in range(20):
    B.set_party_size(gx, 5)
    gx.call("CreateEgg")
    eggs.add(B.party_mon(gx, 5)[NAT] & 0x9F)  # (bits 5-6: the egg's own ability slot, B9.3)
check("Everstone: the egg has the minted nature (CALME), 20 eggs", eggs == {0x80 | 20} and minted == 0x80 | 20, (eggs, hex(minted)))

# ---------------------------------------------------------------- the link side channel
gx.set_mem(gx.addr("wPartyCount"), 6)
raw = [bytes(gx.mem(gx.mon_addr(s) + i) for i in range(44)) for s in range(6)]
gx.call("EncodeLinkParty")
chan = bytes(gx.mem(gx.addr("wLinkOwnSideChannel") + i) for i in range(35))
want = L.side_channel([L.encode_struct(r)[1] for r in raw])
check("link: the side channel carries the minted nature byte", chan == want and chan[4 + 5 * KADABRA + 1] == minted, (chan.hex(), want.hex()))
for s in range(6):                                              # EncodeLinkParty leaves the party in the wire format: put it back
    for i, b in enumerate(raw[s]):
        gx.set_mem(gx.mon_addr(s) + i, b)

# ---------------------------------------------------------------- the shop, Celadon Dept. Store 5F
gx.w8("wPlayerMoney", 0x99)
gx.w8("wPlayerMoney", 0x99, 1)
gx.w8("wPlayerMoney", 0x99, 2)
gx.set_event("EVENT_BEAT_ELITE_FOUR", False)
bag_clear()
gx.fly_to("CELADON_CITY")
x, y = gx.warp_door(0, "CELADON_MART_5F", 2)
gx.walk_to(x, y)
gx.wait_ready(extra=30)
gx.settle()
gx.walk_to(9, 4)
gx.press("up")
n_menu = gx.hits[MENU]
gx.press("a", after=20)
pages = []
for _ in range(400):
    gx.tick(3)
    t = box_text()
    if t and (not pages or pages[-1] != t):
        pages.append(t)
    if gx.screen_text(18, 16, 1) == "▼":
        if len(pages) == 1:
            shot("clerk_before_1", "5F clerk before the League: page 1")
        else:
            shot("clerk_before_2", "5F clerk before the League: page 2")
        gx.press("a", after=4)
    if any("vaincue" in p for p in pages):
        break
gx.tick(20)
gx.press("a", after=20)
gx.settle(stable=20)
flat = " ".join(pages)
check("before the League: the clerk's text, no shop menu", "AROMATES" in flat and "LIGUE" in flat and "vaincue" in flat and gx.hits[MENU] == n_menu, (pages, gx.hits[MENU], n_menu))

gx.set_event("EVENT_BEAT_ELITE_FOUR", True)
gx.walk_to(9, 4)
gx.press("up")
gx.press("a", after=20)
need(gx.until(lambda: gx.hits[MENU] > n_menu, "a", max_frames=900), "no mart menu after the League")
gx.press("a", after=20)                                         # BUY
need(gx.until_called(LIST, None, max_frames=900), "no shop list")
gx.tick(20)
bad = []
for i, (m, n) in enumerate(zip(MINTS, EXPECTED)):
    gx.list_select(i)
    gx.tick(6)
    row = 4 + 2 * gx.r8("wCurrentMenuItem")
    line = gx.screen_text(6, row, 13).rstrip()
    price = gx.screen_text(5, row + 1, 14).replace(" ", "")
    if line != f"AROM. {NATURE_FR[n]}" or "20000¥" not in price or gx.screen_text(19, row, 1) != "│":
        bad.append((i, line, price))
    if m in ("MINT_LONELY", "MINT_SERIOUS", "MINT_CAREFUL"):
        shot("shop_" + m.lower(), f"shop: AROM. {NATURE_FR[n]} 20000")
check("after the League: the shop lists the 21 mints in order, 13-letter names whole, 20000 each", not bad, bad[:3])
gx.list_select(13)                                              # AROM. MODESTE
gx.press("a", after=20)
for _ in range(40):
    gx.tick(4)
    if "×" in "".join(gx.screen_text(0, r, 20) for r in range(18)):
        break
cap = gx.r8("wMaxItemQuantity")
shot("shop_quantity", "shop: how many (at most 49)")
check("the quantity is capped at 49", cap == 49, cap)
gx.press("a", after=20)                                         # the quantity (1): "AROM. MODESTE? / Cela fera 20000"
for _ in range(60):
    gx.tick(4)
    if "Cela fera" in box_text():
        break
shot("shop_confirm", "shop: confirmation")
money_before = gx.mem(gx.addr("wPlayerMoney")), gx.mem(gx.addr("wPlayerMoney") + 1), gx.mem(gx.addr("wPlayerMoney") + 2)
for _ in range(4):                                              # A: the price, OUI (the cursor starts on it), "Voila voila! Merci!"
    gx.press("a", after=30)
    if gx.r8("wNumBagItems") > 0:
        break
need(gx.r8("wNumBagItems") > 0, "the purchase")      # A through the price, OUI, the thanks
gx.tick(30)
money_after = gx.mem(gx.addr("wPlayerMoney")), gx.mem(gx.addr("wPlayerMoney") + 1), gx.mem(gx.addr("wPlayerMoney") + 2)
bcd = lambda t: int(f"{t[0]:02x}{t[1]:02x}{t[2]:02x}")
check("buying one takes 20 000 and puts the mint in the bag", bcd(money_before) - bcd(money_after) == 20000 and gx.bag_index("MINT_MODEST") is not None
      and gx.r8("wBagItems", 2 * gx.bag_index("MINT_MODEST") + 1) == 1, (money_before, money_after, gx.r8("wNumBagItems")))
for _ in range(10):
    gx.press("b", after=20)
gx.settle(stable=10)

# selling 99 mints at once pays 99 x 10 000 (the unit price is halved before the quantity loop; halving the
# total saturated at 999 999 and paid 499 999)
bag_clear()
gx.give_item("MINT_MODEST", 99)
for i in range(3):
    gx.w8("wPlayerMoney", 0, i)
gx.walk_to(9, 4)
gx.press("up")
n_menu = gx.hits[MENU]
gx.press("a", after=20)
need(gx.until(lambda: gx.hits[MENU] > n_menu, "a", max_frames=900), "no mart menu for the sale")
gx.press("down", after=10)                                      # SELL
gx.press("a", after=20)
need(gx.until_called(LIST, None, max_frames=900), "no bag list")
gx.tick(20)
q = gx.hits["DisplayChooseQuantityMenu"]
gx.press("a", after=20)                                         # the mint
need(gx.until(lambda: gx.hits["DisplayChooseQuantityMenu"] > q, None, max_frames=600), "no quantity menu")
gx.tick(20)
gx.press("down", after=20)                                      # 1 wraps to the bag quantity
shown = bcd(tuple(gx.mem(gx.addr("hMoney") + i) for i in range(3)))
qty = gx.r8("wItemQuantity")
shot("sell_99", "shop: selling 99 mints")
for _ in range(8):
    gx.press("a", after=30)
    if gx.bag_index("MINT_MODEST") is None:
        break
gx.tick(30)
got = bcd(tuple(gx.mem(gx.addr("wPlayerMoney") + i) for i in range(3)))
check("selling 99 mints: the box shows 990 000 and the money gains 990 000", qty == 99 and shown == 990000 and got == 990000, (qty, shown, got))

make_sheets()
gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
