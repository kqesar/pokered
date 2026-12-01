"""B7.6: a Cable Club trade against a scripted partner (docs/natures.md "Link cable (B7.6)"; debug ROM).

PyBoy has no link cable: link_tools.Partner hooks Serial_ExchangeBytes (the three exchanges of
CableClub_DoBattleOrTrade: random numbers, the party block, the patch list) and Serial_SyncAndExchangeNybble
(the menu choices), and writes a Python-built block into the receive buffers. The real game code runs the rest:
the patching of the $FE bytes, the unpatching, the trade menus, the trade, the evolution check, the save.

  1. a Red / Blue / Yellow partner (Gen 1 structs, stat exp, no side channel; $FE bytes in the party to be
     patched): what we put on the wire is the model's (our party in Gen 1 format, squares, the patch list of
     the stock algorithm, the side channel at offset 150); our party is byte for byte what it was after the
     exchange; the partner's party is the migration's conversion of its structs (EVs from the stat exp,
     Sp. Def = Special's, the derived nature), the stats (bytes 34-43) as sent; we trade our first Pokemon for
     its second: the Pokemon we get is that struct (happiness 70 aside), every struct of the party is v4 after
     the trade, the party saved at the end of the trade (SRAM) is v4 and equal, and the second exchange (the
     party after the trade) leaves it unchanged.
  2. a GX v4 partner (squares + the side channel): the partner's structs arrive identical (EVs, Sp. Def EV, nature,
     reserved), and the trade gives us that exact struct.
  3. the same GX partner with the stream late by 3 bytes (block) and 4 bytes (patch list), which the real serial
     line does: still identical. The same Red partner with the stream late by 2 / 3 bytes.
  Each exchange keeps wGXSaveVersion and wHappinessStepCount, where the block ends (Batch 7 final review B1)."""
import random
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import nature_tools as N
import link_tools as L

ok = True
S = L.STRUCT


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def read(gx, addr, n):
    return bytes(gx.mem(addr + i) for i in range(n))


def party_snapshot(gx):
    """The whole party area: count, species list, 6 structs, OT names, nicknames."""
    a = gx.addr("wPartyDataStart")
    return read(gx, a, gx.addr("wPartyDataEnd") - a)


def scenario(label, kind, rng, shift=0, list_shift=0, trade=True):
    gx = GX(f"b76_link_trade_{label}", video=False)
    gx.boot_debug()
    gx.encounters = False
    C = gx.const
    PARTY, ENEMY = gx.addr("wPartyMons"), gx.addr("wEnemyMons")
    # our party: random EVs and natures, a few $FE bytes (the patching must see them), no Pokemon evolves
    n_own = gx.r8("wPartyCount")
    check(f"{label}: the debug party has Pokemon", n_own >= 2, n_own)
    for i in range(n_own):
        evs = [rng.choice((0, 1, 4, 100, 251, 252, rng.randrange(253))) for _ in range(6)]
        gx.set_evs(i, evs)
        gx.set_mem(gx.mon_addr(i) + C("MON_NATURE"), N.V4_MARK | rng.randrange(25))
    gx.set_mem(gx.mon_addr(0) + 36, 0xFE)  # a stat byte: patched to $ff on the wire
    gx.set_mem(gx.mon_addr(1) + 5, 0xFE)  # a byte before the EVs
    gx.set_mem(gx.mon_addr(1) + 28, 0xFE)  # a byte after them (DVs low: still a valid struct)
    check(f"{label}: our structs are v4 before", gx.assert_v4_structs())
    before = party_snapshot(gx)
    own_structs = [before[8 + i * S:8 + (i + 1) * S] for i in range(6)]

    # the partner: 3 Pokemon that evolve neither by level 5 nor by trade
    species = [C("RATTATA"), C("PIDGEY"), C("PIKACHU")]
    structs = []
    for i, sp in enumerate(species):
        s = bytearray(L.random_red_struct(rng, sp) if kind == "red" else L.random_v4_struct(rng, sp))
        s[3] = s[33] = 5  # levels: nothing evolves
        s[1:3] = bytes([0x00, 0xFE])  # current HP $00fe: patched
        s[36] = 0xFE
        s[7] = 0xA1  # the catch rate / happiness byte
        structs.append(bytes(s))
    if kind == "red":
        wire, chans = structs, None
        expect = [L.decode_struct(s) for s in structs]
    else:
        enc = [L.encode_struct(s) for s in structs]
        wire, chans = [e[0] for e in enc], [e[1] for e in enc]
        expect = list(structs)
    # re-encode the struct the model decoded: bytes 1-2, 36 hold $FE: the block is patched below
    name = bytes([0x91, 0x84, 0x83, 0x50])
    ots = [bytes([0x81 + i, 0x50]) for i in range(3)]
    nicks = [bytes([0x90 + i, 0x50]) for i in range(3)]
    block, lst = L.partner_block(name, 3, species, wire, ots, nicks)
    if chans:
        lst = bytearray(lst)
        lst[150:185] = L.side_channel(chans)
        lst = bytes(lst)
    # menu choices of the partner, in the order the game asks: the first sync of the exchange, its pick (the
    # second of its party), the confirmation (2), the sync after the trade, the first sync of the second
    # exchange, then CANCEL (15) to leave
    # the block's last byte lands on wGXSaveVersion, the $FE after it on wHappinessStepCount (final review B1): a partner
    # byte that is not our version, and known values (step phase bit set) that each exchange must keep
    block = block[:423] + b"\x15"
    gx.w8("wGXSaveVersion", gx.r8("wGXSaveVersion") | 0x80)
    gx.w8("wHappinessStepCount", 0x5A)
    saved_bytes = gx.r8("wGXSaveVersion"), 0x5A
    partner = L.Partner(gx, block, lst, choices=[0, 1, 2, 0, 0, 15], shift=shift, list_shift=list_shift)
    gx.watch("TradeCenter_SelectMon", "TradeCenter_Trade", "CableClub_DoBattleOrTradeAgain")
    gx.w8("wLinkState", C("LINK_STATE_START_TRADE"))
    gx.w8("hSerialConnectionStatus", C("USING_EXTERNAL_CLOCK"))
    done = gx.call_async("CableClub_DoBattleOrTrade")

    def wait(cond, frames=6000, button=None):
        for _ in range(frames):
            if cond() or done():
                return cond()
            if button and gx.hits["WaitForTextScrollButtonPress"] > gx._prompts_done:
                gx.tick(6)
                gx.press("a", after=0)
            gx.tick()
        return cond()

    check(f"{label}: the trade menu appears after the exchange", wait(lambda: gx.hits["TradeCenter_SelectMon"] >= 1), gx.hits)
    check(f"{label}: wGXSaveVersion and wHappinessStepCount kept by the exchange",
          (gx.r8("wGXSaveVersion"), gx.r8("wHappinessStepCount")) == saved_bytes,
          [hex(gx.r8("wGXSaveVersion")), hex(gx.r8("wHappinessStepCount"))])
    gx.tick(30)

    # what we put on the wire: the model of our party in Gen 1 format, patched
    sent_block, sent_list = partner.blocks()
    n_own_cap = min(n_own, 6)
    enc_own = [L.encode_struct(s) if i < n_own_cap else (s, b"") for i, s in enumerate(own_structs)]  # the slots after the party stay as they are
    want_patched, want_list = L.patch_lists([e[0] for e in enc_own])
    want_list = bytearray(want_list)
    want_list[150:185] = L.side_channel([e[1] for e in enc_own[:n_own_cap]])
    got_structs = sent_block[25:25 + 6 * S]
    check(f"{label}: our structs on the wire = squares in 17-26, $FE patched to $FF (bytes 1-2, 5, 28, 36)", got_structs == want_patched,
          [i for i in range(6 * S) if got_structs[i] != want_patched[i]][:6])
    check(f"{label}: the list on the wire = the stock patch list + the side channel at 150", sent_list == bytes(want_list),
          [i for i in range(200) if sent_list[i] != want_list[i]][:6])
    check(f"{label}: name, count and species list of the block", sent_block[6 + 11] == n_own and sent_block[6:6 + 11] == read(gx, gx.addr("wPlayerName"), 11), sent_block[:30].hex())
    check(f"{label}: no struct byte is $FE on the wire (all patched)", 0xFE not in sent_block[25:25 + 6 * S])
    check(f"{label}: no $FE in the side channel sent", 0xFE not in sent_list[150:185])

    after = party_snapshot(gx)
    check(f"{label}: our party area is byte for byte what it was after the exchange", after == before,
          [i for i in range(len(after)) if after[i] != before[i]][:8])
    check(f"{label}: our structs are v4", gx.assert_v4_structs())
    enemy = read(gx, ENEMY, 3 * S)
    check(f"{label}: the partner's count and species", gx.r8("wEnemyPartyCount") == 3 and read(gx, gx.addr("wEnemyPartySpecies"), 4) == bytes(species + [0xFF]),
          gx.r8("wEnemyPartyCount"))
    for i in range(3):
        got = enemy[i * S:(i + 1) * S]
        check(f"{label}: partner struct {i} ({gx.species[species[i]]}) = " + ("the migration's conversion of its Gen 1 struct" if kind == "red" else "the v4 struct it has"),
              got == expect[i], [j for j in range(S) if got[j] != expect[i][j]])
    check(f"{label}: the received stats (34-43) are as sent, never recomputed", all(enemy[i * S + 34:(i + 1) * S] == structs[i][34:] for i in range(3)))
    check(f"{label}: the partner's natures are valid, reserved 0", all(0x80 <= enemy[i * S + 23] <= 0x98 and enemy[i * S + 24:i * S + 27] == bytes(3) for i in range(3)))

    if not trade:
        gx.close()
        return
    # trade our first Pokemon for its second: A (the Pokemon), RIGHT (to ECHANGE), A
    own0 = own_structs[0]
    gx.press("a", after=30)
    gx.press("right", after=20)
    gx.press("a", after=10)
    check(f"{label}: TradeCenter_Trade starts", wait(lambda: gx.hits["TradeCenter_Trade"] >= 1, 1200), gx.hits)
    # the text prompts get A, then the OUI / NON menu A, the animation, the save: until the second exchange
    for _ in range(400):
        if gx.hits["TradeCenter_SelectMon"] >= 2 or done():
            break
        if gx.hits["CableClub_DoBattleOrTradeAgain"] >= 2:  # (the first hit is the fall-through of the first exchange)
            gx.tick(5)
            continue
        gx.press("a", hold=4, after=20)
    check(f"{label}: back in the trade menu after the second exchange", gx.hits["TradeCenter_SelectMon"] >= 2, gx.hits)
    check(f"{label}: wGXSaveVersion and wHappinessStepCount kept by the second exchange",
          (gx.r8("wGXSaveVersion"), gx.r8("wHappinessStepCount")) == saved_bytes,
          [hex(gx.r8("wGXSaveVersion")), hex(gx.r8("wHappinessStepCount"))])
    gx.tick(30)
    check(f"{label}: all structs are v4 after the trade", gx.assert_v4_structs())
    count = gx.r8("wPartyCount")
    post = party_snapshot(gx)
    new = post[8 + (count - 1) * S:8 + count * S]
    want_new = bytearray(expect[1])
    want_new[7] = 70  # BASE_HAPPINESS (on another version the byte is a catch rate)
    check(f"{label}: the Pokemon received is the partner's second struct (happiness 70)", new == bytes(want_new), [j for j in range(S) if new[j] != want_new[j]])
    check(f"{label}: our Pokemon left: the party is the old one without the first, plus the new",
          count == n_own and post[8:8 + (count - 1) * S] == before[8 + S:8 + n_own * S], count)
    # the party saved at the end of the trade (before the second exchange): v4, equal to the WRAM party
    saved = gx.sram(1, gx.addr("sPartyData"), len(post))
    check(f"{label}: the saved party (SRAM) = the party after the trade, all v4",
          saved[:8 + count * S] == post[:8 + count * S] and all(N.is_v4(saved[8 + i * S:8 + (i + 1) * S]) for i in range(count)),
          [i for i in range(8 + count * S) if saved[i] != post[i]][:6])
    # the second exchange sent the party after the trade, decoded it back
    sent_block2, sent_list2 = partner.blocks()
    enc2 = [L.encode_struct(post[8 + i * S:8 + (i + 1) * S]) if i < count else (post[8 + i * S:8 + (i + 1) * S], b"") for i in range(6)]
    patched2, list2 = L.patch_lists([e[0] for e in enc2])
    check(f"{label}: the second exchange: our party after the trade on the wire in Gen 1 format", sent_block2[25:25 + 6 * S] == patched2 and
          sent_list2[150:185] == L.side_channel([e[1] for e in enc2[:count]]), "")
    # CANCEL: down to the CANCEL box, A
    for _ in range(12):
        if gx.tile(1, 16) == 0xED:  # the filled arrow on ANNULER
            break
        gx.press("down", after=12)
    gx.press("a", after=10)
    check(f"{label}: the Cable Club routine returns after CANCEL", wait(done, 3000), gx.hits)
    gx.close()


rng = random.Random(0x7606)
scenario("red", "red", rng)
scenario("gx", "gx", rng)
scenario("gx_late", "gx", rng, shift=3, list_shift=4)
scenario("red_late", "red", rng, shift=2, list_shift=3, trade=False)

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
