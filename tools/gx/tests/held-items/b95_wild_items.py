"""B9.5: the items wild Pokémon hold (data/pokemon/wild_items.asm, docs/held-items.md "Wild holds").

  table     the generated table has one (common, rare) pair per species index, the plan's list: its species, its items
            (tools/gx/gen_wild_items.py WILD), nothing for the others; every item is a held item of Batch 9.
  rates     HeldLoadEnemy on a wild Pokémon with every Random draw 0-255 forced: exactly 128 give the common item
            (50 %), the next 13 the rare one (5 %), the others none; two equal items are held at every draw; a
            species without an entry never holds one (the draws are not even made).
  battle    a real wild encounter of RONFLEX (RESTES twice) sends it out holding RESTES; a Transformed Pokémon (the
            Ditto of a catch) keeps its item; a Pokémon loaded outside a battle holds nothing.
  catch     a caught Pokémon keeps its item (AddPartyMon of a capture, SendNewMonToBox when the party is full); one
            that ate its berry holds nothing."""
import sys
import pathlib
import re

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO
import gen_wild_items as G

gx = GX("b95_wild_items", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


# ---------------------------------------------------------------- the table
rows = G.species_rows()
text = (REPO / "data/pokemon/wild_items.asm").read_text()
entries = re.findall(r"^\twild_items (\w+), (\w+) ; \$([0-9A-F]{2}) (\w+)$", text, re.M)
check("table: one entry per species index", len(entries) == len(rows) == C("NUM_POKEMON_INDEXES"), (len(entries), len(rows)))
by_const = {const: (a, b) for a, b, _, const in entries}
want = {const: G.WILD.get(name, (0, 0)) for _, const, name in rows}
want = {k: (str(a or 0), str(b or 0)) for k, (a, b) in want.items()}
check("table: the plan's species hold their items, the others none", by_const == want,
      [(k, by_const.get(k), v) for k, v in want.items() if by_const.get(k) != v][:3])
HELD = {"LEFTOVERS", "BERRY", "GOLD_BERRY", "MIRACLEBERRY", "FOCUS_BAND", "QUICK_CLAW", "LIGHT_BALL", "LUCKY_PUNCH",
        "STICK", "THICK_CLUB", "METAL_POWDER", "LUCKY_EGG", "SMOKE_BALL", "EVERSTONE", "KINGS_ROCK", "METAL_COAT",
        "DRAGON_SCALE"}
check("table: every item is a held item of Batch 9", all(i == "0" or i in HELD for pair in by_const.values() for i in pair))
check("table: as many species with an item as the generator lists", sum(1 for p in by_const.values() if p != ("0", "0")) == len(G.WILD), len(G.WILD))

# ---------------------------------------------------------------- Random, forced for the held-item routines
forced = []
drawn = []
held_bank, held_lo = gx.sym["HeldItemsActive"]
bank, addr = gx.sym["Random"]
rf = gx.pb.register_file


def random_hook(_):
    m = gx.pb.memory
    sp = rf.SP
    ret = m[sp] | m[sp + 1] << 8
    if forced and gx.r8("hLoadedROMBank") == held_bank and held_lo <= ret < 0x8000:
        a = forced.pop(0)
        drawn.append(a)
        rf.A = a
        rf.PC = ret
        rf.SP = sp + 2


gx.pb.hook_register(bank, addr, random_hook, None)


def roll(species, draw):
    forced[:] = [draw]
    drawn.clear()
    gx.call("HeldLoadEnemy", on_start=lambda: (gx.w8("wIsInBattle", 1), gx.w8("wEnemyMonSpecies2", C(species)),
                                               gx.w8("wEnemyBattleStatus3", 0), gx.w8("wLinkState", 0), gx.w8("wEnemyMonItem", 0xEE)),
            on_return=lambda: gx.w8("wIsInBattle", 0))
    return gx.r8("wEnemyMonItem"), len(drawn)


RATES = (("RATTATAC", "BERRY", "GOLD_BERRY"), ("PIKACHU", "BERRY", "LIGHT_BALL"), ("LEVEINARD", "LUCKY_PUNCH", "LUCKY_EGG"),
         ("MIAOUSS", "0", "QUICK_CLAW"), ("RONDOUDOU", "BERRY", "0"))
SPECIES = {name: const for _, const, name in rows}
for french, common, rare in RATES:
    species = SPECIES[french]
    counts = {}
    for draw in range(256):
        item, n = roll(species, draw)
        counts[item] = counts.get(item, 0) + 1
        if draw in (0, 127):
            check(f"rates: {french} draw {draw} -> the common item", item == (C(common) if common != "0" else 0) and n == 1, hex(item))
        if draw in (128, 140):
            check(f"rates: {french} draw {draw} -> the rare item", item == (C(rare) if rare != "0" else 0) and n == 1, hex(item))
        if draw in (141, 255):
            check(f"rates: {french} draw {draw} -> none", item == 0 and n == 1, hex(item))
    c_item = C(common) if common != "0" else 0
    r_item = C(rare) if rare != "0" else 0
    exp = {}
    for it, k in ((c_item, 128), (r_item, 13), (0, 115)):
        exp[it] = exp.get(it, 0) + k
    check(f"rates: {french}: 256 draws give {exp} (50 % common, 5 % rare)", counts == exp, counts)
for french, item in (("RONFLEX", "LEFTOVERS"), ("MEW", "MIRACLEBERRY")):
    got = [roll(SPECIES[french], d) for d in (0, 100, 128, 141, 255)]
    check(f"rates: {french} holds {item} at every draw, with no draw", got == [(C(item), 0)] * 5, got)
got = [roll("PIDGEY", d) for d in (0, 128, 255)]
check("rates: PIDGEY (no entry) holds nothing and draws nothing", got == [(0, 0)] * 3, got)

# the stack and the registers: HeldLoadEnemy (a hook routine) keeps them
regs = gx.call("HeldLoadEnemy", regs={"B": 0x41, "C": 0x42, "D": 0x43, "E": 0x44, "HL": 0xC555},
               on_start=lambda: (gx.w8("wIsInBattle", 1), gx.w8("wEnemyMonSpecies2", C("PIDGEY")), gx.w8("wEnemyBattleStatus3", 0)),
               on_return=lambda: gx.w8("wIsInBattle", 0))
check("rates: bc, de and hl as the routine leaves them (the hook keeps them)", (regs["B"], regs["C"], regs["D"], regs["E"]) == (0x41, 0x42, 0x43, 0x44),
      regs)

# ---------------------------------------------------------------- a Transformed Pokémon, outside a battle
forced[:] = [0]
gx.call("HeldLoadEnemy", on_start=lambda: (gx.w8("wIsInBattle", 1), gx.w8("wEnemyMonSpecies2", C("RATTATA")), gx.w8("wLinkState", 0),
                                          gx.w8("wEnemyBattleStatus3", 1 << C("TRANSFORMED")), gx.w8("wEnemyMonItem", C("QUICK_CLAW"))),
        on_return=lambda: (gx.w8("wIsInBattle", 0), gx.w8("wEnemyBattleStatus3", 0)))
check("a Transformed wild Pokémon (the Ditto of a catch) keeps its item", gx.r8("wEnemyMonItem") == C("QUICK_CLAW") and forced == [0],
      hex(gx.r8("wEnemyMonItem")))
gx.call("HeldLoadEnemy", on_start=lambda: (gx.w8("wIsInBattle", 0), gx.w8("wEnemyMonSpecies2", C("SNORLAX")), gx.w8("wEnemyMonItem", C("QUICK_CLAW"))))
check("a Pokémon loaded outside a battle (a gift sent to a box) holds nothing", gx.r8("wEnemyMonItem") == 0)
forced.clear()

# ---------------------------------------------------------------- a real encounter
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.w8("wCurEnemyLevel", 30)
gx.w8("wCurOpponent", C("SNORLAX"))
assert gx.battle_menu(), "no battle"
check("battle: a wild RONFLEX is sent out holding RESTES", gx.r8("wEnemyMonItem") == C("LEFTOVERS"), hex(gx.r8("wEnemyMonItem")))

# ---------------------------------------------------------------- catch
count = gx.r8("wPartyCount")
gx.w8("wEnemyMonItem", C("KINGS_ROCK"))
gx.w8("wPartyCount", 5)
gx.w8("wPartySpecies", 0xFF, 5)
gx.w8("wCurPartySpecies", C("SNORLAX"))
gx.w8("wMonDataLocation", 0)
with gx.stub("AskName"):
    gx.call("AddPartyMon", {"HL": 0}, max_frames=900)
raw = gx.struct33(5)
check("catch: AddPartyMon of a capture keeps the item of the battle", raw[C("MON_ITEM")] == C("KINGS_ROCK"), hex(raw[C("MON_ITEM")]))
gx.w8("wPartyCount", count)
gx.w8("wEnemyMonItem", C("GOLD_BERRY"))
box = gx.r8("wBoxCount")
gx.w8("wCurPartySpecies", C("SNORLAX"))
with gx.stub("AskName"):
    gx.call("SendNewMonToBox", max_frames=900)
raw = gx.struct33(gx.r8("wBoxCount") - 1, "box")
check("catch: SendNewMonToBox (party full) keeps the item of the battle", gx.r8("wBoxCount") == box + 1 and raw[C("MON_ITEM")] == C("GOLD_BERRY"),
      (box, gx.r8("wBoxCount"), hex(raw[C("MON_ITEM")])))
gx.w8("wBoxCount", box)
gx.w8("wEnemyMonItem", 0)
gx.w8("wPartyCount", 5)
gx.w8("wPartySpecies", 0xFF, 5)
with gx.stub("AskName"):
    gx.call("AddPartyMon", {"HL": 0}, max_frames=900)
check("catch: a Pokémon that ate its berry (wEnemyMonItem 0) is caught holding nothing", gx.struct33(5)[C("MON_ITEM")] == 0)
gx.w8("wPartyCount", count)

gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
