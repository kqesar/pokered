"""11.5, the machines of an older save move into the TM bits (idempotent, no version gate; docs/save-v6-plan.md "Items: I1, and the machine ids").
Release ROM, REAL old saves: fixtures/v5_gx90_machines.sav is a file the 9.0 release wrote with TM THUNDERBOLT x3, HM SURF, TM EARTHQUAKE x2 in
the bag and TM BLIZZARD x4, HM STRENGTH, TM PSYCHIC x5, TM THUNDERBOLT x2 in the PC box (the bag never opened).

  load        CONTINUE: no machine id (item >= HM01) is left in the bag or the PC box, every machine is a bit of wTMCaseFlags (THUNDERBOLT,
              SURF, EARTHQUAKE, BLIZZARD, STRENGTH, PSYCHIC: 6 bits, the extra copies are one bit), the other items are untouched and
              in their order, the TM CASE is in the bag
  idem        the routine run again changes nothing; a reset without saving and a second CONTINUE give the same state; saved, the file
              holds the bits and no machine in either list, and loads the same
  no gate     a v6 file (written by this build) in which a machine id is put in the bag and the PC box (an old build's leftover, a
              hand-edited file) is migrated at its next CONTINUE too
  elevators   (I1) the elevator floors are not items: the item names and prices have no floor rows, FloorNames has 14 names
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "save-compat"))
from harness import GX, REPO
import v6_tools as V

FIX = V.FIX
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}", flush=True)


def boot(tag, sav, rtc):
    g = GX(f"b115d_{tag}", debug=False, sav=sav, rtc=rtc, feature="moves16", video=False)
    g.encounters = False
    assert g.continue_game(), f"{tag}: CONTINUE"
    g.settle(stable=20)
    return g


def bag(g):
    return [(g.r8("wBagItems", 2 * i), g.r8("wBagItems", 2 * i + 1)) for i in range(g.r8("wNumBagItems"))]


def bits(g):
    return bytes(g.r8("wTMCaseFlags", i) for i in range(7))


def machine_ids(g):
    HM01 = g.const("HM01")
    return [i for i, _ in bag(g) if i >= HM01], [i for i, _ in g.pc_items() if i >= HM01]


meta = json.loads((FIX / "v5_gx90_machines.json").read_text())
sav, rtc = FIX / "v5_gx90_machines.sav", FIX / "v5_gx90_machines.rtc"
g = boot("v5", sav, rtc)
C = g.const
HM01 = C("HM01")
want_machines = ["TM_THUNDERBOLT", "HM_SURF", "TM_EARTHQUAKE", "TM_BLIZZARD", "HM_STRENGTH", "TM_PSYCHIC_M"]
before_bag = [(i, q) for i, q in meta["bag_items"]]
before_pc = [(i, q) for i, q in meta["pc_items"]]
kept_bag = [(i, q) for i, q in before_bag if i < HM01]
kept_pc = [(i, q) for i, q in before_pc if i < HM01]
check("fixture: the v5 file holds machines in both lists (the fixture is what the test says)",
      len(kept_bag) < len(before_bag) and len(kept_pc) < len(before_pc), (before_bag, before_pc))

# ---------------------------------------------------------------- load
b, p = machine_ids(g)
check("load: no machine id is left in the bag or in the PC box", not b and not p, (b, p))
check("load: every machine is a bit of the TM case (6 machines: the extra copies are one bit)",
      all(g.has_machine(m) for m in want_machines) and bin(int.from_bytes(bits(g), "little")).count("1") == 6, bits(g).hex())
check("load: the other items are untouched, in order (bag and PC)", [x for x in bag(g) if x[0] != C("TM_CASE")] == kept_bag and g.pc_items() == kept_pc,
      (bag(g), g.pc_items(), kept_bag, kept_pc))
check("load: the TM CASE is in the bag (the bag was never opened: the old route gave it at the first opening)", g.bag_index("TM_CASE") is not None, bag(g))
state = (bag(g), g.pc_items(), bits(g))

# ---------------------------------------------------------------- idempotent
g.call("MigrateMachinesToBits")
check("idem: the routine run again changes nothing", (bag(g), g.pc_items(), bits(g)) == state)
g.w8("wCurItem", 0x12)
g.w8("wItemQuantity", 0x34)
g.w8("wWhichPokemon", 0x56)
g.call("MigrateMachinesToBits")
check("idem: it keeps the item variables of its caller (wCurItem, wItemQuantity, wWhichPokemon)",
      (g.r8("wCurItem"), g.r8("wItemQuantity"), g.r8("wWhichPokemon")) == (0x12, 0x34, 0x56))
g.close()

# a reset without saving: the file is as it was (v5 or v6 written by the migration's commit), the load migrates again
g2 = boot("again", sav, rtc)
check("idem: a second CONTINUE of the same file gives the same bag, PC list and bits", (bag(g2), g2.pc_items(), bits(g2)) == state)
# saved: the bits and the lists are written; no machine in either
assert g2.save_game()
out = pathlib.Path("/var/tmp/gx/115/b115d_saved.sav")
out_rtc = pathlib.Path("/var/tmp/gx/115/b115d_saved.rtc")
g2.stop_save(str(out), str(out_rtc))
g2.close()
g3 = boot("saved", out, out_rtc)
check("saved: after SAUVER and a CONTINUE the state is the same (no machine in either list, the six bits)",
      (bag(g3), g3.pc_items(), bits(g3)) == state and not any(machine_ids(g3)), (bag(g3), g3.pc_items(), bits(g3).hex()))
saved_pc = g3.pc_items(saved=True)
check("saved: the saved copy of the PC list holds no machine either", all(i < HM01 for i, _ in saved_pc), saved_pc)

# ---------------------------------------------------------------- no version gate: a v6 file with machine ids put back
g3.give_item("TM_ICE_BEAM", 1)
g3.give_item("HM_CUT", 1)
g3.w8("wTMCaseFlags", 0, 0)  # (their bits are clear again)
for k in range(7):
    g3.w8("wTMCaseFlags", 0, k)
g3.set_pc_items(g3.pc_items() + [(C("TM_ICE_BEAM"), 3), (C("POTION"), 2), (C("TM_DIG"), 1)], saved=True)
assert g3.save_game()
g3.stop_save("/var/tmp/gx/115/b115d_v6dirty.sav", "/var/tmp/gx/115/b115d_v6dirty.rtc")
g3.close()
g4 = boot("v6dirty", "/var/tmp/gx/115/b115d_v6dirty.sav", "/var/tmp/gx/115/b115d_v6dirty.rtc")
check("no gate: the machines put back in a v6 file (bag and PC) are bits at the next CONTINUE",
      not any(machine_ids(g4)) and g4.has_machine("TM_ICE_BEAM") and g4.has_machine("HM_CUT") and g4.has_machine("TM_DIG"),
      (machine_ids(g4), bits(g4).hex()))
check("no gate: the plain PC item (POTION x2) is still there, in order", (C("POTION"), 2) in g4.pc_items(), g4.pc_items())

# ---------------------------------------------------------------- I1: the elevator floors are not items
names = (REPO / "data/items/names.asm").read_text()
prices = (REPO / "data/items/prices.asm").read_text()
check("I1: ItemNames and ItemPrices have no floor rows (assert_list_length NUM_ITEMS closes them)",
      "assert_list_length NUM_ITEMS\n" in names and "ETAGE" in names.split("FloorNames::")[1] and "FLOOR_" not in prices,
      names.split("FloorNames::")[0][-80:])
check("I1: 14 floors with their own numbers 1-14, the items end at $A1 and HM01 stays $C4: 34 ids ($A2-$C3) are free",
      C("NUM_FLOORS") == 14 and C("FLOOR_B2F") == 1 and C("FLOOR_B4F") == 14 and C("NUM_ITEMS") == 0xA1 and HM01 == 0xC4)
g4.close()
sys.exit(0 if ok else 1)
