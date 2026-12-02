"""Helpers of the B7.6 tests (Cable Club, docs/natures.md "Link cable (B7.6)"): the wire format of the party
exchange written again in Python, independent of the assembly, and a scripted partner for the harness.

Wire format: a party struct (44 bytes) has its bytes 17-26 in Gen 1 format (five stat exp, 16 bits each, big
endian); a GX v4 sender puts the squares of its HP, Atk, Def, Spe and Sp. Atk EVs there and sends the rest
(Sp. Def EV, nature byte, 3 reserved) in a 35-byte side channel at offset 150 of the patch list:
"GX4" + version 4, 6 x 5 bytes, a 7-bit sum. Since 8.0 an extension block follows the side channel (offset 185):
"GXE", a length n >= 1, n payload bytes (byte 0: the last move ID the sender knows), a 7-bit sum of n and the payload."""
import fcntl
import hashlib
import os
import pathlib
import random
import subprocess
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
EXT_LEN = len(EXT_80)


def encode_struct(raw):
    """A v4 party struct as the wire carries it: (44 bytes in Gen 1 format, its 5 side channel bytes).
    EVs above 252 are clamped; a nature byte that is not one is replaced by the derived nature."""
    r = bytearray(raw)
    evs = [min(e, N.MAX_EV) for e in r[17:23]]
    nat = r[23]
    if not 0x80 <= nat <= 0x80 + N.NUM_NATURES - 1:
        nat = N.V4_MARK | N.derived_nature(r[27:29], r[12:14])
    for k in range(5):
        sq = evs[k] * evs[k]
        r[17 + 2 * k], r[18 + 2 * k] = sq >> 8, sq & 255
    return bytes(r), bytes([evs[5], nat, 0, 0, 0])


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


def shared_last_move(lst, own_last=LAST_MOVE_80):
    """The model of wLinkSharedLastMove after FindLinkSideChannel / FindLinkExtension over a received list."""
    if find_side_channel(lst) is None:
        return LAST_MOVE_OLD
    i, term = 0, 0
    while term < 2:
        term += lst[i] == TERMINATOR
        i += 1
    while lst[i] in (0, PREAMBLE, NO_DATA):
        i += 1
    j = i + SIDE_LEN  # the extension block's first byte
    left = len(lst) - j - 4  # the bytes after its length byte
    if left <= 0 or lst[j:j + 3] != EXT_MAGIC:
        return LAST_MOVE_OLD
    n = lst[j + 3]
    if n == 0 or n >= left:
        return LAST_MOVE_OLD
    payload = lst[j + 4:j + 4 + n]
    if (n + sum(payload)) & 0x7F != lst[j + 4 + n] or payload[0] < LAST_MOVE_OLD:
        return LAST_MOVE_OLD
    return min(payload[0], own_last)


def decode_struct(raw, chan=None):
    """A party struct received in Gen 1 format as a v4 one. `chan` = its 5 side channel bytes or None
    (a Red / Blue / Yellow or older GX partner: the migration's rules)."""
    r = bytearray(raw)
    evs = [min(N.MAX_EV, N.ceil_sqrt(r[17 + 2 * k] << 8 | r[18 + 2 * k])) for k in range(5)]
    spdef, nat = evs[4], None
    if chan is not None:
        spdef = min(chan[0], N.MAX_EV)
        if 0x80 <= chan[1] <= 0x80 + N.NUM_NATURES - 1:
            nat = chan[1]
    if nat is None:
        nat = N.V4_MARK | N.derived_nature(r[27:29], r[12:14])
    r[17:27] = bytes(evs + [spdef, nat, 0, 0, 0])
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
