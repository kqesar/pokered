"""B9.7: page 3 "INFOS" of the status screen (docs/status-page3.md, docs/batch9-plan.md D10 and "Capture ball").

  unit        every ability a Pokémon can show (names and descriptions read from the ROM tables, for the slot of a
              species that has it) is drawn by StatusPage3Ability into a cleared tile map: label (normal / hidden),
              name, 3 description lines, the note of the GEN 1 rules, the frame intact (columns 0 and 19, rows 10 and
              17), row 13 empty and not one cell written outside the box rows; both rule sets; no ability (species 0 and
              $FF, any slot): "---" and no note
  screens     through the real UI (START > POKéMON > STATS > A > A): no item / an item, each ball, a ball code past the
              table, the high nibble of the ball byte, an item the game does not have, the derived / hidden slot,
              the GEN 1 line, the longest item name, the longest ability name and description, a battle, a box Pokémon,
              the shiny star and the gender mark of pages 1 and 2;
              B on page 2 does not open page 3; an egg has no page 3
Captures and the contact sheet go to ~/Images/pokemon-gx-tests/b97/ (the sheet: b97_review_sheet.png)."""
import re
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from PIL import Image, ImageDraw
from harness import GX, REPO, _parse_sym
from check_text import width

gx = GX("b97_page3", video=False, feature="b97")
gx.boot_debug()
gx.encounters = False
C = gx.const
MENU, WAIT, PAGE2 = "HandleMenuInput", "StatusScreenWaitForButton", "StatusScreen2"
PAGE3 = "StatusPage3Name"        # the first call of page 3 (the hook enters StatusScreenPage3Hook by a ret)
gx.watch(MENU, WAIT, PAGE2, PAGE3, "EggStatusScreen")
ok = True
shots = []


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def shot(label, caption):
    shots.append((caption, gx.snap(label)))


# ---------------------------------------------------------------- the ROM tables
ROM = (REPO / "pokered_debug.gbc").read_bytes()
SYM = _parse_sym(REPO / "pokered_debug.sym")


def rom(label, size):
    bank, addr = SYM[label]
    off = addr if bank == 0 else bank * 0x4000 + (addr - 0x4000)
    return ROM[off:off + size]


DEC = {}
for line in open(REPO / "constants/charmap.asm", encoding="utf-8"):
    m = re.match(r'\s*charmap "([^"<]+)",\s*\$([0-9a-f]{2})\s', line)
    if m and ord(m.group(1)[0]) < 0x3000:
        DEC[int(m.group(2), 16)] = m.group(1)


def decode(bs):
    out = []
    for b in bs:
        if b == 0x50:
            break
        out.append(DEC[b])
    return "".join(out)


NUM_ABILITIES = C("NUM_ABILITIES")
LAST_ACTIVE = C("ABILITY_LAST_ACTIVE")
NUM_INDEXES = C("NUM_POKEMON_INDEXES")
NAME_LEN, LINE_LEN, DESC_LEN = C("ABILITY_NAME_LENGTH"), C("ABILITY_DESC_LINE_LENGTH"), C("ABILITY_DESC_LENGTH")
raw_names = rom("AbilityNames", NUM_ABILITIES * NAME_LEN)
raw_desc = rom("AbilityDescriptions", NUM_ABILITIES * DESC_LEN)
ANAME = {a: decode(raw_names[(a - 1) * NAME_LEN:a * NAME_LEN]) for a in range(1, NUM_ABILITIES + 1)}
ADESC = {a: [decode(raw_desc[(a - 1) * DESC_LEN + k * LINE_LEN:(a - 1) * DESC_LEN + (k + 1) * LINE_LEN]) for k in range(3)]
         for a in range(1, NUM_ABILITIES + 1)}
# One row per species id: the Kanto indexes, the egg, then the species of 256+ (the 94 Johto ones and the 3 debug test species, Lot 13a: FIRST_NEW_SPECIES + k,
# their rows follow the egg's in MonAbilities)
NUM_SLOTS, EGG_ID, FIRST_NEW = C("NUM_SPECIES_SLOTS"), C("EGG"), C("FIRST_NEW_SPECIES")
table = rom("MonAbilities", NUM_SLOTS * 3)
ROWS = {(i + 1 if i < EGG_ID else FIRST_NEW + i - EGG_ID): tuple(table[i * 3:i * 3 + 3]) for i in range(NUM_SLOTS)}
ITEM_NAMES = {}                                       # ItemNames: names ended by "@", item 1 first
raw_items = rom("ItemNames", 3000)
pos = 0
for item in range(1, C("NUM_ITEMS") + 1):
    end = raw_items.index(0x50, pos)
    ITEM_NAMES[item] = decode(raw_items[pos:end])
    pos = end + 1
BALL_NAMES = ["POKé BALL", "SUPER BALL", "HYPER BALL", "MASTER BALL", "SAFARI BALL"]
MEWTWO = C("MEWTWO")
MON_NATURE, MON_ITEM, MON_BALL = C("MON_NATURE", "MON_ITEM", "MON_BALL")
SLOT_SHIFT = C("ABILITY_SLOT_SHIFT")
BIT_GEN1 = C("BIT_GEN1_BATTLE_RULES")
NUM_ITEMS = C("NUM_ITEMS")
check("tables read back", len(ANAME) == NUM_ABILITIES and ITEM_NAMES[C("LEFTOVERS")] == "RESTES" and
      ITEM_NAMES[C("POKE_BALL")] == "POKé BALL", (NUM_ABILITIES, LAST_ACTIVE, ITEM_NAMES[C("LEFTOVERS")]))


def ability_of(species, slot, dv_odd=False):
    """The ability of the table for a slot (1, 2, 3 = hidden), with the fallbacks of GetSpeciesAbility."""
    a1, a2, hid = ROWS[species]
    a = {1: a1, 2: a2, 3: hid}[slot]
    return a if a and a <= LAST_ACTIVE else a1


def wtext(col, row, n):
    return gx.screen_text(col, row, n)


def wtiles(col, row, n):
    return [gx.tile(col + i, row) for i in range(n)]


# ---------------------------------------------------------------- unit: every ability through StatusPage3Ability
SPACE = 0x7F
BORDER_V, BORDER_H = 0x7C, 0x7A


def clear_map():
    base = gx.addr("wTileMap")
    for i in range(20 * 18):
        gx.set_mem(base + i, SPACE)


def set_loaded(species, nature_byte, item=0, ball=0, dvs=(0x98, 0x88), otid=(0x12, 0x34)):
    gx.w8("wLoadedMonSpecies", species & 0xFF)
    gx.w8("wLoadedMon", species >> 8, C("MON_SPECIES_HI"))  # (the species word of a species of 256+, byte 26 of the struct)
    gx.w8("wLoadedMonNature", nature_byte)
    gx.w8("wLoadedMonItem", item)
    gx.w8("wLoadedMonBall", ball)
    gx.w8("wLoadedMonDVs", dvs[0])
    gx.w8("wLoadedMonDVs", dvs[1], 1)
    gx.w8("wLoadedMonOTID", otid[0])
    gx.w8("wLoadedMonOTID", otid[1], 1)


def set_gen1(on):
    gx.set_bit("wOptions2", BIT_GEN1, on)


def border_failures(note_row_free):
    """The frame of the box: corners, sides on rows 11-16, edges on rows 10 and 17, row 13 and row 8 empty."""
    bad = []
    t = lambda c, r: gx.tile(c, r)
    if not (t(0, 10) != SPACE and t(19, 10) != SPACE and t(0, 17) != SPACE and t(19, 17) != SPACE):
        bad.append("corner")
    for r in range(11, 17):
        if t(0, r) != BORDER_V or t(19, r) != BORDER_V:
            bad.append(("side", r))
    if any(t(c, 10) == SPACE or t(c, 17) == SPACE for c in range(20)):
        bad.append("top or bottom edge")
    if any(x != SPACE for x in wtiles(1, 13, 18)):                    # the separator under the name and the note
        bad.append(("row", 13))
    if any(x != SPACE for x in wtiles(0, 8, 20)):
        bad.append(("row", 8))
    return bad


combos = {}                                           # ability -> (species, slot) that shows it
for sp in sorted(ROWS):
    for slot in (1, 2, 3):
        a = ability_of(sp, slot)
        if a and ROWS[sp][slot - 1] == a and a not in combos:
            combos[a] = (sp, slot)
# B9.12: the screen shows the effective ability: every built one, and the abilities 1 of later stages (inert until their step,
# FEUILLE GARDE of PHYLLALI among them: the longest name of the 127)
SLOT_ABILITIES = {x for r in ROWS.values() for x in r if x}
MEGA_ONLY = {x for x in rom("MegaAbilities", C("NUM_MEGA_FORMS")) if 0 < x <= LAST_ACTIVE and x not in SLOT_ABILITIES}
# B9.10: the Mega-only abilities (no species has them in a slot) are shown on the Mega form, not through a species slot
reachable = sorted((set(range(1, LAST_ACTIVE + 1)) - MEGA_ONLY) | {r[0] for r in ROWS.values() if r[0]})
check("unit: every active ability (and every ability 1) is the ability of a species slot", all(a in combos for a in reachable),
      [a for a in reachable if a not in combos])
FEUILLE_GARDE = C("ABILITY_LEAF_GUARD")
check("unit: no name of the 127 is over 13 tiles, FEUILLE GARDE (the longest new one) has 13 and PHYLLALI shows it as ability 1",
      max(len(n) for n in ANAME.values()) == 13 and ANAME[FEUILLE_GARDE] == "FEUILLE GARDE" and FEUILLE_GARDE in reachable
      and ROWS[C("LEAFEON")][0] == FEUILLE_GARDE, [n for n in ANAME.values() if len(n) == 13])
longest_name = max(ANAME[a] for a in reachable if len(ANAME[a]) == max(len(ANAME[x]) for x in reachable))
widest = max(reachable, key=lambda a: max(width(l) for l in ADESC[a]))
check("unit: the longest ability name has 13 tiles, the widest description line 18",
      max(len(ANAME[a]) for a in reachable) <= 13 and max(width(l) for a in reachable for l in ADESC[a]) <= 18,
      (longest_name, ADESC[widest]))

failures = []
for gen1 in (False, True):
    set_gen1(gen1)
    for a in reachable:
        sp, slot = combos[a]
        clear_map()
        set_loaded(sp, 0x80 | slot << SLOT_SHIFT)
        gx.call("StatusPage3Ability")
        hidden = slot == 3 and ROWS[sp][2] == a
        want_label = "TALENT CACHE/" if hidden else "TALENT/"
        got = [wtext(1, 9, 13).strip(), wtext(1, 11, 18).rstrip(), wtext(1, 12, 18).rstrip(),
               [wtext(1, 14 + k, 18).rstrip() for k in range(3)]]
        want = [want_label, ANAME[a], "(Actif en MODERNE)" if gen1 else "", ADESC[a]]
        if got != want:
            failures.append((a, ANAME[a], got, want))
        bad = border_failures(gen1)
        if bad:
            failures.append((a, ANAME[a], bad))
        # nothing written left of the label, right of the text, or above row 9
        if any(x != SPACE for r in range(0, 9) for x in wtiles(0, r, 20)):
            failures.append((a, ANAME[a], "text above the box"))
        if any(x != SPACE for x in wtiles(0, 9, 1)) or any(x != SPACE for x in wtiles(14, 9, 6)):
            failures.append((a, ANAME[a], "label row"))
    check(f"unit: {len(reachable)} abilities, {'GEN 1' if gen1 else 'MODERN'} rules: label, name, note, description, frame",
          not failures, failures[:2])
set_gen1(False)

# no ability (a struct without species, a species past the table), any slot, both rule sets: "---", a plain label,
# no description, no GEN 1 note, frame intact
none_ok = True
for gen1 in (False, True):
    set_gen1(gen1)
    for sp0 in (0, 0xFF, NUM_INDEXES + 1):
        for slot0 in (0, 1, 2, 3):
            clear_map()
            set_loaded(sp0, 0x80 | slot0 << SLOT_SHIFT)
            gx.call("StatusPage3Ability")
            good = (wtext(1, 9, 13).strip() == "TALENT/" and wtext(1, 11, 18).strip() == "---"
                    and all(wtext(1, r, 18).strip() == "" for r in (12, 13, 14, 15, 16)) and not border_failures(gen1))
            if not good:
                none_ok = False
                print("  no ability:", sp0, slot0, gen1, wtext(1, 9, 13), wtext(1, 11, 18), wtext(1, 12, 18))
check("unit: species 0, $ff and past the table, slots 0-3, both rule sets: TALENT/ + ---, no note, no description",
      none_ok)
set_gen1(False)
sp = next(i for i, r in ROWS.items() if r[0] and not r[2])           # a species without hidden ability
clear_map()
set_loaded(sp, 0x80 | 3 << SLOT_SHIFT)
gx.call("StatusPage3Ability")
check("unit: hidden slot of a species without one: ability 1, no HIDDEN label",
      wtext(1, 9, 13).strip() == "TALENT/" and wtext(1, 11, 18).strip() == ANAME[ROWS[sp][0]], wtext(1, 9, 13))
sp1 = next(i for i, r in ROWS.items() if r[0] and not r[1])          # a species without ability 2
clear_map()
set_loaded(sp1, 0x80 | 2 << SLOT_SHIFT)
gx.call("StatusPage3Ability")
check("unit: slot 2 of a species without one: ability 1", wtext(1, 11, 18).strip() == ANAME[ROWS[sp1][0]])
# derived slot 0: ability 2 when the species has one and DV1 ^ DV2 ^ ID high ^ ID low is odd
sp2 = next(i for i, r in ROWS.items() if r[0] and r[1])
for dvs, otid, odd in (((0x00, 0x00), (0, 0), False), ((0x10, 0x00), (0, 0), True), ((0x11, 0x10), (0x0F, 0x00), False)):
    clear_map()
    set_loaded(sp2, 0x80, dvs=dvs, otid=otid)
    gx.call("StatusPage3Ability")
    want = ROWS[sp2][1] if (dvs[0] ^ dvs[1] ^ otid[0] ^ otid[1]) & 1 else ROWS[sp2][0]
    want = want if want <= LAST_ACTIVE else ROWS[sp2][0]
    check(f"unit: derived slot, DVs {dvs[0]:02x}{dvs[1]:02x}: {'ability 2' if odd else 'ability 1'}",
          wtext(1, 11, 18).strip() == ANAME[want], (wtext(1, 11, 18), ANAME[want]))

# ---------------------------------------------------------------- unit: the ball and the item routines
LONGEST_ITEM = max((i for i in ITEM_NAMES), key=lambda i: len(ITEM_NAMES[i]))
for code in range(16):
    for hi in (0x00, 0xF0):
        clear_map()
        set_loaded(MEWTWO, 0x80, ball=code | hi)
        gx.call("StatusPage3Ball")
        want = BALL_NAMES[code & 15] if (code & 15) < 5 else "POKé BALL"
        got = wtext(9, 4, 11).strip()
        if got != want or wtext(9, 3, 5) != "BALL/":
            check(f"unit: ball byte ${code | hi:02x}", False, (got, want))
            break
else:
    check("unit: ball bytes $00-$0f and $f0-$ff: the 5 balls, a POKé BALL past the table, the high nibble ignored", True)
ball_ok = True
for item in list(range(0, NUM_ITEMS + 1)) + [NUM_ITEMS + 1, 0xA2, 0xB0, 0xC4, 0xFF]:
    clear_map()
    set_loaded(MEWTWO, 0x80, item=item)
    gx.call("StatusPage3Item")
    want = ITEM_NAMES[item] if 1 <= item <= NUM_ITEMS else "---"
    got = wtext(7, 7, 13).strip()
    if got != want or wtext(1, 7, 6) != "OBJET/" or any(x != SPACE for x in wtiles(0, 7, 1)):
        ball_ok = False
        check(f"unit: item ${item:02x}", False, (got, want))
        break
check(f"unit: every item number 0-${NUM_ITEMS:02x} shows its name, others ($a2, $b0, $c4, $ff) ---; the longest "
      f"({ITEM_NAMES[LONGEST_ITEM]}) ends on column 19", ball_ok and len(ITEM_NAMES[LONGEST_ITEM]) <= 13)


# ---------------------------------------------------------------- through the UI
def set_mon(item=0, ball=0, slot=0, nature=10, species=None, dvs=None):
    base = gx.mon_addr(0)
    gx.set_mem(base + MON_ITEM, item)
    gx.set_mem(base + MON_BALL, ball)
    gx.set_mem(base + MON_NATURE, 0x80 | slot << SLOT_SHIFT | nature)
    if dvs:
        gx.w8("wPartyMon1DVs", dvs[0])
        gx.w8("wPartyMon1DVs", dvs[1], 1)


def open_page3(extra=60):
    gx.start_menu("POKéMON")
    gx.until_called(MENU, None)
    gx.tick(30)
    gx.menu_select(0)
    gx.press("a")
    gx.until_called(MENU, None)
    gx.press("a")                                   # STATS
    assert gx.until_called(WAIT, None), "no status screen"
    gx.tick(30)
    n2, n3 = gx.hits[PAGE2], gx.hits[PAGE3]
    gx.press("a", after=60)                         # page 2
    assert gx.hits[PAGE2] > n2 and gx.hits[PAGE3] == n3, "page 2 not alone"
    gx.press("a", after=extra + 30)                 # page 3
    assert gx.hits[PAGE3] == n3 + 1, "no page 3"


def close_all():
    gx.press("b", after=40)
    gx.settle()


def rows(a=0, b=18):
    return [wtext(0, r, 20) for r in range(a, b)]


def expect_page(label, caption, item, ball, ability, hidden, gen1=False):
    t = rows()
    name = ITEM_NAMES.get(item, "---") if 1 <= item <= NUM_ITEMS else "---"
    ballname = BALL_NAMES[ball & 15] if (ball & 15) < 5 else "POKé BALL"
    got_name = t[1][9:].strip()
    ok_rows = (got_name == "MEWTWO" and t[3][9:].strip() == "BALL/" and t[4][9:].strip() == ballname
               and t[7][1:].rstrip() == "OBJET/" + name.ljust(13)[:13].rstrip()
               and t[9][1:].strip() == ("TALENT CACHE/" if hidden else "TALENT/")
               and t[11][1:19].strip() == ANAME[ability]
               and [t[14 + k][1:19].rstrip() for k in range(3)] == ADESC[ability]
               and t[12][1:19].strip() == ("(Actif en MODERNE)" if gen1 else "")
               and t[13][1:19].strip() == "")
    check(f"{label}: {caption}", ok_rows, [t[i] for i in (1, 3, 4, 7, 9, 11, 12, 13)])
    check(f"{label}: frame and margins", not border_failures(gen1) and all(x == SPACE for x in wtiles(0, 8, 20))
          and all(x == SPACE for x in wtiles(8, 5, 12)) and all(x == SPACE for x in wtiles(8, 6, 12)),
          border_failures(gen1))
    shot(label, caption)


mew = ROWS[MEWTWO]
print("Mewtwo abilities:", [ANAME.get(a, "-") for a in mew])

# 1. an old Pokémon: no item, POKé BALL, the derived slot
set_mon(0, 0, 0, dvs=(0x9E, 0x57))
open_page3()
odd = (0x9E ^ 0x57 ^ gx.r8("wPartyMon1OTID") ^ gx.r8("wPartyMon1OTID", 1)) & 1
a_old = mew[1] if odd and mew[1] and mew[1] <= LAST_ACTIVE else mew[0]
expect_page("01_old", "old Pokemon: no item, POKe BALL, derived ability", 0, 0, a_old, False)
close_all()

# 2-5. the balls, an item each, slot 1 / 2 / hidden
cases = [("02_super", 1, C("LEFTOVERS"), 1), ("03_hyper", 2, C("SOOTHE_BELL"), 2), ("04_master", 3, C("BERRY"), 3),
         ("05_safari", 4, C("POTION"), 1)]
for label, ball, item, slot in cases:
    set_mon(item, ball, slot)
    open_page3()
    a = ability_of(MEWTWO, slot)
    expect_page(label, f"{BALL_NAMES[ball]}, {ITEM_NAMES[item]}, slot {slot}", item, ball, a, slot == 3 and mew[2] == a)
    close_all()

# 6. a ball code past the table, with the reserved nibble set
set_mon(C("SOOTHE_BELL"), 0xA7, 1)
open_page3()
expect_page("06_code7", "ball byte $a7 (code 7 + reserved nibble): POKe BALL", C("SOOTHE_BELL"), 0xA7, ability_of(MEWTWO, 1), False)
close_all()
set_mon(C("SOOTHE_BELL"), 0xF3, 1)
open_page3()
expect_page("06b_nibble", "ball byte $f3: reserved nibble ignored, MASTER BALL", C("SOOTHE_BELL"), 0xF3, ability_of(MEWTWO, 1), False)
close_all()

# 7. an item the game does not have
set_mon(0xB0, 2, 1)
open_page3()
expect_page("07_bad_item", "item $b0 (a floor): ---", 0xB0, 2, ability_of(MEWTWO, 1), False)
close_all()

# 8. the longest item name
set_mon(LONGEST_ITEM, 1, 2)
open_page3()
expect_page("08_longest_item", f"longest item name: {ITEM_NAMES[LONGEST_ITEM]}", LONGEST_ITEM, 1, ability_of(MEWTWO, 2), False)
check("longest item reaches column 19", wtext(7, 7, 13).rstrip() == ITEM_NAMES[LONGEST_ITEM] and
      gx.tile(19, 7) != SPACE if len(ITEM_NAMES[LONGEST_ITEM]) == 13 else True)
close_all()

# 9. GEN 1 rules
set_gen1(True)
set_mon(C("LEFTOVERS"), 4, 3)
open_page3()
expect_page("09_gen1", "GEN 1 rules: Actif en MODERNE.", C("LEFTOVERS"), 4, ability_of(MEWTWO, 3), mew[2] == ability_of(MEWTWO, 3), gen1=True)
close_all()
set_gen1(False)

# 10. the longest ability name and the widest description, shown through a real screen: the species that has it
for tag, a in (("10_longest_name", max(reachable, key=lambda x: len(ANAME[x]))), ("11_widest_desc", widest),
               ("12_feuille_garde", FEUILLE_GARDE)):
    sp, slot = combos[a]
    gx.w8("wPartyMon1Species", sp)
    gx.w8("wPartySpecies", sp)
    gx.w8("wCurPartySpecies", sp)
    set_mon(C("LEFTOVERS"), 3, slot)
    gx.w8("wPartyMon1Species", sp)
    open_page3()
    t = rows()
    shown = (t[11][1:-1].strip() == ANAME[a] and [t[14 + k][1:-1].rstrip() for k in range(3)] == ADESC[a]  # "l'" is one tile, two characters
             and not border_failures(False))
    check(f"{tag}: {ANAME[a]} ({width(max(ADESC[a], key=width))} tiles), frame intact", shown, [t[11], t[14], t[15], t[16]])
    shot(tag, f"{ {'10': 'longest name', '11': 'widest description', '12': 'longest new name'}[tag[:2]] }: {ANAME[a]}")
    close_all()
gx.w8("wPartyMon1Species", MEWTWO)
gx.w8("wPartySpecies", MEWTWO)

# 11b. the top-right marks of pages 1 and 2 (gender at (18,0), shiny star at (19,0)) are on page 3 too
PIKACHU = C("PIKACHU")
for tag, dvs, want_marks in (("16_marks_shiny_f", (0x2A, 0xAA), "♀★"), ("16b_marks_shiny_m", (0xAA, 0xAA), "♂★"),
                             ("16c_marks_plain_f", (0x2B, 0x2A), "♀ "), ("16d_marks_plain_m", (0x97, 0xC7), "♂ ")):
    gx.w8("wPartyMon1Species", PIKACHU)
    gx.w8("wPartySpecies", PIKACHU)
    set_mon(C("LEFTOVERS"), 1, 1, dvs=dvs)
    gx.w8("wPartyMon1Species", PIKACHU)
    open_page3()
    t = rows()
    got_marks = wtext(18, 0, 2)
    check(f"{tag}: marks on page 3 ({want_marks!r}), name, row 0 otherwise empty", got_marks == want_marks
          and t[1][9:].strip() == "PIKACHU" and wtext(9, 0, 9).strip() == "" and not border_failures(False),
          (got_marks, t[0], t[1]))
    shot(tag, "page 3 marks: PIKACHU " + ("female" if "♀" in want_marks else "male") + (", shiny" if "★" in want_marks else ""))
    close_all()
gx.w8("wPartyMon1Species", MEWTWO)
gx.w8("wPartySpecies", MEWTWO)
set_mon(0, 0, 0, dvs=(0x9E, 0x57))

# 12. B on page 2 does not open page 3; B on page 3 leaves
set_mon(C("LEFTOVERS"), 1, 1)
gx.start_menu("POKéMON")
gx.until_called(MENU, None)
gx.tick(30)
gx.menu_select(0)
gx.press("a")
gx.until_called(MENU, None)
gx.press("a")
assert gx.until_called(WAIT, None)
gx.tick(30)
n3 = gx.hits[PAGE3]
gx.press("a", after=60)
check("page 2 shown", "PTS EXP." in " ".join(rows()), rows(2, 4))
gx.press("b", after=60)
check("B on page 2: no page 3", gx.hits[PAGE3] == n3, gx.hits[PAGE3])
gx.settle()
open_page3()
gx.press("b", after=60)
check("B on page 3 leaves the screen", "OBJET" not in " ".join(rows()), rows(7, 9))
gx.settle()
check("back on the map after page 3", gx.r8("wIsInBattle") == 0 and gx.r8("wCurMap") == 0)

# 13. a battle
set_mon(C("SOOTHE_BELL"), 2, 1)
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.w8("wCurEnemyLevel", 20)
gx.w8("wCurOpponent", C("RATTATA"))
gx.encounters = True
assert gx.battle_menu()
gx.press("right", after=10)                           # PKMN
gx.press("a")
gx.until_called(MENU, None)
gx.tick(20)
gx.press("a")                                         # Mewtwo
gx.until_called(MENU, None)
gx.press("down", after=10)                            # STATS
gx.press("a")
assert gx.until_called(WAIT, None), "no status screen from the battle"
gx.tick(40)
n3 = gx.hits[PAGE3]
gx.press("a", after=60)
gx.press("a", after=100)
check("battle: page 3 reached", gx.hits[PAGE3] == n3 + 1)
expect_page("13_battle", "from a battle (POKeMON > STATS)", C("SOOTHE_BELL"), 2, ability_of(MEWTWO, 1), False)
gx.press("b", after=40)
gx.press("b")
gx.until_called(MENU, None)
gx.tick(20)
gx.press("b")
gx.until_called(MENU, None)
gx.tick(30)
check("battle screen back after page 3", gx.in_battle() and "ATTAQ" in gx.screen_text(0, 14, 20) + gx.screen_text(0, 16, 20))
gx.run_away()
gx.settle()
gx.encounters = False

# 14. a box Pokémon, through the PC (deposit, then RETIRER > STATS, A, A)
def say(until, presses=400):
    """Press A through the texts until a line of the text box contains `until`."""
    seen = []
    for k in range(presses):
        gx.tick()
        for y in (14, 16):
            line = gx.screen_text(1, y, 18).strip()
            if line and line not in seen:
                seen.append(line)
        if k % 40 == 39:
            gx.press("a", after=0)
        if any(until in l for l in seen):
            break
    return " ".join(seen)


set_mon(C("SOOTHE_BELL"), 4, 2, nature=15)
gx.set_event("EVENT_GOT_BOX_LINK", True)
gx.start_menu("PC")
gx.until_called(MENU, None, max_frames=900)
gx.tick(20)
gx.press("a", after=30)
gx.a_until(lambda: gx.on_screen("STOCKER"), 20, gap=40)
gx.tick(20)
gx.menu_select(1)                                      # STOCKER: Mewtwo goes into the box
gx.press("a", after=1)
gx.until_called(MENU, None, max_frames=300)
gx.tick(20)
gx.menu_select(0)
gx.press("a", after=1)
gx.until_called(MENU, None, max_frames=300)
gx.tick(20)
gx.press("a", after=1)
say("stocké")
gx.tick(60)
boxed = gx.struct33(0, "box")
check("PC: Mewtwo is in the box with its item, ball and slot", gx.r8("wBoxCount") == 1 and boxed[MON_ITEM] == C("SOOTHE_BELL")
      and boxed[MON_BALL] == 4 and boxed[MON_NATURE] >> SLOT_SHIFT & 3 == 2, (gx.r8("wBoxCount"), boxed[MON_ITEM], boxed[MON_BALL]))
for _ in range(3):                                     # back to the PC menu
    if gx.on_screen("RETIRER") and gx.on_screen("Que faire"):
        break
    gx.press("b", after=40)
gx.tick(30)
gx.menu_select(0)                                      # RETIRER
gx.press("a", after=1)
gx.until_called(MENU, None, max_frames=300)
gx.tick(30)
gx.menu_select(0)
gx.press("a", after=1)
gx.until_called(MENU, None, max_frames=300)
gx.tick(10)
gx.press("down", after=6)                              # STATS
gx.press("a")
assert gx.until_called(WAIT, None, max_frames=300), "no status screen from the PC"
gx.tick(40)
n3 = gx.hits[PAGE3]
gx.press("a", after=60)
gx.press("a", after=100)
check("box Pokemon: page 3 reached", gx.hits[PAGE3] == n3 + 1)
t = rows()
check("box Pokemon: SAFARI BALL, GRELOT ZEN, its ability",
      t[4][9:].strip() == "SAFARI BALL" and t[7][1:].rstrip() == "OBJET/GRELOT ZEN"
      and t[11][1:19].strip() == ANAME[ability_of(MEWTWO, 2)] and not border_failures(False), [t[4], t[7], t[11]])
shot("14_box", "a PC box Pokemon: SAFARI BALL, GRELOT ZEN")
gx.press("b", after=40)
gx.press("b", after=40)
gx.settle()

# 15. an egg: its own page, no page 3
gx.make_egg(1, cycles=30, species="EEVEE")
gx.start_menu("POKéMON")
gx.until_called(MENU, None)
gx.tick(30)
gx.menu_select(1)
gx.press("a")
gx.until_called(MENU, None)
n3 = gx.hits[PAGE3]
gx.press("a")
check("egg: its own screen", gx.until_called("EggStatusScreen", None, max_frames=300))
gx.tick(60)
t = rows()
check("egg: no OBJET / BALL / TALENT", not any(w in " ".join(t) for w in ("OBJET", "BALL", "TALENT")), t[7:12])
shot("15_egg", "an egg: its own page (no page 3)")
gx.press("a", after=60)
check("egg: A closes the page, page 3 never opens", gx.hits[PAGE3] == n3 and "OEUF" not in wtext(9, 1, 11), gx.hits[PAGE3])
gx.settle()

# ---------------------------------------------------------------- the contact sheet
cols = 3
w, h = 480, 432                                        # 160 x 144 at x3, nearest
n_rows = (len(shots) + cols - 1) // cols
sheet = Image.new("RGB", (cols * (w + 12) + 12, n_rows * (h + 32) + 12), (30, 30, 38))
d = ImageDraw.Draw(sheet)
for k, (caption, path) in enumerate(shots):
    im = Image.open(path).convert("RGB").crop((0, 0, w, h))
    x, y = 12 + (k % cols) * (w + 12), 12 + (k // cols) * (h + 32)
    d.text((x, y + 2), caption, fill=(255, 224, 140))
    sheet.paste(im, (x, y + 20))
sheet_path = gx.out_dir / "b97_review_sheet.png"
sheet.save(sheet_path)
print("review sheet:", sheet_path)

gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
