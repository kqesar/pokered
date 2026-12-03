"""B9.9 review (M1, M2): the cable and B9.6 agree on what a Pokemon can hold (LinkItemHoldable calls IsItemHoldable).
  - a 9.0 partner sends COIN (no key item, but not holdable), BICYCLE (key item) and POTION: COIN and BICYCLE are dropped,
    POTION is kept;
  - the trade check (CheckLinkTradeMon) takes a held COIN or key item for "holds nothing", as OBJET does: an older partner
    (shared last item 0) does not refuse it, and nothing is printed (the refusal of a real item is in b99_link_trade);
  - LinkItemHoldable gives IsItemHoldable's answer and keeps wCurItem (= wCurPartySpecies)."""
import os, random, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import nature_tools as N
import link_tools as L

gx = GX("b99_coin_holdable", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
S = L.STRUCT
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


PARTY, ENEMY = gx.addr("wPartyMons"), gx.addr("wEnemyMons")
LIST_OUT, LIST_IN = gx.addr("wSerialPartyMonsPatchList"), gx.addr("wSerialEnemyMonsPatchList")
bs = gx.addr("Bankswitch")
src = f"""
SECTION "t", ROM0[0]
Start:
	ld hl, {gx.sym['EncodeLinkParty'][1]}
	ld b, {gx.sym['EncodeLinkParty'][0]}
	call {bs}
	ld hl, {LIST_OUT}
	ld de, {LIST_IN}
	ld bc, 200
	call {gx.addr('Serial_ExchangeBytes')}
	ld hl, {gx.sym['DecodeLinkParties'][1]}
	ld b, {gx.sym['DecodeLinkParties'][0]}
	call {bs}
	ret
"""
N.run_in_wram(gx, src, gx.addr("wOverworldMap"), "exchange")
partner = L.Partner(gx, b"", b"")


def write(addr, data):
    for i, b in enumerate(data):
        gx.set_mem(addr + i, b)


def make_list(n1=4, n2=1):
    lst = bytearray(200)
    lst[0:3] = bytes([0xFD] * 3)
    body = bytes(range(1, n1 + 1)) + b"\xff" + bytes(range(1, n2 + 1)) + b"\xff"
    lst[10:10 + len(body)] = body
    return lst


rng = random.Random(0xC01)
party = [bytearray(L.random_v9_struct(rng)) for _ in range(3)]
for p, it in zip(party, (C("COIN"), C("BICYCLE"), C("POTION"))):
    p[24], p[25] = it, 1
party = [bytes(p) for p in party]
enc = [L.encode_struct(s) for s in party]
lst = make_list()
lst[150:185] = L.side_channel([e[1] for e in enc])
ext = L.ext90([L.slot_of(s) for s in party])
lst[185:185 + len(ext)] = ext
own = [bytes(L.random_v9_struct(rng))]
gx.w8("wPartyCount", 1)
write(PARTY, own[0])
gx.w8("wEnemyPartyCount", 3)
write(ENEMY, b"".join(e[0] for e in enc))
write(LIST_OUT, make_list(1, 1))
partner.patch_list = lambda sent, l=bytes(lst): l
gx.call("Prog_exchange", max_frames=600)
got = [gx.mem(ENEMY + i * S + 24) for i in range(3)]
check("the cable drops a received COIN and BICYCLE, keeps POTION", got == [0, 0, C("POTION")], got)

CARRY = 0x10


def holdable(item):
    regs = gx.call("LinkItemHoldable", regs={"A": item, "B": 0x12, "C": 0x34, "D": 0x56, "E": 0x78, "HL": 0xC0DE})
    return regs, bool(regs["F"] & CARRY)


# LinkItemHoldable = IsItemHoldable, and it keeps bc, de, hl and wCurItem
gx.w8("wCurItem", 0x5A)
for name in ("COIN", "BICYCLE", "POTION", "LEFTOVERS", "EVERSTONE", "SOOTHE_BELL"):
    regs, carry = holdable(C(name))
    kept = gx.r8("wCurItem")
    ref = gx.call("IsItemHoldable", regs={"A": C(name)})
    check(f"LinkItemHoldable({name}) = IsItemHoldable", carry == bool(ref["F"] & CARRY) and carry == L.holdable(C(name)),
          (carry, bool(ref["F"] & CARRY), L.holdable(C(name))))
    check(f"LinkItemHoldable({name}) keeps bc, de, hl and wCurItem",
          (regs["B"], regs["C"], regs["D"], regs["E"], regs["HL"]) == (0x12, 0x34, 0x56, 0x78, 0xC0DE) and kept == 0x5A, (regs, kept))
    gx.w8("wCurItem", 0x5A)

# CheckLinkTradeMon: an older partner (shared last item 0) refuses a real item, not a byte that is no item
gx.w8("wPartyCount", 2)
gx.w8("wLinkSharedLastItem", 0)
gx.w8("wLinkSharedLastMove", L.LAST_MOVE_90)
PARTY1 = gx.addr("wPartyMons")
for i in range(2):
    write(PARTY1 + i * S, bytes(S))
    gx.set_mem(PARTY1 + i * S, C("MEW"))
gx.w8("wTradingWhichPlayerMon", 0)
for name, refused in (("COIN", False), ("BICYCLE", False), ("POTION", True)):
    gx.set_mem(PARTY1 + 24, C(name))
    regs = gx.call("CheckLinkTradeMon", max_frames=1200)
    carry = bool(regs["F"] & CARRY)
    check(f"CheckLinkTradeMon, older partner: held {name} -> " + ("refused" if refused else "not refused (holds nothing)"),
          carry == refused, regs["F"])
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
