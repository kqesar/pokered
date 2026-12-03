"""B9.12 cable: the five new moves ($C1-$C5) are refused by an 8.0 partner, as HIDDEN_POWER ($C0) is by a 7.0 one.

A 9.0 build sends NUM_ATTACKS = $C5 in its extension block; the 8.0 build sends $C0 and wLinkSharedLastMove becomes the lower of
the two. The guards (LinkMovesUnknown, CheckLinkTradeMon, CheckLinkBattleParty) compare every move of a Pokémon with it, so no
new code is needed; this test checks they refuse each new move, name it in the text and leave the older moves alone:
  - shared $C0 (8.0 partner): a Pokémon that knows DANSE PLUIE .. ATTRACTION is refused for a trade and for a battle, the move
    named is the one it knows (wNameBuffer); HIDDEN_POWER ($C0) and CRUNCH are not refused
  - shared $C5 (9.0 partner): none of the five is refused
  - shared $BF (7.0 or Red partner): HIDDEN_POWER is refused as before
The refusal text itself is a text of the link bank, 14 tiles with the colon at most (DANSE PLUIE 11, TEMPETESABLE 12: `make check`)."""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import link_tools as L

gx = GX("b912_link_refusal", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
CARRY = 0x10
S = 44
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


check("link_tools: a 9.0 build ends at $C5, 8.0 at $C0", (L.LAST_MOVE_90, L.LAST_MOVE_80, C("NUM_ATTACKS")) == (0xC5, 0xC0, 0xC5))
NEW = [("RAIN_DANCE", "DANSE PLUIE"), ("SUNNY_DAY", "ZENITH"), ("SANDSTORM", "TEMPETESABLE"), ("SNOWSCAPE", "CHUTE NEIGE"), ("ATTRACT", "ATTRACTION")]
PARTY1 = gx.addr("wPartyMons")
MOVES = C("MON_MOVES")
gx.w8("wPartyCount", 2)
gx.w8("wLinkSharedLastItem", 0xA1)
for i in range(2):
    for k in range(S):
        gx.set_mem(PARTY1 + i * S + k, 0)
    gx.set_mem(PARTY1 + i * S, C("MEW"))
    gx.set_mem(PARTY1 + i * S + C("MON_MOVES"), C("TACKLE"))
gx.w8("wTradingWhichPlayerMon", 0)


def know(move, slot=1, mon=0):
    gx.set_mem(PARTY1 + mon * S + MOVES + slot, move)


def name_buffer():
    return bytes(gx.mem(gx.addr("wNameBuffer") + i) for i in range(14))


def refused():
    regs = gx.call("CheckLinkTradeMon", max_frames=1500)
    return bool(regs["F"] & CARRY)


for const, name in NEW:
    gx.w8("wLinkSharedLastMove", L.LAST_MOVE_80)
    know(C(const))
    check(f"8.0 partner: a Pokémon that knows {name} is refused in a trade", refused())
    # the text names the move: wNameBuffer holds its name (the game's charmap: capitals are $80 + letter)
    buf = name_buffer()
    letters = "".join(chr(b - 0x80 + 65) if 0x80 <= b <= 0x99 else " " if b == 0x7F else "?" for b in buf[: len(name)])
    check(f"   ... and the text names it: {name}", letters == name.replace("É", "E"), (letters, buf.hex()))
    gx.w8("wPartyCount", 2)
    gx.set_mem(PARTY1 + S, C("MEW"))
    check(f"8.0 partner: the same Pokémon in the party blocks a battle (CheckLinkBattleParty)",
          bool(gx.call("CheckLinkBattleParty", max_frames=1500)["F"] & CARRY))
    gx.w8("wLinkSharedLastMove", L.LAST_MOVE_90)
    check(f"9.0 partner: {name} is not refused", not refused() and not (gx.call("CheckLinkBattleParty", max_frames=1500)["F"] & CARRY))

know(C("HIDDEN_POWER"))
gx.w8("wLinkSharedLastMove", L.LAST_MOVE_80)
check("8.0 partner: HIDDEN_POWER ($C0) is not refused", not refused())
gx.w8("wLinkSharedLastMove", L.LAST_MOVE_OLD)
check("7.0 partner: HIDDEN_POWER is refused as before", refused())
know(C("CRUNCH"))
check("7.0 partner: CRUNCH ($B3) is not refused", not refused())
gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
