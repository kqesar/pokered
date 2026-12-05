"""Lot 14v, micro-scripts on the debug map (docs/script-vm.md "Lot 14v"): the commands a real map reaches only with a long set-up.

  checkpoke            the var is 1 for a species in the party (a word: a Johto species too), 0 for one that is not, and an egg of it does not count
  verbosegiveitemvar   the number of items comes from a variable (a variable the VM does not know reads 0: one item)
  opcodes              the 14v commands are appended after the 112 of 12.3 (a test pins their numbers: saves hold no script, but tests and docs do)"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from gxvm_session import VMSession

s = VMSession("b14v_micro")
gx = s.gx
C = s.C
asm = s.asm
run = s.run

s.enter_johto()
s.goto("GXJ_TEST_A", 0)
gx.tick(20)

# ===================================================================================================== opcodes
pins = ["follow", "stopfollow", "loadmenu", "verticalmenu", "closewindow", "checkpoke", "pokepic", "closepokepic", "catchtutorial",
        "verbosegiveitemvar", "giveegg", "trade", "elevator"]
ids = [C("gxs_" + n) for n in pins]
s.check("the 14v opcodes follow the 112 of 12.3, in order", ids == list(range(0x70, 0x70 + len(pins))), ids)
s.check("the last opcode of 12.3 is unchanged ($6f)", C("gxs_askforphonenumber") == 0x6F)

# ===================================================================================================== checkpoke
gx.w8("wPartyCount", 2)
gx.w8("wPartySpecies", C("PIKACHU"), 0)
gx.w8("wPartySpecies", C("EKANS"), 1)
gx.w8("wPartySpecies", 0xFF, 2)
for i, sp in enumerate((C("PIKACHU"), C("EKANS"))):
    m = gx.mon_addr(i)
    gx.set_mem(m, sp)
    gx.set_mem(m + C("MON_SPECIES_HI"), 0)
run(asm().op("checkpoke", ("w", C("PIKACHU"))))
s.check("checkpoke: Pikachu is in the party, the var is 1", s.var() == 1, s.var())
run(asm().op("checkpoke", ("w", C("MEOWTH"))))
s.check("checkpoke: Meowth is not, the var is 0", s.var() == 0, s.var())
run(asm().op("checkpoke", ("w", C("CYNDAQUIL"))))
s.check("checkpoke: a species of 256 and above that is not there is 0 (the low byte alone would match Charmander: no)", s.var() == 0, s.var())
gx.set_mem(gx.mon_addr(1), C("CYNDAQUIL") & 0xFF)
gx.set_mem(gx.mon_addr(1) + C("MON_SPECIES_HI"), C("CYNDAQUIL") >> 8)
gx.w8("wPartySpecies", C("CYNDAQUIL") & 0xFF, 1)
run(asm().op("checkpoke", ("w", C("CYNDAQUIL"))))
s.check("checkpoke: a Cyndaquil (word $0104) in slot 2 is found", s.var() == 1, s.var())
run(asm().op("checkpoke", ("w", C("CHARMANDER"))))
s.check("checkpoke: and Charmander ($04) is not mistaken for it", s.var() == 0, s.var())
gx.w8("wPartySpecies", C("EGG"), 1)
run(asm().op("checkpoke", ("w", C("CYNDAQUIL"))))
s.check("checkpoke: an egg of Cyndaquil does not count (the list says EGG)", s.var() == 0, s.var())

# ===================================================================================================== verbosegiveitemvar
gx.w8("wNumBagItems", 0)
gx.w8("wBagItems", 0xFF, 0)
run(asm().op("verbosegiveitemvar", "POTION", 200))  # a variable the VM does not know: 0 -> one item
s.finish_text()
i = gx.bag_index("POTION")
s.check("verbosegiveitemvar with an unknown variable gives one item", i is not None and gx.r8("wBagItems", 2 * i + 1) == 1, i)

# ===================================================================================================== setspecies and the specials that read it
gx.w8("wPartyCount", 2)
for i, sp in enumerate((C("PIKACHU"), C("TOGEPI"))):
    m = gx.mon_addr(i)
    gx.w8("wPartySpecies", sp & 0xFF, i)
    gx.set_mem(m, sp & 0xFF)
    gx.set_mem(m + C("MON_SPECIES_HI"), sp >> 8)
gx.w8("wPartySpecies", 0xFF, 2)
run(asm().op("setspecies", ("w", C("TOGEPI"))))
s.check("setspecies: the var is the low byte, wCurPartySpeciesHi the high one", s.var() == C("TOGEPI") & 0xFF and gx.r8("wCurPartySpeciesHi") == C("TOGEPI") >> 8,
        (s.var(), gx.r8("wCurPartySpeciesHi")))
run(asm().op("setspecies", ("w", C("TOGEPI"))).special("SPECIAL_FIND_PARTY_MON_THAT_SPECIES_YOUR_TRAINER_ID"))
s.check("FindPartyMonThatSpeciesYourTrainerID: Togepi is in the party, the var is 1", s.var() == 1, s.var())
run(asm().op("setspecies", ("w", C("TOGETIC"))).special("SPECIAL_FIND_PARTY_MON_THAT_SPECIES_YOUR_TRAINER_ID"))
s.check("and Togetic is not: 0", s.var() == 0, s.var())
gx.w8("wPartySpecies", C("EGG"), 1)
run(asm().op("setspecies", ("w", C("TOGEPI"))).special("SPECIAL_FIND_PARTY_MON_THAT_SPECIES_YOUR_TRAINER_ID"))
s.check("an egg of Togepi is not a Togepi", s.var() == 0, s.var())
run(asm().special("SPECIAL_CHECK_FIRST_MON_IS_EGG"))
s.check("CheckFirstMonIsEgg: the first member is Pikachu: 0", s.var() == 0, s.var())
gx.w8("wPartySpecies", C("EGG"), 0)
run(asm().special("SPECIAL_CHECK_FIRST_MON_IS_EGG"))
s.check("and with an egg first: 1", s.var() == 1, s.var())
gx.w8("wPartySpecies", C("PIKACHU"), 0)
gx.w8("wPartySpecies", C("EGG"), 1)
gx.set_mem(gx.mon_addr(0) + C("MON_HAPPINESS"), 77)
run(asm().special("SPECIAL_GET_FIRST_POKEMON_HAPPINESS"))
s.check("GetFirstPokemonHappiness: the var is the happiness of the first member (77)", s.var() == 77, s.var())
name = bytes(gx.mem(gx.addr("wStringBuffer") + i) for i in range(5))
s.check("and its name is in string buffer 3 (PIKACHU)", name == bytes([0x8f, 0x88, 0x8a, 0x80, 0x82]), name.hex())
run(asm().op("setval", 9).special("SPECIAL_PARKED"))
s.check("a parked special: nothing happens and the var is 0", s.var() == 0, s.var())
gx.w8("wPartyCount", 3)
gx.w8("wPartySpecies", 0xFF, 3)
n = gx.r8("wPartyCount")
run(asm().special("SPECIAL_GIVE_ODD_EGG"))
last = gx.r8("wPartyCount") - 1
odd = gx.mem(gx.mon_addr(last)) | gx.mem(gx.mon_addr(last) + C("MON_SPECIES_HI")) << 8
s.check("GiveOddEgg: an egg of a baby Pokemon joins the party", gx.r8("wPartyCount") == n + 1 and gx.r8("wPartySpecies", last) == C("EGG")
        and odd in [C(x) for x in ("PICHU", "CLEFFA", "IGGLYBUFF", "SMOOCHUM", "MAGBY", "ELEKID", "TYROGUE")], (gx.r8("wPartyCount"), hex(odd)))
s.done()
