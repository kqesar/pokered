"""11.4 (b), review C1: a species of 256 and above in the party through a REAL Cable Club session (debug ROM, GX_HI_GUARD=1).
The game's own CableClub_DoBattleOrTrade runs against a scripted 10.0-style partner (link_tools.Partner, as b99_link_trade): the
exchange, the unpatching, DecodeLinkParties, then the Trade Center menu or the Colosseum check. b114c calls the two checks directly;
here they run where they run in play, after EncodeLinkMon and DecodeLinkMon have been through our party.

  attendant   (11.6) the Pokemon Center attendant (CableClubNPC) no longer refuses a party with a 256+ species: the link carries it and the
              refusal is the partner-dependent check below (before 11.6 it refused by name, since the link was 8-bit)
  trade       the party has TEST_MON_1 in its last slot. After the exchange our party is byte for byte what it was (EncodeLinkMon
              keeps byte 26 in our own side channel, DecodeLinkMon puts it back; to a 10.0 partner's copy it is 0, the exchange has no room for it). Choosing it shows
              the refusal ("ne connait pas ESSAI1"), TradeCenter_Trade never runs, no choice goes on the wire. Cancelling at the
              menu leaves the party the same. A trade of the first Pokemon (a Kanto one) completes: the slots of the others, the
              256+ one included, are unchanged
  battle      the Colosseum with the 256+ party: refused by name, InitOpponent never runs, our party unchanged afterwards"""
import os
import random
import sys
import pathlib

os.environ.setdefault("GX_HI_GUARD", "1")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, PROMPT
import link_tools as L

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


def session(mode, choices, name):
    gx = GX(f"b114f_{name}", feature="species16", video=False)
    gx.boot_debug()
    gx.encounters = False
    C = gx.const
    HI = C("MON_SPECIES_HI")
    T1 = C("TEST_MON_1")
    S = C("PARTYMON_STRUCT_LENGTH")
    gx.w8("wPartyCount", 5)
    gx.w8("wPartySpecies", 0xFF, 5)
    gx.w8("wCurPartySpecies", T1 & 0xFF)
    gx.w8("wCurPartySpeciesHi", T1 >> 8)
    gx.w8("wCurEnemyLevel", 20)
    gx.w8("wMonDataLocation", 0x40)
    gx.call("AddPartyMon")
    gx.w8("wMonDataLocation", 0)
    k = gx.r8("wPartyCount") - 1
    assert gx.mem(gx.mon_addr(k) + HI) == 1

    def party():
        a = gx.addr("wPartyDataStart")
        return bytes(gx.mem(a + i) for i in range(gx.addr("wPartyDataEnd") - a))

    before = party()
    rng = random.Random(0x114F)
    species = [C("RATTATA"), C("PIDGEY"), C("PIKACHU")]
    structs = []
    for sp in species:
        s = bytearray(L.random_v4_struct(rng, sp))
        s[3] = s[33] = 5
        s[1:3] = bytes([0x00, 0x14])
        s[24] = s[25] = 0
        structs.append(bytes(s))
    enc = [L.encode_struct(s) for s in structs]
    lst_tail = L.side_channel([e[1] for e in enc]) + L.ext10([L.slot_of(s) for s in structs])
    block, lst = L.partner_block(bytes([0x91, 0x84, 0x83, 0x50]), 3, species, [e[0] for e in enc],
                                 [bytes([0x81 + i, 0x50]) for i in range(3)], [bytes([0x90 + i, 0x50]) for i in range(3)])
    lst = bytearray(lst)
    lst[150:150 + len(lst_tail)] = lst_tail
    block = block[:423] + b"\x15"
    partner = L.Partner(gx, block, bytes(lst), choices=choices)
    gx.watch("TradeCenter_SelectMon", "TradeCenter_Trade", "ReturnToCableClubRoom", "InitOpponent")
    gx.w8("wLinkState", C("LINK_STATE_START_TRADE" if mode == "trade" else "LINK_STATE_START_BATTLE"))
    gx.w8("hSerialConnectionStatus", C("USING_EXTERNAL_CLOCK"))
    return gx, partner, before, party, k, S, HI, T1


def rows(gx):
    return " ".join(gx.screen_text(0, r) for r in range(12, 18))


# ---------------------------------------------------------------- the attendant
gx = GX("b114f_attendant", feature="species16", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
T1 = C("TEST_MON_1")
gx.set_event("EVENT_GOT_POKEDEX", True)
gx.w8("wPartyCount", 5)
gx.w8("wPartySpecies", 0xFF, 5)
gx.w8("wCurPartySpecies", T1 & 0xFF)
gx.w8("wCurPartySpeciesHi", T1 >> 8)
gx.w8("wCurEnemyLevel", 20)
gx.w8("wMonDataLocation", 0x40)
gx.call("AddPartyMon")
gx.w8("wMonDataLocation", 0)
gx.watch("Serial_SyncAndExchangeNybble", "SaveGameData", "YesNoChoice", "DisplayTwoOptionMenu")
a0 = {k: gx.hits[k] for k in ("Serial_SyncAndExchangeNybble", "SaveGameData")}
texts = []
done = gx.call_async("CableClubNPC")
for _ in range(2400):
    if done():
        break
    t = " ".join(gx.screen_text(1, y, 18).strip() for y in range(13, 17)).strip()
    if t and (not texts or texts[-1] != t):
        texts.append(t)
    if gx.hits[PROMPT] > gx._prompts_done:
        gx.tick(6)
        gx.press("a", after=0)
    gx.tick()
check("attendant: the call returns", done())
check("attendant (11.6): the attendant does not refuse a party with a 256+ species any more: the link carries the high byte, the check is made against "
      "the partner's block once it is known (CheckLinkTradeMon, CheckLinkBattleParty). The text of the zone appears, no refusal",
      any("réservée" in t for t in texts) and not any("ne peut pas aller" in t or "ESSAI1" in t for t in texts), texts)
check("attendant (11.6): PartyHasBigSpecies is gone", "PartyHasBigSpecies" not in gx.sym)
gx.close()

# ---------------------------------------------------------------- the Trade Center, a 256+ mon refused, then the session cancelled
gx, partner, before, party, k, S, HI, T1 = session("trade", [0, 1, 2, 0, 0, 15], "trade")
done = gx.call_async("CableClub_DoBattleOrTrade")
for _ in range(6000):
    if gx.hits["TradeCenter_SelectMon"] >= 1 or done():
        break
    gx.tick()
gx.tick(30)
sent_block, sent_list = partner.blocks()
check("trade: the exchange ran and our party is byte for byte what it was (byte 26 included)", party() == before, "differs")
check("trade: the partner got our species list with $01 for the 256+ one (the wire is 8-bit)", sent_block[18 + k] == T1 & 0xFF)
for _ in range(k):
    gx.press("down", after=12)
syncs, trades = partner.sync_calls, gx.hits["TradeCenter_Trade"]
gx.press("a", after=30)
gx.press("right", after=20)
gx.press("a", after=10)
seen = []
for _ in range(900):
    t = " ".join(gx.screen_text(1, y, 18).strip() for y in range(13, 17)).strip()
    if t and (not seen or seen[-1] != t):
        seen.append(t)
    if any("refus" in s for s in seen) or gx.hits["TradeCenter_Trade"] > trades or done():
        break
    if gx.hits[PROMPT] > gx._prompts_done:
        gx.tick(6)
        gx.press("a", after=0)
    gx.tick()
check("trade: choosing the 256+ mon shows the refusal with its name", any("ESSAI1" in s for s in seen) and any("refus" in s for s in seen), seen[-4:])
check("trade: TradeCenter_Trade did not run and no choice went on the wire", gx.hits["TradeCenter_Trade"] == trades and partner.sync_calls == syncs)
gx.press("a", after=60)
gx.press("b", after=60)  # back at the party menu: cancel the session
gx.tick(300)
check("trade: after the refusal and the cancel our party is still what it was", party() == before)
gx.close()

# ---------------------------------------------------------------- a trade of the first Pokemon completes: the others, the 256+ one included, are unchanged
gx, partner, before, party, k, S, HI, T1 = session("trade", [0, 1, 2, 0, 0, 15], "trade_done")
done = gx.call_async("CableClub_DoBattleOrTrade")
for _ in range(6000):
    if gx.hits["TradeCenter_SelectMon"] >= 1 or done():
        break
    gx.tick()
gx.tick(30)
trades = gx.hits["TradeCenter_Trade"]
gx.press("a", after=30)  # the first Pokemon, TRADE
gx.press("right", after=20)
gx.press("a", after=10)
for _ in range(4000):
    if gx.hits["TradeCenter_SelectMon"] >= 2 or done():
        break
    if gx.hits[PROMPT] > gx._prompts_done:
        gx.tick(6)
        gx.press("a", after=0)
    elif gx.hits["TradeCenter_Trade"] > trades:
        gx.press("a", hold=4, after=20)
    gx.tick()
after = party()
count = gx.r8("wPartyCount")
check("trade done: the trade ran", gx.hits["TradeCenter_Trade"] > trades)
off = gx.addr("wPartyMons") - gx.addr("wPartyDataStart")
big = next((i for i in range(count) if gx.mem(gx.mon_addr(i) + HI) == 1), None)  # (the traded slot is removed: the others move up)
check("trade done: the 256+ Pokemon is untouched: struct (byte 26 = 1) and list entry",
      big is not None and gx.r8("wPartySpecies", big) == T1 & 0xFF
      and bytes(gx.mem(gx.mon_addr(big) + i) for i in range(S)) == before[off + k * S:off + (k + 1) * S], (big, count))
gx.close()

# ---------------------------------------------------------------- the Colosseum
gx, partner, before, party, k, S, HI, T1 = session("battle", [0, 1, 2, 0, 0, 15], "battle")
texts = []
done = gx.call_async("CableClub_DoBattleOrTrade")
for _ in range(5000):
    t = rows(gx)
    if t.strip() and (not texts or texts[-1] != t):
        texts.append(t)
    if gx.hits["InitOpponent"] or gx.hits["ReturnToCableClubRoom"] or done():
        break
    if gx.hits[PROMPT] > gx._prompts_done:
        gx.tick(6)
        gx.press("a", after=0)
    gx.tick()
gx.tick(60)
check("battle: refused by name, the battle never starts", gx.hits["InitOpponent"] == 0 and any("ESSAI1" in s and "annul" in s for s in texts), texts[-2:])
check("battle: our party is byte for byte what it was", party() == before)
gx.close()

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
