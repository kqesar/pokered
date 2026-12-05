"""B9.12 second Move Tutor list: DANSE PLUIE, ZENITH, TEMPETESABLE, CHUTE NEIGE and ATTRACTION, taught by the 5th NPC of Mr.
Psychic's house (6, 1), for 1500 each.

  unit      compatibility of each move out of the species of the game (144 / 148 / 52 / 48 / 174 of the 193 PokeAPI species,
            read through CanLearnTutorMove: the species are picked by what the table says, not by name); price 1500; the
            five rows sit after HIDDEN_POWER and CanLearnTutorMove still answers for the older moves
  list 1    the first NPC still sells the 27 moves CRUNCH..HIDDEN_POWER
  list 2    5 entries $C1..$C5 ended by $ff, the info box of each (type, STATUS, PP) in both rule sets, a sheet of the five
  flow      a Pokémon that can learn DANSE PLUIE pays 1500 and gets it with 5 PP; one that cannot is refused and nothing is
            paid; the money is checked after each"""
import re
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from PIL import Image
from harness import GX
import happiness_tools as H

gx = GX("b912_tutor_list2")
gx.boot_debug()
gx.encounters = False
C = gx.const
GEN1 = C("BIT_GEN1_BATTLE_RULES")
YESNO, LIST, PARTY, MENU = "DisplayTwoOptionMenu", "DisplayListMenuID", "DisplayPartyMenu", "HandleMenuInput"
gx.watch(YESNO, LIST, PARTY, MENU)
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def need(cond, what):
    if not cond:
        gx.snap("fail")
        gx.close()
        raise SystemExit(f"FAIL {what} (caption {gx.caption!r})")


MOVE = {}
for line in open(gx.src / "constants/move_constants.asm"):
    m = re.match(r"\s*const (\w+)\s*; ([0-9a-f]{2})$", line)
    if m:
        MOVE[int(m.group(2), 16)] = m.group(1)
NEW = [("RAIN_DANCE", "DANSE PLUIE", 144, "EAU", 5), ("SUNNY_DAY", "ZENITH", 148, "FEU", 5),
       ("SANDSTORM", "TEMPETESABLE", 52, "ROCHE", 10), ("SNOWSCAPE", "CHUTE NEIGE", 48, "GLACE", 10),
       ("ATTRACT", "ATTRACTION", 174, "NORMAL", 15)]


def moves(n):
    return [MOVE.get(gx.r8("wPartyMon1Moves", n * H.PARTY_STRUCT + i), "-") for i in range(4)]


def money():
    return int("".join(f"{gx.r8('wPlayerMoney', i):02x}" for i in range(3)))


def wait(label, button="a", blind=False):
    need(gx.until_called(label, button, blind), f"{label} never opened")


def talk(cell, face):
    gx.walk_to(*cell)
    gx.press(face)
    gx.press("a", after=30)


# ---------------------------------------------------------------- unit: compatibility, prices
species = {i: n for i, n in gx.species.items() if n != "NO_MON" and not n.startswith(("MISSINGNO", "FOSSIL_", "MON_GHOST"))}
able = {}
for const, name, count, *_ in NEW:
    able[const] = set()
    for idx in species:
        gx.w8("wCurPartySpecies", idx)
        if gx.call("CanLearnTutorMove", {"A": C(const)})["C"]:
            able[const].add(idx)
    check(f"{name}: {count} species of {len(species)} can learn it", len(able[const]) == count, len(able[const]))
check("the five rows sit after HIDDEN_POWER: 32 rows, CanLearnTutorMove still right for the old moves",
      C("NUM_TUTOR_ROWS") == 32 and C("FIRST_TUTOR_MOVE_2") == C("HIDDEN_POWER") + 1, (C("NUM_TUTOR_ROWS"), C("FIRST_TUTOR_MOVE_2")))
gx.w8("wCurPartySpecies", C("KADABRA"))
check("RETURN is still learnable by Kadabra and MOONBLAST not by Mewtwo",
      gx.call("CanLearnTutorMove", {"A": C("RETURN")})["C"] == 1 and (gx.w8("wCurPartySpecies", C("MEWTWO")) or True)
      and gx.call("CanLearnTutorMove", {"A": C("MOONBLAST")})["C"] == 0)
bank, base = gx.sym["TutorMovePrices"]
first = C("FIRST_TUTOR_MOVE")
price = lambda mid: int("".join(f"{gx.pb.memory[bank, base + (mid - first) * 3 + i]:02x}" for i in range(3)))
check("the five cost 1500 each, HIDDEN_POWER 3000 and RETURN 5000 unchanged",
      [price(C(n[0])) for n in NEW] == [1500] * 5 and price(C("HIDDEN_POWER")) == 3000 and price(C("RETURN")) == 5000)
check("NUM_TUTOR_MOVES 27 (list 1) and NUM_TUTOR_MOVES_2 5 (list 2)", (C("NUM_TUTOR_MOVES"), C("NUM_TUTOR_MOVES_2")) == (27, 5))

# list 1 unchanged from 8.0: every compatibility row and price of CRUNCH..HIDDEN_POWER equals the file of the gx-8.0 tag
import subprocess
old = subprocess.run(["git", "-C", str(gx.src), "show", "gx-8.0:data/moves/tutor_moves.asm"], capture_output=True, text=True)
if old.returncode:  # CI checks out without tags
    print("SKIP list 1 against the gx-8.0 tag: the tag is not in this clone")
else:
    old_rows = [[int(b, 16) for b in re.findall(r"\$([0-9a-f]{2})", l)] for l in old.stdout.splitlines() if l.startswith("\tdb $")]
    old_price = [int(x) for x in re.findall(r"^\tbcd3 +(\d+) ;", old.stdout, re.M)]
    cbank, cbase = gx.sym["TutorCompatibility"]
    rom_rows = [[gx.pb.memory[cbank, cbase + r * C("TUTOR_FLAGS_LENGTH") + i] for i in range(C("TUTOR_FLAGS_LENGTH"))] for r in range(27)]
    for row in rom_rows:
        row[-1] &= ~C("TUTOR_TEST_BITS") & 0xFF  # 11.4: the test species of the debug ROM learn the universal moves
    # Lot 13a: the rows are 37 B now. The 25 first bytes are 8.0's, except bits 5-7 of byte 24 (the species slots after EGG: the first three Johto species)
    rom_rows = [row[:24] + [row[24] & 0x1F] for row in rom_rows]
    old_rows = [row[:24] + [row[24] & 0x1F] for row in old_rows]
    rom_price = [price(first + r) for r in range(27)]
    check("list 1 (27 moves): every compatibility row equals 8.0's, ANNIHILAPE still learns NIGHT_SLASH",
          len(old_rows) == 27 and rom_rows == old_rows and
          rom_rows[C("NIGHT_SLASH") - first][(C("ANNIHILAPE") - 1) // 8] >> ((C("ANNIHILAPE") - 1) % 8) & 1,
          [r for r in range(27) if rom_rows[r] != old_rows[r]] if len(old_rows) == 27 else len(old_rows))
    check("list 1 (27 moves): every price equals 8.0's", len(old_price) == 27 and rom_price == old_price)

# ---------------------------------------------------------------- the house
gx.w8("wPlayerMoney", 0x02); gx.w8("wPlayerMoney", 0x00, 1); gx.w8("wPlayerMoney", 0x00, 2)  # 20000
gx.fly_to("SAFFRON_CITY")
gx.walk_to(29, 29)
gx.wait_ready(extra=30)


def info_box():
    return [gx.screen_text(1, r, 18).rstrip() for r in range(13, 17)]


def open_list(cell):
    talk(cell, "up")
    wait(YESNO)
    gx.press("a")
    wait(LIST, None)


gx.caption = "TUTOR LIST 1"
open_list((2, 2))
n = gx.r8("wBuffer", 1)
check("list 1: still 27 moves, CRUNCH first, HIDDEN_POWER last", n == 27 and gx.r8("wBuffer", 2) == C("FIRST_TUTOR_MOVE")
      and gx.r8("wBuffer", 2 + 26) == C("HIDDEN_POWER") and gx.r8("wBuffer", 2 + 27) == 0xFF, n)
gx.snap("list1")
gx.press("b")
gx.settle()

gx.caption = "TUTOR LIST 2"
shots = []
for modern in (True, False):
    label = "MODERN" if modern else "GEN 1"
    gx.set_bit("wOptions2", GEN1, not modern)
    open_list((6, 2))
    n = gx.r8("wBuffer", 1)
    ids = [gx.r8("wBuffer", 2 + i) for i in range(n)]
    check(f"{label}: list 2 holds 5 moves $C1-$C5 ended by $ff", n == 5 and ids == [C(x[0]) for x in NEW] and gx.r8("wBuffer", 2 + 5) == 0xFF, (n, ids))
    for i, (const, name, _, typ, pp) in enumerate(NEW):
        gx.list_select(i)
        gx.tick(25)
        box = info_box()
        print(f"{label} box:", box)
        check(f"{label}: info box of {name}: name, TYPE/{typ}, PUI/--- (status), PP {pp}, STATUT",
              box[0] == name and box[1] == f"TYPE/{typ}" and box[2].startswith("PUI/---") and box[3] == f"PP/{pp:4d}  STATUT", box)
        if modern:
            shots.append(gx._frame_image().resize((320, 288), Image.NEAREST).copy())
    gx.snap(f"list2_{label.replace(' ', '').lower()}")
    gx.press("b")
    gx.settle()
gx.set_bit("wOptions2", GEN1, False)
sheet = Image.new("RGB", (320 * 3, 288 * 2), "white")
for i, s in enumerate(shots):
    sheet.paste(s, ((i % 3) * 320, (i // 3) * 288))
sheet.save(gx.out_dir / "b912_tutor_list2_sheet.png")
print("sheet:", gx.out_dir / "b912_tutor_list2_sheet.png")

# ---------------------------------------------------------------- the flow
RAIN = C("RAIN_DANCE")
good = sorted(i for i in able["RAIN_DANCE"])[0]
bad = sorted(i for i in species if i not in able["RAIN_DANCE"])[0]
GOOD_SLOT, BAD_SLOT = 4, 5
for slot, sp in ((GOOD_SLOT, good), (BAD_SLOT, bad)):
    gx.w8("wPartySpecies", sp, slot)
    gx.w8("wPartyMon1Species", sp, slot * H.PARTY_STRUCT)
    for k in range(4):
        gx.w8("wPartyMon1Moves", C("TACKLE") if k == 0 else 0, slot * H.PARTY_STRUCT + k)
print("good species:", species[good], "bad species:", species[bad])
open_list((6, 2))
before = money()
gx.list_select(0)
gx.press("a")
wait(YESNO)
gx.snap("price_rain_dance")
gx.press("a")
wait(PARTY, None)
gx.tick(30)
gx.menu_select(BAD_SLOT)
gx.tick(10)
gx.snap("party_not_able")
gx.press("a", after=30)
gx.tick(90)
check("a Pokémon that cannot learn it: refused, nothing learned, nothing paid", "RAIN_DANCE" not in moves(BAD_SLOT) and money() == before, (money(), before))
wait(PARTY)
gx.tick(30)
gx.menu_select(GOOD_SLOT)
gx.tick(10)
gx.press("a", after=30)
gx.tick(120)
wait(LIST, "a", blind=True)
check("a Pokémon that can learns DANSE PLUIE", "RAIN_DANCE" in moves(GOOD_SLOT), moves(GOOD_SLOT))
check("paid 1500", before - money() == 1500, (before, money()))
pp = gx.r8("wPartyMon1PP", GOOD_SLOT * H.PARTY_STRUCT + moves(GOOD_SLOT).index("RAIN_DANCE"))
check("DANSE PLUIE starts with 5 PP", pp == 5, pp)
gx.press("b")
gx.settle()
gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
