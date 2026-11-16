"""B5.5 happiness hooks of the bag: Rare Candy (a level up), the vitamins, a TM taught
(a HM gives nothing, a refused move gives nothing), at 50 / 150 / 220 each, from the
real menus. Only the chosen mon moves; Rare Candy at the level cap changes nothing."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import happiness_tools as H

gx = GX("h3_item_hooks")
gx.boot_debug()
gx.encounters = False
C = gx.const
check, verdict = H.checker()
LIST, MENU, PARTY, YESNO = "DisplayListMenuID", "HandleMenuInput", "DisplayPartyMenu", "DisplayTwoOptionMenu"
gx.watch(LIST, MENU, PARTY, YESNO, "LearnMove")
KADABRA = 3
PIDGEY = 5


def need(cond, what):
    if not cond:
        gx.snap("fail")
        gx.close()
        raise SystemExit(f"FAIL {what} (caption {gx.caption!r})")


def use_item_on(item_index, slot, button="b"):
    """START > ITEM > the item (USE) > the party mon `slot`; returns once back on the map."""
    gx.start_menu("OBJET")
    need(gx.until_called(LIST, None), "bag")
    gx.list_select(item_index)
    gx.press("a")
    need(gx.until_called(MENU, None), "USE / TOSS")
    gx.press("a")
    need(gx.until_called(PARTY, None), "party menu")
    gx.until_called(MENU, None, max_frames=120)
    gx.menu_select(slot)
    gx.press("a")
    gx.tick(150)
    gx.settle(stable=30, button=button)   # B would cancel an evolution


def bag_clear():
    gx.w8("wNumBagItems", 0)
    gx.w8("wBagItems", 0xFF)


# ---------------------------------------------------------------- Rare Candy
for value in H.BANDS:
    gx.caption = f"Rare Candy at {value}"
    bag_clear()
    H.set_all_happy(gx, 33)
    H.set_happy(gx, KADABRA, value)
    gx.w8("wPartyMon1Level", 50, KADABRA * H.PARTY_STRUCT)
    candy = gx.give_item("RARE_CANDY", 3)
    use_item_on(candy, KADABRA)
    lv = gx.r8("wPartyMon1Level", KADABRA * H.PARTY_STRUCT)
    check(f"Rare Candy at {value}: level 51", lv == 51, lv)
    check(f"Rare Candy at {value}: GAINLEVEL", H.happy(gx, KADABRA) == H.expected("HAPPINESS_GAINLEVEL", value),
          f"{value} -> {H.happy(gx, KADABRA)}")
    check(f"Rare Candy at {value}: the others untouched",
          all(H.happy(gx, i) == 33 for i in range(6) if i != KADABRA), H.all_happy(gx))
    check(f"Rare Candy at {value}: one candy used", gx.r8("wBagItems", 1) == 2, gx.r8("wBagItems", 1))

# the stats box, the learned moves and the evolution still see the right mon (the
# party index is kept across the level-up code)
gx.caption = "Rare Candy: evolution"
bag_clear()
H.set_all_happy(gx, 33)
H.set_happy(gx, PIDGEY, 150)
gx.w8("wPartyMon1Level", 17, PIDGEY * H.PARTY_STRUCT)
H.set_exp(gx, PIDGEY, H.exp_for(17))
candy = gx.give_item("RARE_CANDY")
use_item_on(candy, PIDGEY, button="a")
check("Rare Candy: Pidgey 17 -> 18 evolves", gx.species.get(gx.r8("wPartySpecies", PIDGEY)) == "PIDGEOTTO",
      gx.species.get(gx.r8("wPartySpecies", PIDGEY)))
check("Rare Candy before an evolution: happiness kept and raised", H.happy(gx, PIDGEY) == 153, H.happy(gx, PIDGEY))

# at the cap nothing happens
gx.caption = "Rare Candy at the level cap"
bag_clear()
H.set_all_happy(gx, 150)
gx.w8("wPartyMon1Level", 100, KADABRA * H.PARTY_STRUCT)
candy = gx.give_item("RARE_CANDY")
use_item_on(candy, KADABRA)
check("Rare Candy at level 100: no change", H.all_happy(gx) == [150] * 6 and gx.r8("wBagItems", 1) == 1, H.all_happy(gx))

# ---------------------------------------------------------------- vitamins
for vit in ("PROTEIN", "CALCIUM"):
    for value in H.BANDS:
        gx.caption = f"{vit} at {value}"
        bag_clear()
        H.set_all_happy(gx, 33)
        H.set_happy(gx, KADABRA, value)
        for k in range(10):
            gx.w8("wPartyMon1HPExp", 0, KADABRA * H.PARTY_STRUCT + k)
        item = gx.give_item(vit, 2)
        use_item_on(item, KADABRA)
        check(f"{vit} at {value}: USEDITEM", H.happy(gx, KADABRA) == H.expected("HAPPINESS_USEDITEM", value),
              f"{value} -> {H.happy(gx, KADABRA)}")
        check(f"{vit} at {value}: the others untouched",
              all(H.happy(gx, i) == 33 for i in range(6) if i != KADABRA), H.all_happy(gx))
        check(f"{vit} at {value}: used", gx.r8("wBagItems", 1) == 1, gx.r8("wBagItems", 1))
# a vitamin with no effect (stat exp at the cap) gives nothing
gx.caption = "vitamin without effect"
bag_clear()
H.set_all_happy(gx, 150)
for k in range(0, 10, 2):
    gx.w8("wPartyMon1HPExp", 100, KADABRA * H.PARTY_STRUCT + k)
item = gx.give_item("HP_UP")
use_item_on(item, KADABRA)
check("HP UP at the stat exp limit: no effect, no happiness", H.all_happy(gx) == [150] * 6 and gx.r8("wBagItems", 1) == 1,
      (H.all_happy(gx), gx.r8("wBagItems", 1)))

# ---------------------------------------------------------------- TM / HM
def teach_from_case(machine, slot, forget=None):
    gx.open_tm_case()
    n = gx.hits[LIST]
    gx.press("a")
    need(gx.until_called(YESNO), "Teach ...?")
    gx.until_called(MENU, None, max_frames=120)
    gx.press("a")                                   # YES
    need(gx.until_called(PARTY, None), "party menu")
    gx.until_called(MENU, None, max_frames=120)
    gx.menu_select(slot)
    gx.press("a")
    if forget is not None:
        need(gx.until_called(YESNO), "forget a move?")
        gx.press("a")
        need(gx.until_called(MENU, None), "which move")
        gx.menu_select(forget)
        gx.press("a")
    gx.until(lambda: gx.hits[LIST] > n, "a", max_frames=1500)
    gx.tick(30)
    gx.press("b", after=20)                         # back to the bag
    gx.press("b", after=20)
    gx.settle()


def clear_case():
    for i in range(7):
        gx.w8("wTMCaseFlags", 0, i)


MOVES = lambda i: [gx.r8("wPartyMon1Moves", i * H.PARTY_STRUCT + k) for k in range(4)]
for value in H.BANDS:
    gx.caption = f"TM at {value}"
    bag_clear()
    clear_case()
    gx.give_machine("TM_MEGA_PUNCH")               # Kadabra can learn it, with 4 moves: forgets one
    H.set_all_happy(gx, 33)
    H.set_happy(gx, KADABRA, value)
    before = MOVES(KADABRA)
    teach_from_case("TM_MEGA_PUNCH", KADABRA, forget=0)
    check(f"TM at {value}: learned", C("MEGA_PUNCH") in MOVES(KADABRA), MOVES(KADABRA))
    check(f"TM at {value}: LEARNMOVE", H.happy(gx, KADABRA) == H.expected("HAPPINESS_LEARNMOVE", value),
          f"{value} -> {H.happy(gx, KADABRA)}")
    check(f"TM at {value}: the others untouched", all(H.happy(gx, i) == 33 for i in range(6) if i != KADABRA), H.all_happy(gx))
    gx.w8("wPartyMon1Moves", before[0], KADABRA * H.PARTY_STRUCT)   # give the move back for the next round

gx.caption = "HM: no happiness"
bag_clear()
clear_case()
gx.give_machine("HM_FLASH")                         # Kadabra learns FLASH (4 moves: it forgets one)
H.set_all_happy(gx, 50)
teach_from_case("HM_FLASH", KADABRA, forget=0)
check("HM taught: the move is learned", C("FLASH") in MOVES(KADABRA), MOVES(KADABRA))
check("HM taught: no happiness (as Crystal)", H.all_happy(gx) == [50] * 6, H.all_happy(gx))

gx.caption = "TM refused: no happiness"
bag_clear()
clear_case()
gx.give_machine("TM_MEGA_PUNCH")
H.set_all_happy(gx, 50)
gx.open_tm_case()
gx.press("a")
need(gx.until_called(YESNO), "Teach ...?")
gx.until_called(MENU, None, max_frames=120)
gx.press("a")                                        # YES
need(gx.until_called(PARTY, None), "party menu")
gx.until_called(MENU, None, max_frames=120)
gx.menu_select(PIDGEY)                               # Pidgey cannot learn it
gx.press("a")
gx.tick(120)
check("a mon that cannot learn it: no happiness", H.all_happy(gx) == [50] * 6 and C("MEGA_PUNCH") not in MOVES(PIDGEY), H.all_happy(gx))
gx.close()
verdict()
