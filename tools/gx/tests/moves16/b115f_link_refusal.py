"""11.5, the link and the moves of 256+ (docs/link-protocol.md, docs/moves16.md). Until 11.6 writes payload byte 5 (the highest move id above $FF a build
knows: 0 here), a move of 256 and above is refused for EVERY partner, before a trade or a battle starts, like a species of 256+:

  - CheckLinkTradeMon: a Pokémon that knows ESSAI01 (any slot) is refused, the text names the move, whatever wLinkSharedLastMove says
    (a 11.x partner's shared maximum is still the $C5 of payload byte 0)
  - CheckLinkBattleParty: a party whose second Pokémon knows it is refused
  - the Kanto moves are not refused (the control)
Debug ROM."""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
from moves16_tools import Moves16, M, name_of
import link_tools as L

gx = GX("b115f_link_refusal", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
V = Moves16(gx)
CARRY = 0x10
S = C("PARTYMON_STRUCT_LENGTH")
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


PARTY1 = gx.addr("wPartyMons")
gx.w8("wPartyCount", 2)
gx.w8("wLinkSharedLastItem", 0xA1)
for i in range(2):
    for k in range(S):
        gx.set_mem(PARTY1 + i * S + k, 0)
    gx.set_mem(PARTY1 + i * S, C("MEW"))
    V.set_struct_moves(PARTY1 + i * S, [C("TACKLE")])
gx.w8("wTradingWhichPlayerMon", 0)


def refused():
    return bool(gx.call("CheckLinkTradeMon", max_frames=1500)["F"] & CARRY)


def battle_refused():
    return bool(gx.call("CheckLinkBattleParty", max_frames=1500)["F"] & CARRY)


def name_buffer(n):
    buf = bytes(gx.mem(gx.addr("wNameBuffer") + i) for i in range(n))
    return "".join(chr(b - 0x80 + 65) if 0x80 <= b <= 0x99 else chr(b - 0xF6 + 48) if 0xF6 <= b <= 0xFF else " " if b == 0x7F else "?" for b in buf)


for shared, label in ((L.LAST_MOVE_90, "a 9.0 / 11.x partner ($C5)"), (L.LAST_MOVE_80, "an 8.0 partner ($C0)"), (L.LAST_MOVE_OLD, "a 7.0 partner")):
    gx.w8("wLinkSharedLastMove", shared)
    gx.w8("wPartyCount", 2)
    V.set_struct_moves(PARTY1, [C("TACKLE"), C("GROWL"), 0, 0])
    V.set_struct_moves(PARTY1 + S, [C("TACKLE")])
    check(f"{label}: Kanto moves of low ids are not refused (the control)", not refused() and not battle_refused())
    for slot in range(4):
        mv = [C("TACKLE"), C("GROWL"), C("POUND"), C("TACKLE")]
        mv[slot] = M(1)
        V.set_struct_moves(PARTY1, mv)
        r = refused()
        check(f"{label}: ESSAI01 in slot {slot} is refused in a trade", r)
        if r and slot == 0:
            check("   ... and the text names it: GRIBOUILLE", name_buffer(len(name_of(1))) == name_of(1), name_buffer(14))
    V.set_struct_moves(PARTY1, [C("TACKLE")])
    V.set_struct_moves(PARTY1 + S, [C("TACKLE"), M(23)])
    check(f"{label}: ESSAI23 on the second Pokémon blocks a battle (CheckLinkBattleParty)", battle_refused())
    V.set_struct_moves(PARTY1 + S, [C("TACKLE")])
    check(f"{label}: and the battle is allowed again without it", not battle_refused())

gx.close()
sys.exit(0 if ok else 1)
