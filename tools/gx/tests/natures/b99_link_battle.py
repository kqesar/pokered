"""B9.9: a Cable Club battle with held items, balls and ability slots (docs/link-protocol.md; debug ROM).

Same method as b76_link_battle.py (a scripted partner answers the exchanges, the real code runs up to the first enemy
Pokemon being loaded). Our party holds items, balls and slots; the partner is

  v9    a 9.0 (model): its Pokemon carry items, balls and slots too. The battle starts; our party area is byte for byte what
        it was (slots, items, balls); the partner's structs are the model's; the stats of its first Pokemon are the sent
        ones, so the two Game Boys compute the same battle (held items stay inert in a link battle: B9.5 tests wLinkState);
  v80   an 8.0 (model: channel + 1-byte block): a battle against an older partner is never refused for items (only moves
        refuse a Colosseum battle); the same checks, the partner's structs have item 0, ball 0, slot 0;
  red   a Red / Blue / Yellow partner (Gen 1 structs): the same."""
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


def scenario(label, kind, rng):
    gx = GX(f"b99_link_battle_{label}", video=False, feature="b99")
    gx.boot_debug()
    gx.encounters = False
    C = gx.const
    ENEMY = gx.addr("wEnemyMons")
    n_own = gx.r8("wPartyCount")
    plan = [(C("LEFTOVERS"), 1, 2), (C("QUICK_CLAW"), 2, 3), (0, 3, 1), (C("SOOTHE_BELL"), 4, 0)]
    for i in range(n_own):
        gx.set_evs(i, [rng.choice((0, 4, 100, 252, rng.randrange(253))) for _ in range(6)])
        it, ball, sl = plan[i % len(plan)]
        gx.set_mem(gx.mon_addr(i) + C("MON_NATURE"), N.V4_MARK | sl << 5 | rng.randrange(25))
        gx.set_mem(gx.mon_addr(i) + C("MON_ITEM"), it)
        gx.set_mem(gx.mon_addr(i) + C("MON_BALL"), ball)
    check(f"{label}: our structs are v5 before", gx.assert_v4_structs())
    a = gx.addr("wPartyDataStart")
    before = read(gx, a, gx.addr("wPartyDataEnd") - a)
    species = [C("RATTATA"), C("PIDGEY")]
    structs = []
    for k, sp in enumerate(species):
        s = bytearray(L.random_red_struct(rng, sp) if kind == "red" else L.random_v4_struct(rng, sp))
        s[3] = s[33] = 5
        s[1:3] = bytes([0x00, 0x14])
        s[4] = 0
        if kind == "v9":
            s[23] |= (k + 2) << 5
            s[24], s[25] = (C("LEFTOVERS"), C("FOCUS_BAND"))[k], k + 1
        structs.append(bytes(s))
    if kind == "red":
        wire, chans, expect = structs, None, [L.decode_struct(s) for s in structs]
    else:
        enc = [L.encode_struct(s) for s in structs]
        wire, chans = [e[0] for e in enc], [e[1] for e in enc]
        expect = [L.decode_struct(w, e[1], v9=(L.slot_of(s), L.LAST_ITEM_90)) if kind == "v9" else s
                  for w, e, s in zip(wire, enc, structs)]
    block, lst = L.partner_block(bytes([0x91, 0x84, 0x83, 0x50]), 2, species, wire,
                                 [bytes([0x81, 0x50])] * 2, [bytes([0x90, 0x50])] * 2)
    if chans:
        lst = bytearray(lst)
        lst[150:185] = L.side_channel(chans)
        ext = L.ext90([L.slot_of(s) for s in structs]) if kind == "v9" else L.EXT_80
        lst[185:185 + len(ext)] = ext
        lst = bytes(lst)
    block = block[:423] + b"\x15"
    L.Partner(gx, block, lst, shift=1, list_shift=2)
    gx.watch("InitOpponent", "LoadEnemyMonFromParty", "ReturnToCableClubRoom", "WaitForTextScrollButtonPress", "VBlank")
    gx.w8("hSerialConnectionStatus", C("USING_EXTERNAL_CLOCK"))
    gx.w8("wSpritePlayerStateData1FacingDirection", C("SPRITE_FACING_LEFT"))
    done = gx.call_async("CableClubRightGameboy")
    prompts = 0
    for _ in range(4000):
        if gx.hits["InitOpponent"] >= 1 or done():
            break
        if gx.hits["WaitForTextScrollButtonPress"] > prompts:
            prompts = gx.hits["WaitForTextScrollButtonPress"]
            gx.tick(30)
            gx.press("a", after=0)
        gx.tick()
    check(f"{label}: the battle starts (no refusal for items, only moves refuse a Colosseum battle)", gx.hits["InitOpponent"] >= 1, gx.hits)
    want_item = 0xA1 if kind == "v9" else 0
    check(f"{label}: wLinkSharedLastItem = ${want_item:02X}", gx.r8("wLinkSharedLastItem") == want_item, hex(gx.r8("wLinkSharedLastItem")))
    after = read(gx, a, gx.addr("wPartyDataEnd") - a)
    check(f"{label}: at the start of the battle our party area (slots, items, balls) is byte for byte what it was", after == before,
          [i for i in range(len(after)) if after[i] != before[i]][:8])
    enemy = read(gx, ENEMY, 2 * S)
    for i in range(2):
        check(f"{label}: partner struct {i} = the model's (item {expect[i][24]:#04x}, ball {expect[i][25]}, slot {L.slot_of(expect[i])})",
              enemy[i * S:(i + 1) * S] == expect[i], [j for j in range(S) if enemy[i * S + j] != expect[i][j]])
    for _ in range(3000):
        if gx.hits["LoadEnemyMonFromParty"] >= 1:
            break
        gx.tick()
    gx.tick(20)
    first = structs[0]
    got = [gx.r16("wEnemyMonMaxHP"), gx.r16("wEnemyMonAttack"), gx.r16("wEnemyMonDefense"), gx.r16("wEnemyMonSpeed"), gx.r16("wEnemyMonSpecial")]
    want = [first[34] << 8 | first[35], first[36] << 8 | first[37], first[38] << 8 | first[39], first[40] << 8 | first[41],
            first[42] << 8 | first[43]]
    check(f"{label}: the enemy's stats are the sent ones (an item changes nothing in a link battle)", got == want, (got, want))
    check(f"{label}: link state is LINK_STATE_BATTLING", gx.r8("wLinkState") == C("LINK_STATE_BATTLING"), gx.r8("wLinkState"))
    gx.tick(120)
    now = read(gx, a, gx.addr("wPartyDataEnd") - a)
    check(f"{label}: our items, balls and slots are unchanged when the battle is running",
          all(now[8 + i * S + 23:8 + i * S + 26] == before[8 + i * S + 23:8 + i * S + 26] for i in range(n_own)), "")
    gx.close()


rng = random.Random(0x9908)
scenario("v9", "v9", rng)
scenario("v80", "v80", rng)
scenario("red", "red", rng)
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
