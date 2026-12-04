"""11.4 (f), gifts and in-game trades of a species of 256 and above (docs/species16.md "11.4 (f)"). Debug ROM, test species $0101-$0103.

  gifts   the script VM's `givepoke16` (species word, level) gives a 256+ Pokémon: struct byte 26, nickname, level, result var, and the
          byte form `givepoke` of a Kanto species afterwards is byte 26 = 0; a gift for a full party goes to the box with its word;
          the fossil of the Cinnabar lab is a word (wFossilMonHi): picking a fossil clears it, the name comes from the pair, the gift
          is GivePokemon16 of the pair
  trades  the NPC trade table has words (16-byte entries): the debug trades TROC1 (a TEST_MON_1 for MR_MIME) and TROC2 (an ABRA for a
          TEST_MON_3) are really done through the dialogue and the animation: the Pokémon of the party is replaced by the word received, with
          the nickname of the table, the level and the owner of the given one; the names in the dialogue are the words' (ESSAI1, ESSAI3);
          a party member that is not the word asked for (a 256+ one that shares its low byte, a Kanto one) is "the wrong Pokémon"; the high
          bytes of the traded mons are 0 again afterwards (the animation and the link read them)
usage: b114f_gifts_trades.py"""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, PROMPT
import gxvm_tools as T
from battle16_tools import Battle16

gx = GX("b114f_gifts_trades", feature="species16")
gx.boot_debug()
gx.encounters = False
C = gx.const
M = "HandleMenuInput"
gx.watch(M, "DisplayPartyMenu", "DisplayTwoOptionMenu", "DisplayListMenuID")
B = Battle16(gx)
HI, S, BS = C("MON_SPECIES_HI"), C("PARTYMON_STRUCT_LENGTH"), C("BOXMON_STRUCT_LENGTH")
T1, T2, T3 = B.T1, B.T2, B.T3
NUM_TRADES = C("NUM_NPC_TRADES")
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


def text_of(addr):
    out = ""
    for i in range(11):
        b = gx.mem(addr + i)
        if b == 0x50:
            break
        out += chr(b - 0x80 + 65) if 0x80 <= b <= 0x99 else chr(b - 0xF6 + 48) if 0xF6 <= b <= 0xFF else {0xE3: "-", 0x7F: " "}.get(b, f"<{b:02x}>")
    return out


def nick(i):
    return text_of(gx.addr("wPartyMonNicks") + i * 11)


def party_word(i):
    return gx.r8("wPartySpecies", i) | gx.r8("wPartyMon1", i * S + HI) << 8


def pstruct(i):
    return bytes(gx.mem(gx.addr("wPartyMon1") + i * S + k) for k in range(S))


def settle():
    gx.settle(stable=30, button="b")


def carry(r):
    return bool(r["F"] & 0x10)


def run_call(label, regs, max_frames=3600):
    """A routine that talks (a gift): the texts get A, the nickname question NON."""
    done = gx.call_async(label, regs)
    for _ in range(max_frames):
        if done():
            return done.result
        if gx.on_screen("surnom") and gx.on_screen("OUI") and gx.on_screen("NON"):
            gx.tick(10)
            gx.press("down", after=6)
            gx.press("a", after=20)
            continue
        if gx.hits[PROMPT] > gx._prompts_done:
            gx.tick(6)
            gx.press("a", after=0)
        gx.tick()
    raise TimeoutError(" / ".join(gx.screen_text(0, r) for r in range(18)))


# ================================================================ gifts: the script VM
SCR = gx.addr("wOverworldMap") + 1000


def run_script(a, max_frames=1500):
    for i, b in enumerate(a.out + bytes(32)):
        gx.set_mem(SCR + i, b)
    for n in range(22):
        gx.w8("wGXScriptState", 0, n)
    gx.call("GXScriptBegin", regs={"A": 1, "HL": SCR})
    for _ in range(max_frames // 20):  # B for every text that waits (the gift's "received" text, the box message)
        if not gx.r8("wGXScriptFlags") & 1:
            break
        gx.press("b", after=20)
    gx.tick(10)
    return not gx.r8("wGXScriptFlags") & 1


B.make_party((C("PIKACHU"), 20))
gx.guard_species_hi()
n = gx.r8("wPartyCount")
done = run_script(T.Asm(gx, SCR).op("givepoke16", ("w", T2), 12))
check("givepoke16: the script ends, the party grows by one, the var is 1", done and gx.r8("wPartyCount") == n + 1 and gx.r8("wGXScriptVar") == 1,
      (done, n, gx.r8("wPartyCount"), gx.r8("wGXScriptVar")))
check("givepoke16: the new member is the word of TEST_MON_2 (list low byte, struct byte 26), level 12, nicknamed ESSAI2",
      party_word(n) == T2 and gx.r8("wPartyMon1Level", n * S) == 12 and nick(n) == "ESSAI2", (hex(party_word(n)), nick(n)))
check("givepoke16: the gift's base data are the clone's (HP and stats of the word, not of its low byte)",
      gx.r16("wPartyMon1MaxHP", n * S) > 0 and gx.r8("wPartyMon1Type1", n * S) == B.base[T2, "types"][0], gx.r8("wPartyMon1Type1", n * S))
done = run_script(T.Asm(gx, SCR).op("givepoke", "PIDGEY", 7))
check("givepoke (the byte form) afterwards: a Kanto Pokémon, byte 26 = 0, wCurPartySpeciesHi back to 0",
      done and party_word(n + 1) == C("PIDGEY") and gx.r8("wCurPartySpeciesHi") == 0, (hex(party_word(n + 1)), gx.r8("wCurPartySpeciesHi")))
# a full party: the gift goes to the box, with its word
for k in range(gx.r8("wPartyCount"), 6):
    gx.w8("wCurPartySpecies", C("RATTATA"))
    gx.w8("wCurPartySpeciesHi", 0)
    gx.w8("wCurEnemyLevel", 5)
    gx.w8("wMonDataLocation", 0x40)
    gx.call("AddPartyMon")
    gx.w8("wMonDataLocation", 0)
box = gx.r8("wBoxCount")
done = run_script(T.Asm(gx, SCR).op("givepoke16", ("w", T3), 20), max_frames=3000)
check("givepoke16 with a full party: the gift is in the box with its word (byte 26 of the box struct = 1)",
      done and gx.r8("wBoxCount") == box + 1 and gx.r8("wBoxSpecies", box) == (T3 & 0xFF)
      and gx.r8("wBoxMon1", box * BS + HI) == T3 >> 8, (done, gx.r8("wBoxCount"), box))
settle()

# ================================================================ gifts: the fossil
gx.w8("wFossilMonHi", 1)
gx.w8("wFossilMon", C("RHYDON"))
gx.w8("wFossilItem", C("HELIX_FOSSIL"))
gx.call("LoadFossilItemAndMonName", max_frames=300)
check("LoadFossilItemAndMonName names the fossil's word (ESSAI1: the pair wFossilMon / wFossilMonHi), not RHYDON",
      text_of(gx.addr("wStringBuffer")) == "ESSAI1", text_of(gx.addr("wStringBuffer")))
gx.w8("wFossilMon", C("KABUTO"))
gx.w8("wFossilMonHi", 0)
gx.call("LoadFossilItemAndMonName", max_frames=300)
check("... and a Kanto fossil's name as before (KABUTO)", text_of(gx.addr("wStringBuffer")) == "KABUTO", text_of(gx.addr("wStringBuffer")))
# picking a fossil in the lab (the real menu): wFossilMonHi is cleared and the species is the Kanto one
gx.give_item("HELIX_FOSSIL", 1)
gx.w8("wFossilMonHi", 1)
gx.set_event("EVENT_GAVE_FOSSIL_TO_LAB", False)
gx.w8("wFilteredBagItemsCount", 1)  # (the lab's script filters the bag before the menu)
gx.w8("wFilteredBagItems", C("HELIX_FOSSIL"), 0)
gx.w8("wFilteredBagItems", 0xFF, 1)
done = gx.call_async("GiveFossilToCinnabarLab")
hm, yn = gx.hits[M], gx.hits["DisplayTwoOptionMenu"]
for _ in range(4000):
    if done():
        break
    gx.tick()
    if gx.hits[M] > hm:  # the fossil menu: the first one
        hm = gx.hits[M]
        gx.tick(15)
        gx.press("a", after=10)
    elif gx.hits["DisplayTwoOptionMenu"] > yn:  # "do you want me to revive it?": YES
        yn = gx.hits["DisplayTwoOptionMenu"]
        gx.tick(15)
        gx.press("a", after=10)
    elif gx.hits[PROMPT] > gx._prompts_done:
        gx.tick(6)
        gx.press("a", after=0)
check("GiveFossilToCinnabarLab: a HELIX FOSSIL gives OMANYTE and clears wFossilMonHi (a stale high byte would revive another species)",
      gx.r8("wFossilMon") == C("OMANYTE") and gx.r8("wFossilMonHi") == 0 and gx.event("EVENT_GAVE_FOSSIL_TO_LAB"),
      (gx.r8("wFossilMon"), gx.r8("wFossilMonHi")))
settle()
# the gift: the fossil's pair goes to GivePokemon16
B.make_party((C("PIKACHU"), 20))
gx.w8("wFossilMon", T3 & 0xFF)
gx.w8("wFossilMonHi", T3 >> 8)
gx.w8("wCurEnemyLevel", 0)
gx.w8("wCurPartySpecies", C("PIDGEY"))
r = run_call("GivePokemon16", {"B": gx.r8("wFossilMon"), "D": gx.r8("wFossilMonHi"), "C": 30})
check("the fossil's pair through GivePokemon16: a TEST_MON_3 of level 30 (the lab's call)", carry(r) and party_word(1) == T3
      and gx.r8("wPartyMon1Level", S) == 30, hex(party_word(1)))
settle()

# ================================================================ trades
def do_trade(which, slot, max_ticks=14000):
    """The real dialogue: YES, the party member `slot` (None: the first one that is not asked for... the caller picks), the animation."""
    gx.w8("wWhichTrade", which)
    done = gx.call_async("DoInGameTradeDialogue")
    yn, pm = gx.hits["DisplayTwoOptionMenu"], gx.hits["DisplayPartyMenu"]
    picked = False
    for _ in range(max_ticks):
        if done():
            break
        gx.tick()
        if gx.hits["DisplayTwoOptionMenu"] > yn:
            yn = gx.hits["DisplayTwoOptionMenu"]
            gx.tick(30)
            gx.press("a", after=10)
        elif gx.hits["DisplayPartyMenu"] > pm and not picked:
            picked = True
            gx.until_called(M, None, max_frames=120)
            gx.tick(20)
            gx.menu_select(slot)
            gx.press("a", after=10)
        elif gx.hits[PROMPT] > gx._prompts_done:
            gx.tick(6)
            gx.press("a", after=0)
    return done(), picked


# the table: 16-byte entries of words
TRADE1, TRADE2 = NUM_TRADES, NUM_TRADES + 1
bank, addr = gx.sym["TradeMons"]
rom = gx.rom_path.read_bytes()
off = bank * 0x4000 + (addr - 0x4000 if bank else addr)
ent = lambda k: rom[off + 16 * k: off + 16 * k + 16]
check("TradeMons: 16-byte entries; trade 0 is NIDORINO for NIDORINA, TROC1 and TROC2 name the test species",
      (ent(0)[0], ent(0)[1], ent(0)[2], ent(0)[3]) == (C("NIDORINO"), 0, C("NIDORINA"), 0)
      and (ent(TRADE1)[:4] == bytes((T1 & 0xFF, T1 >> 8, C("MR_MIME"), 0))) and (ent(TRADE2)[:4] == bytes((C("ABRA"), 0, T3 & 0xFF, T3 >> 8))))

# TROC1: the player gives the TEST_MON_1 (slot 2), gets a MR_MIME
B.make_party((C("PIKACHU"), 20), (C("PIDGEY"), 9), (T1, 33), (T2, 40))
gx.w8("wPartyMon1OTID", 0x12, 2 * S + 12)
gx.w8("wPartyMon1OTID", 0x34, 2 * S + 13)
otid = bytes(gx.mem(gx.addr("wPartyMon1") + 2 * S + 12 + k) for k in range(2))
gx.w16("wCompletedInGameTradeFlags", 0)
done, picked = do_trade(TRADE1, 2)
check("TROC1: the dialogue and the trade animation end", done and picked, (done, picked))
check("TROC1: the given Pokémon left the party and a MR_MIME was added at the end (byte 26 = 0), nickname TROC1, the given one's level 33",
      party_word(3) == C("MR_MIME") and gx.r8("wPartyMon1", 3 * S + HI) == 0 and nick(3) == "TROC1" and gx.r8("wPartyMon1Level", 3 * S) == 33,
      (hex(party_word(3)), nick(3), gx.r8("wPartyMon1Level", 3 * S)))
check("TROC1: the others are as they were, in order (PIKACHU, PIDGEY, TEST_MON_2) and the party has the same size",
      [party_word(i) for i in (0, 1, 2)] == [C("PIKACHU"), C("PIDGEY"), T2] and gx.r8("wPartyCount") == 4 and nick(2) == "ESSAI2",
      [hex(party_word(i)) for i in range(4)])
tb, ta = gx.sym["InGameTrade_TrainerString"]
want_ot = rom[tb * 0x4000 + (ta - 0x4000 if tb else ta):][:11]
got_ot = bytes(gx.mem(gx.addr("wPartyMonOT") + 3 * 11 + k) for k in range(11))
check("TROC1: the received Pokémon's owner is the table's trainer string, not the player's", got_ot == want_ot and got_ot != bytes(gx.mem(gx.addr("wPlayerName") + k) for k in range(11)), got_ot.hex())
check("TROC1: the names of the dialogue are the words' (ESSAI1 given, MR. MIME received)",
      text_of(gx.addr("wInGameTradeGiveMonName")) == "ESSAI1", text_of(gx.addr("wInGameTradeGiveMonName")))
check("TROC1: the high bytes of the traded mons are 0 again", gx.r8("wTradedPlayerMonSpeciesHi") == 0 and gx.r8("wTradedEnemyMonSpeciesHi") == 0)
check("TROC1: the trade is marked done (flag of its index)", gx.r16("wCompletedInGameTradeFlags") & (1 << TRADE1) != 0 or
      gx.r8("wCompletedInGameTradeFlags", TRADE1 // 8) >> (TRADE1 % 8) & 1, gx.r16("wCompletedInGameTradeFlags"))
settle()

# TROC2: gives an ABRA (slot 1), gets a TEST_MON_3
B.make_party((C("PIKACHU"), 20), (C("ABRA"), 14), (T1, 33))
done, picked = do_trade(TRADE2, 1)
check("TROC2: the dialogue and the animation end", done and picked, (done, picked))
check("TROC2: the ABRA left and the word of TEST_MON_3 (byte 26 = 1) was added at the end: nickname TROC2, level 14, the clone's stats and types",
      party_word(2) == T3 and gx.r8("wPartyMon1", 2 * S + HI) == 1 and nick(2) == "TROC2" and gx.r8("wPartyMon1Level", 2 * S) == 14
      and gx.r16("wPartyMon1MaxHP", 2 * S) > 0 and gx.r8("wPartyMon1Type1", 2 * S) == B.base[T3, "types"][0], (hex(party_word(2)), nick(2)))
check("TROC2: PIKACHU and the TEST_MON_1 are as they were", [party_word(0), party_word(1)] == [C("PIKACHU"), T1] and gx.r8("wPartyCount") == 3,
      [hex(party_word(i)) for i in range(3)])
check("TROC2: the names of the dialogue are the words' (ABRA given, ESSAI3 received)",
      text_of(gx.addr("wInGameTradeReceiveMonName")) == "ESSAI3", text_of(gx.addr("wInGameTradeReceiveMonName")))
check("TROC2: no held item (only the FARFETCHD of Vermilion holds one) and the high bytes are 0 again",
      gx.r8("wPartyMon1Item", 2 * S) == 0 and gx.r8("wTradedPlayerMonSpeciesHi") == 0 and gx.r8("wTradedEnemyMonSpeciesHi") == 0)
settle()

# the wrong Pokémon: TROC1 asks for a TEST_MON_1; a party member that has only its low byte (RHYDON) or none of it is refused
B.make_party((C("PIKACHU"), 20), (C("RHYDON"), 30), (T2, 30))
gx.w16("wCompletedInGameTradeFlags", 0)
before = [pstruct(i) for i in range(3)]
for slot, label in ((1, "a RHYDON (the low byte of TEST_MON_1)"), (2, "a TEST_MON_2"), (0, "a PIKACHU")):
    done, picked = do_trade(TRADE1, slot)
    check(f"TROC1 offered {label}: it is the wrong Pokémon, nothing changes, the trade is not marked",
          done and picked and gx.r8("wInGameTradeTextPointerTableIndex") == 2 and [pstruct(i) for i in range(3)] == before
          and gx.r16("wCompletedInGameTradeFlags") == 0, (done, picked, gx.r8("wInGameTradeTextPointerTableIndex")))
    settle()
check("the high bytes of the traded mons are 0 after a refusal too", gx.r8("wTradedPlayerMonSpeciesHi") == 0 and gx.r8("wTradedEnemyMonSpeciesHi") == 0)

gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
