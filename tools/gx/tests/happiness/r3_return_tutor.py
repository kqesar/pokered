"""B5.10 Return / Frustration at the Move Tutor: the compatibility table (every species
of the game but the 7 that cannot learn them in any game, per PokeAPI), the prices
(5000 / 1500), the French names and the info box in the tutor list ("PUI/---": the power is
variable), the real flow (paid, LEARNMOVE happiness, move learned), a mon that cannot
learn them (refused, nothing paid) and a move already known."""
import re
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import happiness_tools as H

gx = GX("r3_return_tutor")
gx.boot_debug()
gx.encounters = False
check, verdict = H.checker()
C = gx.const
RETURN, FRUSTRATION = C("RETURN"), C("FRUSTRATION")
YESNO, LIST, PARTY, MENU = "DisplayTwoOptionMenu", "DisplayListMenuID", "DisplayPartyMenu", "HandleMenuInput"
gx.watch(YESNO, LIST, PARTY, MENU)
MOVE = {}
for line in open(gx.src / "constants/move_constants.asm"):
    m = re.match(r"\s*const (\w+)\s*; ([0-9a-f]{2})$", line)
    if m:
        MOVE[int(m.group(2), 16)] = m.group(1)
KADABRA, PIDGEY = 3, 5
# Species PokeAPI lists neither Return nor Frustration for, in any game (2026-11)
INCOMPATIBLE = {"DITTO", "WEEDLE", "KAKUNA", "CATERPIE", "METAPOD", "MAGIKARP", "ANNIHILAPE"}


def need(cond, what):
    if not cond:
        gx.snap("fail")
        gx.close()
        raise SystemExit(f"FAIL {what} (caption {gx.caption!r})")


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


# ---------------------------------------------------------------- compatibility table (unit)
species = {i: n for i, n in gx.species.items() if n != "NO_MON"}
able = {}
for idx, name in species.items():
    gx.w8("wCurPartySpecies", idx)
    for move in (RETURN, FRUSTRATION):
        gx.w8("wMoveNum", move)
        r = gx.call("CanLearnTutorMove", {"A": move})
        able[(name, move)] = r["C"]
refused = sorted({n for (n, m), c in able.items() if not c})
real_refused = {n for n in refused if not n.startswith(("MISSINGNO", "FOSSIL_", "MON_GHOST"))}
check("Return: the same 7 species are refused as in PokeAPI", real_refused == INCOMPATIBLE, sorted(real_refused ^ INCOMPATIBLE))
check("Return and Frustration have the same compatibility",
      all(able[(n, RETURN)] == able[(n, FRUSTRATION)] for n in species.values()))
check("186 species can learn them", sum(able[(n, RETURN)] for n in species.values()) == 186,
      sum(able[(n, RETURN)] for n in species.values()))
for name in ("MEWTWO", "PIKACHU", "SNORLAX", "PIDGEY", "KADABRA", "EEVEE", "ESPEON", "GYARADOS", "SLOWBRO"):
    check(f"{name} can learn Return and Frustration", name in species.values() and
          all(able[(name, m)] for m in (RETURN, FRUSTRATION)))
for name in sorted(INCOMPATIBLE):
    check(f"{name} cannot", not able[(name, RETURN)] and not able[(name, FRUSTRATION)])
# an existing tutor move still tests the right row (nothing shifted)
gx.w8("wCurPartySpecies", C("MEWTWO"))
check("MOONBLAST is still not learnable by Mewtwo (row not shifted)", not gx.call("CanLearnTutorMove", {"A": C("MOONBLAST")})["C"])
gx.w8("wCurPartySpecies", C("KADABRA"))
check("SHADOW_BALL is still learnable by Kadabra", gx.call("CanLearnTutorMove", {"A": C("SHADOW_BALL")})["C"])

# prices: the table is read by GetItemPrice-like indexing: entry (id - FIRST_TUTOR_MOVE)
bank, base = gx.sym["TutorMovePrices"]
first = C("FIRST_TUTOR_MOVE")
price = lambda mid: int("".join(f"{gx.pb.memory[bank, base + (mid - first) * 3 + i]:02x}" for i in range(3)))
check("Return costs 5000", price(RETURN) == 5000, price(RETURN))
check("Frustration costs 1500", price(FRUSTRATION) == 1500, price(FRUSTRATION))
check("27 tutor moves (Hidden Power, B8.3, is the last)", C("NUM_TUTOR_MOVES") == 27, C("NUM_TUTOR_MOVES"))

# ---------------------------------------------------------------- the real flow
gx.w8("wPlayerMoney", 0x02); gx.w8("wPlayerMoney", 0x00, 1); gx.w8("wPlayerMoney", 0x00, 2)  # 20000
gx.fly_to("SAFFRON_CITY")
gx.walk_to(29, 29)
gx.wait_ready(extra=30)
H.set_all_happy(gx, 150)
kadabra0 = [gx.r8("wPartyMon1Moves", KADABRA * H.PARTY_STRUCT + i) for i in range(4)]


def info_box():
    return [gx.screen_text(1, r, 18).rstrip() for r in range(13, 17)]


def open_list():
    talk((2, 2), "up")
    wait(YESNO)
    gx.press("a")
    wait(LIST, None)


def learn(index, label, mon, forget=True):
    """Pick list entry `index`, pay, choose party slot `mon`, answer the forget prompt."""
    gx.list_select(index)
    gx.tick(25)
    box = info_box()
    gx.snap(label + "_info")
    gx.press("a")
    wait(YESNO)                                    # the price
    gx.snap(label + "_price")
    gx.press("a")
    wait(PARTY, None)
    gx.tick(30)
    gx.menu_select(mon)
    gx.tick(10)
    gx.snap(label + "_party")
    gx.press("a", after=30)
    return box


gx.caption = "TUTOR: RETURN"
open_list()
entries = gx.r8("wBuffer", 1)
check("the tutor list holds 27 moves", entries == 27, entries)
check("RETURN is the 25th and FRUSTRATION the 26th entry",
      [gx.r8("wBuffer", 2 + i) for i in (24, 25)] == [RETURN, FRUSTRATION])
gx.list_select(24)
gx.tick(25)
box = info_box()
print("RETURN box:", box)
gx.snap("tutor_info_retour")
check("info box: RETOUR / TYPE / PUI---", box[0] == "RETOUR" and box[1].startswith("TYPE/") and "PUI/---" in box[2], box)
check("info box: PRE 100 %, PP 20, PHYSIQUE", "PRE/100%" in box[2] and box[3].startswith("PP/  20") and box[3].endswith("PHYSIQUE"), box)
gx.list_select(25)
gx.tick(25)
box = info_box()
print("FRUSTRATION box:", box)
gx.snap("tutor_info_frustration")
check("info box: FRUSTRATION / PUI--- / PHYSIQUE", box[0] == "FRUSTRATION" and "PUI/---" in box[2] and box[3].endswith("PHYSIQUE"), box)
check("the list shows the French names", gx.on_screen("RETOUR") or gx.on_screen("FRUSTRATION"))

# a mon that cannot learn it: refused, nothing paid
gx.w8("wPartySpecies", C("METAPOD"), PIDGEY)
gx.w8("wPartyMon1Species", C("METAPOD"), PIDGEY * H.PARTY_STRUCT)
pidgey_moves = moves(PIDGEY)
gx.list_select(24)
before = money()
gx.press("a")
wait(YESNO)
gx.press("a")
wait(PARTY, None)
gx.tick(30)
gx.menu_select(PIDGEY)
gx.tick(10)
gx.snap("tutor_party_metapod_not_able")
gx.press("a", after=30)
gx.tick(90)
check("Metapod: nothing learned, nothing paid, no happiness change",
      moves(PIDGEY) == pidgey_moves and money() == before and H.all_happy(gx) == [150] * 6,
      (money(), before, H.all_happy(gx)))
check("Metapod did not get Return", "RETURN" not in moves(PIDGEY), moves(PIDGEY))
wait(PARTY)
wait(LIST, "b", blind=True)                        # cancel the party menu: back to the list
gx.w8("wPartySpecies", C("PIDGEY"), PIDGEY)
gx.w8("wPartyMon1Species", C("PIDGEY"), PIDGEY * H.PARTY_STRUCT)

# a compatible mon (Kadabra, 4 moves: the forget prompt)
before = money()
gx.list_select(24)
gx.press("a")
wait(YESNO)
gx.press("a")
wait(PARTY, None)
gx.tick(30)
gx.menu_select(KADABRA)
gx.tick(10)
gx.press("a", after=30)
wait(YESNO)                                        # forget a move?
gx.press("a")
wait(MENU, None)
gx.menu_select(0)
gx.press("a")
wait(LIST)
check("Kadabra learned RETURN", "RETURN" in moves(KADABRA), moves(KADABRA))
check("paid 5000", before - money() == 5000, (before, money()))
check("LEARNMOVE happiness (150 -> 151) on Kadabra only",
      H.happy(gx, KADABRA) == H.expected("HAPPINESS_LEARNMOVE", 150) and
      all(H.happy(gx, i) == 150 for i in range(6) if i != KADABRA), H.all_happy(gx))
pp = gx.r8("wPartyMon1PP", KADABRA * H.PARTY_STRUCT + moves(KADABRA).index("RETURN"))
check("RETURN starts with 20 PP", pp == 20, pp)

# the same move again: refused (already known), nothing paid
before = money()
gx.list_select(24)
gx.press("a")
wait(YESNO)
gx.press("a")
wait(PARTY, None)
gx.tick(30)
gx.menu_select(KADABRA)
gx.tick(10)
gx.press("a", after=30)
gx.tick(90)
check("already known: not paid twice", money() == before, (money(), before))
wait(PARTY)
wait(LIST, "b", blind=True)

# FRUSTRATION, 1500, replacing another move
gx.caption = "TUTOR: FRUSTRATION"
before = money()
gx.list_select(25)
gx.press("a")
wait(YESNO)
gx.press("a")
wait(PARTY, None)
gx.tick(30)
gx.menu_select(KADABRA)
gx.tick(10)
gx.press("a", after=30)
wait(YESNO)
gx.press("a")
wait(MENU, None)
gx.menu_select(1)
gx.press("a")
wait(LIST)
check("Kadabra learned FRUSTRATION", "FRUSTRATION" in moves(KADABRA), moves(KADABRA))
check("paid 1500", before - money() == 1500, (before, money()))
gx.snap("tutor_after_frustration")
gx.press("b")
gx.settle()
print("Kadabra:", moves(KADABRA))

gx.close()
ok = verdict()
sys.exit(0 if ok else 1)
