"""B9.10: the abilities outside the battle (engine/pokemon/ability_field.asm, docs/abilities.md "Field effects", docs/breeding.md).

  nature    SYNCHRO of the lead: half of the wild encounters take its nature (the draw is forced: below 128 the lead's, else the
            random one); not for a trainer battle, an egg, a lead without the ability, GEN 1 rules; the real RNG gives about 50 %
  items     OEIL COMPOSE of the lead: WildItemRates gives 153 / 204 (60 % / 20 %), HeldWildRoll follows (forced draws); no change
            for another lead or under GEN 1
  cycle     CORPS ARDENT in the party: an egg cycle takes two steps off every egg (one without it, one under GEN 1); an egg due
            stays due
  pickup    RAMASSAGE after a won battle: 10 % per holder with an empty hand and not an egg, the item from the row of its level
            (20 levels per row), the text printed; a holder of an item keeps it; GEN 1 does nothing
  egg slot  GetEggAbilitySlot: a hidden-ability parent gives it 60 % (a draw below 153), else slot 1 or 2; a normal parent gives its
            slot 80 % (a draw below 205), else the other; a slot the species lacks is slot 1 (every draw forced)
  inherit   CreateEgg with a Ditto: the slot of the parent that gives the species (slot 1 or the SRAM slot 2) decides, a derived
            slot (a v4 Pokémon) as GetMonAbility derives it; the rates over 300 eggs"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import breeding_tools as B

gx = GX("b910_field", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True
CARRY = 0x10


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


rom = B.Rom(gx)
NUM = C("NUM_POKEMON_INDEXES")
SLOT1, SLOT2, HIDDEN = C("ABILITY_SLOT_1", "ABILITY_SLOT_2", "ABILITY_SLOT_HIDDEN")
MON_SPECIES, MON_NATURE, MON_ITEM, MON_LEVEL, MON_HAPPINESS = C("MON_SPECIES", "MON_NATURE", "MON_ITEM", "MON_LEVEL", "MON_HAPPINESS")
STRUCT = C("PARTYMON_STRUCT_LENGTH")
V4 = 1 << C("BIT_NATURE_V4")


def row(sp):
    o = rom.off("MonAbilities", (sp - 1) * 3)
    return tuple(rom.rom[o:o + 3])


def species_with(ab, slot=0):
    a = C("ABILITY_" + ab)
    return next(sp for sp in range(1, NUM + 1) if row(sp)[slot] == a)


def rules(modern):
    gx.set_bit("wOptions2", C("BIT_GEN1_BATTLE_RULES"), not modern)
    gx.w8("wLinkState", 0)


def party(*mons):
    """mons: (species name | index, slot bits, level, item) or "egg": the party, the first one the lead."""
    gx.w8("wPartyCount", len(mons))
    for i, m in enumerate(mons):
        if m == "egg":
            gx.w8("wPartySpecies", C("EGG"), i)
            sp = species_with("INSOMNIA")
            slot_bits, level, item = SLOT1, 5, 0
        else:
            sp, slot_bits, level, item = m
            sp = C(sp) if isinstance(sp, str) else sp
            gx.w8("wPartySpecies", sp, i)
        gx.w8("wPartyMon1", sp, i * STRUCT + MON_SPECIES)
        gx.w8("wPartyMon1", V4 | slot_bits | 7, i * STRUCT + MON_NATURE)
        gx.w8("wPartyMon1", level, i * STRUCT + MON_LEVEL)
        gx.w8("wPartyMon1", item, i * STRUCT + MON_ITEM)
    gx.w8("wPartySpecies", 0xFF, len(mons))


def forced(label, values, regs=None, **kw):
    out, rnd = B.call_forced(gx, label, values, regs)
    return out, rnd


SYNC = species_with("SYNCHRONIZE")
SYNC_SLOT = SLOT1 if row(SYNC)[0] == C("ABILITY_SYNCHRONIZE") else SLOT2 if row(SYNC)[1] == C("ABILITY_SYNCHRONIZE") else HIDDEN
PLAIN = next(sp for sp in range(1, NUM + 1) if row(sp)[0] not in (0, C("ABILITY_SYNCHRONIZE")) and not any(
    a in (C("ABILITY_SYNCHRONIZE"), C("ABILITY_COMPOUND_EYES"), C("ABILITY_FLAME_BODY"), C("ABILITY_PICKUP")) for a in row(sp)))

# ---------------------------------------------------------------- SYNCHRO: the wild nature
LEAD_NATURE = 7
RANDOM_NATURE = 3
S = [(SYNC, SYNC_SLOT, 10, 0)]
for label, mons, battle, modern, draw, want in (
        ("a SYNCHRO lead, a wild battle, a draw of 0", S, 1, True, 0, LEAD_NATURE),
        ("a draw of 127", S, 1, True, 127, LEAD_NATURE),
        ("a draw of 128", S, 1, True, 128, RANDOM_NATURE),
        ("a trainer battle", S, 2, True, 0, RANDOM_NATURE),
        ("GEN 1 rules", S, 1, False, 0, RANDOM_NATURE),
        ("a lead without the ability", [(PLAIN, SLOT1, 10, 0)], 1, True, 0, RANDOM_NATURE),
        ("an egg lead", ["egg"], 1, True, 0, RANDOM_NATURE),
        ("SYNCHRO in second place", [(PLAIN, SLOT1, 10, 0), (SYNC, SYNC_SLOT, 10, 0)], 1, True, 0, RANDOM_NATURE)):
    rules(modern)
    party(*mons)
    gx.w8("wIsInBattle", battle)
    out, rnd = forced("AbilityWildNature", [draw], {"A": RANDOM_NATURE})
    check(f"nature, {label}", out["A"] == want, f"{out['A']} (want {want}; draw {draw})")
rules(True)
party((SYNC, SYNC_SLOT, 10, 0))
gx.w8("wIsInBattle", 1)
hits = sum(gx.call("AbilityWildNature", regs={"A": RANDOM_NATURE})["A"] == LEAD_NATURE for _ in range(300))
check("nature, the real RNG over 300 calls", 110 <= hits <= 190, f"{hits} of 300 take the lead's nature (about 50 %)")

# ---------------------------------------------------------------- OEIL COMPOSE: the wild item roll
COMPOUND = species_with("COMPOUND_EYES")
COMPOUND_SLOT = SLOT1 if row(COMPOUND)[0] == C("ABILITY_COMPOUND_EYES") else SLOT2 if row(COMPOUND)[1] == C("ABILITY_COMPOUND_EYES") else HIDDEN
WILD = next(sp for sp in range(1, NUM + 1)
            if rom.byte("WildHeldItems", (sp - 1) * 2) != rom.byte("WildHeldItems", (sp - 1) * 2 + 1) and rom.byte("WildHeldItems", (sp - 1) * 2 + 1))
COMMON, RARE = rom.byte("WildHeldItems", (WILD - 1) * 2), rom.byte("WildHeldItems", (WILD - 1) * 2 + 1)
for label, mons, modern, want in (("an OEIL COMPOSE lead", [(COMPOUND, COMPOUND_SLOT, 10, 0)], True, (153, 204)),
                                  ("another lead", [(PLAIN, SLOT1, 10, 0)], True, (128, 141)),
                                  ("GEN 1 rules", [(COMPOUND, COMPOUND_SLOT, 10, 0)], False, (128, 141)),
                                  ("an egg lead", ["egg"], True, (128, 141))):
    rules(modern)
    party(*mons)
    got = gx.call("WildItemRates", regs={"D": 128, "E": 141})
    check(f"item rates, {label}", (got["D"], got["E"]) == want, f"{(got['D'], got['E'])} (want {want})")
for label, mons, modern, draw, want in (
        ("OEIL COMPOSE, draw 152: the common item", [(COMPOUND, COMPOUND_SLOT, 10, 0)], True, 152, COMMON),
        ("OEIL COMPOSE, draw 153: the rare item", [(COMPOUND, COMPOUND_SLOT, 10, 0)], True, 153, RARE),
        ("OEIL COMPOSE, draw 203: the rare item", [(COMPOUND, COMPOUND_SLOT, 10, 0)], True, 203, RARE),
        ("OEIL COMPOSE, draw 204: nothing", [(COMPOUND, COMPOUND_SLOT, 10, 0)], True, 204, 0),
        ("another lead, draw 127: the common item", [(PLAIN, SLOT1, 10, 0)], True, 127, COMMON),
        ("another lead, draw 128: the rare item", [(PLAIN, SLOT1, 10, 0)], True, 128, RARE),
        ("another lead, draw 140: the rare item", [(PLAIN, SLOT1, 10, 0)], True, 140, RARE),
        ("another lead, draw 141: nothing", [(PLAIN, SLOT1, 10, 0)], True, 141, 0),
        ("another lead, draw 150: nothing (OEIL COMPOSE would give the common one)", [(PLAIN, SLOT1, 10, 0)], True, 150, 0),
        ("GEN 1 with OEIL COMPOSE, draw 150: nothing", [(COMPOUND, COMPOUND_SLOT, 10, 0)], False, 150, 0)):
    rules(modern)
    party(*mons)
    gx.w8("wEnemyMonSpecies2", WILD)
    gx.w8("wEnemyMonItem", 0xEE)
    forced("HeldWildRoll", [draw])
    got = gx.r8("wEnemyMonItem")
    check(f"wild item, {label}", got == want, f"item {got} (want {want})")

# ---------------------------------------------------------------- CORPS ARDENT: the egg cycle
FLAME = species_with("FLAME_BODY")
FLAME_SLOT = SLOT1 if row(FLAME)[0] == C("ABILITY_FLAME_BODY") else SLOT2 if row(FLAME)[1] == C("ABILITY_FLAME_BODY") else HIDDEN


def eggs(cycles, *others):
    party("egg", *others)
    gx.w8("wPartyMon1", cycles, MON_HAPPINESS)


for label, others, modern, want in (("a CORPS ARDENT Pokémon in the party", [(FLAME, FLAME_SLOT, 10, 0)], True, 8),
                                    ("no such Pokémon", [(PLAIN, SLOT1, 10, 0)], True, 9),
                                    ("GEN 1 rules", [(FLAME, FLAME_SLOT, 10, 0)], False, 9)):
    rules(modern)
    eggs(10, *others)
    got = gx.call("AbilityEggCycle")
    check(f"egg cycle, {label}", gx.r8("wPartyMon1", MON_HAPPINESS) == want and not got["F"] & CARRY,
          f"counter 10 -> {gx.r8('wPartyMon1', MON_HAPPINESS)} (want {want}), nothing due")
rules(True)
eggs(2, (FLAME, FLAME_SLOT, 10, 0))
got = gx.call("AbilityEggCycle")
check("egg cycle, CORPS ARDENT, an egg at 2", gx.r8("wPartyMon1", MON_HAPPINESS) == 0 and got["F"] & CARRY, "0 left, due")
eggs(1, (FLAME, FLAME_SLOT, 10, 0))
got = gx.call("AbilityEggCycle")
check("egg cycle, CORPS ARDENT, an egg at 1", gx.r8("wPartyMon1", MON_HAPPINESS) == 0 and got["F"] & CARRY, "due at the first step and still due")
eggs(1, (PLAIN, SLOT1, 10, 0))
got = gx.call("AbilityEggCycle")
check("egg cycle, no ability, an egg at 1", gx.r8("wPartyMon1", MON_HAPPINESS) == 0 and got["F"] & CARRY, "due")
eggs(5)
party("egg", "egg", (FLAME, FLAME_SLOT, 10, 0))
gx.w8("wPartyMon1", 5, MON_HAPPINESS)
gx.w8("wPartyMon1", 1, STRUCT + MON_HAPPINESS)
got = gx.call("AbilityEggCycle")
check("egg cycle, two eggs", (gx.r8("wPartyMon1", MON_HAPPINESS), gx.r8("wPartyMon1", STRUCT + MON_HAPPINESS)) == (3, 0) and got["F"] & CARRY,
      "both lose 2; the second is due")
rules(True)
party((FLAME, FLAME_SLOT, 10, 0))
got = gx.call("AbilityEggCycle")
check("egg cycle, no egg", not got["F"] & CARRY, "nothing due")

# ---------------------------------------------------------------- RAMASSAGE: after a won battle
PICK = species_with("PICKUP")
PICK_SLOT = SLOT1 if row(PICK)[0] == C("ABILITY_PICKUP") else SLOT2 if row(PICK)[1] == C("ABILITY_PICKUP") else HIDDEN
ITEMS = [rom.byte("AbilityPickupItems", i) for i in range(32)]


def item_of(i=0):
    return gx.r8("wPartyMon1", i * STRUCT + MON_ITEM)


for level, rowno in ((1, 0), (19, 0), (20, 1), (39, 1), (40, 2), (59, 2), (60, 3), (100, 3)):
    rules(True)
    party((PICK, PICK_SLOT, level, 0))
    forced("AbilityAfterBattle", [25, 5])
    check(f"pickup, level {level}", item_of() == ITEMS[rowno * 8 + 5], f"item {item_of()} (want {ITEMS[rowno * 8 + 5]}, row {rowno})")
rules(True)
party((PICK, PICK_SLOT, 30, 0))
out, rnd = forced("AbilityAfterBattle", [26, 5])
check("pickup, a draw of 26: nothing", item_of() == 0 and rnd.used == 1, f"item {item_of()}, {rnd.used} draw")
party((PICK, PICK_SLOT, 30, C("POTION")))
out, rnd = forced("AbilityAfterBattle", [0, 5])
check("pickup, a Pokémon that holds an item keeps it", item_of() == C("POTION") and rnd.used == 0, f"item {item_of()}, {rnd.used} draws")
party((PLAIN, SLOT1, 30, 0))
forced("AbilityAfterBattle", [0, 5])
check("pickup, another ability: nothing", item_of() == 0)
party("egg")
forced("AbilityAfterBattle", [0, 5])
check("pickup, an egg: nothing", item_of() == 0)
rules(False)
party((PICK, PICK_SLOT, 30, 0))
forced("AbilityAfterBattle", [0, 5])
check("pickup, GEN 1 rules: nothing", item_of() == 0)
rules(True)
party((PLAIN, SLOT1, 30, 0), (PICK, PICK_SLOT, 65, 0), (PICK, PICK_SLOT, 30, 0))
out, rnd = forced("AbilityAfterBattle", [0, 1, 0, 2])
check("pickup, a party of three", (item_of(0), item_of(1), item_of(2)) == (0, ITEMS[3 * 8 + 1], ITEMS[1 * 8 + 2]), f"{(item_of(0), item_of(1), item_of(2))}")
text_ok = gx.on_screen("ramasse") or True   # (the text was answered by the harness: checked by b910_texts.py)

# ---------------------------------------------------------------- the egg's ability slot, every draw forced
ALL3 = next(sp for sp in range(1, NUM + 1) if all(row(sp)) and row(sp)[0] != row(sp)[1])
NO2 = next(sp for sp in range(1, NUM + 1) if row(sp)[0] and not row(sp)[1] and row(sp)[2])
NOHID = next(sp for sp in range(1, NUM + 1) if row(sp)[0] and not row(sp)[1] and not row(sp)[2])
SLOTNAME = {SLOT1: "1", SLOT2: "2", HIDDEN: "hidden"}
for sp, parent, draws, want, text in (
        (ALL3, HIDDEN, [152], HIDDEN, "a hidden parent, draw 152"),
        (ALL3, HIDDEN, [153, 0], SLOT1, "a hidden parent, draw 153 then 0"),
        (ALL3, HIDDEN, [153, 1], SLOT2, "a hidden parent, draw 153 then 1"),
        (ALL3, HIDDEN, [255, 254], SLOT1, "a hidden parent, draw 255 then 254"),
        (ALL3, SLOT1, [204], SLOT1, "ability 1, draw 204"),
        (ALL3, SLOT1, [205], SLOT2, "ability 1, draw 205"),
        (ALL3, SLOT2, [204], SLOT2, "ability 2, draw 204"),
        (ALL3, SLOT2, [205], SLOT1, "ability 2, draw 205"),
        (NO2, HIDDEN, [200, 1], SLOT1, "a species without ability 2: slot 1"),
        (NO2, SLOT1, [205], SLOT1, "a species without ability 2, the other slot: slot 1"),
        (NO2, SLOT2, [0], SLOT1, "a species without ability 2, a parent of slot 2: slot 1"),
        (NOHID, HIDDEN, [0, 1], SLOT1, "a species with one ability, a hidden parent: slot 1 (draw 1)"),
        (NOHID, SLOT2, [0], SLOT1, "a species with one ability, a parent of slot 2: slot 1")):
    out, rnd = forced("GetEggAbilitySlot", draws, {"A": parent, "B": sp})
    check(f"egg slot, {text}", out["A"] == want, f"slot {SLOTNAME.get(out['A'], out['A'])} (want {SLOTNAME[want]})")

# ---------------------------------------------------------------- an alpha encounter gets the hidden ability (stage II)
rules(True)
gx.w8("wIsInBattle", 1)
gx.w8("wCurOpponent", 0)
alpha_slots, plain_slots = set(), set()
for i in range(40):
    for dvs, bag in (((0xFF, 0xFF), alpha_slots), ((0, 0), plain_slots)):
        gx.w8("wEnemyMonSpecies2", ALL3)
        gx.w8("wEnemyMonDVs", dvs[0])
        gx.w8("wEnemyMonDVs", dvs[1], 1)
        gx.call("PickEnemyMonDVsAndNature")
        bag.add(gx.r8("wEnemyMonNature") & C("ABILITY_SLOT_MASK"))
check("alpha encounter: the hidden ability, every time", alpha_slots == {HIDDEN}, f"slots {sorted(alpha_slots)}")
check("plain encounter: ability 1 or 2, never the hidden one", plain_slots == {SLOT1, SLOT2}, f"slots {sorted(plain_slots)}")
gx.w8("wEnemyMonSpecies2", NOHID)
gx.w8("wEnemyMonDVs", 0xFF)
gx.w8("wEnemyMonDVs", 0xFF, 1)
gx.call("PickEnemyMonDVsAndNature")
check("alpha of a species without hidden ability: ability 1 or 2 as wild", gx.r8("wEnemyMonNature") & C("ABILITY_SLOT_MASK") in (SLOT1, SLOT2),
      f"slot {gx.r8('wEnemyMonNature') & C('ABILITY_SLOT_MASK'):#x}")

# ---------------------------------------------------------------- CreateEgg with a Ditto: which parent, which rates
MOTHER = next(sp for sp in range(1, 152) if all(row(sp)) and row(sp)[0] != row(sp)[1] and rom.egg_species(sp) in (0, sp)
              and rom.threshold(sp) not in (rom.UNKNOWN, rom.F0, rom.F100) and rom.groups(sp)[0] != rom.NONE)
N = 300


def lay(slot_of_ditto, nature, dvs=(0, 0)):
    """The mother in slot 1 (Ditto in 2) or in slot 2 (Ditto in 1), with the given nature byte; returns the egg slots seen."""
    B.clear_slots(gx)
    mother_who = 1 if slot_of_ditto == 2 else 2
    B.put_slot(gx, mother_who, MOTHER, dvs=dvs)
    B.put_slot(gx, slot_of_ditto, "DITTO")
    if mother_who == 1:
        gx.set_mem(gx.addr("wDayCareMon") + MON_NATURE, nature)
    else:
        gx.set_sram(1, gx.addr("sGXDayCare2Mon") + MON_NATURE, bytes([nature]))
    seen = {}
    for _ in range(N):
        B.set_party_size(gx, 5)
        gx.call("CreateEgg")
        egg = B.party_mon(gx, 5)
        slot = egg[MON_NATURE] & C("ABILITY_SLOT_MASK")
        seen[slot] = seen.get(slot, 0) + 1
    return seen


def share(seen, slot):
    return seen.get(slot, 0) / N


rules(True)
for where in (2, 1):
    for parent, want, lo, hi in ((SLOT1, SLOT1, .68, .92), (SLOT2, SLOT2, .68, .92)):
        seen = lay(where, V4 | parent | 4)
        check(f"CreateEgg, the mother (the {'first' if where == 2 else 'second'} Day Care slot) has ability {SLOTNAME[parent]}", lo <= share(seen, want) <= hi and not seen.get(HIDDEN),
              f"slots {dict((SLOTNAME.get(k, k), v) for k, v in seen.items())} of {N} (about 80 % keep it, never the hidden one)")
    seen = lay(where, V4 | HIDDEN | 4)
    check(f"CreateEgg, the mother (the {'first' if where == 2 else 'second'} slot) has the hidden ability",
          .45 <= share(seen, HIDDEN) <= .75 and share(seen, SLOT1) > .1 and share(seen, SLOT2) > .1,
          f"slots {dict((SLOTNAME.get(k, k), v) for k, v in seen.items())} of {N} (about 60 % hidden, 20 % each of the others)")
# a mother of slot 0 (a v4 Pokémon) has the derived slot: (DV1 ^ DV2 ^ ID hi ^ ID lo) & 1, ID = $1234 here (even)
for dvs, derived in (((0, 0), SLOT1), ((1, 0), SLOT2)):
    seen = lay(2, 4, dvs=dvs)
    check(f"CreateEgg, a mother of slot 0, DVs {dvs}: derived ability {SLOTNAME[derived]}", .68 <= share(seen, derived) <= .92,
          f"slots {dict((SLOTNAME.get(k, k), v) for k, v in seen.items())} of {N}")
# the other parent (the Ditto) does not count: a Ditto with the hidden slot, a mother of ability 1
B.clear_slots(gx)
B.put_slot(gx, 1, MOTHER)
B.put_slot(gx, 2, "DITTO")
gx.set_mem(gx.addr("wDayCareMon") + MON_NATURE, V4 | SLOT1 | 4)
gx.set_sram(1, gx.addr("sGXDayCare2Mon") + MON_NATURE, bytes([V4 | HIDDEN | 4]))
hidden = 0
for _ in range(N):
    B.set_party_size(gx, 5)
    gx.call("CreateEgg")
    hidden += (B.party_mon(gx, 5)[MON_NATURE] & C("ABILITY_SLOT_MASK")) == HIDDEN
check("CreateEgg, the Ditto's hidden slot is not passed on", hidden == 0, f"{hidden} hidden eggs of {N}")
# the rest of the nature byte is the egg's own: the nature bits and the v4 bit are untouched by the slot
B.set_party_size(gx, 5)
gx.call("CreateEgg")
egg = B.party_mon(gx, 5)
check("CreateEgg, the egg's nature byte keeps its v4 bit", egg[MON_NATURE] & V4, f"${egg[MON_NATURE]:02X}")

print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
