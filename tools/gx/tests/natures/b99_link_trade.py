"""B9.9: a Cable Club trade with a held item, a ball and an ability slot (docs/link-protocol.md; debug ROM).

Same method as b76_link_trade.py: link_tools.Partner scripts the partner's side of the three exchanges and the menu
choices, the real game code runs the rest (patching, trade menus, the trade, the save). Three partners:

  v10  a 10.0 partner (model): as v9, with the block of n = 5 (data level 1): wLinkGXPartner is 2 (I2)
  v9   a 9.0 / 9.0.1 partner (model, n = 4): items, balls and slots travel both ways. Our Pokemon that holds an item is traded without
       a refusal; the one we get has the item, ball and slot its partner sent (the key item and the ball code 9 it
       also sent are dropped); our own party is byte for byte what it was after each exchange (slots, items, balls);
  v80  the 8.0 release build (link_tools.ref80_dir, built outside the repo): its real EncodeLinkParty makes the side
       channel and the extension block that 8.0 sends. A Pokemon of ours that holds an item is refused ("<name> tient
       un objet. Retire-le avant l'echange."; two pages, screenshots); nothing is sent; the next Pokemon, without
       item, is traded; the one we get has item 0, ball 0, slot 0. What we sent, given to the real 8.0 DecodeLinkParties:
       it takes us for a GX partner with last move $C0, every nature byte is $80-$98 (the slot did not reach it: a hidden
       ability is lost) and bytes 24-26 are 0;
  red  a Red / Blue / Yellow partner (Gen 1 structs, no channel): the same refusal, the same defaults.
Each exchange keeps wGXSaveVersion and wHappinessStepCount (the block's last bytes land on them)."""
import random
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import nature_tools as N
import link_tools as L

ok = True
S = L.STRUCT
FEATURE = "b99"


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def read(gx, addr, n):
    return bytes(gx.mem(addr + i) for i in range(n))


def party_snapshot(gx):
    a = gx.addr("wPartyDataStart")
    return read(gx, a, gx.addr("wPartyDataEnd") - a)


def set_struct_bytes(gx, slot, item, ball, slot_bits):
    base = gx.mon_addr(slot)
    gx.set_mem(base + gx.const("MON_NATURE"), gx.mem(base + gx.const("MON_NATURE")) & ~N.ABILITY_SLOT_MASK & 0xFF | slot_bits << 5)
    gx.set_mem(base + gx.const("MON_ITEM"), item)
    gx.set_mem(base + gx.const("MON_BALL"), ball)


def real_80_partner(species, structs, workdir_ref):
    """Run the 8.0 build's EncodeLinkParty on `structs` (v4 structs of the partner): returns (its wire structs, the 41
    bytes it puts at offset 150 of its list: the side channel and the extension block)."""
    g80 = GX("b99_link_trade_8.0", rom_dir=workdir_ref, video=False, feature=FEATURE)
    g80.boot_debug()
    g80.w8("wPartyCount", len(structs))
    for i, s in enumerate(structs):
        for k, b in enumerate(s):
            g80.set_mem(g80.mon_addr(i) + k, b)
    g80.call("EncodeLinkParty")
    wire = [read(g80, g80.mon_addr(i), S) for i in range(len(structs))]
    tail = read(g80, g80.addr("wSerialPartyMonsPatchList") + 150, 35 + 6)
    g80.close()
    return wire, tail


def snap_box(gx, label):
    """The scripted flow runs from the overworld, whose VBlank does not copy wTileMap to the screen: write the tile map
    into both BG maps by hand, scroll to 0, snap."""
    gx.w8("hSCX", 0)
    gx.w8("hSCY", 0)
    gx.tick(2)
    base = gx.addr("wTileMap")
    for r in range(18):
        for c in range(20):
            t = gx.mem(base + r * 20 + c)
            gx.set_mem(0x9800 + r * 32 + c, t)
            gx.set_mem(0x9C00 + r * 32 + c, t)
    gx.set_mem(0xFF43, 0)
    gx.set_mem(0xFF42, 0)
    gx.tick(3)
    gx.snap(label)


def scenario(label, kind, rng, ref80):
    gx = GX(f"b99_link_trade_{label}", video=False, feature=FEATURE)
    gx.boot_debug()
    gx.encounters = False
    C = gx.const
    PARTY, ENEMY = gx.addr("wPartyMons"), gx.addr("wEnemyMons")
    n_own = gx.r8("wPartyCount")
    check(f"{label}: the debug party has Pokemon", n_own >= 3, n_own)
    # our party: EVs and natures, and the v5 bytes: item, ball, slot (a hidden ability on the second)
    plan = [(C("LEFTOVERS"), 1, 2), (0, 2, 3), (C("SOOTHE_BELL"), 3, 1), (C("POTION"), 4, 0)]
    for i in range(n_own):
        gx.set_evs(i, [rng.choice((0, 1, 4, 100, 251, 252, rng.randrange(253))) for _ in range(6)])
        gx.set_mem(gx.mon_addr(i) + C("MON_NATURE"), N.V4_MARK | rng.randrange(25))
        it, ball, sl = plan[i % len(plan)]
        set_struct_bytes(gx, i, it, ball, sl)
    check(f"{label}: our structs are v5 before", gx.assert_v4_structs())
    before = party_snapshot(gx)
    own_structs = [before[8 + i * S:8 + (i + 1) * S] for i in range(6)]

    species = [C("RATTATA"), C("PIDGEY"), C("PIKACHU")]
    structs = []
    for i, sp in enumerate(species):
        s = bytearray(L.random_red_struct(rng, sp) if kind == "red" else L.random_v4_struct(rng, sp))
        s[3] = s[33] = 5
        s[1:3] = bytes([0x00, 0x14])
        s[7] = 213 if i == 1 else 0xA1
        structs.append(bytes(s))
    if kind in ("v9", "v10"):  # the second Pokemon (the one we get) holds LEFTOVERS in ball 2, hidden ability; the first a key item
        for i, (it, ball, sl) in enumerate(((C("BICYCLE"), 9, 2), (C("LEFTOVERS"), 2, 3), (C("SOOTHE_BELL"), 4, 1))):
            b = bytearray(structs[i])
            b[23] |= sl << 5
            b[24], b[25] = it, ball
            structs[i] = bytes(b)
    if kind == "red":
        wire, tail = structs, None
        expect = [L.decode_struct(s) for s in structs]
        lst_tail = None
    elif kind == "v80":
        wire, tail = real_80_partner(species, structs, ref80)
        check(f"{label}: the real 8.0 sends the channel and an extension block of 1 byte", tail[35:41] == L.EXT_80 and tail[:4] == L.MAGIC, tail.hex())
        expect = list(structs)  # 8.0 structs are v4: its bytes 24-26 are 0
        lst_tail = tail
    else:
        enc = [L.encode_struct(s) for s in structs]
        wire = [e[0] for e in enc]
        slots = [L.slot_of(s) for s in structs]
        lst_tail = L.side_channel([e[1] for e in enc]) + (L.ext10(slots) if kind == "v10" else L.ext90(slots))
        expect = [L.decode_struct(w, e[1], v9=(L.slot_of(s), L.LAST_ITEM_90)) for w, e, s in zip(wire, enc, structs)]
    if kind == "v10":  # a partner of data level 1: its party has its species' types (RefreshEnemyTypes), the rest as sent
        expect = L.refresh_enemy_types(expect, N.rom_base_stats(gx))
    is_gx = kind != "red"
    want_partner = {"v10": 2, "v9": 1, "v80": 1, "red": 0}[kind]  # wLinkGXPartner: 2 = the partner sent a data level of 1 (I2)
    last_move = {"v9": L.LAST_MOVE_90, "v10": L.LAST_MOVE_90, "v80": 0xC0, "red": 0xBF}[kind]
    shared_item = 0xA1 if kind in ("v9", "v10") else 0
    name = bytes([0x91, 0x84, 0x83, 0x50])
    ots = [bytes([0x81 + i, 0x50]) for i in range(3)]
    nicks = [bytes([0x90 + i, 0x50]) for i in range(3)]
    block, lst = L.partner_block(name, 3, species, wire, ots, nicks)
    if lst_tail:
        lst = bytearray(lst)
        lst[150:150 + len(lst_tail)] = lst_tail
        lst = bytes(lst)
    block = block[:423] + b"\x15"
    gx.w8("wGXSaveVersion", gx.r8("wGXSaveVersion") | 0x80)
    gx.w8("wHappinessStepCount", 0x5A)
    saved_bytes = gx.r8("wGXSaveVersion"), 0x5A
    refused = kind not in ("v9", "v10")  # our first Pokemon holds an item: refused unless the partner is a 9.0
    partner = L.Partner(gx, block, lst, choices=[0, 1, 2, 0, 0, 15])
    gx.watch("TradeCenter_SelectMon", "TradeCenter_Trade", "CableClub_DoBattleOrTradeAgain")
    gx.w8("wLinkSharedLastItem", 0x77)
    gx.w8("wLinkState", C("LINK_STATE_START_TRADE"))
    gx.w8("hSerialConnectionStatus", C("USING_EXTERNAL_CLOCK"))
    done = gx.call_async("CableClub_DoBattleOrTrade")

    def wait(cond, frames=6000):
        for _ in range(frames):
            if cond() or done():
                return cond()
            gx.tick()
        return cond()

    check(f"{label}: the trade menu appears after the exchange", wait(lambda: gx.hits["TradeCenter_SelectMon"] >= 1), gx.hits)
    check(f"{label}: wGXSaveVersion and wHappinessStepCount kept by the exchange",
          (gx.r8("wGXSaveVersion"), gx.r8("wHappinessStepCount")) == saved_bytes, [hex(gx.r8("wGXSaveVersion")), hex(gx.r8("wHappinessStepCount"))])
    gx.tick(30)
    sent_block, sent_list = partner.blocks()
    enc_own = [L.encode_struct(s) for s in own_structs[:n_own]]
    want_ext = L.ext11([L.slot_of(s) for s in own_structs[:n_own]], last_item=L.LAST_ITEM_90, species_hi=L.DEBUG_SPECIES_HI, move_hi=L.DEBUG_MOVE_HI)  # 11.0: n = 7
    check(f"{label}: we send the 11.0 block (n = 7, last item $A1, our slots {[L.slot_of(s) for s in own_structs[:n_own]]}, data level 1)",
          sent_list[185:197] == want_ext and sent_list[150:185] == L.side_channel([e[1] for e in enc_own]),
          (sent_list[185:197].hex(), want_ext.hex()))
    check(f"{label}: our items and balls are in the channel (byte 24 and 25 of each entry), the nature bytes without slot",
          all(sent_list[154 + 5 * i + 2:154 + 5 * i + 5] == bytes([own_structs[i][24], own_structs[i][25], 0]) and
              0x80 <= sent_list[154 + 5 * i + 1] <= 0x98 for i in range(n_own)),
          sent_list[150:185].hex())
    check(f"{label}: no $FD-$FF in the channel and the block sent", max(sent_list[150:197]) < 0xFD)
    check(f"{label}: wLinkSharedLastMove = ${last_move:02X}, wLinkSharedLastItem = ${shared_item:02X} after the exchange",
          (gx.r8("wLinkSharedLastMove"), gx.r8("wLinkSharedLastItem")) == (last_move, shared_item),
          (hex(gx.r8("wLinkSharedLastMove")), hex(gx.r8("wLinkSharedLastItem"))))
    after = party_snapshot(gx)
    check(f"{label}: our party area (slots, items, balls included) is byte for byte what it was after the exchange", after == before,
          [i for i in range(len(after)) if after[i] != before[i]][:8])
    enemy = read(gx, ENEMY, 3 * S)
    for i in range(3):
        got = enemy[i * S:(i + 1) * S]
        check(f"{label}: partner struct {i} = the model's (item, ball, slot as the rules say)", got == expect[i], [j for j in range(S) if got[j] != expect[i][j]])
    if kind in ("v9", "v10"):
        check(f"{label}: BICYCLE (key item) and ball code 9 dropped, LEFTOVERS / ball 2 / slot 3 and SOOTHE_BELL / ball 4 / slot 1 kept",
              [(enemy[i * S + 24], enemy[i * S + 25], L.slot_of(enemy[i * S:(i + 1) * S])) for i in range(3)] ==
              [(0, 0, 2), (C("LEFTOVERS"), 2, 3), (C("SOOTHE_BELL"), 4, 1)], [(enemy[i * S + 24], enemy[i * S + 25]) for i in range(3)])
    else:
        check(f"{label}: item 0, ball 0, slot 0 on every partner struct (an older build)",
              all(enemy[i * S + 24:i * S + 27] == bytes(3) and L.slot_of(enemy[i * S:(i + 1) * S]) == 0 for i in range(3)))
    check(f"{label}: wLinkGXPartner = {want_partner}", gx.r8("wLinkGXPartner") == want_partner, gx.r8("wLinkGXPartner"))

    # trade our first Pokemon (it holds LEFTOVERS): A, RIGHT (ECHANGE), A
    own0 = own_structs[0]
    syncs = partner.sync_calls
    gx.press("a", after=30)
    gx.press("right", after=20)
    gx.press("a", after=10)
    if refused:
        check(f"{label}: the refusal, page 1: the Pokemon's name and 'tient un objet.'",
              wait(lambda: gx.on_screen("tient un objet"), 600) and gx.tile(0, 12) == 0x78, [gx.screen_text(0, r) for r in range(12, 18)])
        name_row = gx.screen_text(1, 14, 10).strip()
        check(f"{label}: page 1 starts with the Pokemon's name (its nickname, {name_row!r}) above 'tient un objet.'",
              name_row != "" and gx.screen_text(1, 16, 16).strip() == "tient un objet.", [gx.screen_text(0, r) for r in range(12, 18)])
        gx.tick(30)
        snap_box(gx, "refusal_page1")
        gx.press("a", after=10)
        check(f"{label}: page 2: 'Retire-le avant l'echange.'",
              wait(lambda: gx.on_screen("change."), 300) and gx.on_screen("Retire-le avant"), [gx.screen_text(0, r) for r in range(12, 18)])
        gx.tick(30)
        snap_box(gx, "refusal_page2")
        gx.press("a", after=60)
        check(f"{label}: nothing sent (no menu sync), no trade, back in our party menu",
              partner.sync_calls == syncs and gx.hits["TradeCenter_Trade"] == 0 and not gx.on_screen("tient un objet") and gx.screen_text(5, 0, 4) != "",
              (partner.sync_calls, syncs, gx.hits))
        own0 = own_structs[1]  # no item
        gx.press("down", after=20)
        gx.press("a", after=30)
        gx.press("right", after=20)
        gx.press("a", after=10)
    check(f"{label}: TradeCenter_Trade starts", wait(lambda: gx.hits["TradeCenter_Trade"] >= 1, 1200), gx.hits)
    check(f"{label}: the Pokemon traded is our " + ("second (no item)" if refused else "first (it holds LEFTOVERS: a 9.0 partner takes it)"),
          gx.r8("wTradingWhichPlayerMon") == int(refused), gx.r8("wTradingWhichPlayerMon"))
    for _ in range(400):
        if gx.hits["TradeCenter_SelectMon"] >= 2 or done():
            break
        if gx.hits["CableClub_DoBattleOrTradeAgain"] >= 2:
            gx.tick(5)
            continue
        gx.press("a", hold=4, after=20)
    check(f"{label}: back in the trade menu after the second exchange", gx.hits["TradeCenter_SelectMon"] >= 2, gx.hits)
    check(f"{label}: wGXSaveVersion and wHappinessStepCount kept by the second exchange",
          (gx.r8("wGXSaveVersion"), gx.r8("wHappinessStepCount")) == saved_bytes)
    gx.tick(30)
    check(f"{label}: all structs are v5 after the trade", gx.assert_v4_structs())
    count = gx.r8("wPartyCount")
    post = party_snapshot(gx)
    new = post[8 + (count - 1) * S:8 + count * S]
    # B10.6c: a received Pokemon gets this build's types and stats (RefreshPartyMon); every other byte is the partner's
    want_new = bytearray(N.recalc_party_struct(bytes(expect[1]), N.rom_base_stats(gx)))
    want_new[7] = expect[1][7] if is_gx else 70
    check(f"{label}: the Pokemon received = the partner's second struct as the rules say (item {want_new[24]:#04x}, ball {want_new[25]}, slot {L.slot_of(bytes(want_new))})",
          new == bytes(want_new), [j for j in range(S) if new[j] != want_new[j]])
    keep = [own_structs[i] for i in range(n_own) if i != int(refused)]
    check(f"{label}: our other Pokemon are byte for byte what they were after two exchanges (slots, items, balls)",
          count == n_own and [post[8 + i * S:8 + (i + 1) * S] for i in range(count - 1)] == keep, count)
    sent_block2, sent_list2 = partner.blocks()
    enc2 = [L.encode_struct(post[8 + i * S:8 + (i + 1) * S]) for i in range(count)]
    check(f"{label}: the second exchange sends the party after the trade with its items and slots",
          sent_list2[150:185] == L.side_channel([e[1] for e in enc2]) and
          sent_list2[185:197] == L.ext11([L.slot_of(post[8 + i * S:8 + (i + 1) * S]) for i in range(count)], last_item=L.LAST_ITEM_90, species_hi=L.DEBUG_SPECIES_HI, move_hi=L.DEBUG_MOVE_HI), "")
    if kind == "v80":  # what the real 8.0 makes of what we sent (first exchange): our party before the trade
        g80 = GX("b99_link_trade_8.0_receives", rom_dir=ref80, video=False, feature=FEATURE)
        g80.boot_debug()
        n = n_own
        g80.w8("wPartyCount", 0)
        g80.w8("wEnemyPartyCount", n)
        wire1 = sent_block[25:25 + n * S]
        for i, b in enumerate(wire1):
            g80.set_mem(g80.addr("wEnemyMons") + i, b)
        for i, b in enumerate(sent_list):
            g80.set_mem(g80.addr("wSerialEnemyMonsPatchList") + i, b)
        g80.call("DecodeLinkParties")
        got = read(g80, g80.addr("wEnemyMons"), n * S)
        check(f"{label}: the real 8.0 takes us for a GX partner (last move $C0, flag 1) and reads the 9.0 block",
              (g80.r8("wLinkSharedLastMove"), g80.r8("wLinkGXPartner")) == (0xC0, 1), (hex(g80.r8("wLinkSharedLastMove")), g80.r8("wLinkGXPartner")))
        check(f"{label}: 8.0 decodes our structs: EVs, nature (no slot: a hidden ability is lost, $80-$98) and happiness as ours; bytes 24-26 = 0",
              all(got[i * S + 17:i * S + 22] == own_structs[i][17:22] and got[i * S + 22] == own_structs[i][22] and
                  got[i * S + 23] == own_structs[i][23] & 0x9F and 0x80 <= got[i * S + 23] <= 0x98 and got[i * S + 24:i * S + 27] == bytes(3)
                  for i in range(n)),
              [(got[i * S + 23], own_structs[i][23], got[i * S + 24:i * S + 27].hex()) for i in range(n)])
        g80.close()
    # CANCEL to leave
    for _ in range(12):
        if gx.tile(1, 16) == 0xED:
            break
        gx.press("down", after=12)
    gx.press("a", after=10)
    check(f"{label}: the Cable Club routine returns after CANCEL", wait(done, 3000), gx.hits)
    gx.close()


rng = random.Random(0x9909)
ref80 = L.ref80_dir()
for name in (sys.argv[1:] or ("v9", "v10", "v80", "red")):  # a scenario name picks it alone (while iterating)
    if name == "v80" and ref80 is None:  # CI checks out without tags: only the real-8.0 scenario needs the build
        print("SKIP v80: the gx-8.0 build cannot be had here (tag missing, build failed or SHA1 not 8.0's)")
        continue
    scenario(name, name, rng, ref80)
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
