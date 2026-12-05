"""Helpers of the B7.6 tests (Cable Club, docs/natures.md "Link cable (B7.6)"): the wire format of the party
exchange written again in Python, independent of the assembly, and a scripted partner for the harness.

Wire format: a party struct (44 bytes) has its bytes 17-26 in Gen 1 format (five stat exp, 16 bits each, big
endian); a GX v4 sender puts the squares of its HP, Atk, Def, Spe and Sp. Atk EVs there and sends the rest
(Sp. Def EV, nature byte, 3 reserved) in a 35-byte side channel at offset 150 of the patch list:
"GX4" + version 4, 6 x 5 bytes, a 7-bit sum. Since 8.0 an extension block follows the side channel (offset 185):
"GXE", a length n >= 1, n payload bytes (byte 0: the last move ID the sender knows), a 7-bit sum of n and the payload.
Since 9.0 (B9.9, docs/link-protocol.md) the 3 reserved side channel bytes of a Pokemon are its held item, its ball and 0,
and the extension block has n = 4: byte 1 the last item ID the sender knows, bytes 2-3 the ability slots of the Pokemon
1-3 and 4-6 (2 bits each, from bit 0). Since 10.0 (I2 of the 10.0 review) n = 5: byte 4 is the data level (1 = modern types and
base stats); the level both Game Boys share, min(ours, theirs), is wLinkGXPartner - 1 (1 = a GX side channel, 2 = also level 1).
Since 11.0 (Lot 11.6, docs/link-protocol.md "Link v6") n = 7: byte 5 is the highest species id above $FF the sender knows minus $FF, byte 6 the same for
moves (0 = none), and entry byte 4 of each Pokemon is (the four high bits of its moves << 3) | its species' high byte."""
import fcntl
import hashlib
import os
import pathlib
import random
import shutil
import subprocess
import re
import nature_tools as N

STRUCT = 44
MAGIC = bytes([0x47, 0x58, 0x34, 4])
SIDE_OFFSET = 150
SIDE_LEN = 35
NO_DATA, PREAMBLE, TERMINATOR = 0xFE, 0xFD, 0xFF
EXT_MAGIC = bytes([0x47, 0x58, 0x45])
LAST_MOVE_80 = 0xC0  # HIDDEN_POWER: the last move of 8.0
LAST_MOVE_OLD = 0xBF  # FRUSTRATION: the last move of GX 6.8-7.0 (and what a partner without the block is taken to know)


def ext_block(payload=bytes([LAST_MOVE_80]), n=None, total=None):
    """The 8.0 extension block for `payload` (n = its length unless forced; total = the sum byte unless forced)."""
    n = len(payload) if n is None else n
    return EXT_MAGIC + bytes([n]) + payload + bytes([(n + sum(payload)) & 0x7F if total is None else total])


EXT_80 = ext_block()  # what 8.0 sends: 47 58 45 01 c0 41
LAST_ITEM_90 = 0xD0  # NUM_ITEMS of this build (13a appended $A2-$A5: the Johto evolution items; 14b $A6-$A7: SQUIRTBOTTLE, SECRETPOTION; 14i $A8-$C3: Crystal's items the Lot 14 maps use): the bound OUR side applies
PEER_ITEM_90 = 0xA1  # SOOTHE_BELL: the last item a 9.0 .. 11.x partner sends in its block (the default of the blocks of the partners we model)
NUM_BALL_CODES = 5
LAST_MOVE_90 = 0xC5  # NUM_ATTACKS of 9.0 since B9.12 (the five weather moves, $C1-$C5); 8.0 stops at $C0


def pack_slots(slots):
    """The two slot bytes for the ability slots (0-3) of up to six Pokemon: 2 bits each, 3 per byte, from bit 0."""
    s = list(slots) + [0] * (6 - len(slots))
    return bytes([s[0] | s[1] << 2 | s[2] << 4, s[3] | s[4] << 2 | s[5] << 4])


def ext90(slots=(), last_move=LAST_MOVE_90, last_item=PEER_ITEM_90, n=4):
    """The extension block of 9.0 for the slots of the party sent (n = 4: last move, last item, 2 slot bytes)."""
    return ext_block((bytes([last_move, last_item]) + pack_slots(slots))[:n])


EXT_90 = ext90()  # 9.0 with no slot: 47 58 45 04 c5 a1 00 00 6a
DATA_LEVEL_10 = 1  # LINK_DATA_LEVEL: modern types and base stats


def ext10(slots=(), last_move=LAST_MOVE_90, last_item=PEER_ITEM_90, level=DATA_LEVEL_10, n=5):
    """The extension block of 10.0 (n = 5: last move, last item, 2 slot bytes, data level). 9.0 and 9.0.1 send ext90 (n = 4)."""
    return ext_block((bytes([last_move, last_item]) + pack_slots(slots) + bytes([level]))[:n])


EXT_10 = ext10()  # 10.0 with no slot: 47 58 45 05 c5 a1 00 00 01 6c
EXT_LEN = len(EXT_10)  # (10.0's; ours is EXT_11_LEN)


def ext11(slots=(), last_move=LAST_MOVE_90, last_item=PEER_ITEM_90, level=DATA_LEVEL_10, species_hi=0, move_hi=0, n=7):
    """The extension block of 11.0 (n = 7: 10.0's five bytes, then the highest species and move id above $FF it knows, minus $FF; 0 = none).
    The release has none until Lot 13 (0, 0); the debug ROM has the test species $0101-$0103 (4) and the moves up to $146 (71)."""
    return ext_block((bytes([last_move, last_item]) + pack_slots(slots) + bytes([level, species_hi, move_hi]))[:n])


RELEASE_SPECIES_HI = 95  # the release's last species DUDUNSPARCE = $015E: $015E - $FF
EXT_11_LEN = 12  # 11.0: n = 7
EXT_11 = ext11(last_item=LAST_ITEM_90, species_hi=RELEASE_SPECIES_HI)  # this release with no slot (13a: it has the 94 Johto species, the moves stay 0): 47 58 45 07 c5 c3 00 00 01 5f 00 ..
DEBUG_SPECIES_HI = 98  # TEST_MON_3 = $0161 (13a: after the 94 Johto species): $0161 - $FF
DEBUG_MOVE_HI = 0x47  # LAST_NEW_MOVE = $146: $0146 - $FF
EXT_11_DEBUG = ext11(last_item=LAST_ITEM_90, species_hi=DEBUG_SPECIES_HI, move_hi=DEBUG_MOVE_HI)  # the debug ROM


def encode_struct(raw):
    """A v4 party struct as the wire carries it: (44 bytes in Gen 1 format, its 5 side channel bytes).
    EVs above 252 are clamped; a nature byte that is not one is replaced by the derived nature. Since B9.3 the
    ability slot (bits 5-6) is not sent: the nature byte goes out masked ($80-$98, what an 8.0 partner accepts)."""
    r = bytearray(raw)
    evs = [min(e, N.MAX_EV) for e in r[17:23]]
    nat = r[23] & ~N.ABILITY_SLOT_MASK & 0xFF
    if not 0x80 <= nat <= 0x80 + N.NUM_NATURES - 1:
        nat = N.V4_MARK | N.derived_nature(r[27:29], r[12:14])
    item = r[24] if r[24] <= LAST_ITEM_90 else 0  # B9.9: never $FD-$FF in the wire
    ball = r[25] & 0x0F
    high = ((r[25] >> 4) << 3) | (r[26] & 7)  # 11.0: the moves' four high bits and the species' high byte
    for k in range(5):
        sq = evs[k] * evs[k]
        r[17 + 2 * k], r[18 + 2 * k] = sq >> 8, sq & 255
    return bytes(r), bytes([evs[5], nat, item, ball, high])


def slot_of(raw):
    """The ability slot (0-3) of a v5 struct: bits 5-6 of its nature byte."""
    return (raw[23] & N.ABILITY_SLOT_MASK) >> 5


_KEY_ITEMS = None


def key_items():
    """The key item flags of data/items/key_items.asm (one `dbit` line per item ID from 1): a set of item IDs."""
    global _KEY_ITEMS
    if _KEY_ITEMS is None:
        repo = pathlib.Path(__file__).resolve().parents[2]
        flags = re.findall(r"^\s*dbit (TRUE|FALSE)", (repo / "data/items/key_items.asm").read_text(), re.M)
        _KEY_ITEMS = {i + 1 for i, f in enumerate(flags) if f == "TRUE"}
    return _KEY_ITEMS


def coin():
    """The COIN item ID (the Game Corner's coins: no key item, but B9.6's IsItemHoldable refuses it)."""
    repo = pathlib.Path(__file__).resolve().parents[2]
    return int(re.search(r"const COIN\s*;\s*\$([0-9A-Fa-f]+)", (repo / "constants/item_constants.asm").read_text()).group(1), 16)


def holdable(item):
    """B9.6's IsItemHoldable within the 9.0 items: not a key item (the Mega Stones are flagged there), not COIN."""
    return 1 <= item <= LAST_ITEM_90 and item not in key_items() and item != coin()


def side_channel(chans):
    """The 35 bytes for up to six 5-byte entries (the others 0)."""
    payload = b"".join(chans).ljust(30, b"\0")
    return MAGIC + payload + bytes([(MAGIC[3] + sum(payload)) & 0x7F])


def find_side_channel(lst):
    """The model of FindLinkSideChannel over a received 200-byte list: the six 5-byte entries, or None.
    Walk to the second terminator, skip $00 / $FD / $FE after it (as the stock parsers do), require 35 bytes
    left, then the magic and version, then the 7-bit sum."""
    i, term = 0, 0
    while term < 2:
        if i >= 199:  # the stock-style walk gives up when its 200 bytes are spent
            return None
        term += lst[i] == TERMINATOR
        i += 1
    while True:
        if len(lst) - i < SIDE_LEN:
            return None
        if lst[i] not in (0, PREAMBLE, NO_DATA):
            break
        i += 1
    if lst[i:i + 4] != MAGIC:
        return None
    payload = lst[i + 4:i + 34]
    if (MAGIC[3] + sum(payload)) & 0x7F != lst[i + 34]:
        return None
    return [payload[k:k + 5] for k in range(0, 30, 5)]


def ext_fields(lst, own_last=LAST_MOVE_90, own_item=LAST_ITEM_90):
    """The model of FindLinkExtension over a received 200-byte list: (wLinkSharedLastMove, wLinkSharedLastItem, the
    2 slot bytes or None). A block with n < 4 is an 8.0's: no item, no slots; no valid block: ($BF, 0, None)."""
    return ext_all(lst, own_last, own_item)[:3]


def ext_all(lst, own_last=LAST_MOVE_90, own_item=LAST_ITEM_90):
    """ext_fields plus the shared data level (4th item): min(ours = 1, payload byte 4) when n >= 5, else 0."""
    none = (LAST_MOVE_OLD, 0, None, 0)
    if find_side_channel(lst) is None:
        return none
    i, term = 0, 0
    while term < 2:
        term += lst[i] == TERMINATOR
        i += 1
    while lst[i] in (0, PREAMBLE, NO_DATA):
        i += 1
    j = i + SIDE_LEN  # the extension block's first byte
    left = len(lst) - j - 4  # the bytes after its length byte
    if left <= 0 or lst[j:j + 3] != EXT_MAGIC:
        return none
    n = lst[j + 3]
    if n == 0 or n >= left:
        return none
    payload = lst[j + 4:j + 4 + n]
    if (n + sum(payload)) & 0x7F != lst[j + 4 + n] or payload[0] < LAST_MOVE_OLD:
        return none
    last = min(payload[0], own_last)
    if n < 4:
        return (last, 0, None, 0)
    level = min(payload[4], DATA_LEVEL_10) if n >= 5 else 0
    return (last, min(payload[1], own_item), bytes(payload[2:4]), level)


def refresh_enemy_types(structs, base):
    """The model of RefreshEnemyTypes (a partner of data level 1): each struct with a real species (base.valid) gets that species' two types
    (base = nature_tools.rom_base_stats(gx)); the others, and every other byte, stay as they were."""
    return [bytes(r[:5]) + bytes(base.types(r[0])) + bytes(r[7:]) if base.valid(r[0]) else bytes(r) for r in structs]


def ext_bounds(lst, own_species=0, own_move=0):
    """The model of the 11.0 high bounds after FindLinkExtension: (wLinkSharedLastSpeciesHi, wLinkSharedLastMoveHi) = min(ours, the
    partner's payload bytes 5 and 6) when its block has n >= 7, else (0, 0). `own_*` are this build's advertisement (the release: 0, 0;
    the debug ROM: DEBUG_SPECIES_HI, DEBUG_MOVE_HI)."""
    if ext_all(lst)[2] is None:
        return (0, 0)
    i, term = 0, 0
    while term < 2:
        term += lst[i] == TERMINATOR
        i += 1
    while lst[i] in (0, PREAMBLE, NO_DATA):
        i += 1
    j = i + SIDE_LEN
    n = lst[j + 3]
    if n < 7:
        return (0, 0)
    payload = lst[j + 4:j + 4 + n]
    return (min(payload[5], own_species), min(payload[6], own_move))


def gx_partner(lst):
    """The model of wLinkGXPartner after DecodeLinkParties: 0 without a valid side channel, 1 for a GX one, 2 when the
    shared data level is 1 (a 10.0 partner)."""
    return 0 if find_side_channel(lst) is None else 1 + ext_all(lst)[3]


def shared_last_move(lst, own_last=LAST_MOVE_90):
    """The model of wLinkSharedLastMove after FindLinkSideChannel / FindLinkExtension over a received list."""
    return ext_fields(lst, own_last)[0]


def decode_struct(raw, chan=None, v9=None, own_hi=None, bounds=(0, 0)):
    """A party struct received in Gen 1 format as a v5 one. `chan` = its 5 side channel bytes or None
    (a Red / Blue / Yellow or older GX partner: the migration's rules). `v9` = None for a sender older than 9.0 (item, ball
    and slot 0), else (the slot 0-3 it sent, the last item both builds know or None for our own party): the item is kept when it is
    holdable and at most that, the ball when it is below NUM_BALL_CODES (our own party: both as sent).
    11.0: entry byte 4 of the channel is (the moves' high nibble << 3) | the species' high byte. Our own party gets both back
    (byte 26, and the nibble in the high bits of byte 25); the partner's are kept only within `bounds` = (the shared species bound,
    the shared move bound) of the extension blocks (wLinkSharedLastSpeciesHi / MoveHi, 0 for a partner older than 11.0): a species
    $01xx with xx from 1 to the first minus 1, a move whose low byte is from 1 to the second minus 1 ($0100 and $100 are no ids)."""
    r = bytearray(raw)
    evs = [min(N.MAX_EV, N.ceil_sqrt(r[17 + 2 * k] << 8 | r[18 + 2 * k])) for k in range(5)]
    spdef, nat = evs[4], None
    if chan is not None:
        spdef = min(chan[0], N.MAX_EV)
        c = chan[1] & ~N.ABILITY_SLOT_MASK & 0xFF  # B9.3: a slot in the channel is dropped, not a reason to derive
        if 0x80 <= c <= 0x80 + N.NUM_NATURES - 1:
            nat = c
    if nat is None:
        nat = N.V4_MARK | N.derived_nature(r[27:29], r[12:14])
    item = ball = hi_sp = hi_mv = 0
    if v9 is not None and chan is not None:
        slot, shared = v9
        nat |= slot << 5
        e4 = chan[4] & 0x7F
        sp, mv = e4 & 7, e4 >> 3 & 15
        if shared is None:  # our own party: what we sent comes back, whatever it is
            item, ball, hi_sp, hi_mv = chan[2], chan[3] & 0x0F, sp, mv
        else:
            item = chan[2] if 1 <= chan[2] <= shared and holdable(chan[2]) else 0
            ball = chan[3] & 0x0F
            ball = ball if ball < NUM_BALL_CODES else 0
            if sp == 0 or (sp == 1 and 0 < r[0] < bounds[0]):  # (11.6 review M3: $0100 is no id)
                hi_sp = sp
            hi_mv = sum(1 << j for j in range(4) if mv >> j & 1 and 0 < r[8 + j] < bounds[1])
    r[17:27] = bytes(evs + [spdef, nat, item, ball | hi_mv << 4, hi_sp])
    return bytes(r)


def random_v4_struct(rng, species=None):
    """A random valid v4 party struct: any EVs 0-252 (a total above 510 included), a nature, reserved 0."""
    r = bytearray(rng.randrange(256) for _ in range(STRUCT))
    if species is not None:
        r[0] = species
    r[17:23] = bytes(rng.choice((0, 1, 4, 100, 251, 252, rng.randrange(253))) for _ in range(6))
    r[23] = N.V4_MARK | rng.randrange(N.NUM_NATURES)
    r[24:27] = bytes(3)
    return bytes(r)


def random_v9_struct(rng, species=None):
    """A random v5 party struct: a random v4 one with an ability slot (0-3), a held item (0 or any holdable one, some key
    items and some above $A1 too: the wire carries what the struct holds) and a ball code (0-4, and some 5-15)."""
    r = bytearray(random_v4_struct(rng, species))
    r[23] |= rng.randrange(4) << 5
    r[24] = rng.choice((0, 0, rng.randrange(1, LAST_ITEM_90 + 1), rng.randrange(1, LAST_ITEM_90 + 1)))
    r[25] = rng.choice((0, 1, 2, 3, 4, rng.randrange(16)))
    return bytes(r)


def random_red_struct(rng, species=None):
    """A random Gen 1 party struct: five stat exp 0-65 535 (some 0, some at the cap)."""
    r = bytearray(rng.randrange(256) for _ in range(STRUCT))
    if species is not None:
        r[0] = species
    for k in range(5):
        x = rng.choice((0, 1, 63504, 63505, 65535, rng.randrange(65536), rng.randrange(65536)))
        r[17 + 2 * k], r[18 + 2 * k] = x >> 8, x & 255
    return bytes(r)


def patch_lists(structs):
    """The patch list of the stock exchange for `structs` (the bytes of the party, 264 at most): the $FE bytes
    become $FF in the returned structs, the offsets go in two parts (1-252, then 1-12), each ended by $FF,
    from byte 10 of the list. Returns (patched bytes, the 200-byte list). The model stops at 190 entries, where
    the game's builder writes past the 200-byte list (stock behaviour, out of reach in play: it needs about 190
    $FE bytes in a party, and the encoding adds none)."""
    data = bytearray(b"".join(structs).ljust(6 * STRUCT, b"\0"))
    part1, part2 = [], []
    for i, b in enumerate(data):
        if b == NO_DATA:
            data[i] = 0xFF
            (part1 if i < 252 else part2).append(i + 1 if i < 252 else i - 252 + 1)
    lst = bytearray(200)
    lst[0:3] = bytes([PREAMBLE] * 3)
    body = bytes(part1) + bytes([TERMINATOR]) + bytes(part2) + bytes([TERMINATOR])
    lst[10:10 + len(body)] = body[:190]
    return bytes(data), bytes(lst)


def partner_block(name, count, species, structs, ots, nicks):
    """The 424 bytes of the player data block a partner sends (preamble, name, count, species list, structs,
    OT names, nicknames, 3 bytes), with its $FE bytes patched; returns (block, patch list)."""
    patched, lst = patch_lists(structs)
    blk = bytearray([PREAMBLE] * 6)
    blk += name.ljust(11, b"\x50")[:11]
    blk.append(count)
    sp = bytes(species[:count]) + b"\xff"
    blk += sp.ljust(7, b"\xff")
    blk += patched
    blk += b"".join(o.ljust(11, b"\x50") for o in ots).ljust(66, b"\x50")
    blk += b"".join(n.ljust(11, b"\x50") for n in nicks).ljust(66, b"\x50")
    blk += bytes(3)
    assert len(blk) == 424, len(blk)
    return bytes(blk), lst


def shifted(data, k, fill=PREAMBLE):
    """What a receiver stores when the stream is k bytes late (k > 0: k `fill` bytes first, the end cut)
    or early (k < 0: the first bytes lost, zeros at the end)."""
    n = len(data)
    if k >= 0:
        return (bytes([fill] * k) + data)[:n]
    return (data[-k:] + bytes(-k))[:n]


class Partner:
    """A scripted partner on the harness: hooks Serial_ExchangeBytes (the three exchanges of
    CableClub_DoBattleOrTrade, told apart by their length) and Serial_SyncAndExchangeNybble (the menu
    choices, taken in turn from `choices`). Everything it receives is kept: `sent` (a list of
    (length, bytes), what the game under test put on the wire) and `sync_calls`."""

    def __init__(self, gx, block, patch_list, choices=(), shift=0, list_shift=0, rnd=None):
        self.gx, self.block, self.patch_list = gx, block, patch_list
        self.choices = list(choices)
        self.shift, self.list_shift = shift, list_shift
        self.rnd = rnd or bytes([PREAMBLE] * 7 + [3, 5, 7, 11, 13, 17, 19, 23, 29, 31])
        self.sent, self.sync_calls, self.on_exchange = [], 0, None
        rf = self.rf = gx.pb.register_file
        bank, addr = gx.sym["Serial_ExchangeBytes"]
        gx.pb.hook_register(bank, addr, self._exchange, None)
        bank, addr = gx.sym["Serial_SyncAndExchangeNybble"]
        gx.pb.hook_register(bank, addr, self._sync, None)

    def _ret(self):
        rf, m = self.rf, self.gx.pb.memory
        sp = rf.SP
        rf.PC = m[sp] | m[sp + 1] << 8
        rf.SP = sp + 2

    def _exchange(self, _):
        rf, gx = self.rf, self.gx
        hl, de, bc = rf.HL, rf.D << 8 | rf.E, rf.B << 8 | rf.C
        sent = bytes(gx.mem(hl + i) for i in range(bc))
        self.sent.append((bc, sent))
        if bc == 17:
            data = self.rnd
        elif bc == 200:
            lst = self.patch_list(sent) if callable(self.patch_list) else self.patch_list
            data = shifted(lst, self.list_shift)
        else:
            data = shifted(self.block, self.shift)
        assert len(data) == bc, (len(data), bc)
        for i, b in enumerate(data):
            gx.set_mem(de + i, b)
        if self.on_exchange:
            self.on_exchange(bc, sent)
        end = de + bc
        rf.D, rf.E = end >> 8, end & 255
        rf.B = rf.C = 0
        rf.HL = (hl + bc) & 0xFFFF
        self._ret()

    def _sync(self, _):
        self.sync_calls += 1
        v = self.choices.pop(0) if self.choices else 0
        self.gx.w8("wSerialSyncAndExchangeNybbleReceiveData", v)
        self._ret()

    def blocks(self):
        """The (player data block, patch list) the game sent last, as bytes."""
        blk = next(s for n, s in reversed(self.sent) if n == 424)
        lst = next(s for n, s in reversed(self.sent) if n == 200)
        return blk, lst


REF70_SHA1 = "973896cb78b12481ebe893b07710b39cbe6098e3"  # the 7.0 release ROM given to the players


def ref70_dir():
    """A build of the gx-7.0 tag, outside the repo: $GX_REF70_DIR, else `git archive gx-7.0` made once in
    $GX_WORKDIR/old-gx-7.0 (a lock keeps parallel tests from building it twice). None when the tag cannot be had or
    the release ROM is not 7.0's (SHA1): the caller skips its 7.0 checks."""
    repo = pathlib.Path(__file__).resolve().parents[2]
    d = pathlib.Path(os.environ.get("GX_REF70_DIR") or pathlib.Path(os.environ["GX_WORKDIR"]) / "old-gx-7.0")
    d.mkdir(parents=True, exist_ok=True)
    with open(d.parent / f".{d.name}.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not (d / "pokered_debug.gbc").exists():
            if subprocess.run(["git", "-C", str(repo), "cat-file", "-e", "gx-7.0^{commit}"], capture_output=True).returncode:
                return None
            tar = subprocess.Popen(["git", "-C", str(repo), "archive", "gx-7.0"], stdout=subprocess.PIPE)
            subprocess.run(["tar", "-x", "-C", str(d)], stdin=tar.stdout, check=True)
            tar.wait()
            if subprocess.run(["make", "-j4"], cwd=d, capture_output=True).returncode:
                return None
    if not (d / "pokered.gbc").exists() or hashlib.sha1((d / "pokered.gbc").read_bytes()).hexdigest() != REF70_SHA1:
        return None
    return d


REF80_SHA1 = "55c93e014860b4b5cb5116065968970c7c0c9de8"  # the 8.0 release ROM given to the players (releases/8.0/checksums.txt)


def ref80_dir():
    """A build of the gx-8.0 tag, outside the repo, as ref70_dir: $GX_REF80_DIR, else `git archive gx-8.0` made once
    in $GX_WORKDIR/old-gx-8.0. None when the tag cannot be had or the release ROM is not 8.0's (SHA1)."""
    repo = pathlib.Path(__file__).resolve().parents[2]
    d = pathlib.Path(os.environ.get("GX_REF80_DIR") or pathlib.Path(os.environ["GX_WORKDIR"]) / "old-gx-8.0")
    d.mkdir(parents=True, exist_ok=True)
    with open(d.parent / f".{d.name}.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not (d / "pokered_debug.gbc").exists():
            if subprocess.run(["git", "-C", str(repo), "cat-file", "-e", "gx-8.0^{commit}"], capture_output=True).returncode:
                return None
            tar = subprocess.Popen(["git", "-C", str(repo), "archive", "gx-8.0"], stdout=subprocess.PIPE)
            subprocess.run(["tar", "-x", "-C", str(d)], stdin=tar.stdout, check=True)
            tar.wait()
            if subprocess.run(["make", "-j4"], cwd=d, capture_output=True).returncode:
                return None
    if not (d / "pokered.gbc").exists() or hashlib.sha1((d / "pokered.gbc").read_bytes()).hexdigest() != REF80_SHA1:
        return None
    return d


REF90_SHA1 = "88754102ab82ca28ae8c219927379adef1b347ca"  # the 9.0 release ROM given to the players (releases/9.0/checksums.txt)


def ref90_dir():
    """A build of the gx-9.0 tag, outside the repo, as ref70_dir: $GX_REF90_DIR, else `git archive gx-9.0` made once
    in $GX_WORKDIR/old-gx-9.0. None when the tag cannot be had or the release ROM is not 9.0's (SHA1). Lot 10 on,
    the saves of the players are 9.0's: the ids a save stores (toggles, events, sprites...) are compared with this build."""
    repo = pathlib.Path(__file__).resolve().parents[2]
    d = pathlib.Path(os.environ.get("GX_REF90_DIR") or pathlib.Path(os.environ["GX_WORKDIR"]) / "old-gx-9.0")
    d.mkdir(parents=True, exist_ok=True)
    with open(d.parent / f".{d.name}.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not (d / "pokered_debug.gbc").exists():
            if subprocess.run(["git", "-C", str(repo), "cat-file", "-e", "gx-9.0^{commit}"], capture_output=True).returncode:
                return None
            tar = subprocess.Popen(["git", "-C", str(repo), "archive", "gx-9.0"], stdout=subprocess.PIPE)
            subprocess.run(["tar", "-x", "-C", str(d)], stdin=tar.stdout, check=True)
            tar.wait()
            if subprocess.run(["make", "-j4"], cwd=d, capture_output=True).returncode:
                return None
    if not (d / "pokered.gbc").exists() or hashlib.sha1((d / "pokered.gbc").read_bytes()).hexdigest() != REF90_SHA1:
        return None
    return d


REF100_SHA1 = "5fbb3a401869b2a416eb42c5002e69fabb5b455d"  # the 10.0 release ROM given to the players (releases/10.0/checksums.txt)


def ref100_dir():
    """A build of the gx-10.0 tag (the last release before Lot 11), outside the repo, as ref90_dir: $GX_REF100_DIR, else
    the tag archived once in $GX_WORKDIR/old-gx-10.0. None when the tag cannot be had or the release ROM is not 10.0's (SHA1)."""
    repo = pathlib.Path(__file__).resolve().parents[2]
    d = pathlib.Path(os.environ.get("GX_REF100_DIR") or pathlib.Path(os.environ["GX_WORKDIR"]) / "old-gx-10.0")
    d.mkdir(parents=True, exist_ok=True)
    with open(d.parent / f".{d.name}.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not (d / "pokered_debug.gbc").exists():
            if subprocess.run(["git", "-C", str(repo), "cat-file", "-e", "gx-10.0^{commit}"], capture_output=True).returncode:
                return None
            tar = subprocess.Popen(["git", "-C", str(repo), "archive", "gx-10.0"], stdout=subprocess.PIPE)
            subprocess.run(["tar", "-x", "-C", str(d)], stdin=tar.stdout, check=True)
            tar.wait()
            if subprocess.run(["make", "-j4"], cwd=d, capture_output=True).returncode:
                return None
    if not (d / "pokered.gbc").exists() or hashlib.sha1((d / "pokered.gbc").read_bytes()).hexdigest() != REF100_SHA1:
        return None
    return d


REF110_SHA1 = "7ef88cfe3b65db37ce111b533527523f2b327d5b"  # the 11.0 release ROM given to the players (releases/11.0/release.json)


def ref110_dir():
    """A build of the gx-11.0 tag (save v6, link v6: the last release before Lot 15d), outside the repo, as ref100_dir: $GX_REF110_DIR, else the
    tag archived once in $GX_WORKDIR/old-gx-11.0. None when the tag cannot be had or the release ROM is not 11.0's (SHA1)."""
    repo = pathlib.Path(__file__).resolve().parents[2]
    d = pathlib.Path(os.environ.get("GX_REF110_DIR") or pathlib.Path(os.environ["GX_WORKDIR"]) / "old-gx-11.0")
    d.mkdir(parents=True, exist_ok=True)
    with open(d.parent / f".{d.name}.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not (d / "pokered_debug.gbc").exists():
            if subprocess.run(["git", "-C", str(repo), "cat-file", "-e", "gx-11.0^{commit}"], capture_output=True).returncode:
                return None
            tar = subprocess.Popen(["git", "-C", str(repo), "archive", "gx-11.0"], stdout=subprocess.PIPE)
            subprocess.run(["tar", "-x", "-C", str(d)], stdin=tar.stdout, check=True)
            tar.wait()
            if subprocess.run(["make", "-j4"], cwd=d, capture_output=True).returncode:
                return None
    if not (d / "pokered.gbc").exists() or hashlib.sha1((d / "pokered.gbc").read_bytes()).hexdigest() != REF110_SHA1:
        return None
    return d


REF901_SHA1 = "61aedce9e01cc85b094685b207c36553e067d459"  # the 9.0.1 release ROM given to the players (releases/9.0.1)


def ref901_dir():
    """A build of the gx-9.0.1 tag (the last release before the modern types and base stats of 10.0), outside the repo, as
    ref90_dir: $GX_REF901_DIR, else the tag archived once in $GX_WORKDIR/old-gx-9.0.1. None when the tag cannot be had or the
    release ROM is not 9.0.1's (SHA1)."""
    repo = pathlib.Path(__file__).resolve().parents[2]
    d = pathlib.Path(os.environ.get("GX_REF901_DIR") or pathlib.Path(os.environ["GX_WORKDIR"]) / "old-gx-9.0.1")
    d.mkdir(parents=True, exist_ok=True)
    with open(d.parent / f".{d.name}.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not (d / "pokered_debug.gbc").exists():
            if subprocess.run(["git", "-C", str(repo), "cat-file", "-e", "gx-9.0.1^{commit}"], capture_output=True).returncode:
                return None
            tar = subprocess.Popen(["git", "-C", str(repo), "archive", "gx-9.0.1"], stdout=subprocess.PIPE)
            subprocess.run(["tar", "-x", "-C", str(d)], stdin=tar.stdout, check=True)
            tar.wait()
            if subprocess.run(["make", "-j4"], cwd=d, capture_output=True).returncode:
                return None
    if not (d / "pokered.gbc").exists() or hashlib.sha1((d / "pokered.gbc").read_bytes()).hexdigest() != REF901_SHA1:
        return None
    return d


def red_pret_dir():
    """A build of the real Red / Blue / Yellow data: the `pret/master` ref (pret/pokered itself, the ref docs/release.md builds the base ROM
    from). NOT this repo's `master` branch, which merges the pokered-gbc / crysaudio fork and changed game data (BITE is DARK, the
    chart has DARK / STEEL / FAIRY, GHOST is $1B). Built outside the repo, as ref901_dir: $GX_REDMASTER_DIR, else `git archive pret/master`
    built once in $GX_WORKDIR/red-pret. pret has no Red debug target: it builds `make blue_debug` (Red and Blue share every battle data
    table; only text, wild lists and graphics differ) and the result is copied to pokered_debug.gbc / .sym, the names the harness reads. None when the ref cannot be had or the build fails: the caller skips its Red checks."""
    repo = pathlib.Path(__file__).resolve().parents[2]
    d = pathlib.Path(os.environ.get("GX_REDMASTER_DIR") or pathlib.Path(os.environ["GX_WORKDIR"]) / "red-pret")
    d.mkdir(parents=True, exist_ok=True)
    with open(d.parent / f".{d.name}.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not (d / "pokered_debug.gbc").exists():
            if subprocess.run(["git", "-C", str(repo), "cat-file", "-e", "pret/master^{commit}"], capture_output=True).returncode:
                return None
            tar = subprocess.Popen(["git", "-C", str(repo), "archive", "pret/master"], stdout=subprocess.PIPE)
            subprocess.run(["tar", "-x", "-C", str(d)], stdin=tar.stdout, check=True)
            tar.wait()
            if subprocess.run(["make", "-j4", "blue_debug"], cwd=d, capture_output=True).returncode:
                return None
            for ext in ("gbc", "sym"):
                shutil.copy(d / f"pokeblue_debug.{ext}", d / f"pokered_debug.{ext}")
    return d if (d / "pokered_debug.gbc").exists() else None
