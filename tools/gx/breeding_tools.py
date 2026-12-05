"""Helpers shared by the breeding tests of tools/gx/tests/breeding/b66_*.py (B6.6, docs/breeding.md).

  - ForcedRandom: replaces `Random_` (which reads rDIV) with a list of values, so a test controls every
    draw of the Day Care code and never weakens an assertion to a tolerance;
  - Rom: the breeding tables and the learnsets read from the ROM file, with the rules of Crystal written
    again in Python (compatibility, gender, egg species, egg moves), independent of the assembly;
  - put_slot / flags helpers for the two Day Care slots and the breeding state in the SRAM block."""
import contextlib
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from harness import REPO

BIT_EGG_READY, BIT_COMPATIBLE = 0, 1


class ForcedRandom:
    """With gx.forced_random(values): every call of `Random` returns the next value (a list is
    consumed in order; once it is empty the last value repeats and `overrun` counts the extra
    calls). `used` is the number of values consumed."""

    def __init__(self, gx, values):
        self.gx, self.values = gx, list(values)
        self.used = self.overrun = 0
        self.bank, self.addr = gx.sym["Random_"]
        # the VBlank handler also calls Random (every frame): a draw made from it is not the code under test's
        syms = sorted(a for b, a in gx.sym.values() if b == 0 and a < 0x4000)
        self.vblank = (gx.sym["VBlank"][1], next(a for a in syms if a > gx.sym["VBlank.skipDec"][1] and a >= gx.sym["DelayFrame"][1]))

    def _hook(self, _):
        if not self.on:
            return   # the game's own draws (before and after the routine) run as usual
        gx = self.gx
        rf = gx.pb.register_file
        for i in range(12):    # called from the VBlank handler: left alone
            w = gx.pb.memory[rf.SP + 2 * i] | gx.pb.memory[rf.SP + 2 * i + 1] << 8
            if self.vblank[0] <= w < self.vblank[1]:
                return
        if self.used < len(self.values):
            v = self.values[self.used]
            self.used += 1
        else:
            v = self.values[-1] if self.values else 0
            self.overrun += 1
        gx.w8("hRandomAdd", v)
        sp = rf.SP
        rf.PC = gx.pb.memory[sp] | gx.pb.memory[sp + 1] << 8   # return, as if Random_ had run
        rf.SP = sp + 2

    def __enter__(self):
        self.on = False
        self.gx.pb.hook_register(self.bank, self.addr, self._hook, None)
        return self

    def start(self):
        self.on = True

    def stop(self):
        """The real `Random_` again. gx.call(on_start=r.start, on_return=r.stop): the game runs frames of
        its own, with their own draws, before the routine is entered and after it returns."""
        self.on = False

    def __exit__(self, *exc):
        self.on = False
        self.gx.pb.hook_deregister(self.bank, self.addr)


def forced_random(gx, values):
    return ForcedRandom(gx, values)


def call_forced(gx, label, values, regs=None):
    """gx.call(label) with `Random` returning `values` while the routine runs; returns (registers,
    ForcedRandom) - `.used` values were drawn, `.overrun` more than there were."""
    with ForcedRandom(gx, values) as r:
        regs = gx.call(label, regs, on_start=r.start, on_return=r.stop)
    return regs, r


# ---------------------------------------------------------------- breeding state (SRAM bank 1)
def flags(gx):
    """(egg_ready, compatible, steps, compatibility) of the play copy of the extension block."""
    f, steps, comp = gx.sram(1, gx.addr("sGXBreedFlags"), 3)
    return bool(f >> BIT_EGG_READY & 1), bool(f >> BIT_COMPATIBLE & 1), steps, comp


BIT_EVERSTONE_SLOT1, BIT_EVERSTONE_SLOT2, BIT_EVERSTONE_GIVEN = 3, 4, 5


def raw_flags(gx):
    """The whole sGXBreedFlags byte (the PIERRE STASE bits included)."""
    return gx.sram(1, gx.addr("sGXBreedFlags"))[0]


def set_flags(gx, egg=False, compatible=False, steps=0, compat=0, given=True, held=0):
    """given: the old man has already given the PIERRE STASE (B7.7: he gives it at his first talk, so the
    tests that talk to him start from "given"); held: the PIERRE STASE bits 3-4 (1 = slot 1, 2 = slot 2, 3 = both)."""
    gx.set_sram(1, gx.addr("sGXBreedFlags"), bytes([egg << BIT_EGG_READY | compatible << BIT_COMPATIBLE
                                                    | held << BIT_EVERSTONE_SLOT1 | given << BIT_EVERSTONE_GIVEN, steps, compat]))


def slot_bytes(gx, species, dvs=(0, 0), moves=(33, 0, 0, 0), otid=0x1234, level=20, name="TEST", ot="OT"):
    """A 56-byte Day Care slot (in use) for `species` (a constant name or an index)."""
    c = gx.const
    sp = c(species) if isinstance(species, str) else species

    def text(s):
        return bytes([0x80 + ord(ch) - 65 for ch in s] + [0x50]).ljust(11, b"\x50")   # padded with terminators, as the game does
    mon = bytearray(33)
    mon[c("MON_SPECIES")] = sp
    mon[c("MON_BOX_LEVEL")] = level
    mon[c("MON_MOVES"):c("MON_MOVES") + 4] = bytes(moves)
    mon[c("MON_OTID")], mon[c("MON_OTID") + 1] = otid >> 8, otid & 0xFF
    mon[c("MON_DVS")], mon[c("MON_DVS") + 1] = dvs
    return b"\x01" + text(name) + text(ot) + bytes(mon)


def put_slot(gx, who, species, **kw):
    """who = 1: WRAM slot 1 (the gentleman), 2: the SRAM play copy (the old woman)."""
    raw = slot_bytes(gx, species, **kw)
    if who == 1:
        for i, b in enumerate(raw):
            gx.set_mem(gx.addr("wDayCareInUse") + i, b)
    else:
        gx.set_sram(1, gx.addr("sGXDayCare2InUse"), raw)


def clear_slots(gx):
    for i in range(56):
        gx.set_mem(gx.addr("wDayCareInUse") + i, 0)
    gx.set_sram(1, gx.addr("sGXDayCare2InUse"), bytes(56))
    set_flags(gx)


def party_mon(gx, n):
    """The 44-byte struct of party mon n (0-based)."""
    base = gx.addr("wPartyMon1") + n * 44
    return bytes(gx.mem(base + i) for i in range(44))


def set_party_size(gx, n):
    """Truncate the party to n mons (the list terminator moved)."""
    gx.w8("wPartyCount", n)
    gx.w8("wPartySpecies", 0xFF, n)


# ---------------------------------------------------------------- the ROM and Crystal's rules
class Rom:
    """Reads the tables of pokered.gbc (the debug ROM the tests run is built from the same sources)."""

    def __init__(self, gx, rom="pokered_debug.gbc"):
        self.gx = gx
        self.rom = (REPO / rom).read_bytes()
        self.c = gx.const
        self.n = gx.const("NUM_POKEMON")
        self.num_idx = gx.const("NUM_POKEMON_INDEXES")
        self.DITTO = gx.const("DITTO")
        self.NONE = gx.const("EGG_NONE")
        self.dex_of = {i: self.byte("PokedexOrder", i - 1) for i in range(1, self.num_idx + 1)}
        self.idx_of = {d: i for i, d in self.dex_of.items() if d}
        self.UNKNOWN = gx.const("GENDER_UNKNOWN") & 0xFF
        self.F0, self.F100 = gx.const("GENDER_F0", "GENDER_F100")

    def off(self, label, add=0):
        bank, addr = self.gx.sym[label]
        return bank * 0x4000 + (addr - 0x4000 if bank else addr) + add

    def byte(self, label, add=0):
        return self.rom[self.off(label, add)]

    def word(self, label, add=0):
        return self.rom[self.off(label, add)] | self.rom[self.off(label, add + 1)] << 8

    def at(self, label, ptr, n=1):
        """n bytes at the pointer `ptr` of the bank of `label`."""
        bank = self.gx.sym[label][0]
        o = bank * 0x4000 + ptr - 0x4000
        return self.rom[o:o + n]

    # --- tables in Pokédex order
    def dex(self, idx):
        if idx >= 0x101:   # 13c: a Johto species word ($0101 + k): the Pokédex number is FIRST_NEW_DEX + k
            return self.c("FIRST_NEW_DEX") + idx - 0x101
        return self.dex_of.get(idx, 0)

    def groups(self, idx):
        d = self.dex(idx)
        if not d or d > self.n:
            return (self.NONE, self.NONE)
        v = self.byte("BaseEggGroups", d - 1)
        return (v >> 4, v & 15)

    def threshold(self, idx):
        d = self.dex(idx)
        return self.UNKNOWN if not d or d > self.n else self.byte("BaseGender", d - 1)

    def cycles(self, idx):
        return self.byte("BaseEggCycles", self.dex(idx) - 1)

    def egg_species(self, idx):
        d = 2 * (self.dex(idx) - 1)  # 11.4: a table of words
        return self.byte("EggSpecies", d) | self.byte("EggSpecies", d + 1) << 8

    def gender(self, idx, dvs):
        """'F', 'M' or None (genderless)."""
        t = self.threshold(idx)
        if t == self.UNKNOWN:
            return None
        if t == self.F0:
            return "M"
        if t == self.F100:
            return "F"
        return "F" if (dvs[0] & 0xF0 | dvs[1] >> 4 & 0x0F) <= t else "M"

    def egg_moves(self, idx):
        ptr = self.word("EggMovePointers", (self.dex(idx) - 1) * 2)
        out = []
        bank = self.gx.sym["EggMovePointers"][0]
        o = bank * 0x4000 + ptr - 0x4000
        while self.rom[o] != 0xFF:
            if self.rom[o] == 0:   # 13c: a 0 before the low byte marks a move of 256 and above (`egg_move_hi`)
                o += 1
                out.append(0x100 | self.rom[o])
            else:
                out.append(self.rom[o])
            o += 1
        return out

    def levelup_moves(self, idx):
        """Every move the species learns by level (the evolutions skipped)."""
        slot = idx - 1 if idx < 0x101 else self.c("EGG") + idx - 0x101   # 13c: the Johto rows follow EGG in the species tables
        ptr = self.word("EvosMovesPointerTable", slot * 2)
        bank = self.gx.sym["EvosMovesPointerTable"][0]
        o = bank * 0x4000 + ptr - 0x4000
        while self.rom[o] != 0:   # evolutions
            o += 1
        o += 1
        out = []
        while self.rom[o] != 0:
            out.append(self.rom[o + 1] | (0x100 if self.rom[o] & 0x80 else 0))   # bit 7 of the level: the high bit of the move
            o += 2
        return out

    def tm_list(self):
        n = self.c("NUM_TM_HM")
        return [self.byte("TechnicalMachines", i) for i in range(n)]

    def learns_tm(self, idx, move):
        tms = self.tm_list()
        if move not in tms:
            return False
        i = tms.index(move)
        size = self.c("BASE_DATA_SIZE")
        hdr = self.off("BaseStats", (self.dex(idx) - 1) * size)
        flagbyte = self.rom[hdr + self.c("BASE_TMHM") + i // 8]
        return bool(flagbyte >> (i % 8) & 1)

    def growth(self, idx):
        size = self.c("BASE_DATA_SIZE")
        return self.rom[self.off("BaseStats", (self.dex(idx) - 1) * size + self.c("BASE_GROWTH_RATE"))]

    def base_stats(self, idx):
        size = self.c("BASE_DATA_SIZE")
        o = self.off("BaseStats", (self.dex(idx) - 1) * size + self.c("BASE_STATS"))
        return list(self.rom[o:o + 5])   # hp atk def spd spc

    # --- Crystal's rules, written from the documentation of the engine
    def compat(self, a, b):
        """a, b = (species, dvs, otid). 0: no egg, 255: inbred, else the base value of the odds."""
        (sa, da, ia), (sb, db, ib) = a, b
        ga, gb = self.groups(sa), self.groups(sb)
        if self.NONE in ga or self.NONE in gb:
            return 0
        ditto = (sa == self.DITTO) + (sb == self.DITTO)
        if ditto == 2:
            return 0
        if not ditto and not set(ga) & set(gb):
            return 0
        if not ditto:
            xa, xb = self.gender(sa, da), self.gender(sb, db)
            if xa is None or xb is None or xa == xb:
                return 0
        if da[0] & 15 == db[0] & 15 and da[1] & 7 == db[1] & 7:
            return 255
        v = 254 if sa == sb else 128
        return v - 77 if ia == ib else v

    @staticmethod
    def chance(compat):
        """Out of 256, the chance of an egg at each draw."""
        return 80 if compat >= 230 else 40 if compat >= 170 else 30 if compat >= 110 else 10

    def mother(self, a, b):
        """0 if parent a is the 'mother or the non-Ditto' (female, or b is a Ditto), 1 if b."""
        if a[0] == self.DITTO:
            return 1
        if b[0] == self.DITTO:
            return 0
        return 0 if self.gender(*a[:2]) == "F" else 1
