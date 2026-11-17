"""B5 polish: a Pokémon received in a cable trade starts at happiness 70 (BASE_HAPPINESS).

The partner's party struct crosses the cable as is; on vanilla Gen 1 (or a GX build older
than Batch 5) its byte 7 is the species' catch rate, not a happiness. As Crystal's Time
Capsule (Link_ConvertPartyStruct1to2 sets BASE_HAPPINESS for every Gen 1 mon), the received
mon gets 70: _AddEnemyMonToPlayerParty, which only the Trade Center calls, sets it in
wLoadedMon before the copy. A trade between two GX games resets it too (the byte alone
cannot tell the versions apart).

Unit test of AddEnemyMonToPlayerParty (the serial exchange needs two consoles): the partner
data is written where TradeCenter_Trade leaves it (wLoadedMon = the chosen wEnemyMons
struct, wEnemyMonOT / wEnemyMonNicks, wWhichPokemon, wCurPartySpecies), then the routine
runs. Every other struct byte, the OT name and the nickname must arrive unchanged; a full
party is refused and nothing moves. The call order in TradeCenter_Trade is checked in the
source."""
import re
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO
import happiness_tools as H

gx = GX("h8_link_trade")
gx.boot_debug()
gx.encounters = False
C = gx.const
check, verdict = H.checker()
NAME = 11
PARTY0 = H.save_party(gx)


def name_bytes(base, i):
    return [gx.mem(gx.addr(base) + i * NAME + k) for k in range(NAME)]


def write_name(base, i, data):
    for k, b in enumerate(data):
        gx.w8(base, b, i * NAME + k)


def struct(base, i=0):
    return [gx.r8(base, i * H.PARTY_STRUCT + k) for k in range(H.PARTY_STRUCT)]


# ---- the source: TradeCenter_Trade copies the partner's struct to wLoadedMon, then adds it
src = (REPO / "engine/link/cable_club.asm").read_text(encoding="utf-8")
trade = src.split("TradeCenter_Trade:")[1]
check("TradeCenter_Trade: wEnemyMons struct -> wLoadedMon -> AddEnemyMonToPlayerParty",
      re.search(r"ld hl, wEnemyMons\n(?:.*\n){1,5}?\tld de, wLoadedMon\n\tld bc, PARTYMON_STRUCT_LENGTH\n"
                r"\tcall CopyData\n\tcall AddEnemyMonToPlayerParty", trade) is not None)
callers = [p.relative_to(REPO).as_posix() for p in (REPO / "engine").rglob("*.asm")
           if "call AddEnemyMonToPlayerParty" in p.read_text(encoding="utf-8")]
check("AddEnemyMonToPlayerParty is only called by the Trade Center", callers == ["engine/link/cable_club.asm"], callers)

# ---- partner data: three mons; the received one is the partner's second (index 1)
for case, partner_byte in (("vanilla Gen 1 partner, catch rate 45", 45),
                           ("GX partner, happiness 220", 220),
                           ("partner byte 0", 0),
                           ("partner byte 255", 255)):
    gx.caption = case
    H.restore_party(gx, PARTY0)
    gx.w8("wPartyCount", 5)
    gx.w8("wPartySpecies", 0xFF, 5)
    for i in range(5):
        H.set_happy(gx, i, 100 + i)
    # the partner's struct: Mewtwo's slot copied, with recognizable bytes
    loaded = struct("wPartyMon1", 0)
    loaded[0] = C("MACHAMP")
    loaded[7] = partner_byte
    loaded[12:14] = [0x12, 0x34]       # OT ID
    loaded[27:29] = [0xAB, 0xCD]       # DVs
    loaded[33] = 61                    # level
    for k, b in enumerate(loaded):
        gx.w8("wLoadedMon", b, k)
    gx.w8("wCurPartySpecies", C("MACHAMP"))
    gx.w8("wWhichPokemon", 1)
    ot_name = name_bytes("wPartyMonOT", 0)
    nick = name_bytes("wPartyMonNicks", 2)
    write_name("wEnemyMonOT", 1, ot_name)
    write_name("wEnemyMonNicks", 1, nick)
    write_name("wEnemyMonOT", 0, [0x50] * NAME)
    write_name("wEnemyMonNicks", 0, [0x50] * NAME)
    r = gx.call("AddEnemyMonToPlayerParty")
    got = struct("wPartyMon1", 5)
    check(f"{case}: added (carry clear), 6 mons, MACHAMP last", not r["F"] & 0x10 and gx.r8("wPartyCount") == 6
          and gx.r8("wPartySpecies", 5) == C("MACHAMP") and gx.r8("wPartySpecies", 6) == 0xFF,
          (hex(r["F"]), gx.r8("wPartyCount")))
    check(f"{case}: happiness 70", H.happy(gx, 5) == 70, H.happy(gx, 5))
    check(f"{case}: every other struct byte as sent", got[:7] + got[8:] == loaded[:7] + loaded[8:],
          [k for k in range(H.PARTY_STRUCT) if k != 7 and got[k] != loaded[k]])
    check(f"{case}: OT name and nickname of the partner's second mon", name_bytes("wPartyMonOT", 5) == ot_name
          and name_bytes("wPartyMonNicks", 5) == nick)
    check(f"{case}: the player's other mons keep their happiness", H.all_happy(gx)[:5] == [100, 101, 102, 103, 104],
          H.all_happy(gx))

gx.caption = "full party"
H.restore_party(gx, PARTY0)
before = H.all_happy(gx)
r = gx.call("AddEnemyMonToPlayerParty")
check("full party: refused (carry set), nothing added", r["F"] & 0x10 and gx.r8("wPartyCount") == 6
      and H.all_happy(gx) == before, (hex(r["F"]), gx.r8("wPartyCount")))

gx.close()
verdict()
