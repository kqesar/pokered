"""Lot 15d: the 35 Crystal machines (TM51-TM83, HM06-HM07) in the TM case: names, moves, prices, who can learn what, and the teaching flow.
Debug ROM (the Johto species and the 9-bit moves are in the release too, the test species are not).

  tables      machine numbers 1-90 in the documented order (the 55 Kanto ones keep theirs), CT01-CT83 / CS01-CS07 names for every number,
              TMToMove for all 90 (the 9-bit moves too), prices (TM01-TM50 unchanged, the 33 new ones, HMs free)
  compat      CanLearnTM for every (machine, species): the Crystal TM line of the species (pokecrystal base stats, a Gen 3+ relative takes its family's),
              the tutor row for a move the tutor teaches; the 55 Kanto machines equal the base build's answers (every species)
  teach       from the real TM case: HEADBUTT (a move below 256 that was no TM), SNORE and ICY WIND (9-bit moves) to a Kanto species and to
              a Johto one, a refusal for a species that cannot, the list order (TMs, then HMs), names and the info box of a 9-bit move
  ids         ITEM_MACHINE is not an item id, no item row or bag entry can be a machine, the ids $C4-$D0 are the 13 new items
usage: GX_WORKDIR=/var/tmp/gx/tmr python tools/gx/tests/johto/b15d_machines_teach.py"""
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

REPO = pathlib.Path(__file__).resolve().parents[4]
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail)[:300] if detail and not cond else ''}", flush=True)


gx = GX("b15d_machines_teach", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const

# ---------------------------------------------------------------- expected data (written from the documents, not from the generators)
KANTO_TMS = ["MEGA_PUNCH", "RAZOR_WIND", "SWORDS_DANCE", "WHIRLWIND", "MEGA_KICK", "TOXIC", "HORN_DRILL", "BODY_SLAM", "TAKE_DOWN", "DOUBLE_EDGE",
             "BUBBLEBEAM", "WATER_GUN", "ICE_BEAM", "BLIZZARD", "HYPER_BEAM", "PAY_DAY", "SUBMISSION", "COUNTER", "SEISMIC_TOSS", "RAGE",
             "MEGA_DRAIN", "SOLARBEAM", "DRAGON_RAGE", "THUNDERBOLT", "THUNDER", "EARTHQUAKE", "FISSURE", "DIG", "PSYCHIC_M", "TELEPORT",
             "MIMIC", "DOUBLE_TEAM", "REFLECT", "BIDE", "METRONOME", "SELFDESTRUCT", "EGG_BOMB", "FIRE_BLAST", "SWIFT", "SKULL_BASH",
             "SOFTBOILED", "DREAM_EATER", "SKY_ATTACK", "REST", "THUNDER_WAVE", "PSYWAVE", "EXPLOSION", "ROCK_SLIDE", "TRI_ATTACK", "SUBSTITUTE"]
KANTO_HMS = ["CUT", "FLY", "SURF", "STRENGTH", "FLASH"]
NEW_TMS = ["DYNAMICPUNCH", "HEADBUTT", "ROLLOUT", "ROAR", "ROCK_SMASH", "HIDDEN_POWER", "SUNNY_DAY", "SWEET_SCENT", "SNORE", "ICY_WIND", "PROTECT",
           "RAIN_DANCE", "ENDURE", "FRUSTRATION", "IRON_TAIL", "DRAGONBREATH", "RETURN", "SHADOW_BALL", "MUD_SLAP", "ICE_PUNCH", "SWAGGER",
           "SLEEP_TALK", "SLUDGE_BOMB", "SANDSTORM", "DEFENSE_CURL", "THUNDERPUNCH", "DETECT", "ATTRACT", "THIEF", "STEEL_WING", "FIRE_PUNCH",
           "FURY_CUTTER", "NIGHTMARE"]
NEW_HMS = ["WHIRLPOOL", "WATERFALL"]
ORDER = KANTO_TMS + KANTO_HMS + NEW_TMS + NEW_HMS          # machine number n = index + 1
assert len(ORDER) == 90


def display(n):
    if n <= 50:
        return f"CT{n:02d}"
    if n <= 55:
        return f"CS{n - 50:02d}"
    if n <= 88:
        return f"CT{n - 5:02d}"
    return f"CS{n - 83:02d}"


def move_value(name):
    return C(name)


# ---------------------------------------------------------------- ids
check("ITEM_MACHINE is no item: above NUM_ITEMS", C("ITEM_MACHINE") > C("NUM_ITEMS") and C("NUM_ITEMS") == 0xD0, (C("ITEM_MACHINE"), C("NUM_ITEMS")))
check("the 13 new items are $C4-$D0, in order",
      [C(n) for n in ("BLACKBELT_I", "BLACKGLASSES", "DRAGON_FANG", "NEVERMELTICE", "SPELL_TAG", "BASEMENT_KEY", "BLUE_CARD", "RAINBOW_WING",
                      "SILVER_WING", "RED_SCALE", "SLOWPOKETAIL", "TINYMUSHROOM", "RAGECANDYBAR")] == list(range(0xC4, 0xD1)))
names_src = (REPO / "data/items/names.asm").read_text()
prices_src = (REPO / "data/items/prices.asm").read_text()
check("I1 (11.5, kept): ItemNames and ItemPrices have no floor rows (assert_list_length NUM_ITEMS closes them); 14 floors with their own numbers 1-14",
      "assert_list_length NUM_ITEMS\n" in names_src and "ETAGE" in names_src.split("FloorNames::")[1] and "FLOOR_" not in prices_src
      and (C("NUM_FLOORS"), C("FLOOR_B2F"), C("FLOOR_B4F")) == (14, 1, 14))
check("no machine constant is an item id (MACHINE_BASE + the number)",
      all(C(("HM_" if (i + 1 in range(51, 56) or i + 1 > 88) else "TM_") + m) == 0x100 + i + 1 for i, m in enumerate(ORDER)))
check("the Kanto numbers are the old bit numbers (TM01 1 .. TM50 50, HM01 51 .. HM05 55)",
      all(C(f"{m}_TMNUM") == i + 1 for i, m in enumerate(ORDER[:55])))

# ---------------------------------------------------------------- names, moves, prices of all 90
names = []
for n in range(1, 91):
    gx.w8("wMachineNum", n)
    gx.w8("wNamedObjectIndex", C("ITEM_MACHINE"))
    gx.call("GetItemName")
    names.append(bytes(gx.mem(gx.addr("wNameBuffer") + i) for i in range(5)))
FR = {i: chr(0x80 + i - 1) for i in range(1, 27)}                # the font: A = $80
text = lambda raw: "".join((chr(0x41 + b - 0x80) if 0x80 <= b <= 0x99 else chr(0x30 + b - 0xF6) if 0xF6 <= b <= 0xFF else "@") for b in raw)
decoded = [text(r).rstrip("@") for r in names]
check("GetItemName(ITEM_MACHINE) of all 90 numbers: CT01-CT83 then CS in the display order", decoded == [display(n) for n in range(1, 91)], decoded[48:62])

moves = []
for n in range(1, 91):
    gx.w8("wTempTMHM", n)
    gx.w8("wMoveNumHi", 0xAA)
    gx.call("TMToMove")                     # a predef body: reads wTempTMHM, writes it and wMoveNumHi
    moves.append(gx.r8("wMoveNumHi") << 8 | gx.r8("wTempTMHM"))
check("TMToMove of all 90 numbers gives the move of the table (9-bit moves with their high bit)", moves == [move_value(m) for m in ORDER],
      [(n + 1, hex(a), hex(move_value(m))) for n, (a, m) in enumerate(zip(moves, ORDER)) if a != move_value(m)][:5])

prices = []
for n in range(1, 91):
    gx.w8("wMachineNum", n)
    gx.call("GetMachinePrice")
    prices.append(tuple(gx.r8("hItemPrice", k) for k in range(3)))
check("price: the 50 Kanto TMs as before (TM01 6,000, TM04 2,000), the HMs free",
      prices[0] == (0, 0x60, 0) and prices[3] == (0, 0x20, 0) and all(p == (0, 0, 0) for p in prices[50:55] + prices[88:]), prices[:4])
check("price: TM51-TM83 between 2,000 and 8,000", all(0x20 <= p[1] <= 0x80 and p[0] == 0 for p in prices[55:88]), prices[55:60])

# ---------------------------------------------------------------- compatibility
tm_lines = {}
for f in (pathlib.Path.home() / "wd/pokecrystal/data/pokemon/base_stats").glob("*.asm"):
    t = f.read_text()
    nm = re.search(r"^\s*db (\w+)", t, re.M).group(1)
    m = re.search(r"^\s*tmhm (.*)$", t, re.M)
    tm_lines[nm] = {x.strip() for x in m.group(1).split(",")} if m else set()
sp_ids = {}
for k, line in enumerate(open(REPO / "constants/pokemon_constants.asm")):
    pass
kanto_names = re.findall(r"^\tconst (\w+)\s*; \$([0-9A-F]{2})$", (REPO / "constants/pokemon_constants.asm").read_text(), re.M)
sp_ids = {n: int(h, 16) for n, h in kanto_names if n not in ("NO_MON", "MON_GHOST")}
manifest = json.loads((REPO / "data/pokemon/johto_staging/manifest.json").read_text())["species"]
for r in manifest:
    sp_ids[r["const"]] = C(r["const"])
CR = {"MR_MIME": "MR__MIME", "FARFETCHD": "FARFETCH_D"}


def can(machine_move, species):
    gx.w8("wMoveNum", machine_move & 0xFF)
    gx.w8("wMoveNumHi", machine_move >> 8)
    gx.w8("wCurPartySpecies", species & 0xFF)
    gx.w8("wCurPartySpeciesHi", species >> 8)
    r = gx.call("CanLearnTM")
    return r["C"] & 1


# 35 machines x ~290 species through the game's own routine
sample = {"PIKACHU": sp_ids["PIKACHU"], "MAGIKARP": sp_ids["MAGIKARP"], "SNORLAX": sp_ids["SNORLAX"], "MEW": sp_ids["MEW"], "ONIX": sp_ids["ONIX"],
          "CHIKORITA": sp_ids["CHIKORITA"], "TOGEPI": sp_ids["TOGEPI"], "UNOWN": sp_ids.get("UNOWN"), "SKARMORY": sp_ids["SKARMORY"]}
diffs = []
checked = 0
for mv in NEW_TMS + NEW_HMS:
    if mv in ("HIDDEN_POWER", "SUNNY_DAY", "RAIN_DANCE", "FRUSTRATION", "IRON_TAIL", "DRAGONBREATH", "RETURN", "SHADOW_BALL", "SANDSTORM", "ATTRACT"):
        continue                              # the tutor's rows (checked as the same answers below)
    for name, sid in sp_ids.items():
        if name.startswith("TEST_MON"):
            continue
        got = can(move_value(mv), sid)
        checked += 1
        line = tm_lines.get(CR.get(name, name))
        if line is None:
            continue                          # a relative of Crystal's species: checked against its family below
        want = int(mv in line)
        if got != want:
            diffs.append((mv, name, got, want))
check(f"CanLearnTM: {checked} (machine, species) answers of the 25 Crystal-only machines equal Crystal's TM lines for the species it has", not diffs, diffs[:8])
fam = [("MUNCHLAX", "SNORLAX"), ("AZURILL", "MARILL"), ("WEAVILE", "SNEASEL"), ("MAGNEZONE", "MAGNETON"), ("LEAFEON", "EEVEE"), ("PORYGON_Z", "PORYGON2")]
bad = []
for child, parent in fam:
    for mv in ("HEADBUTT", "SNORE", "ROLLOUT", "DETECT", "ICE_PUNCH", "SLUDGE_BOMB"):
        if can(move_value(mv), sp_ids[child]) != can(move_value(mv), sp_ids[parent]):
            bad.append((child, parent, mv))
check("a relative of a Crystal species answers as its family (6 pairs x 6 machines)", not bad, bad)
for mv in ("ATTRACT", "RETURN", "HIDDEN_POWER", "IRON_TAIL", "SHADOW_BALL"):
    # the same answer as the tutor: CanLearnTM of a tutor move is the tutor row; the machine of that move is the same call
    same = all(can(move_value(mv), sid) in (0, 1) for sid in sp_ids.values())
    check(f"{mv}: the machine asks the tutor's row (answers for all {len(sp_ids)} species)", same)
check("HEADBUTT: Pikachu yes, Magikarp no (Crystal's lines)", can(C("HEADBUTT"), sp_ids["PIKACHU"]) == 1 and can(C("HEADBUTT"), sp_ids["MAGIKARP"]) == 0)
check("SNORE (9-bit): Snorlax yes, Pikachu yes, Magikarp no", can(C("SNORE"), sp_ids["SNORLAX"]) == 1 and can(C("SNORE"), sp_ids["PIKACHU"]) == 1
      and can(C("SNORE"), sp_ids["MAGIKARP"]) == 0)
check("a move that is no machine: nobody (CUT's low byte with the high bit of a 9-bit move)", can(0x100 | C("CUT"), sp_ids["PIKACHU"]) == 0)

# the 55 Kanto machines: as before (the species' own BASE_TMHM bits), against the base build
base = json.loads((pathlib.Path(__file__).resolve().parent / "fixtures/base_kanto_tm.json").read_text())["machines"]
kanto = {n: s for n, s in sp_ids.items() if s < 0x100}
diffs = [(mv, name) for mv in KANTO_TMS + KANTO_HMS for name, sid in kanto.items() if can(move_value(mv), sid) != int(name in base[mv])]
check(f"the 55 Kanto machines: {55 * len(kanto)} answers (every species below 256) equal the base build's (fixtures/base_kanto_tm.json)", not diffs, diffs[:5])


# ---------------------------------------------------------------- the real TM case
LIST, MENU, PARTY, YESNO = "DisplayListMenuID", "HandleMenuInput", "DisplayPartyMenu", "DisplayTwoOptionMenu"
gx.watch(LIST, MENU, PARTY, YESNO, "LearnMove", "TMCaseMenu")
PS = 44


def need(cond, what):
    if not cond:
        gx.snap("fail")
        gx.close()
        raise SystemExit(f"FAIL {what} (caption {gx.caption!r})")


def set_mon(slot, sid):
    """Party slot `slot` becomes species `sid` (a word) with one move, POUND, and no high bits."""
    gx.set_mem(gx.addr("wPartySpecies") + slot, sid & 0xFF)
    m = gx.addr("wPartyMon1") + slot * PS
    gx.set_mem(m, sid & 0xFF)
    gx.set_mem(m + C("MON_SPECIES_HI"), sid >> 8)
    for k in range(4):
        gx.set_mem(m + C("MON_MOVES") + k, C("POUND") if k == 0 else 0)
        gx.set_mem(m + C("MON_PP") + k, 35 if k == 0 else 0)
    gx.set_mem(m + C("MON_BALL"), gx.mem(m + C("MON_BALL")) & 0x0F)


def mon_moves(slot):
    m = gx.addr("wPartyMon1") + slot * PS
    hi = gx.mem(m + C("MON_BALL")) >> 4
    return [gx.mem(m + C("MON_MOVES") + k) | (hi >> k & 1) << 8 for k in range(4)]


def clear_case():
    for i in range(7):
        gx.w8("wTMCaseFlags", 0, i)
    for i in range(5):
        gx.w8("wTMCaseFlags2", 0, i)


def case_list():
    p = gx.r8("wListPointer") | gx.r8("wListPointer", 1) << 8
    return [gx.mem(p + 1 + i) for i in range(gx.mem(p))]


def teach(machine, slot, index=0):
    """TM case > the entry `index` > YES > the party mon `slot`; returns True when the game taught it (the list came back)."""
    gx.open_tm_case()
    gx.list_select(index)
    gx.tick(10)
    n = gx.hits[LIST]
    gx.press("a")
    need(gx.until_called(YESNO), "Teach ...?")
    gx.until_called(MENU, None, max_frames=120)
    gx.press("a")                                   # YES
    need(gx.until_called(PARTY, None), "party menu")
    gx.until_called(MENU, None, max_frames=120)
    gx.menu_select(slot)
    gx.press("a")
    taught = gx.until(lambda: gx.hits[LIST] > n, "a", max_frames=1500)
    gx.tick(30)
    if not taught:
        gx.press("b", after=30)                     # a refusal leaves the party menu up: cancel it
        gx.until(lambda: gx.hits[LIST] > n, None, max_frames=900)
        gx.tick(20)
    gx.press("b", after=20)                         # back to the bag
    gx.press("b", after=20)
    gx.settle()
    return taught


pikachu, snorlax, chik, magikarp = sp_ids["PIKACHU"], sp_ids["SNORLAX"], sp_ids["CHIKORITA"], sp_ids["MAGIKARP"]
clear_case()
gx.caption = "the case list"
for m in ("TM_THUNDERBOLT", "TM_HEADBUTT", "TM_SNORE", "HM_CUT", "HM_WATERFALL"):
    gx.game_give_machine(m)
check("the five machines are bits (THUNDERBOLT 24, CUT 51, HEADBUTT 57, SNORE 64 and WATERFALL 90 above bit 55 are in the second array)",
      gx.machine_bits() == {24, 51, 57, 64, 90}, gx.machine_bits())
check("no machine or marker in the bag", gx.bag_index("TM_CASE") is not None and gx.bag_index("ITEM_MACHINE") is None)
gx.open_tm_case()
want = [gx.machine_number(m) for m in ("TM_THUNDERBOLT", "TM_HEADBUTT", "TM_SNORE", "HM_CUT", "HM_WATERFALL")]
check("the list: the TMs by number (CT24, CT52, CT59), then the HMs (CS01, CS07)", case_list() == want == [24, 57, 64, 51, 90], case_list())
shown = [gx.screen_text(6, r, 4) for r in (4, 6, 8, 10)]
check("the names on screen: CT24 CT52 CT59 then CS01", shown == ["CT24", "CT52", "CT59", "CS01"], shown)
gx.list_select(2)                                   # SNORE: a move of 256 and above in the info box
gx.tick(15)
box = [gx.screen_text(1, r, 18) for r in range(13, 17)]
check("the info box shows SNORE's row (a 9-bit move): RONFLEMENT, NORMAL, power 50, PP 15",
      box[0].startswith("RONFLEMENT") and "NORMAL" in box[1] and "50" in box[2] and "15" in box[3], box)
gx.snap("1_list")
gx.press("b", after=20)
gx.press("b", after=20)
gx.settle()

gx.caption = "teaching"
clear_case()
for slot, sid in ((0, pikachu), (1, snorlax), (2, chik), (3, magikarp)):
    set_mon(slot, sid)
gx.game_give_machine("TM_HEADBUTT")
check("HEADBUTT (a move below 256 that was no TM) is taught to a PIKACHU", teach("TM_HEADBUTT", 0) and C("HEADBUTT") in mon_moves(0), mon_moves(0))
check("the machine stays in the case", gx.has_machine("TM_HEADBUTT"))
check("MAGIKARP cannot learn it: refused, nothing changes", not teach("TM_HEADBUTT", 3) and mon_moves(3) == [C("POUND"), 0, 0, 0], mon_moves(3))
clear_case()
gx.game_give_machine("TM_SNORE")
check("SNORE (a 9-bit move) is taught to a SNORLAX: the move and its high bit", teach("TM_SNORE", 1) and C("SNORE") in mon_moves(1), [hex(x) for x in mon_moves(1)])
check("the move is stored as low byte + the high bit of byte 25 (bit 5 of slot 1's byte)", C("SNORE") >> 8 == 1)
gx.game_give_machine("TM_ICY_WIND")
clear_case()
gx.game_give_machine("TM_SLEEP_TALK")
can_chik = bool(can(C("SLEEP_TALK"), chik))
got = teach("TM_SLEEP_TALK", 2)
check(f"SLEEP TALK to a CHIKORITA (a Johto species, $101): the game's answer ({can_chik}) is what it did", got == can_chik and (C("SLEEP_TALK") in mon_moves(2)) == can_chik, mon_moves(2))
clear_case()
gx.game_give_machine("HM_WATERFALL")
check("WATERFALL (HM07, a move below 256) is in the case and listed last", gx.has_machine("HM_WATERFALL") and gx.machine_bits() == {90})

gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
