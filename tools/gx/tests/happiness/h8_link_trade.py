"""B5 polish + B8.6: a Pokémon received in a cable trade starts at happiness 70 (BASE_HAPPINESS), unless
the partner is a GX v4 build, whose byte 7 is its real happiness and is kept.

The partner's party struct crosses the cable as is; on vanilla Gen 1 (or a GX build older
than Batch 5) its byte 7 is the species' catch rate, not a happiness. As Crystal's Time
Capsule (Link_ConvertPartyStruct1to2 sets BASE_HAPPINESS for every Gen 1 mon), the received
mon gets 70: _AddEnemyMonToPlayerParty, which only the Trade Center calls, sets it in
wLoadedMon before the copy. When DecodeLinkParties found a valid GX side channel
(wLinkGXPartner = 1) the byte is kept, an egg's hatch counter included (B8.6).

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
import nature_tools as N

gx = GX("h8_link_trade")
gx.boot_debug()
gx.encounters = False
C = gx.const
check, verdict = H.checker()
NAME = 11
PARTY0 = H.save_party(gx)
OWNED = gx.addr("wPokedexOwnedEnd") - gx.addr("wPokedexOwned")   # 25 bytes (193 species; Gen 1 had 19)
SEEN_SPAN = 32  # the whole Seen array plus the bytes up to $D32F, where the old dec-a bug (bit 255) wrote
assert OWNED == 25, OWNED


def species_id(name):
    base, _, plus = name.partition("+")
    return (int(base) if base.isdigit() else C(base)) + (int(plus) if plus else 0)


def pokedex():
    return [gx.r8("wPokedexOwned", i) for i in range(OWNED)] + [gx.r8("wPokedexSeen", i) for i in range(SEEN_SPAN)]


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
# (case, the partner's byte 7, wLinkGXPartner, species, the happiness we must end up with)
CASES = [("vanilla Gen 1 partner, catch rate 45", 45, 0, "MACHAMP", 70),
         ("no GX channel (damaged transfer or older GX), byte 220", 220, 0, "MACHAMP", 70),
         ("no GX channel, byte 0", 0, 0, "MACHAMP", 70),
         ("no GX channel, byte 255", 255, 0, "MACHAMP", 70),
         ("GX v4 partner, happiness 213", 213, 1, "MACHAMP", 213),
         ("GX v4 partner, happiness 0", 0, 1, "MACHAMP", 0),
         ("GX v4 partner, happiness 255", 255, 1, "MACHAMP", 255),
         ("GX v4 partner, an egg with 37 hatch cycles left", 37, 1, "EGG", 37),
         ("no GX channel, a byte that looks like an egg counter", 37, 0, "EGG", 70),
         ("vanilla partner, a glitch species past the egg", 45, 0, "EGG+1", 70),  # the Pokédex index guard (review N3)
         # B10.6c: an egg as the game makes it (the list says EGG, the struct keeps the real species) and species 0 / $FF
         ("GX v4 partner, a real egg (list EGG, struct MACHAMP)", 37, 1, "MACHAMP", 37, "EGG"),
         ("vanilla partner, species 0 in the struct", 45, 0, "0", 70, "EGG+1"),
         ("vanilla partner, species $FF in the struct", 45, 0, "0+255", 70, "EGG+1")]
for case, partner_byte, gx_partner, species_name, want_happy, *listed in CASES:
    listed = listed[0] if listed else species_name
    gx.caption = case
    gx.w8("wLinkGXPartner", gx_partner)
    dex = pokedex()
    H.restore_party(gx, PARTY0)
    gx.w8("wPartyCount", 5)
    gx.w8("wPartySpecies", 0xFF, 5)
    for i in range(5):
        H.set_happy(gx, i, 100 + i)
    # the partner's struct: Mewtwo's slot copied, with recognizable bytes
    loaded = struct("wPartyMon1", 0)
    loaded[0] = species_id(species_name)
    loaded[7] = partner_byte
    loaded[12:14] = [0x12, 0x34]       # OT ID
    loaded[27:29] = [0xAB, 0xCD]       # DVs
    loaded[33] = 61                    # level
    for k, b in enumerate(loaded):
        gx.w8("wLoadedMon", b, k)
    gx.w8("wCurPartySpecies", species_id(listed))
    gx.w8("wWhichPokemon", 1)
    ot_name = name_bytes("wPartyMonOT", 0)
    nick = name_bytes("wPartyMonNicks", 2)
    write_name("wEnemyMonOT", 1, ot_name)
    write_name("wEnemyMonNicks", 1, nick)
    write_name("wEnemyMonOT", 0, [0x50] * NAME)
    write_name("wEnemyMonNicks", 0, [0x50] * NAME)
    r = gx.call("AddEnemyMonToPlayerParty")
    got = struct("wPartyMon1", 5)
    check(f"{case}: added (carry clear), 6 mons, the species last", not r["F"] & 0x10 and gx.r8("wPartyCount") == 6
          and gx.r8("wPartySpecies", 5) == species_id(listed) and gx.r8("wPartySpecies", 6) == 0xFF,
          (hex(r["F"]), gx.r8("wPartyCount")))
    check(f"{case}: happiness {want_happy}", H.happy(gx, 5) == want_happy, H.happy(gx, 5))
    if listed.startswith("EGG"):
        now = pokedex()
        check(f"{case}: an egg or a species past it marks nothing in the Pokédex (Owned, Seen, and the bytes after them)",
              now == dex, [i for i in range(len(dex)) if now[i] != dex[i]])
    # B10.6c: a Pokemon received by trade gets its species' types and its stats from this ROM's base data on arrival;
    # an egg and a glitch species (no base data) arrive byte for byte as sent
    unchanged = listed.startswith("EGG")
    want = bytes(loaded) if unchanged else N.recalc_party_struct(bytes(loaded), N.rom_base_stats(gx))
    want = list(want)
    check(f"{case}: every other struct byte as sent ("
          + ("an egg or a glitch species is not refreshed, B10.6c)" if unchanged else "types and stats refreshed, B10.6c)"),
          list(got[:7]) + list(got[8:]) == want[:7] + want[8:],
          [k for k in range(H.PARTY_STRUCT) if k != 7 and got[k] != want[k]])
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
