"""B8.3 Hidden Power at the Move Tutor: the compatibility row (every species of the game but the
7 that cannot learn it in any game, per PokeAPI), the price (3000), the 27-entry list (the most the
`wBuffer` list can hold), the info box (type VARIABLE: the DVs decide it, category SPECIAL with
MODERN rules and VARIABLE with GEN 1 rules, where the type decides it), the real flow (paid, learned
with 15 PP, a mon that cannot learn it refused) and the type in the FIGHT menu afterwards."""
import re
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import happiness_tools as H

gx = GX("b83b_hidden_power_tutor")
gx.boot_debug()
gx.encounters = False
check, verdict = H.checker()
C = gx.const
HP_ = C("HIDDEN_POWER")
GEN1 = C("BIT_GEN1_BATTLE_RULES")
YESNO, LIST, PARTY, MENU = "DisplayTwoOptionMenu", "DisplayListMenuID", "DisplayPartyMenu", "HandleMenuInput"
gx.watch(YESNO, LIST, PARTY, MENU)
MOVE = {}
for line in open(gx.src / "constants/move_constants.asm"):
    m = re.match(r"\s*const (\w+)\s*; ([0-9a-f]{2})$", line)
    if m:
        MOVE[int(m.group(2), 16)] = m.group(1)
KADABRA, PIDGEY = 3, 5
# Species PokeAPI lists Hidden Power for in no game (2026-12), the same 7 as Return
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


# ---------------------------------------------------------------- compatibility, price, constants (unit)
species = {i: n for i, n in gx.species.items() if n != "NO_MON"}
able = {}
for idx, name in species.items():
    gx.w8("wCurPartySpecies", idx)
    able[name] = gx.call("CanLearnTutorMove", {"A": HP_})["C"]
refused = {n for n, c in able.items() if not c and not n.startswith(("MISSINGNO", "FOSSIL_", "MON_GHOST"))}
check("the same 7 species are refused as in PokeAPI", refused == INCOMPATIBLE, sorted(refused ^ INCOMPATIBLE))
check("186 species can learn it", sum(able.values()) == 186, sum(able.values()))
for name in ("MEWTWO", "PIKACHU", "SNORLAX", "PIDGEY", "KADABRA", "EEVEE", "GYARADOS", "UMBREON", "MEW"):
    check(f"{name} can learn Hidden Power", able.get(name, False))
for name in sorted(INCOMPATIBLE):
    check(f"{name} cannot", not able[name])
gx.w8("wCurPartySpecies", C("MEWTWO"))
check("MOONBLAST is still not learnable by Mewtwo (row not shifted)", not gx.call("CanLearnTutorMove", {"A": C("MOONBLAST")})["C"])
gx.w8("wCurPartySpecies", C("KADABRA"))
check("RETURN is still learnable by Kadabra", gx.call("CanLearnTutorMove", {"A": C("RETURN")})["C"])
bank, base = gx.sym["TutorMovePrices"]
first = C("FIRST_TUTOR_MOVE")
price = lambda mid: int("".join(f"{gx.pb.memory[bank, base + (mid - first) * 3 + i]:02x}" for i in range(3)))
check("Hidden Power costs 3000 (a mid-tier move; the power tier would say 1500)", price(HP_) == 3000, price(HP_))
check("Return 5000 and Frustration 1500 unchanged", (price(C("RETURN")), price(C("FRUSTRATION"))) == (5000, 1500))
check("27 tutor moves", C("NUM_TUTOR_MOVES") == 27, C("NUM_TUTOR_MOVES"))

# ---------------------------------------------------------------- the real flow
gx.w8("wPlayerMoney", 0x02); gx.w8("wPlayerMoney", 0x00, 1); gx.w8("wPlayerMoney", 0x00, 2)  # 20000
gx.fly_to("SAFFRON_CITY")
gx.walk_to(29, 29)
gx.wait_ready(extra=30)


def info_box():
    return [gx.screen_text(1, r, 18).rstrip() for r in range(13, 17)]


def open_list():
    talk((2, 2), "up")
    wait(YESNO)
    gx.press("a")
    wait(LIST, None)


gx.caption = "TUTOR: HIDDEN POWER"
for modern in (True, False):
    label = "MODERN" if modern else "GEN 1"
    gx.set_bit("wOptions2", GEN1, not modern)
    open_list()
    entries = gx.r8("wBuffer", 1)
    check(f"{label}: the tutor list holds 27 moves", entries == 27, entries)
    check(f"{label}: HIDDEN_POWER is the 27th entry, the list ends with $ff inside wBuffer (30 bytes)",
          gx.r8("wBuffer", 2 + 26) == HP_ and gx.r8("wBuffer", 2 + 27) == 0xFF, [gx.r8("wBuffer", 2 + i) for i in (25, 26, 27)])
    gx.list_select(26)
    gx.tick(25)
    box = info_box()
    print(f"{label} box:", box)
    gx.snap(f"tutor_info_hidden_power_{label.replace(' ', '').lower()}")
    check(f"{label}: info box: name and TYPE/VARIABLE", box[0] == "PUISS. CACHEE" and box[1] == "TYPE/VARIABLE", box[:2])
    check(f"{label}: info box: PUI/ 60, PRE/100%", box[2].startswith("PUI/ 60") and "PRE/100%" in box[2], box[2])
    cat = "SPECIAL" if modern else "VARIABLE"
    check(f"{label}: info box: PP 15, category {cat}", box[3].startswith("PP/  15") and box[3].endswith(cat), box[3])
    gx.list_select(25)                                       # FRUSTRATION: a plain move, the box is the normal one
    gx.tick(25)
    box = info_box()
    check(f"{label}: the next entry (FRUSTRATION) gets a plain type and category", box[1] == "TYPE/NORMAL" and box[3].endswith("PHYSIQUE"), box)
    gx.press("b")
    gx.settle()
gx.set_bit("wOptions2", GEN1, False)

H.set_all_happy(gx, 150)
open_list()
# a mon that cannot learn it: refused, nothing paid
gx.w8("wPartySpecies", C("METAPOD"), PIDGEY)
gx.w8("wPartyMon1Species", C("METAPOD"), PIDGEY * H.PARTY_STRUCT)
pidgey_moves = moves(PIDGEY)
gx.list_select(26)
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
check("Metapod: nothing learned, nothing paid", moves(PIDGEY) == pidgey_moves and money() == before, (money(), before))
wait(PARTY)
wait(LIST, "b", blind=True)
gx.w8("wPartySpecies", C("PIDGEY"), PIDGEY)
gx.w8("wPartyMon1Species", C("PIDGEY"), PIDGEY * H.PARTY_STRUCT)

# Kadabra (4 moves: the forget prompt)
before = money()
gx.list_select(26)
gx.press("a")
wait(YESNO)
gx.snap("tutor_price_hidden_power")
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
check("Kadabra learned HIDDEN_POWER", "HIDDEN_POWER" in moves(KADABRA), moves(KADABRA))
check("paid 3000", before - money() == 3000, (before, money()))
pp = gx.r8("wPartyMon1PP", KADABRA * H.PARTY_STRUCT + moves(KADABRA).index("HIDDEN_POWER"))
check("HIDDEN_POWER starts with 15 PP", pp == 15, pp)
gx.press("b")
gx.settle()
print("Kadabra:", moves(KADABRA))

# the same mon in battle: the type comes from its own DVs (Atk 2, Def 1: 2 << 2 | 1 = 9 = Water)
H.swap_party(gx, 0, KADABRA)
gx.w8("wPartyMon1DVs", 0x21)
gx.w8("wPartyMon1DVs", 0x88, 1)
gx.w8("wCurEnemyLevel", 5)
gx.w8("wCurOpponent", C("RATTATA"))
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
need(gx.battle_menu(), "no battle")
slot = moves(0).index("HIDDEN_POWER")
gx.press("a", after=10)
gx.until_called("HandleMenuInput", None, max_frames=120)
gx.tick(20)
for _ in range(slot):
    gx.press("down", after=15)
gx.tick(20)
row = gx.screen_text(1, 9, 8)
check("FIGHT menu on the taught move: type from the DVs (Atk 2, Def 1 = EAU)", row.startswith("EAU"), row)
check("... and the category / power", gx.screen_text(0, 10, 12).startswith("│S 60 100%"), gx.screen_text(0, 10, 12))
gx.snap("fight_menu_taught_hidden_power")
gx.press("b", after=20)
if gx.in_battle():
    gx.run_away()
gx.close()
ok = verdict()
sys.exit(0 if ok else 1)
