"""B7.6: the party exchange of the Cable Club, unit (docs/natures.md "Link cable (B7.6)"; debug ROM).

A small program in WRAM runs what CableClub_DoBattleOrTrade does around the exchange: EncodeLinkParty, the
exchange of the patch list (the scripted partner of link_tools.Partner takes the call: it keeps what was sent and
answers what the test wants), DecodeLinkParties. The own party and the partner's party are set in WRAM, the
result is read back and compared with link_tools' model (independent of the assembly).

  A. our party at the exchange: bytes 17-26 are the squares of the five EVs, the other 34 bytes of each struct
     as they were; the side channel (35 bytes) is at offset 150 of the list that is sent, equal to the model; the
     slots after the last Pokemon are left alone; and after DecodeLinkParties our party is byte for byte what it
     was (random v4 structs, 1-6 Pokemon, totals above 510, 0 and 252, an EV of 192 with Sp. Atk 0 that looks
     like a v4 nature byte in the wire format).
  B. a GX partner's party (the squares it sends + its side channel at the stream offset 150 with the stream
     shifted by -5..+5 bytes) decodes to the struct it had, stats (bytes 34-43) untouched.
  C. no side channel (Red / Blue / Yellow, older GX: zeros after the second terminator): the migration's rules,
     checked against nature_tools.convert_struct (stat exp -> EVs, Sp. Def = Special's, DerivedNature).
  D. a wrong side channel falls back to C: bad magic byte, version, sum; the two parts of the patch list reaching
     byte 150 (the channel is overwritten); one terminator only; nothing at all; the channel cut off by the end.
     A stray $FE / $FD in the zeros before the channel is skipped (as in the stock parsers), also against the
     model link_tools.find_side_channel.
  E. what the side channel says is range-checked: a Sp. Def EV above 252 is 252, a nature byte that is not
     $80-$98 is the derived nature, the reserved bytes are not read (0 in the struct).
  G. (8.0) the extension block after the side channel: wLinkSharedLastMove is $C0 for an 8.0 partner (block at 185,
     the stream shifted by -5..+5), $BF for a 7.0 partner (zeros after the channel), a Red one (no channel) and every
     bad block (magic, length 0, a length past the end of the list, sum, a last move below $BF, cut by the end, after
     a damaged channel); a later build's longer block with a higher last move gives min(its, ours) = $C0; the
     block never changes what the side channel decodes, and wLinkGXPartner is 1 for a GX channel, 2 when the block (n >= 5) carries
     a data level of 1 (10.0, I2); all against link_tools.shared_last_move / gx_partner.
  F. a hacked own struct (EV above 252, a nature byte that is not one) is repaired the same way (clamped,
     derived) in the wire and in our copy; a party count above 6 is capped; the WRAM after the 6th enemy
     struct is not touched."""
import random
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import nature_tools as N
import link_tools as L

gx = GX("b76_link_unit", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


rng = random.Random(0x76)
S = L.STRUCT


def notypes(b):
    """B10.6c: the two type bytes of every struct are left out of a byte-for-byte comparison: EncodeLinkParty gives the seven species
    their Gen 1 types and DecodeLinkParties our own party the species' ones (these structs have random species and types; the types are
    checked in type-chart/b106c_link.py)."""
    b = bytearray(b)
    for i in range(0, len(b), S):
        b[i + 5:i + 7] = bytes(2)
    return bytes(b)
PARTY, ENEMY = gx.addr("wPartyMons"), gx.addr("wEnemyMons")
LIST_OUT, LIST_IN = gx.addr("wSerialPartyMonsPatchList"), gx.addr("wSerialEnemyMonsPatchList")
OWN_CHAN = gx.addr("wLinkOwnSideChannel")
check("the own side channel follows the received list in the union", OWN_CHAN == LIST_IN + 200 == LIST_OUT + 400, hex(OWN_CHAN))
check("constants: 35 bytes, offset 150, 5 per Pokemon", C("LINK_SIDE_LENGTH", "LINK_SIDE_OFFSET", "LINK_SIDE_PER_MON") == [35, 150, 5],
      C("LINK_SIDE_LENGTH", "LINK_SIDE_OFFSET", "LINK_SIDE_PER_MON"))

# the program: callfar EncodeLinkParty, the exchange of the 200-byte list, callfar DecodeLinkParties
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
partner = L.Partner(gx, b"", b"")  # hooks the exchange; the list is set per case

SENTINEL = 0x5A
JUNK = bytes((0x11 + i) & 255 for i in range(6 * S))


def make_list(n1=3, n2=2):
    """The list the game builds: preamble, zeros, n1 + n2 entries (1.. arbitrary), the two terminators from byte 10."""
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


def run(own, enemy_wire, enemy_count=None, recv=None, own_count=None, sent_list=None):
    """own: our v4 structs (written to the party), enemy_wire: the structs as received (Gen 1 format),
    recv(sent list) -> the 200 bytes the partner sends. Returns (our party at the exchange, the list sent,
    our party after, the partner's party after)."""
    gx.w8("wPartyCount", len(own) if own_count is None else own_count)
    write(PARTY, JUNK)  # slots after the last Pokemon: whatever is there
    write(PARTY, b"".join(own))
    gx.w8("wEnemyPartyCount", len(enemy_wire) if enemy_count is None else enemy_count)
    write(ENEMY, bytes([SENTINEL]) * (6 * S))
    write(ENEMY, b"".join(enemy_wire))
    write(ENEMY + 6 * S, bytes([0xC3]) * 12)  # what follows the 6th struct
    write(LIST_OUT, bytes(200))
    write(LIST_OUT, sent_list or make_list())
    write(LIST_IN, bytes([0xEE]) * 200)
    cap = {}

    def on_exchange(bc, sent):
        cap["wire"] = read(PARTY, 6 * S)
        cap["sent"] = sent
    partner.on_exchange = on_exchange
    partner.patch_list = recv or (lambda sent: sent)
    partner.list_shift = 0
    gx.call("Prog_exchange", max_frames=600)
    return cap["wire"], cap["sent"], read(PARTY, 6 * S), read(ENEMY, 6 * S)


def split(b):
    return [b[i * S:(i + 1) * S] for i in range(6)]


# ---------------------------------------------------------------- A
bad_wire = bad_chan = bad_back = bad_junk = 0
for case in range(60):
    n = rng.randrange(1, 7) if case else 6
    own = [L.random_v4_struct(rng) for _ in range(n)]
    enc = [L.encode_struct(s) for s in own]
    wire, sent, back, _ = run(own, [e[0] for e in enc])
    bad_wire += notypes(wire) != notypes(b"".join(e[0] for e in enc) + JUNK[n * S:])
    bad_chan += sent[L.SIDE_OFFSET:L.SIDE_OFFSET + 35] != L.side_channel([e[1] for e in enc])
    bad_back += notypes(back[:n * S]) != notypes(b"".join(own))
    bad_junk += back[n * S:] != JUNK[n * S:]
check("A: at the exchange, 17-26 are the squares and the other bytes unchanged (60 parties of 1-6)", not bad_wire, bad_wire)
check("A: the side channel at offset 150 of the list sent equals the model", not bad_chan, bad_chan)
check("A: after DecodeLinkParties our party is byte for byte what it was", not bad_back, bad_back)
check("A: the slots after the last Pokemon are never touched", not bad_junk, bad_junk)
check("A: the rest of the list sent is as built (entries and terminators kept, zeros between), the 11.0 extension block at 185 (n = 7, 12 bytes; the debug ROM advertises species 4 and move $47)",
      sent[:150] == make_list()[:150] and sent[185:] == L.EXT_11_DEBUG + bytes(3), sent[185:].hex())
own = [L.random_v4_struct(rng)]
own[0] = own[0][:17] + bytes([0, 0, 0, 192, 0, 0, 0x80 | 5, 0, 0, 0]) + own[0][27:]
wire, _, back, _ = run(own, [L.encode_struct(own[0])[0]])
check("A: Spe EV 192 and Sp. Atk 0 (bytes 23-26 = $9000 $0000, a v4-looking struct in Gen 1 format) comes back",
      notypes(back[:S]) == notypes(own[0]) and wire[23:27] == bytes([0x90, 0, 0, 0]), (wire[17:27].hex(), back[17:27].hex()))

# ---------------------------------------------------------------- B
bad = []
for k in range(-5, 6):
    own = [L.random_v4_struct(rng) for _ in range(rng.randrange(1, 7))]
    partner_party = [L.random_v4_struct(rng) for _ in range(rng.randrange(1, 7))]
    enc = [L.encode_struct(s) for s in partner_party]
    lst = bytearray(make_list(4, 1))
    lst[150:185] = L.side_channel([e[1] for e in enc])
    _, _, _, enemy = run(own, [e[0] for e in enc], recv=lambda s, l=bytes(lst), k=k: L.shifted(l, k, 0xFD))
    n = len(partner_party)
    if enemy[:n * S] != b"".join(partner_party) or enemy[n * S:] != bytes([SENTINEL]) * ((6 - n) * S):
        bad.append(k)
check("B: a GX partner's party comes back exactly, the list shifted by -5..+5", not bad, bad)

# the number of entries before the channel (the channel is at 150 whatever they are, up to 130)
for n_ent in (0, 1, 30, 100, 130):
    partner_party = [L.random_v4_struct(rng) for _ in range(3)]
    enc = [L.encode_struct(s) for s in partner_party]
    lst = bytearray(make_list(n_ent, 0))
    lst[150:185] = L.side_channel([e[1] for e in enc])
    _, _, _, enemy = run([L.random_v4_struct(rng)], [e[0] for e in enc], recv=lambda s, l=bytes(lst): l)
    check(f"B: {n_ent} entries in the partner's list: found", enemy[:3 * S] == b"".join(partner_party), n_ent)

# ---------------------------------------------------------------- C
red = [L.random_red_struct(rng) for _ in range(6)]
want = [L.decode_struct(s) for s in red]
check("C: the Python model equals nature_tools.convert_struct", all(w == N.convert_struct(s) for w, s in zip(want, red)))
for name, lst in (("zeros after the terminators", make_list(5, 3)), ("empty lists", make_list(0, 0))):
    _, _, _, enemy = run([L.random_v4_struct(rng)], red, recv=lambda s, l=lst: l)
    check(f"C: a Red / Blue / Yellow partner ({name}): stat exp -> EVs, derived nature", enemy == b"".join(want),
          [i for i in range(6) if split(enemy)[i] != want[i]])
starter = bytearray(L.random_red_struct(rng))
starter[17:27] = bytes(10)  # a starter or a gift of Red: all stat exp 0
_, _, _, enemy = run([L.random_v4_struct(rng)], [bytes(starter)], recv=lambda s: make_list())
check("C: a Red Pokemon with 0 stat exp: EVs 0, a derived nature, reserved 0",
      enemy[:S] == L.decode_struct(bytes(starter)) and enemy[17:23] == bytes(6) and enemy[24:27] == bytes(3), enemy[17:27].hex())

# ---------------------------------------------------------------- D
partner_party = [L.random_v4_struct(rng) for _ in range(4)]
enc = [L.encode_struct(s) for s in partner_party]
chan = bytearray(L.side_channel([e[1] for e in enc]))
fallback = b"".join(L.decode_struct(e[0]) for e in enc)


def with_channel(c, base=None, at=150):
    lst = bytearray(base or make_list(4, 1))
    lst[at:at + len(c)] = c
    return bytes(lst[:200])  # what lies beyond the list is cut off


cases = {}
for i, what in ((0, "magic byte 0"), (1, "magic byte 1"), (2, "magic byte 2"), (3, "version")):
    c = bytearray(chan)
    c[i] ^= 0x04
    cases[what] = with_channel(bytes(c))
c = bytearray(chan)
c[34] ^= 1
cases["sum"] = with_channel(bytes(c))
c = bytearray(chan)
c[10] ^= 1
cases["a payload byte changed (sum no longer right)"] = with_channel(bytes(c))
body = bytes(range(1, 141)) + b"\xff" + bytes(range(1, 11)) + b"\xff"
over = bytearray(200)
over[0:3] = bytes([0xFD] * 3)
over[150:185] = chan  # the channel written first, the entries on top (the game builds the lists after the encoding)
over[10:10 + len(body)] = body
cases["the lists reach byte 150 (the entries overwrite the channel)"] = bytes(over)
one = bytearray(200)
one[0:3] = bytes([0xFD] * 3)
one[10] = 0xFF
one[150:185] = chan
cases["one terminator only"] = bytes(one)
cases["no terminator at all, the channel alone"] = with_channel(chan, bytes(200))
cases["the channel cut off by the end of the list"] = with_channel(chan, None, 170)
for name, lst in cases.items():
    _, _, _, enemy = run([L.random_v4_struct(rng)], [e[0] for e in enc], recv=lambda s, l=lst: l)
    check(f"D: {name}: derived as for Red", enemy[:4 * S] == fallback,
          [i for i in range(4) if enemy[i * S:(i + 1) * S] != fallback[i * S:(i + 1) * S]])
_, _, _, enemy = run([L.random_v4_struct(rng)], [e[0] for e in enc], recv=lambda s, l=with_channel(chan, None, 120): l)
check("D: a channel at offset 120 is found too (the zeros after the terminators are skipped)", enemy[:4 * S] == b"".join(partner_party))
check("D: the model (link_tools.find_side_channel) finds no channel in any of the bad lists above",
      all(L.find_side_channel(l) is None for l in cases.values()))
good_lst = with_channel(chan)
check("D: the model finds the channel of a good list", L.find_side_channel(good_lst) == [e[1] for e in enc] + [bytes(5)] * 2,
      L.find_side_channel(good_lst))

# a stray "no data" ($FE) or preamble ($FD) byte in the zeros before the channel is skipped, as the stock parsers do
# (B7.6 review N1: one $FE at offset 120 made the parser give up)
for what, at, val in (("$FE at 120", 120, 0xFE), ("$FD at 120", 120, 0xFD), ("$FE right after the terminators", 17, 0xFE),
                      ("$FE right before the magic", 149, 0xFE)):
    lst = bytearray(with_channel(chan))
    lst[at] = val
    _, _, _, enemy = run([L.random_v4_struct(rng)], [e[0] for e in enc], recv=lambda s, l=bytes(lst): l)
    check(f"D: a stray {what} in the zeros: the channel is found", enemy[:4 * S] == b"".join(partner_party) and
          L.find_side_channel(bytes(lst)) is not None, [i for i in range(4) if enemy[i * S:(i + 1) * S] != partner_party[i]])
lst = bytearray(with_channel(chan))
lst[120:123] = bytes([0xFE, 0xFD, 0xFE])
_, _, _, enemy = run([L.random_v4_struct(rng)], [e[0] for e in enc], recv=lambda s, l=bytes(lst): l)
check("D: several stray bytes in a row are skipped", enemy[:4 * S] == b"".join(partner_party))
lst = bytearray(with_channel(chan, None, 165))  # the last place that fits: 35 bytes left at its first byte
lst[164] = 0xFE
_, _, _, enemy = run([L.random_v4_struct(rng)], [e[0] for e in enc], recv=lambda s, l=bytes(lst): l)
check("D: the last place that fits (offset 165) with a stray byte before it is found, the model agrees",
      enemy[:4 * S] == b"".join(partner_party) and L.find_side_channel(bytes(lst)) is not None)

# ---------------------------------------------------------------- E
partner_party = [L.random_v4_struct(rng) for _ in range(6)]
chans = []
for i in range(6):
    sp = [0, 1, 252, 253, 255, 0x80][i]
    nat = [0x80, 0x98, 0x99, 0x00, 0x7F, 0xFF][i]
    chans.append(bytes([sp, nat, 0xAA, 0xBB, 0xCC]))  # reserved bytes that are not 0 must be ignored
wire_structs = [L.encode_struct(s)[0] for s in partner_party]
want = b"".join(L.decode_struct(w, c) for w, c in zip(wire_structs, chans))
_, _, _, enemy = run([L.random_v4_struct(rng)], wire_structs, recv=lambda s, l=with_channel(L.side_channel(chans)): l)
check("E: every struct equals the model", enemy == want, [i for i in range(6) if split(enemy)[i] != split(want)[i]])
ev = [enemy[i * S + 22] for i in range(6)]
nat = [enemy[i * S + 23] for i in range(6)]
check("E: Sp. Def EVs 0, 1, 252, 253, 255, 128 become 0, 1, 252, 252, 252, 128 -> 252 at most", ev == [0, 1, 252, 252, 252, 252][:5] + [128], ev)
check("E: nature bytes $80 and $98 kept; $99, $00, $7f, $ff are the derived nature, all with the marker",
      nat[:2] == [0x80, 0x98] and all(0x80 <= x <= 0x98 for x in nat) and
      all(nat[i] == 0x80 | N.derived_nature(enemy[i * S + 27:i * S + 29], enemy[i * S + 12:i * S + 14]) for i in range(2, 6)), nat)
check("E: the reserved bytes of every struct are 0", all(enemy[i * S + 24:i * S + 27] == bytes(3) for i in range(6)))

# ---------------------------------------------------------------- G
partner_party = [L.random_v4_struct(rng) for _ in range(3)]
enc = [L.encode_struct(s) for s in partner_party]
chan = L.side_channel([e[1] for e in enc])
chan_bad = bytearray(chan)
chan_bad[10] ^= 1


def ext_list(ext, chan=chan, at=150):
    lst = bytearray(make_list(4, 1))
    lst[at:at + 35] = chan
    lst[at + 35:at + 35 + len(ext)] = ext
    return bytes(lst[:200])


base = N.rom_base_stats(gx)
cases = [  # (name, list, wLinkSharedLastMove, wLinkGXPartner)
    ("8.0 partner", ext_list(L.EXT_80), 0xC0, 1),
    ("7.0 partner (zeros after the channel)", ext_list(b""), 0xBF, 1),
    ("Red partner (no channel)", make_list(4, 1), 0xBF, 0),
    ("a later build: 6 payload bytes, last move $C8, level 4 (min(4, 1) = 1)", ext_list(L.ext_block(bytes([0xC8, 0xA1, 0, 0, 4, 5]))), 0xC5, 2),
    ("10.0 partner (n = 5, data level 1)", ext_list(L.EXT_10), 0xC5, 2),
    ("10.0 block with data level 0", ext_list(L.ext10(level=0)), 0xC5, 1),
    ("9.0 / 9.0.1 partner (n = 4)", ext_list(L.EXT_90), 0xC5, 1),
    ("last move $BF in the block", ext_list(L.ext_block(bytes([0xBF]))), 0xBF, 1),
    ("last move $10 (below $BF)", ext_list(L.ext_block(bytes([0x10]))), 0xBF, 1),
    ("bad magic", ext_list(b"\x47\x58\x46" + L.EXT_80[3:]), 0xBF, 1),
    ("length 0", ext_list(L.ext_block(b"", n=0) + b"\xc0"), 0xBF, 1),
    ("bad sum", ext_list(L.ext_block(total=0x42)), 0xBF, 1),
    ("a length past the end of the list", ext_list(L.ext_block(bytes([0xC0]), n=12)), 0xBF, 1),
    ("the block cut by the end of the list (channel at 160)", ext_list(L.EXT_80, at=160), 0xBF, 1),
    ("the last place that fits (channel at 159)", ext_list(L.EXT_80, at=159), 0xC0, 1),
    ("a good block after a damaged channel", ext_list(L.EXT_80, chan=bytes(chan_bad)), 0xBF, 0),
]
for k in (-5, -1, 1, 3, 5):
    cases.append((f"8.0 partner, list shifted by {k}", L.shifted(ext_list(L.EXT_80), k, 0xFD), 0xC0, 1))
for name, lst, want_last, want_gx in cases:
    gx.w8("wLinkSharedLastMove", 0x33)  # a stale value: EncodeLinkParty must reset it
    gx.w8("wLinkGXPartner", 0x33)
    _, sent, _, enemy = run([L.random_v4_struct(rng)], [e[0] for e in enc], recv=lambda s, l=lst: l)
    got = gx.r8("wLinkSharedLastMove"), gx.r8("wLinkGXPartner")
    model = L.shared_last_move(lst)
    seen = partner_party
    if want_gx == 2:  # a partner of data level 1: its party has its species' types (RefreshEnemyTypes), nothing else changed
        seen = L.refresh_enemy_types(partner_party, base)
    decoded_ok = enemy[:3 * S] == (b"".join(seen) if want_gx else b"".join(L.decode_struct(e[0]) for e in enc))
    check(f"G: {name}: shared last move ${want_last:02X}, GX partner {want_gx}, the model agrees, the channel decoded as without a block",
          got == (want_last, want_gx) and model == want_last and L.gx_partner(lst) == want_gx and decoded_ok, (hex(got[0]), got[1], hex(model), decoded_ok))
check("G: constants", C("LINK_EXT_LENGTH", "LINK_OLD_LAST_MOVE", "NUM_ATTACKS") == [12, 0xBF, 0xC5],
      C("LINK_EXT_LENGTH", "LINK_OLD_LAST_MOVE", "NUM_ATTACKS"))

# ---------------------------------------------------------------- F
hacked = L.random_v4_struct(rng)
hacked = hacked[:17] + bytes([255, 254, 253, 252, 251, 254, 0x10, 0, 0, 0]) + hacked[27:]  # EVs above 252, a bad nature
hacked2 = bytearray(L.random_v4_struct(rng))
hacked2[23] = 0x99
hacked2[24] = 0xFE  # a reserved byte that is not 0 is not sent
good = L.random_v4_struct(rng)
own = [hacked, bytes(hacked2), good]
enc = [L.encode_struct(s) for s in own]
wire, sent, back, _ = run(own, [e[0] for e in enc])
check("F: the wire of a hacked struct holds no $fe in bytes 17-26", all(0xFE not in wire[i * S + 17:i * S + 27] for i in range(3)), wire[17:27].hex())
check("F: our hacked structs come back repaired (EVs 252 at most, a nature, reserved 0)",
      notypes(back[:3 * S]) == notypes(b"".join(L.decode_struct(e[0], e[1]) for e in enc)) and
      all(0x80 <= back[i * S + 23] <= 0x98 and back[i * S + 24:i * S + 27] == bytes(3) and max(back[i * S + 17:i * S + 23]) <= 252 for i in range(3)),
      back[17:27].hex())
check("F: the valid struct next to them is unchanged", notypes(back[2 * S:3 * S]) == notypes(good))
_, _, _, enemy = run([good], [L.encode_struct(good)[0]] * 6, enemy_count=9,
                     recv=lambda s, l=with_channel(L.side_channel([L.encode_struct(good)[1]] * 6)): l)
check("F: a partner party count of 9 decodes 6 structs and nothing after them",
      enemy[:6 * S] == good * 6 and read(ENEMY + 6 * S, 12) == bytes([0xC3]) * 12, enemy[:4].hex())
own6 = [L.random_v4_struct(rng) for _ in range(6)]
_, _, back, _ = run(own6, [], own_count=9)
check("F: our party count of 9 is treated as 6", back == b"".join(own6), "")

gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
