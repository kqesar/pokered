"""B9.6: the PC release and the Day Care with held items (docs/held-items-ui.md), debug ROM, real screens and scripts.

  - releasing a Pokémon from the PC gives its held item back to the bag ("Pris ... de ..."); with no room for it "Le SAC
    est plein." and the Pokémon stays in the box (the item too); an item that stacks onto one in a full bag has room; a held
    byte that is not holdable (a key item) is dropped, never put in the bag; an egg is refused as before;
  - the Day Care keepers no longer ask about the PIERRE STASE (the old question is gone, even with the stone in the bag): the
    bits 3-4 of sGXBreedFlags stay off; a Pokémon deposited with an item gets it back at the withdrawal;
  - CreateEgg, hundreds of calls with the real `Random`: a parent that holds the PIERRE STASE passes its nature (slot 1, slot 2,
    a Ditto in either slot, the partner of a Ditto), both holding it: both natures come out (50 / 50); another item or none: the
    egg's own draw; a held byte that is not a nature is ignored; the egg holds nothing and takes the ball of the mother (the
    partner of a Ditto), a MASTER BALL becoming a POKE BALL;
  - the old man of Route 5 still gives the stone once (a full bag: 'trop chargé', then the next talk), and his text says what it is for."""
import os, sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import breeding_tools as B
import daycare_tools as D
import held_tools as T

gx = GX("b96_pc_daycare", video=False, feature="b96")
gx.boot_debug()
gx.encounters = False
D.watch(gx)
C = gx.const
M = "HandleMenuInput"
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


NAT, ITEM, BALL = C("MON_NATURE"), C("MON_ITEM"), C("MON_BALL")
EVERSTONE, EGG = C("EVERSTONE"), C("EGG")
MARK = 0x80
NEW = 5
OFF = 23                   # a Day Care slot: in-use byte, name, OT, then the 33-byte box struct
male, female = (0xFF, 0xFF), (0x00, 0x00)

# ================================================================ the PC: RELACHER
BOX_LEN = 33


def box_put(i, species, item):
    """Box slot i = a plain `species` (name, OT, level 20) holding `item`."""
    base = gx.addr("wBoxMon1") + i * BOX_LEN
    for k in range(BOX_LEN):
        gx.set_mem(base + k, gx.mem(gx.addr("wPartyMon1") + 3 * 44 + k))     # (Kadabra of the debug party)
    gx.w8("wBoxMon1", C(species), i * BOX_LEN)
    gx.w8("wBoxSpecies", C(species), i)
    gx.w8("wBoxSpecies", 0xFF, i + 1)
    for k in range(11):
        gx.set_mem(gx.addr("wBoxMonOT") + i * 11 + k, gx.mem(gx.addr("wPartyMonOT") + 3 * 11 + k))
        gx.set_mem(gx.addr("wBoxMonNicks") + i * 11 + k, gx.mem(gx.addr("wPartyMonNicks") + 3 * 11 + k))
    gx.w8("wBoxMon1BoxLevel", 20, i * BOX_LEN)
    T.set_item(gx, i, item, where="box")
    gx.w8("wBoxCount", i + 1)


def open_pc():
    gx.set_event("EVENT_GOT_BOX_LINK", True)
    gx.start_menu("PC")
    gx.until_called(M, None, max_frames=900)
    gx.tick(20)
    gx.press("a", after=30)
    gx.a_until(lambda: gx.on_screen("STOCKER"), 20, gap=40)
    gx.tick(20)


def release(index, until, shot=None, presses=500):
    """From the PC menu: RELACHER, the box mon `index`, YES; A every 40 frames until a text with `until`; the texts."""
    gx.menu_select(2)
    gx.press("a", after=1)
    gx.until_called(M, None, max_frames=300)
    gx.tick(30)
    gx.menu_select(index)
    gx.press("a", after=1)
    seen = []
    for k in range(presses):
        gx.tick()
        line = " ".join(gx.screen_text(1, y, 18).strip() for y in range(13, 17)).strip()
        if line and line not in seen:
            seen.append(line)
            if shot and any("tient" in s or "Pris" in s or "plein" in s for s in seen):
                gx.tick(40)
                gx.snap(shot)
                shot = None
        if any(until in s for s in seen):
            break
        if k % 40 == 39:
            gx.press("a", after=0)
    return " | ".join(seen)


T.set_bag(gx, [("POTION", 2)])
box_put(0, "KADABRA", "LEFTOVERS")
box_put(1, "KADABRA", "BICYCLE")           # not holdable: dropped
box_put(2, "KADABRA", None)
open_pc()
t = release(0, "Adieu", shot="pc_release_item")
check("RELACHER: the LEFTOVERS go to the bag, the Pokémon is released, 'Pris ... de ...'",
      T.qty(gx, "LEFTOVERS") == 1 and gx.r8("wBoxCount") == 2 and "Pris" in t, (T.bag(gx), gx.r8("wBoxCount"), t))
check("... the next one moved up (its byte is the key item)", T.item_of(gx, 0, "box") == C("BICYCLE"), T.item_of(gx, 0, "box"))
gx.until_called(M, None, max_frames=300)
gx.tick(30)
before = T.bag(gx)
t = release(0, "Adieu")
check("RELACHER of a Pokémon whose byte is a key item: released, nothing added to the bag (no BICYCLE)",
      gx.r8("wBoxCount") == 1 and T.bag(gx) == before and "Pris" not in t, (T.bag(gx), t))
gx.until_called(M, None, max_frames=300)
gx.tick(30)

# a full bag
box_put(0, "KADABRA", "MOON_STONE")
box_put(1, "KADABRA", "POTION")
T.set_bag(gx, [(n, 1) for n in ("POTION", "ANTIDOTE", "BURN_HEAL", "ICE_HEAL", "AWAKENING", "PARLYZ_HEAL", "SUPER_POTION",
                                "HYPER_POTION", "MAX_POTION", "FULL_HEAL", "REVIVE", "ESCAPE_ROPE", "REPEL", "POKE_BALL",
                                "GREAT_BALL", "ULTRA_BALL", "FOCUS_BAND", "SOOTHE_BELL", "LEFTOVERS", "BERRY")])
check("the bag is full", gx.r8("wNumBagItems") == 20)
before = T.bag(gx)
t = release(0, "plein", shot="pc_release_bag_full")
check("RELACHER with a full bag: 'Le SAC est plein.', the Pokémon and its item stay",
      gx.r8("wBoxCount") == 2 and T.item_of(gx, 0, "box") == C("MOON_STONE") and T.bag(gx) == before, (gx.r8("wBoxCount"), t))
for _ in range(6):
    gx.press("a", after=30)
    if gx.hits[M] and gx.on_screen("RETOUR"):
        break
gx.until_called(M, None, max_frames=300)
gx.tick(30)
gx.menu_select(1)                           # its list is back: the POTION one stacks onto the POTION of the bag
gx.press("a", after=1)
seen = []
for k in range(500):
    gx.tick()
    line = " ".join(gx.screen_text(1, y, 18).strip() for y in range(13, 17)).strip()
    if line and line not in seen:
        seen.append(line)
    if any("Adieu" in s for s in seen):
        break
    if k % 40 == 39:
        gx.press("a", after=0)
check("RELACHER of a POTION in a full bag that has a POTION stack: it stacks (2) and the Pokémon goes",
      T.qty(gx, "POTION") == 2 and gx.r8("wBoxCount") == 1 and gx.r8("wNumBagItems") == 20, (T.qty(gx, "POTION"), " | ".join(seen)))
gx.close()

# ================================================================ the Day Care
gx = GX("b96_daycare", video=False, feature="b96")
gx.boot_debug()
gx.encounters = False
D.watch(gx)
C = gx.const


def set_slot_byte(who, off, value):
    if who == 1:
        gx.set_mem(gx.addr("wDayCareInUse") + OFF + off, value)
    else:
        gx.set_sram(1, gx.addr("sGXDayCare2InUse") + OFF + off, bytes([value]))


def pair(s1, s2, n1, n2, i1=None, i2=None, b1=0, b2=0, mother=2):
    """Slot 1 is the male and slot 2 the female (the mother), or the other way round with mother=1."""
    B.clear_slots(gx)
    B.put_slot(gx, 1, s1, dvs=female if mother == 1 else male, otid=0x1111)
    B.put_slot(gx, 2, s2, dvs=male if mother == 1 else female, otid=0x2222)
    for who, n, i, b in ((1, n1, i1, b1), (2, n2, i2, b2)):
        set_slot_byte(who, NAT, n)
        set_slot_byte(who, ITEM, C(i) if i else 0)
        set_slot_byte(who, BALL, b)


def make_egg():
    B.set_party_size(gx, NEW)
    gx.call("CreateEgg")
    return B.party_mon(gx, NEW)


EGG_SLOTS = set()


def natures(n):
    out = []
    for _ in range(n):
        egg = make_egg()
        EGG_SLOTS.add(egg[NAT] >> 5 & 3)
        out.append(egg[NAT] & 0x9F)
    return out


N = 400
for label, s1, s2, n1, n2, i1, i2, want in [
        ("slot 1 holds", "PIDGEOTTO", "PIDGEY", MARK | 3, MARK | 19, "EVERSTONE", None, {MARK | 3}),
        ("slot 2 holds", "PIDGEOTTO", "PIDGEY", MARK | 3, MARK | 19, None, "EVERSTONE", {MARK | 19}),
        ("slot 1 holds, the mother is in slot 2", "PIDGEY", "PIDGEOTTO", MARK | 24, MARK | 0, "EVERSTONE", None, {MARK | 24}),
        ("slot 2 holds nature 0", "PIDGEOTTO", "PIDGEY", MARK | 3, MARK | 0, None, "EVERSTONE", {MARK | 0}),
        ("a Ditto in slot 1 holds", "DITTO", "PIDGEY", MARK | 12, MARK | 7, "EVERSTONE", None, {MARK | 12}),
        ("a Ditto in slot 2 holds", "PIDGEY", "DITTO", MARK | 7, MARK | 21, None, "EVERSTONE", {MARK | 21}),
        ("the partner of a Ditto holds", "DITTO", "PIDGEY", MARK | 12, MARK | 7, None, "EVERSTONE", {MARK | 7}),
        ("both hold it: both natures come out", "PIDGEOTTO", "PIDGEY", MARK | 3, MARK | 19, "EVERSTONE", "EVERSTONE", {MARK | 3, MARK | 19}),
        ("slot 1 holds $a3 (bit 5 set): nature 3, clean byte", "PIDGEOTTO", "PIDGEY", MARK | 0x20 | 3, MARK | 19, "EVERSTONE", None, {MARK | 3})]:
    pair(s1, s2, n1, n2, i1, i2)
    got = set(natures(N))
    check(f"{label}: {N} eggs, natures {sorted(g & 31 for g in got)}", got == want, sorted(got))
# both hold it: 50 / 50
pair("PIDGEOTTO", "PIDGEY", MARK | 3, MARK | 19, "EVERSTONE", "EVERSTONE")
got = natures(1000)
a = got.count(MARK | 3)
check("both hold it: slot 1 about 500 of 1000 (within 5 sigma)", abs(a - 500) <= 5 * 15.8 and a + got.count(MARK | 19) == 1000, a)
# nobody, or another item: the egg's own draw, uniform over the 25
for label, i1, i2 in (("nobody holds it", None, None), ("a BERRY held", "BERRY", "LEFTOVERS")):
    pair("PIDGEOTTO", "PIDGEY", MARK | 3, MARK | 19, i1, i2)
    got = natures(5000)
    counts = [got.count(MARK | n) for n in range(25)]
    mean, sd = 5000 / 25, (5000 * (1 / 25) * (24 / 25)) ** 0.5
    check(f"{label}: 5000 eggs, every nature 0-24, counts within 5 sigma of {mean:.0f}",
          sum(counts) == 5000 and all(abs(c - mean) <= 5 * sd for c in counts), (min(counts), max(counts)))
for label, byte in (("no marker (3)", 3), ("25", MARK | 25), ("bits 0-4 = 31", MARK | 31), ("$ff", 0xFF), ("0", 0)):
    pair("PIDGEOTTO", "PIDGEY", byte, byte, "EVERSTONE", "EVERSTONE")
    got = natures(200)
    check(f"a holder byte that is not a nature ({label}): ignored, the egg's own draw (a valid nature, varied)",
          all(MARK <= g < MARK + 25 for g in got) and len(set(got)) > 10, (len(set(got)),))
check("every egg has an ability slot (1, 2 or, since B9.10, the hidden 3) next to the inherited nature (B9.3)", EGG_SLOTS and EGG_SLOTS <= {1, 2, 3}, EGG_SLOTS)

# the egg holds nothing, its ball is the mother's (a MASTER BALL becomes a POKE BALL)
for label, s1, s2, b1, b2, want, mother in [
        ("mother (slot 2) in an ULTRA BALL", "PIDGEOTTO", "PIDGEY", 1, 2, 2, 2),
        ("mother (slot 2) in a MASTER BALL: a POKE BALL", "PIDGEOTTO", "PIDGEY", 1, 3, 0, 2),
        ("mother (slot 1) in a SAFARI BALL", "PIDGEY", "PIDGEOTTO", 4, 2, 4, 1),
        ("a Ditto in slot 1: the partner (slot 2) gives the ball", "DITTO", "PIDGEY", 1, 2, 2, 2),
        ("a Ditto in slot 2: the partner (slot 1) gives the ball", "PIDGEY", "DITTO", 3, 1, 0, 1)]:
    pair(s1, s2, MARK | 3, MARK | 4, "EVERSTONE", "BERRY", b1, b2, mother)
    eggs = [make_egg() for _ in range(40)]
    check(f"{label}: egg ball {want}, holds nothing",
          all(e[BALL] & 15 == want and e[ITEM] == 0 for e in eggs), {(e[BALL], e[ITEM]) for e in eggs})

# ---------------------------------------------------------------- the keepers
TEXTS = {}
D.enter(gx)
D.set_money(gx, 99999)
B.clear_slots(gx)
T.set_bag(gx, [("EVERSTONE", 1), ("POTION", 3)])


def setup_party():
    B.set_party_size(gx, 6)
    for i in range(6):
        gx.w8("wPartyMon1Moves", C("TACKLE"), i * 44)
        for k in (1, 2, 3):
            gx.w8("wPartyMon1Moves", 0, i * 44 + k)
        gx.w8("wPartyMon1PP", 35, i * 44)
    for i, (species, dvs) in ((2, ("PIDGEY", male)), (3, ("PIDGEOTTO", female))):
        gx.w8("wPartySpecies", C(species), i)
        gx.w8("wPartyMon1", C(species), i * 44)
        gx.w8("wPartyMon1DVs", dvs[0], i * 44)
        gx.w8("wPartyMon1DVs", dvs[1], i * 44 + 1)
        gx.w16("wPartyMon1OTID", 0x1111, i * 44)
        gx.w8("wPartyMon1Nature", MARK | (i + 1), i * 44)
        T.set_item(gx, i, None)


ROW = {"PIDGEY": 2, "PIDGEOTTO": 3}
ITEM_OFF = C("MON_ITEM")


def deposit(who, species, item=None):
    setup_party()
    if item:
        T.set_item(gx, ROW[species], item)
    return D.joined(D.converse(gx, who, ["yes", ROW[species]], learn_wait=False))


def withdraw(who):
    B.set_party_size(gx, 5)
    return D.joined(D.converse(gx, who, ["yes"], learn_wait=False))


t = deposit("gentleman", "PIDGEY", "BERRY")
check("the PIERRE STASE in the bag, the gentleman keeps a Pokémon holding a BERRY: no question about the stone, no bit set",
      D.slot1(gx)["in_use"] == 1 and "PIERRE STASE" not in t and B.raw_flags(gx) >> 3 & 3 == 0, t)
check("the Day Care keeps the held item (BERRY) in its slot", D.slot1(gx)["raw"][OFF + ITEM_OFF] == C("BERRY"), D.slot1(gx)["raw"][OFF + ITEM_OFF])
withdraw("gentleman")
check("the Pokémon taken back holds the BERRY", D.slot1(gx)["in_use"] == 0 and T.item_of(gx, gx.r8("wPartyCount") - 1) == C("BERRY"),
      (T.item_of(gx, gx.r8("wPartyCount") - 1),))
t = deposit("granny", "PIDGEOTTO", "EVERSTONE")
check("the old woman: no question either, the stone is kept by the Pokémon (slot 2), the bits stay off",
      D.slot2(gx)["in_use"] == 1 and "PIERRE STASE" not in t and B.raw_flags(gx) >> 3 & 3 == 0
      and D.slot2(gx)["raw"][OFF + ITEM_OFF] == EVERSTONE, t)
withdraw("granny")
check("taken back with the stone in the paw", D.slot2(gx)["in_use"] == 0 and T.item_of(gx, gx.r8("wPartyCount") - 1) == EVERSTONE)

# ---------------------------------------------------------------- the old man: the gift, once
D.go_outside(gx)
B.clear_slots(gx)
B.set_flags(gx, given=False)
T.set_bag(gx, [("POTION", 3)])


def stones():
    return T.qty(gx, "EVERSTONE")


def talk(answers=(), shots=None):
    return D.joined(D.converse(gx, "oldman", answers, shots=shots, learn_wait=False))


T.set_bag(gx, [(n, 1) for n in ("POTION", "ANTIDOTE", "BURN_HEAL", "ICE_HEAL", "AWAKENING", "PARLYZ_HEAL", "SUPER_POTION",
                                "HYPER_POTION", "MAX_POTION", "FULL_HEAL", "REVIVE", "ESCAPE_ROPE", "REPEL", "POKE_BALL",
                                "GREAT_BALL", "ULTRA_BALL", "FOCUS_BAND", "SOOTHE_BELL", "LEFTOVERS", "BERRY")])
t = talk()
check("a full bag: 'trop chargé', no stone, the 'given' bit stays off", "chargé" in t and stones() == 0 and not B.raw_flags(gx) >> 5 & 1, t)
T.set_bag(gx, [("POTION", 3)])
t = talk(shots={"cadeau": "oldman_gift", "Fais-la": "oldman_use"})
check("the next talk: the stone is given (1), the bit is on, the text says what it does (no more evolution, the NATURE)",
      stones() == 1 and B.raw_flags(gx) >> 5 & 1 and "PIERRE STASE" in t and "évoluera plus" in t and "NATURE" in t, t)
t = talk()
check("a second talk: no second stone", stones() == 1 and "cadeau" not in t, t)

gx.close()
print("ALL OK" if ok else "FAILURES")
raise SystemExit(0 if ok else 1)
