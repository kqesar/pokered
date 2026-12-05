"""Lot 11.6: the v6 link block, unit (docs/link-protocol.md "Link v6"; debug ROM, which has the test species $0101-$0103 and the 70 new moves).

The program of b99_link_unit.py runs what CableClub_DoBattleOrTrade does around the exchange (EncodeLinkParty, the 200-byte list
exchanged with a scripted partner, DecodeLinkParties) and the results are compared with the model of link_tools.py.

  A. what 11.0 sends: the extension block is n = 7 (10.0's five bytes, then the highest species and move id above $FF it knows, minus $FF:
     4 and $47 in the debug ROM, 0 and 0 in the release: the constants), 197 of 200 bytes, the sum right, no $FD-$FF; entry byte 4 of each
     Pokemon is (the moves' high nibble << 3) | its species' high byte (at most $7F).
  B. OUR OWN party comes back whole (review I3) with every kind of partner: Red / Blue / Yellow (no channel), 7.0 (no block), 8.0, 9.0 and
     9.0.1, 10.0, an 11.0 release, an 11.0 debug build, an 11.0 that advertises more than we have: species high bytes 0-7 and the four
     move high bits come back byte for byte, with the item, ball and slot.
  C. the partner's structs: byte 26 and the high bits of byte 25 are kept only within wLinkSharedLastSpeciesHi / MoveHi (min(ours, theirs),
     0 for every partner without an n >= 7 block); the model decodes the same bytes. A 10.0 or older partner that sends garbage in entry
     byte 4 is not believed. wLinkSharedLastSpeciesHi and MoveHi after the exchange = the model's `ext_bounds`.
  D. the guards (D4): LinkBigSpeciesUnknown (species of 256 and above) and LinkMovesUnknown (the high bits) against each shared bound: the
     species $01xx is known when xx is below the bound, a move of 256 and above when its low byte is; Kanto moves stay bounded by
     wLinkSharedLastMove.
  E. the bytes: constants, the extension block of any slot combination."""
import itertools
import random
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import nature_tools as N
import link_tools as L

gx = GX("b116_link_unit", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


rng = random.Random(0x116)
S = L.STRUCT
PARTY, ENEMY = gx.addr("wPartyMons"), gx.addr("wEnemyMons")
LIST_OUT, LIST_IN = gx.addr("wSerialPartyMonsPatchList"), gx.addr("wSerialEnemyMonsPatchList")
OWN = (L.DEBUG_SPECIES_HI, L.DEBUG_MOVE_HI)  # what the debug ROM advertises

area = gx.addr("wOverworldMap")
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
N.run_in_wram(gx, src, area, "exchange")
partner = L.Partner(gx, b"", b"")
SENTINEL = 0x5A
JUNK = bytes((0x11 + i) & 255 for i in range(6 * S))


def make_list(n1=3, n2=2):
    lst = bytearray(200)
    lst[0:3] = bytes([0xFD] * 3)
    body = bytes(range(1, n1 + 1)) + b"\xff" + bytes(range(1, n2 + 1)) + b"\xff"
    lst[10:10 + len(body)] = body
    return bytes(lst)


def write(addr, data):
    for i, b in enumerate(data):
        gx.set_mem(addr + i, b)


def read(addr, n):
    return bytes(gx.mem(addr + i) for i in range(n))


def run(own, enemy_wire, recv=None):
    """As b99_link_unit.run, plus the two high bounds. Returns a dict."""
    gx.w8("wPartyCount", len(own))
    write(PARTY, JUNK)
    write(PARTY, b"".join(own))
    gx.w8("wEnemyPartyCount", len(enemy_wire))
    write(ENEMY, bytes([SENTINEL]) * (6 * S))
    write(ENEMY, b"".join(enemy_wire))
    write(LIST_OUT, bytes(200))
    write(LIST_OUT, make_list())
    write(LIST_IN, bytes([0xEE]) * 200)
    gx.w8("wLinkSharedLastItem", 0x77)  # stale values: the exchange must overwrite them
    gx.w8("wLinkSharedLastMove", 0x33)
    gx.w8("wLinkSharedLastSpeciesHi", 0x55)
    gx.w8("wLinkSharedLastMoveHi", 0x66)
    cap = {}
    partner.on_exchange = lambda bc, sent: cap.update(sent=sent)
    partner.patch_list = recv or (lambda sent: sent)
    partner.list_shift = 0
    gx.call("Prog_exchange", max_frames=600)
    return dict(sent=cap["sent"], own=read(PARTY, 6 * S), enemy=read(ENEMY, 6 * S), item=gx.r8("wLinkSharedLastItem"),
                move=gx.r8("wLinkSharedLastMove"), gxp=gx.r8("wLinkGXPartner"),
                sp_hi=gx.r8("wLinkSharedLastSpeciesHi"), mv_hi=gx.r8("wLinkSharedLastMoveHi"))


def notypes(b):
    b = bytearray(b)
    for i in range(0, len(b), S):
        b[i + 5:i + 7] = bytes(2)
    return bytes(b)


def big_struct(species_hi=None, nib=None, low=None, moves=None):
    """A random v5 struct with the 11.0 bytes: byte 26 = the species' high byte, the high nibble of byte 25 = the moves' high bits."""
    s = bytearray(L.random_v9_struct(rng))
    s[25] = (s[25] & 0x0F) | (rng.randrange(16) if nib is None else nib) << 4
    s[26] = rng.randrange(8) if species_hi is None else species_hi
    if low is not None:
        s[0] = low
    if moves is not None:
        s[8:12] = bytes(moves)
    return bytes(s)


def partner_list(party, ext, chans=None, at=150):
    enc = [L.encode_struct(s) for s in party]
    ch = chans or [e[1] for e in enc]
    lst = bytearray(make_list(4, 1))
    lst[at:at + 35] = L.side_channel(ch)
    lst[at + 35:at + 35 + len(ext)] = ext
    return bytes(lst[:200]), [e[0] for e in enc]


# ---------------------------------------------------------------- E (constants first)
got = C("LINK_EXT_LENGTH", "LINK_EXT_PAYLOAD_LENGTH", "LINK_EXT_SLOTS", "LINK_ITEMS_TRUSTED", "LINK_EXT_MIN_V9", "LINK_EXT_MIN_V10", "LINK_EXT_MIN_V11")
want = [12, 7, 2, 0xFF, 4, 5, 7]
check("E: constants: block 12 bytes, payload 7, n >= 7 is an 11.0 (LINK_EXT_MIN_V11), 197 of 200 bytes", got == want and 150 + 35 + 12 == 197, got)
check("E: the debug ROM advertises species $0161 ($161 - $FF = 98) and move $146 ($47); the release species $015E (95) and no move (the model's constants, Lot 13a)",
      (L.DEBUG_SPECIES_HI, L.DEBUG_MOVE_HI, L.RELEASE_SPECIES_HI) == (98, 0x47, 95) and C("FIRST_NEW_SPECIES", "NUM_NEW_SPECIES", "LAST_NEW_MOVE") == [0x101, 97, 0x146],
      C("FIRST_NEW_SPECIES", "NUM_NEW_SPECIES", "LAST_NEW_MOVE"))
bad = [slots for slots in itertools.product(range(4), repeat=6) if max(L.ext11(slots, species_hi=0x7F, move_hi=0x7F)) >= 0xFD]
check("E: the 11.0 block of any of the 4096 slot combinations has no $FD-$FF byte, even with both bounds at $7F", not bad, bad[:3])
check("E: the release block model with no slot is 47 58 45 07 c5 d0 00 00 01 5f 00 7c (Lot 15d: last item $D0, 95 species)", L.EXT_11.hex() == "47584507" "c5d00000015f00" "7c", L.EXT_11.hex())

# ---------------------------------------------------------------- A and B: what we send, and our party back whole
bad_ext = bad_ch = bad_ff = bad_back = bad_hi = bad_junk = 0
for case in range(60):
    n = rng.randrange(1, 7) if case else 6
    own = [big_struct() for _ in range(n)]
    if case % 4 == 0:  # the extremes: every species high byte 0-7, all four move bits, in one party
        own = [big_struct(species_hi=i % 8, nib=[0, 15, 5, 10, 8, 1][i]) for i in range(6)][:n]
    if case % 5 == 0:  # hacked bytes: an item at $FD-$FF, a ball nibble of 15, a species high byte above 7
        h = bytearray(own[0])
        h[24], h[26] = rng.choice((0xFD, 0xFE, 0xFF, 0xA6)), rng.choice((8, 0x77, 0xFF))
        own[0] = bytes(h)
    enc = [L.encode_struct(s) for s in own]
    slots = [L.slot_of(s) for s in own]
    r = run(own, [e[0] for e in enc])
    sent = r["sent"]
    bad_ch += sent[150:185] != L.side_channel([e[1] for e in enc])
    bad_ext += sent[185:197] != L.ext11(slots, last_item=L.LAST_ITEM_90, species_hi=OWN[0], move_hi=OWN[1]) or any(sent[197:])
    bad_ff += max(sent[150:197]) >= 0xFD
    bad_hi += any(e[1][4] > 0x7F for e in enc)
    want = [L.decode_struct(e[0], e[1], v9=(L.slot_of(s), None)) for e, s in zip(enc, own)]
    bad_back += notypes(r["own"][:n * S]) != notypes(b"".join(want))
    bad_junk += r["own"][n * S:] != JUNK[n * S:]
    # a valid struct (item <= $A1, byte 26 at most 7) comes back byte for byte, byte 25 and 26 included
    for s, w in zip(own, want):
        if s[24] <= L.LAST_ITEM_90 and s[26] <= 7:
            bad_back += notypes(s) != notypes(w)
check("A: the side channel sent = the model (entry byte 4 = moves' nibble << 3 | species' high byte, never above $7F)", not bad_ch and not bad_hi, (bad_ch, bad_hi))
check("A: the extension block sent = n 7 (last move $C5, last item $A5, slots, data level 1, species bound 98, move bound $47), zeros after", not bad_ext, bad_ext)
check("A: no $FD-$FF anywhere in the side channel and the block sent (60 parties, hacked bytes among them)", not bad_ff, bad_ff)
check("B: our party after the exchange (a partner that echoes our list) = the model; every valid struct comes back byte for byte (byte 25, 26)", not bad_back, bad_back)
check("B: the slots after the last Pokemon are untouched", not bad_junk, bad_junk)

# our own party with every kind of partner
own = [big_struct(species_hi=(1, 3, 7, 0, 2, 5)[i], nib=(15, 9, 6, 0, 3, 12)[i]) for i in range(6)]
enc = [L.encode_struct(s) for s in own]
slots = [L.slot_of(s) for s in own]
kinds = {
    "Red / Blue / Yellow (no channel)": (None, 0),
    "7.0 / 6.8 (a channel, no block)": (b"", 1),
    "8.0 (n = 1)": (L.EXT_80, 1),
    "9.0 / 9.0.1 (n = 4)": (L.ext90(slots), 1),
    "10.0 (n = 5)": (L.ext10(slots), 2),
    "11.0 release (n = 7, no bounds)": (L.ext11(slots), 2),
    "11.0 debug (4, $47)": (L.ext11(slots, species_hi=4, move_hi=0x47), 2),
    "11.0 with more than we have ($7F, $7F)": (L.ext11(slots, species_hi=0x7F, move_hi=0x7F), 2),
    "11.0 with less (2, 3)": (L.ext11(slots, species_hi=2, move_hi=3), 2),
}
for name, (ext, want_gxp) in kinds.items():
    if ext is None:
        lst, wire = make_list(5, 3), [L.random_red_struct(rng) for _ in range(6)]
    else:
        lst, wire = partner_list([big_struct() for _ in range(6)], ext)
    r = run(own, [e[0] for e in enc], recv=lambda s, l=lst: l)
    want = b"".join(L.decode_struct(e[0], e[1], v9=(L.slot_of(s), None)) for e, s in zip(enc, own))
    bounds = L.ext_bounds(lst, *OWN) if ext is not None else (0, 0)
    check(f"B: {name}: our own party back byte for byte (species high bytes 1, 3, 7, 0, 2, 5 and the move bits)",
          notypes(r["own"]) == notypes(b"".join(own)) == notypes(want), [i for i in range(6) if r["own"][i * S + 25:i * S + 27] != own[i][25:27]])
    check(f"B: {name}: wLinkGXPartner {want_gxp}, wLinkSharedLastSpeciesHi / MoveHi = the model {bounds}",
          r["gxp"] == want_gxp and (r["sp_hi"], r["mv_hi"]) == bounds, (r["gxp"], r["sp_hi"], r["mv_hi"], bounds))

# ---------------------------------------------------------------- C: the partner's structs
SPECIES_BOUNDS = ((0, 0), (1, 0x47), (2, 3), (4, 0x47), (0x7F, 0x7F))
bad = []
for sp_b, mv_b in SPECIES_BOUNDS:
    for rounds in range(6):
        party = []
        for i in range(6):
            low = rng.choice((0, 1, 2, 3, 4, 5, 0x70, 0xC4))
            moves = [rng.choice((0, 1, 2, 3, 0x45, 0x46, 0x47, 0x80, 0xC5)) for _ in range(4)]
            party.append(big_struct(species_hi=rng.choice((0, 0, 1, 1, 1, 2, 7)), nib=rng.randrange(16), low=low, moves=moves))
        slots = [L.slot_of(s) for s in party]
        lst, wire = partner_list(party, L.ext11(slots, species_hi=sp_b, move_hi=mv_b))
        r = run([big_struct()], wire, recv=lambda s, l=lst: l)
        bounds = L.ext_bounds(lst, *OWN)
        want = [L.decode_struct(w, L.encode_struct(s)[1], v9=(slots[i], L.ext_fields(lst)[1]), bounds=bounds)
                for i, (w, s) in enumerate(zip(wire, party))]
        got = [r["enemy"][i * S:(i + 1) * S] for i in range(6)]
        if notypes(r["enemy"][:6 * S]) != notypes(b"".join(want)) or (r["sp_hi"], r["mv_hi"]) != bounds:  # (types: RefreshEnemyTypes, a level-1 partner)
            bad.append((sp_b, mv_b, rounds, [i for i in range(6) if got[i] != want[i]], bounds, (r["sp_hi"], r["mv_hi"])))
        for i in range(6):  # nothing above the bound survives
            hi = got[i][26]
            if hi and not (hi == 1 and 0 < got[i][0] < r["sp_hi"]):
                bad.append(("species out of bound", sp_b, i, hi, got[i][0], r["sp_hi"]))
            for j in range(4):
                if got[i][25] >> (4 + j) & 1 and not 0 < got[i][8 + j] < r["mv_hi"]:
                    bad.append(("move out of bound", mv_b, i, j, got[i][8 + j], r["mv_hi"]))
check("C: an 11.0 partner's party (species high byte and move bits within min(ours, theirs) only; bounds (0,0), (1,$47), (2,3), (4,$47), ($7F,$7F); "
      "30 parties) = the model", not bad, bad[:4])

# an older partner that sends garbage in entry byte 4 (a hacked 9.0 / 10.0, an 8.0 with junk) is not believed
party = [big_struct(species_hi=1, nib=15, low=2, moves=[1, 2, 3, 4]) for _ in range(6)]
slots = [L.slot_of(s) for s in party]
for name, ext in (("a 9.0 block (n = 4)", L.ext90(slots)), ("a 10.0 block (n = 5)", L.ext10(slots)), ("an 8.0 block", L.EXT_80), ("no block", b""),
                  ("an n = 6 block (a later build that sends bytes 0-5 only)", L.ext_block(bytes([0xC5, 0xA1]) + L.pack_slots(slots) + bytes([1, 4])))):
    lst, wire = partner_list(party, ext)
    r = run([big_struct()], wire, recv=lambda s, l=lst: l)
    check(f"C: {name}: entry byte 4 is not believed: byte 26 = 0 and no move bit on any struct, bounds 0 / 0",
          all(r["enemy"][i * S + 26] == 0 and r["enemy"][i * S + 25] >> 4 == 0 for i in range(6)) and (r["sp_hi"], r["mv_hi"]) == (0, 0),
          (r["sp_hi"], r["mv_hi"], [(r["enemy"][i * S + 25], r["enemy"][i * S + 26]) for i in range(2)]))
# a partner that advertises species and moves and sends them: kept
lst, wire = partner_list(party, L.ext11(slots, species_hi=4, move_hi=0x47))
r = run([big_struct()], wire, recv=lambda s, l=lst: l)
check("C: an 11.0 debug partner's Pokemon with species $0102 (low 2 < 4) and moves 1-4 with all four high bits: kept (byte 26 = 1, nibble 15)",
      all(r["enemy"][i * S + 26] == 1 and r["enemy"][i * S + 25] >> 4 == 15 for i in range(6)), [(r["enemy"][i * S + 25], r["enemy"][i * S + 26]) for i in range(2)])

# ---------------------------------------------------------------- D: the guards
def carry(res):
    return bool(res["F"] & 0x10)


bad = []
for bound in (0, 1, 2, 3, 4, 5, 0x7F):
    gx.w8("wLinkSharedLastSpeciesHi", bound)
    for low in (0, 1, 2, 3, 4, 5, 0x46, 0xC4):  # (0: $0100 is no id, review M3)
        for hi in (1, 2, 7):
            res = gx.call("LinkBigSpeciesUnknown", regs={"D": hi, "E": low})
            known = hi == 1 and 0 < low < bound
            if carry(res) == known:
                bad.append((bound, hi, low, carry(res)))
check("D: LinkBigSpeciesUnknown: $01xx is known when xx is below the shared bound, $02xx and above never (bounds 0-5, $7F; 24 species each, the low byte 0 never known)", not bad, bad[:4])

# the name of a refused species is in wNameBuffer, a known one leaves the buffer alone
gx.w8("wLinkSharedLastSpeciesHi", 0)
for i in range(11):
    gx.set_mem(gx.addr("wNameBuffer") + i, 0x50)
gx.call("LinkBigSpeciesUnknown", regs={"D": 1, "E": 2})
refused_name = read(gx.addr("wNameBuffer"), 11)
check("D: a refused species is named (wNameBuffer holds its name, not the stale bytes)", refused_name[0] != 0x50, refused_name.hex())

struct_addr = PARTY
bad = []
for mv_bound in (0, 3, 0x47):
    for last in (0xBF, 0xC0, 0xC5):
        gx.w8("wLinkSharedLastMoveHi", mv_bound)
        gx.w8("wLinkSharedLastMove", last)
        for case in range(40):
            low = [rng.choice((0, 1, 2, 3, 0x46, 0x47, 0x48, 0x80, 0xC0, 0xC5, 0xC6)) for _ in range(4)]
            nib = rng.randrange(16)
            struct = bytearray(S)
            struct[8:12] = bytes(low)
            struct[25] = nib << 4 | rng.randrange(5)
            write(struct_addr, bytes(struct))
            # hl = the four moves of a struct; wMoveArgHi is consumed by GetMoveName in the real flow, here at the return
            res = gx.call("LinkMovesUnknown", regs={"HL": struct_addr + 8}, on_return=lambda: gx.w8("wMoveArgHi", 0))
            unknown = None
            for j in range(4):
                if nib >> j & 1:
                    if not 0 < low[j] < mv_bound:
                        unknown = j
                        break
                elif low[j] > last:
                    unknown = j
                    break
            if carry(res) != (unknown is not None) or (unknown is not None and (res["A"] != low[unknown])):
                bad.append((mv_bound, hex(last), low, nib, carry(res), unknown, hex(res["A"])))
check("D: LinkMovesUnknown: a move of 256 and above is known when its low byte is below the shared bound, a Kanto move when at most "
      "wLinkSharedLastMove (3 x 3 x 40 random moves)", not bad, bad[:3])

gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
