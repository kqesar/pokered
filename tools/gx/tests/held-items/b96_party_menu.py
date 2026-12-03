"""B9.6: OBJET in the Pokémon menu: DONNER / PRENDRE / swap, through the real screens (docs/held-items-ui.md).

  - the Pokémon menu has an OBJET row (STATS / ORDRE / OBJET / RETOUR; with field moves above them); an egg has none;
  - DONNER: the bag list, the item leaves the bag, the byte is written, "X tient Y."; B on the bag changes nothing;
    an item that cannot be held (a key item, a Mega Stone) is refused with "Cet objet ne peut être tenu.";
  - a Pokémon that already holds one: "tient déjà ... Changer d'objet?"; OUI swaps (new item out of the bag, old one in) with
    Crystal's one text "Pris A / de X et / fait tenir / B.", NON does nothing; in a full bag the swap works when the new item frees its slot and is refused ("Le SAC est plein.", nothing
    moved) when it does not;
  - PRENDRE: the item goes back to the bag; empty hands: "ne tient rien."; a full bag: "Le SAC est plein." and the item stays,
    unless the item stacks onto one already in the bag;
  - a held byte that is not holdable (a key item, COIN, a TM, $ff, a Mega Stone) is never given to the bag: PRENDRE drops it
    ("ne tient rien."), DONNER treats it as empty hands; COIN in the bag is refused ("Cet objet ne peut être tenu.");
  - the edge cases of the B9.6 review: the bottom rows of a scrolled bag, the same item, a stack of 1 in a full bag, the cancel row,
    an empty bag, B at the YES / NO box, 4 field moves;
  - the contact sheet (~/Images/pokemon-gx-tests/b96/party_menu_sheet.png) keeps every screen to look at."""
import os, sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import held_tools as T

gx = GX("b96_party_menu", feature="b96")
gx.boot_debug()
gx.encounters = False
C = gx.const
T.watch(gx)
ok = True
sheet = T.Sheet(gx)


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def bag_index(item):
    for i, (it, q) in enumerate(T.bag(gx)):
        if it == C(item):
            return i
    return None


def objet_menu(slot):
    """START > POKéMON > `slot` > OBJET: the OBJET menu takes input."""
    T.open_party(gx)
    T.choose_mon(gx, slot)
    T.pick_entry(gx, "OBJET")
    gx.until_called(T.MENU, None, max_frames=300)
    gx.tick(20)


def held_menu(slot, entry, answers=(), shots=None, sheet=None):
    """OBJET > `entry`, played to the party menu; the texts shown, joined."""
    objet_menu(slot)
    since = T.marks(gx)
    T.pick_entry(gx, entry)
    return " | ".join(T.play(gx, answers, shots=shots, sheet=sheet, since=since))


def leave():
    T.close_menus(gx)


BAG = [("BERRY", 3), ("POTION", 5), ("LEFTOVERS", 1), ("BICYCLE", 1), ("VENUSAURITE", 1), ("COIN", 1)]
T.set_bag(gx, BAG)
for i in range(6):
    T.set_item(gx, i, None)
SLOT, FIELD = 0, 5      # MEWTWO; the debug party's last Pokémon knows SURF (a field move above the rows)
FLAT = [(C(n), q) for n, q in BAG]

# ---------------------------------------------------------------- the menus
T.open_party(gx)
sheet.shot("1 party menu")
gx.snap("party_menu")
T.choose_mon(gx, SLOT)
names = T.entry_names(gx)
check("the Pokémon menu: STATS / ORDRE / OBJET / RETOUR", names == ["STATS", "ORDRE", "OBJET", "RETOUR"], names)
sheet.shot("2 Pokémon menu (OBJET row)")
gx.snap("pokemon_menu")
T.pick_entry(gx, "OBJET")
gx.until_called(T.MENU, None, max_frames=300)
gx.tick(20)
names = T.entry_names(gx)
check("the OBJET menu: DONNER / PRENDRE / RETOUR", names == ["DONNER", "PRENDRE", "RETOUR"], names)
sheet.shot("3 OBJET menu")
gx.snap("objet_menu")
since = T.marks(gx)
T.pick_entry(gx, "RETOUR")
T.play(gx, since=since)
check("RETOUR: back to the party menu, nothing changed", T.item_of(gx, SLOT) == 0 and T.bag(gx) == FLAT)
leave()

T.open_party(gx)
T.choose_mon(gx, FIELD)
names = T.entry_names(gx)
check("a Pokémon with a field move: the move, then STATS / ORDRE / OBJET / RETOUR",
      names[-4:] == ["STATS", "ORDRE", "OBJET", "RETOUR"] and len(names) == 5, names)
sheet.shot("4 Pokémon menu with a field move")
gx.snap("pokemon_menu_field_move")
gx.press("b", after=20)
leave()

gx.w8("wPartySpecies", C("EGG"), 3)             # an egg: no OBJET
T.open_party(gx)
T.choose_mon(gx, 3)
names = T.entry_names(gx)
check("an egg: no OBJET in its menu", names and "OBJET" not in names, names)
sheet.shot("5 an egg: no OBJET")
gx.snap("egg_menu")
gx.press("b", after=20)
leave()
gx.w8("wPartySpecies", C("KADABRA"), 3)

# ---------------------------------------------------------------- DONNER
t = held_menu(SLOT, "DONNER", [None])           # B on the bag
check("DONNER, B on the bag: nothing moved", T.item_of(gx, SLOT) == 0 and T.bag(gx) == FLAT, T.bag(gx))
leave()

t = held_menu(SLOT, "DONNER", [("bag", bag_index("LEFTOVERS"))], shots={"@bag": "give_bag", "tient": "gave"}, sheet=sheet)
check("DONNER LEFTOVERS to an empty-handed Pokémon: held, out of the bag, 'tient'",
      T.item_of(gx, SLOT) == C("LEFTOVERS") and bag_index("LEFTOVERS") is None and "tient" in t, t)
leave()

for item, label in (("BICYCLE", "key item"), ("VENUSAURITE", "Mega Stone"), ("COIN", "COIN")):
    held_before, bag_before = T.item_of(gx, SLOT), T.bag(gx)
    first = item == "BICYCLE"
    t = held_menu(SLOT, "DONNER", [("bag", bag_index(item))], shots={"peut": "cant_hold"} if first else None,
                  sheet=sheet if first else None)
    check(f"DONNER a {label}: 'Cet objet ne peut être tenu.', nothing moved",
          "ne peut" in t and T.item_of(gx, SLOT) == held_before and T.bag(gx) == bag_before, t)
    leave()

# ---------------------------------------------------------------- the swap
bag_before = T.bag(gx)
t = held_menu(SLOT, "DONNER", [("bag", bag_index("BERRY")), "no"], shots={"déjà": "swap_question"}, sheet=sheet)
check("a Pokémon holding LEFTOVERS, DONNER BERRY: 'tient déjà ... Changer d'objet?', NON: nothing moved",
      "déjà" in t and "Changer" in t and T.item_of(gx, SLOT) == C("LEFTOVERS") and T.bag(gx) == bag_before, t)
leave()
t = held_menu(SLOT, "DONNER", [("bag", bag_index("BERRY")), "yes"], shots={"Pris RESTES": "swapped_1", "fait tenir": "swapped"}, sheet=sheet)
check("OUI: BERRY held, 2 BERRY left in the bag (3 -> 2), LEFTOVERS back (1), Crystal's one text 'Pris RESTES de ... et fait tenir BAIE.'",
      T.item_of(gx, SLOT) == C("BERRY") and T.qty(gx, "BERRY") == 2 and T.qty(gx, "LEFTOVERS") == 1
      and "Pris RESTES de MEWTWO et" in t and "fait tenir BAIE." in t and "tient BAIE" not in t,
      (t, T.bag(gx)))
leave()

# ---------------------------------------------------------------- PRENDRE
t = held_menu(SLOT, "PRENDRE", shots={"Pris": "took"}, sheet=sheet)
check("PRENDRE: the BERRY is back in the bag (3), hands empty, 'Pris'",
      T.item_of(gx, SLOT) == 0 and T.qty(gx, "BERRY") == 3 and "Pris" in t, (t, T.bag(gx)))
leave()
t = held_menu(SLOT, "PRENDRE", shots={"rien": "nothing"}, sheet=sheet)
check("PRENDRE with empty hands: 'ne tient rien.', the bag untouched",
      "rien" in t and T.item_of(gx, SLOT) == 0 and T.qty(gx, "BERRY") == 3, t)
leave()

# ---------------------------------------------------------------- a full bag
FULL = [("BERRY", 3), ("POTION", 5), ("LEFTOVERS", 2)] + [(n, 1) for n in (
    "ANTIDOTE", "BURN_HEAL", "ICE_HEAL", "AWAKENING", "PARLYZ_HEAL", "SUPER_POTION", "HYPER_POTION", "MAX_POTION",
    "FULL_HEAL", "REVIVE", "ESCAPE_ROPE", "REPEL", "POKE_BALL", "GREAT_BALL", "ULTRA_BALL", "FOCUS_BAND", "SOOTHE_BELL")]
T.set_bag(gx, FULL)
check("the bag is full (20 entries)", gx.r8("wNumBagItems") == 20, gx.r8("wNumBagItems"))
T.set_item(gx, SLOT, "MOON_STONE")
bag_before = T.bag(gx)
t = held_menu(SLOT, "PRENDRE", shots={"plein": "bag_full"}, sheet=sheet)
check("PRENDRE in a full bag: 'Le SAC est plein.', the MOON STONE stays held, the bag untouched",
      "plein" in t and T.item_of(gx, SLOT) == C("MOON_STONE") and T.bag(gx) == bag_before, t)
leave()
T.set_item(gx, SLOT, "POTION")
t = held_menu(SLOT, "PRENDRE")
check("PRENDRE a POTION in a full bag that has a POTION stack: it stacks (5 -> 6)",
      T.item_of(gx, SLOT) == 0 and T.qty(gx, "POTION") == 6 and gx.r8("wNumBagItems") == 20, (T.bag(gx)[:3], t))
leave()
# the swap in a full bag: a stack of one frees its slot, so the old item has room
T.set_item(gx, SLOT, "MOON_STONE")
t = held_menu(SLOT, "DONNER", [("bag", bag_index("FOCUS_BAND")), "yes"])
check("swap in a full bag, the new item (qty 1) frees its slot: done",
      T.item_of(gx, SLOT) == C("FOCUS_BAND") and T.qty(gx, "MOON_STONE") == 1 and bag_index("FOCUS_BAND") is None
      and gx.r8("wNumBagItems") == 20, (t, T.bag(gx)[-3:]))
leave()
# a stack of two does not free its slot: refused, nothing moved
T.set_item(gx, SLOT, "FULL_RESTORE")
bag_before = T.bag(gx)
t = held_menu(SLOT, "DONNER", [("bag", bag_index("LEFTOVERS")), "yes"], shots={"plein": "swap_full"}, sheet=sheet)
check("swap in a full bag, the new item has a stack (LEFTOVERS x2): 'Le SAC est plein.', nothing moved",
      "plein" in t and T.item_of(gx, SLOT) == C("FULL_RESTORE") and T.bag(gx) == bag_before, (t, T.bag(gx)[:3]))
leave()

# ---------------------------------------------------------------- a held byte that is not holdable
T.set_bag(gx, [("BICYCLE", 1), ("BERRY", 3)])
for label, byte in (("a key item (BICYCLE)", C("BICYCLE")), ("$ff", 0xFF), ("a TM", 0xC9),
                    ("a Mega Stone", C("VENUSAURITE")), ("COIN", C("COIN")),
                    ("past the last item", C("SOOTHE_BELL") + 1)):
    T.set_item(gx, SLOT, byte)
    bag_before = T.bag(gx)
    t = held_menu(SLOT, "PRENDRE")
    check(f"PRENDRE of a byte that is {label}: dropped, 'ne tient rien.', never put in the bag",
          "rien" in t and T.item_of(gx, SLOT) == 0 and T.bag(gx) == bag_before, (t, T.item_of(gx, SLOT)))
    leave()
T.set_item(gx, SLOT, C("BICYCLE"))
t = held_menu(SLOT, "DONNER", [("bag", bag_index("BERRY"))])
check("DONNER to a Pokémon whose byte is a key item: treated as empty hands (no question), BERRY held, no BICYCLE added",
      "Changer" not in t and T.item_of(gx, SLOT) == C("BERRY") and T.qty(gx, "BICYCLE") == 1 and T.qty(gx, "BERRY") == 2,
      (t, T.bag(gx)))
leave()

# ---------------------------------------------------------------- the edge cases of the review
BIG = [("POTION", 5), ("ANTIDOTE", 2), ("BURN_HEAL", 2), ("ICE_HEAL", 2), ("AWAKENING", 2), ("PARLYZ_HEAL", 2), ("BERRY", 4),
       ("LEFTOVERS", 1)]


def reset_edge(held=None, bag=BIG):
    T.set_bag(gx, bag)
    T.set_item(gx, SLOT, held)


# the bottom of a scrolled list: index 6 and 7 of 8 (scroll offset 4, the cursor on the last rows), through the YES / NO box
reset_edge("MOON_STONE")
t = held_menu(SLOT, "DONNER", [("bag", 6), "yes"])
check("scrolled bag, item 6 (BERRY) over a MOON_STONE: the right item (BERRY 4 -> 3 held), the MOON_STONE in the bag",
      T.item_of(gx, SLOT) == C("BERRY") and T.qty(gx, "BERRY") == 3 and T.qty(gx, "MOON_STONE") == 1 and T.qty(gx, "LEFTOVERS") == 1, (t, T.bag(gx)))
leave()
reset_edge("MOON_STONE")
t = held_menu(SLOT, "DONNER", [("bag", 7), "yes"])
check("scrolled bag, the last item (LEFTOVERS, a stack of 1): held, gone from the bag, the MOON_STONE back (8 entries)",
      T.item_of(gx, SLOT) == C("LEFTOVERS") and bag_index("LEFTOVERS") is None and T.qty(gx, "MOON_STONE") == 1
      and gx.r8("wNumBagItems") == 8 and T.qty(gx, "BERRY") == 4, (t, T.bag(gx)))
leave()
# the same item: BERRY 4 stays 4, held BERRY
reset_edge("BERRY")
t = held_menu(SLOT, "DONNER", [("bag", 6), "yes"])
check("the same item (BERRY held, BERRY picked): BERRY 4 stays 4, still held, 'fait tenir'",
      T.item_of(gx, SLOT) == C("BERRY") and T.qty(gx, "BERRY") == 4 and gx.r8("wNumBagItems") == 8 and "fait tenir" in t, (t, T.bag(gx)))
leave()
# the same item, a stack of 1, in a full bag: the 20 entries are kept
reset_edge("FOCUS_BAND", FULL)
t = held_menu(SLOT, "DONNER", [("bag", bag_index("FOCUS_BAND")), "yes"])
check("the same item (stack of 1) in a full bag: held, the 20 entries kept, nothing lost",
      T.item_of(gx, SLOT) == C("FOCUS_BAND") and T.qty(gx, "FOCUS_BAND") == 1 and gx.r8("wNumBagItems") == 20
      and "plein" not in t and sorted(T.bag(gx)) == sorted((C(n), q) for n, q in FULL), (t, T.bag(gx)[-3:]))
leave()
# the cancel row of the bag (the row under the last item) and B: nothing moves
for label, pick in (("the cancel row", ("bag", len(BIG))), ("B", None)):
    reset_edge("MOON_STONE")
    t = held_menu(SLOT, "DONNER", [pick])
    check(f"the bag left through {label}: nothing moved, no question",
          T.item_of(gx, SLOT) == C("MOON_STONE") and T.bag(gx) == [(C(n), q) for n, q in BIG] and "Changer" not in t, (t, T.bag(gx)))
    leave()
# an empty bag: only the cancel row; nothing held, nothing moves
for label, pick in (("the cancel row", ("bag", 0)), ("B", None)):
    reset_edge(None, [])
    t = held_menu(SLOT, "DONNER", [pick])
    check(f"an empty bag, left through {label}: nothing held, still empty", T.item_of(gx, SLOT) == 0 and gx.r8("wNumBagItems") == 0, (t, T.bag(gx)))
    leave()
# B on the OBJET menu: back to the party menu, nothing changed
reset_edge("MOON_STONE")
objet_menu(SLOT)
gx.press("b", after=30)
gx.until_called(T.MENU, None, max_frames=300)
gx.tick(20)
check("B on the OBJET menu: the party menu again, nothing changed",
      T.item_of(gx, SLOT) == C("MOON_STONE") and T.bag(gx) == [(C(n), q) for n, q in BIG] and "DONNER" not in T.entry_names(gx), T.entry_names(gx))
leave()
# B at the YES / NO box: nothing moved
reset_edge("MOON_STONE")
t = held_menu(SLOT, "DONNER", [("bag", 6), "b"])
check("B at the 'Changer d'objet?' box: nothing moved",
      "Changer" in t and T.item_of(gx, SLOT) == C("MOON_STONE") and T.bag(gx) == [(C(n), q) for n, q in BIG], (t, T.bag(gx)))
leave()
# 4 field moves: COUPE, VOL, SURF, FORCE, then STATS / ORDRE / OBJET / RETOUR (8 entries); STATS still opens this Pokémon
T.set_moves(gx, FIELD, ["CUT", "FLY", "SURF", "STRENGTH"])
T.open_party(gx)
T.choose_mon(gx, FIELD)
names = T.entry_names(gx)
check("4 field moves: COUPE / VOL / SURF / FORCE + STATS / ORDRE / OBJET / RETOUR (8 entries)",
      names == ["COUPE", "VOL", "SURF", "FORCE", "STATS", "ORDRE", "OBJET", "RETOUR"], names)
sheet.shot("6 Pokémon menu with 4 field moves")
gx.snap("pokemon_menu_4_field_moves")
gx.watch("StatusScreen")
n = gx.hits["StatusScreen"]
T.pick_entry(gx, "STATS")
gx.until(lambda: gx.hits["StatusScreen"] > n, None, max_frames=300)
check("STATS (8-entry menu): opens the status screen of the same Pokémon", gx.r8("wWhichPokemon") == FIELD, gx.r8("wWhichPokemon"))
gx.press("b", after=30)
gx.press("b", after=30)
leave()
T.set_moves(gx, FIELD, ["SURF"])
check("the overworld is intact after the menus", gx.ready())

path = sheet.save(pathlib.Path(os.environ.get("GX_OUT") or pathlib.Path.home() / "Images" / "pokemon-gx-tests") / "b96" / "party_menu_sheet.png")
print("contact sheet:", path)
gx.close()
print("ALL OK" if ok else "FAILURES")
raise SystemExit(0 if ok else 1)
