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
  4. (B8.6) happiness: a GX partner's byte 7 (213 on the Pokemon we get) is kept, wLinkGXPartner is 1 after each exchange;
     a Red partner's gives 70 and the flag 0; a GX partner whose side channel is damaged (one payload byte flipped: the sum
     fails) is not a GX partner: flag 0, 70, natures derived; the received happiness is in the saved party (SRAM).
  5. (8.0) the extension block: we send it at offset 185 (right after the side channel); an 8.0 partner (channel + block)
     gives wLinkSharedLastMove $C0, a 7.0 partner (channel only), a Red one or a damaged channel $BF.
  6. (8.0) Hidden Power (move $C0, unknown to 7.0 and Red): our first Pokemon knows it. Against a 7.0 or a Red
     partner, choosing it for the trade shows the refusal ("PUISS. CACHEE: échange refusé"), sends no choice (no
     nybble sync) and goes back to our party menu; our second Pokemon is then traded normally. Against an 8.0 partner
     the Hidden Power Pokemon is traded.
  7. (8.0) what 7.0 sees: the list 8.0 sent (channel + extension block) given to the 7.0 build's DecodeLinkParties
     (gx-7.0 built outside the repo, link_tools.ref70_dir; skipped if it cannot be had) decodes our structs from the
     side channel, natures and Sp. Def EVs included: 7.0 still takes 8.0 for a GX v4 partner.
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


def scenario(label, kind, rng, shift=0, list_shift=0, trade=True, hp=False):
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
    gx.set_mem(gx.mon_addr(1) + 16, 0xFE)  # a byte before the EVs (B10.6c: not byte 5, a type, which DecodeLinkParties puts back by species)
    gx.set_mem(gx.mon_addr(1) + 28, 0xFE)  # a byte after them (DVs low: still a valid struct)
    if hp:  # our first Pokemon knows Hidden Power (move $C0), the second does not
        gx.set_mem(gx.mon_addr(0) + C("MON_MOVES") + 1, C("HIDDEN_POWER"))
        for k in range(4):
            if gx.mem(gx.mon_addr(1) + C("MON_MOVES") + k) > 0xBF:
                gx.set_mem(gx.mon_addr(1) + C("MON_MOVES") + k, 0x21)  # TACKLE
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
        s[7] = 213 if i == 1 else 0xA1  # the catch rate / happiness byte (the Pokemon we get: 213)
        structs.append(bytes(s))
    if kind == "red":
        wire, chans = structs, None
        expect = [L.decode_struct(s) for s in structs]
    else:
        enc = [L.encode_struct(s) for s in structs]
        wire, chans = [e[0] for e in enc], [e[1] for e in enc]
        expect = list(structs)
        if kind == "gx_damaged":  # the channel is sent but damaged below: the partner is taken for an older build
            expect = [L.decode_struct(w) for w in wire]
    is_gx = kind in ("gx", "gx_late", "gx80")
    last_move = 0xC0 if kind == "gx80" else 0xBF
    # re-encode the struct the model decoded: bytes 1-2, 36 hold $FE: the block is patched below
    name = bytes([0x91, 0x84, 0x83, 0x50])
    ots = [bytes([0x81 + i, 0x50]) for i in range(3)]
    nicks = [bytes([0x90 + i, 0x50]) for i in range(3)]
    block, lst = L.partner_block(name, 3, species, wire, ots, nicks)
    if chans:
        lst = bytearray(lst)
        lst[150:185] = L.side_channel(chans)
        if kind == "gx_damaged":
            lst[150 + 4 + 7] ^= 0x01  # a payload byte: the 7-bit sum no longer matches
            lst[185:185 + len(L.EXT_80)] = L.EXT_80  # a good extension block does not make a damaged channel valid
        if kind == "gx80":
            lst[185:185 + len(L.EXT_80)] = L.EXT_80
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
    gx.w8("wLinkGXPartner", int(not is_gx))  # a stale value from an earlier partner: every exchange must overwrite it (review N1)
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
    want_list[185:185 + L.EXT_11_LEN] = L.EXT_11_DEBUG  # 11.0's block (n = 7; the debug ROM advertises species 4 and move $47)
    got_structs = sent_block[25:25 + 6 * S]
    check(f"{label}: our structs on the wire = squares in 17-26, $FE patched to $FF (bytes 1-2, 5, 28, 36)", got_structs == want_patched,
          [i for i in range(6 * S) if got_structs[i] != want_patched[i]][:6])
    check(f"{label}: the list on the wire = the stock patch list + the side channel at 150 + the extension block at 185", sent_list == bytes(want_list),
          [i for i in range(200) if sent_list[i] != want_list[i]][:6])
    check(f"{label}: name, count and species list of the block", sent_block[6 + 11] == n_own and sent_block[6:6 + 11] == read(gx, gx.addr("wPlayerName"), 11), sent_block[:30].hex())
    check(f"{label}: no struct byte is $FE on the wire (all patched)", 0xFE not in sent_block[25:25 + 6 * S])
    check(f"{label}: no $FD-$FF in the side channel and the extension block sent", max(sent_list[150:185 + L.EXT_11_LEN]) < 0xFD)
    check(f"{label}: wLinkSharedLastMove = ${last_move:02X} after the exchange", gx.r8("wLinkSharedLastMove") == last_move, hex(gx.r8("wLinkSharedLastMove")))
    if kind == "gx80":
        seen["sent_list"], seen["own_structs"], seen["n_own"] = sent_list, own_structs, n_own_cap
        seen["sent_block"] = sent_block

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
    check(f"{label}: wLinkGXPartner = {int(is_gx)} after the exchange", gx.r8("wLinkGXPartner") == int(is_gx), gx.r8("wLinkGXPartner"))
    check(f"{label}: the received stats (34-43) are as sent, never recomputed", all(enemy[i * S + 34:(i + 1) * S] == structs[i][34:] for i in range(3)))
    check(f"{label}: the partner's natures are valid, reserved 0", all(0x80 <= enemy[i * S + 23] <= 0x98 and enemy[i * S + 24:i * S + 27] == bytes(3) for i in range(3)))

    if not trade:
        gx.close()
        return
    # trade our first Pokemon for its second: A (the Pokemon), RIGHT (to ECHANGE), A
    own0 = own_structs[0]
    refused = hp and kind != "gx80"
    syncs = partner.sync_calls
    gx.press("a", after=30)
    gx.press("right", after=20)
    gx.press("a", after=10)
    if refused:
        check(f"{label}: the Hidden Power Pokemon is refused: page 1 in the Cable Club box",
              wait(lambda: gx.on_screen("ne conna"), 600) and gx.on_screen("Le jeu de ton ami") and gx.tile(0, 12) == 0x78,
              [gx.screen_text(0, r) for r in range(12, 18)])
        gx.tick(30)
        gx.snap("page1")
        gx.press("a", after=10)
        check(f"{label}: page 2 says why", wait(lambda: gx.on_screen("change refus"), 300) and gx.on_screen("PUISS. CACHEE:"),
              [gx.screen_text(0, r) for r in range(12, 18)])
        gx.tick(30)
        gx.snap("page2")
        gx.press("a", after=60)
        check(f"{label}: nothing sent (no menu sync), no trade, back in our party menu", partner.sync_calls == syncs and
              gx.hits["TradeCenter_Trade"] == 0 and not gx.on_screen("PUISS. CACHEE:") and gx.screen_text(5, 0, 4) != "", (partner.sync_calls, syncs, gx.hits))
        own0 = own_structs[1]
        gx.press("down", after=20)
        gx.press("a", after=30)
        gx.press("right", after=20)
        gx.press("a", after=10)
    check(f"{label}: TradeCenter_Trade starts", wait(lambda: gx.hits["TradeCenter_Trade"] >= 1, 1200), gx.hits)
    if hp:
        check(f"{label}: the Pokemon traded is our " + ("second (no Hidden Power)" if refused else "first (Hidden Power: an 8.0 partner knows it)"),
              gx.r8("wTradingWhichPlayerMon") == int(refused), gx.r8("wTradingWhichPlayerMon"))
        for _ in range(400):
            if gx.hits["TradeCenter_SelectMon"] >= 2 or done():
                break
            if gx.hits["CableClub_DoBattleOrTradeAgain"] >= 2:
                gx.tick(5)
                continue
            gx.press("a", hold=4, after=20)
        count = gx.r8("wPartyCount")
        post = party_snapshot(gx)
        moves_left = [gx.mem(gx.mon_addr(i) + C("MON_MOVES") + 1) for i in range(count - 1)]
        check(f"{label}: the trade went through: the Hidden Power Pokemon " + ("stayed" if refused else "left"),
              gx.hits["TradeCenter_SelectMon"] >= 2 and (C("HIDDEN_POWER") in moves_left) == refused, moves_left)
        gx.close()
        return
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
    # B10.6c: a received Pokemon gets this build's types and stats (RefreshPartyMon); every other byte is the partner's
    want_new = bytearray(N.recalc_party_struct(bytes(expect[1]), N.rom_base_stats(gx)))
    want_new[7] = expect[1][7] if is_gx else 70  # a GX partner: its happiness; another version: BASE_HAPPINESS (a catch rate)
    check(f"{label}: the Pokemon received is the partner's second struct (happiness {want_new[7]})", new == bytes(want_new), [j for j in range(S) if new[j] != want_new[j]])
    check(f"{label}: wLinkGXPartner still {int(is_gx)} after the trade and the second exchange", gx.r8("wLinkGXPartner") == int(is_gx), gx.r8("wLinkGXPartner"))
    check(f"{label}: our Pokemon left: the party is the old one without the first, plus the new",
          count == n_own and post[8:8 + (count - 1) * S] == before[8 + S:8 + n_own * S], count)
    # the party saved at the end of the trade (before the second exchange): v4, equal to the WRAM party
    saved = gx.sram(1, gx.addr("sPartyData"), len(post))
    check(f"{label}: the saved party (SRAM) = the party after the trade, all v4",
          saved[:8 + count * S] == post[:8 + count * S] and all(N.is_v5_struct(saved[8 + i * S:8 + (i + 1) * S]) for i in range(count)),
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
    if kind == "gx":  # B8.6: the kept happiness is in the file a real save (START > SAVE) writes
        # (the debug build has no CONTINUE: the SRAM party is what the release build loads)
        gx.settle()
        check(f"{label}: START > SAVE", gx.save_game())
        n = gx.r8("wPartyCount")
        file_party = gx.sram(1, gx.addr("sPartyData"), 8 + n * S)
        check(f"{label}: the saved party holds the Pokemon we got with its happiness ({want_new[7]})",
              file_party[0] == n and file_party[8 + (n - 1) * S + 7] == want_new[7], (n, file_party[8 + (n - 1) * S + 7]))
    gx.close()


seen = {}
rng = random.Random(0x7606)
scenario("red", "red", rng)
scenario("gx", "gx", rng)
scenario("gx80", "gx80", rng)
scenario("gx_late", "gx", rng, shift=3, list_shift=4)
scenario("red_late", "red", rng, shift=2, list_shift=3, trade=False)
scenario("gx_damaged", "gx_damaged", rng)
scenario("hp_vs_70", "gx", rng, hp=True)
scenario("hp_vs_red", "red", rng, hp=True)
scenario("hp_vs_80", "gx80", rng, hp=True)

# 7. what 7.0 sees: the list and the structs 8.0 sent, decoded by the 7.0 build
ref = L.ref70_dir()
if ref is None:
    print("SKIP 7: the gx-7.0 build cannot be had here (tag missing, build failed or SHA1 not 7.0's)")
else:
    g7 = GX("b76_link_trade_seen_by_70", rom_dir=ref, video=False)
    g7.boot_debug()
    n = seen["n_own"]
    wire = seen["sent_block"][25:25 + n * S]  # our structs as 8.0 sent them (Gen 1 format; the $FE patched to $FF are not in 17-26)
    g7.w8("wPartyCount", 0)
    g7.w8("wEnemyPartyCount", n)
    for i, b in enumerate(wire):
        g7.set_mem(g7.addr("wEnemyMons") + i, b)
    for i, b in enumerate(seen["sent_list"]):
        g7.set_mem(g7.addr("wSerialEnemyMonsPatchList") + i, b)
    g7.call("DecodeLinkParties")
    got = read(g7, g7.addr("wEnemyMons"), n * S)
    want = seen["own_structs"][:n]
    ok_fields = all(got[i * S + 17:i * S + 27] == want[i][17:27] for i in range(n))
    not_derived = sum(want[i][23] != N.V4_MARK | N.derived_nature(want[i][27:29], want[i][12:14]) for i in range(n))
    check(f"7: the 7.0 build decodes 8.0's structs from the side channel (EVs, Sp. Def EV, nature: ours; {not_derived} natures differ from the derived one)",
          ok_fields and not_derived > 0,
          [(got[i * S + 17:i * S + 27].hex(), want[i][17:27].hex()) for i in range(n) if got[i * S + 17:i * S + 27] != want[i][17:27]][:2])
    g7.close()

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
