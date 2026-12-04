"""Helpers shared by the Batch 7 tests (B7.3 and B7.4, docs/natures.md): the rules of natures and EVs written
again in Python, independent of the assembly, and the little programs the tests run in WRAM.

Struct offsets of a box struct (33 bytes) in save version 4: 17-22 the EVs (HP, Atk, Def, Spe, SpA,
SpD), 23 the nature byte ($80 | nature; save v5: the ability slot in bits 5-6), 24-26 reserved (0; save v5: the held
item, the ball, 0), 27-28 the DVs, 12-13 the OT ID."""
import subprocess

MON_OTID, MON_EVS, MON_NATURE, MON_RESERVED, MON_DVS, MON_LEVEL, MON_MAXHP = 12, 17, 23, 24, 27, 33, 34
NUM_NATURES, MAX_EV, MAX_TOTAL, VITAMIN_EVS = 25, 252, 510, 10
V4_MARK = 0x80


def ceil_sqrt(x):
    """ceil(sqrt(x)) of a 16-bit number: 0 for 0, 255 for every x above 255 * 255 (what CeilSqrt16 returns)."""
    r = 0
    while r * r < x and r < 255:
        r += 1
    return r


def ev_of_statexp(x):
    """The EV a stat exp becomes in the migration: min(252, ceil(sqrt(x)))."""
    return min(MAX_EV, ceil_sqrt(x))


def old_bonus(x):
    """The stat exp bonus of Gen 1's CalcStat, in stat points (before the level): floor(b / 4) where
    b = min(255, ceil(sqrt(x))), and 1 for x = 0 (the loop starts at 1)."""
    b = 1
    while b < 255 and b * b < x:
        b += 1
    return b >> 2


def xorshift16(x):
    x &= 0xFFFF
    x ^= (x << 7) & 0xFFFF
    x ^= x >> 9
    x ^= (x << 8) & 0xFFFF
    return x


def derived_nature(dvs, otid):
    """DerivedNature of the plan: xorshift16(DVs XOR swap_bytes(OT ID)) mod 25. `dvs` and `otid` are the
    (high, low) bytes as stored in the struct."""
    x = ((dvs[0] ^ otid[1]) << 8) | (dvs[1] ^ otid[0])
    return xorshift16(x) % 25


def trainer_nature(cls, trainer_no, species, slot):
    """TrainerNatureHash: xorshift16(((class << 8) | trainer no) XOR ((species << 8) | slot * 37)) mod 25."""
    return xorshift16(((cls << 8) | trainer_no) ^ ((species << 8) | (slot * 37 & 0xFF))) % 25


NUM_ITEMS, BALL_MASK, ABILITY_SLOT_MASK = 0xA1, 0x0F, 0x60  # save v5 (B9.3, docs/save-v5.md)
MON_ITEM, MON_BALL, MON_SPARE = 24, 25, 26


EVERSTONE = 0x78  # the one item a migration writes (MigrateToV5, docs/save-v5.md); b93_layout checks it against the ROM


def is_strict_v4(raw):
    """The v4 test of 7.0 / 8.0 (IsV4BoxMon until B9.3): nature byte $80-$98 and bytes 24-26 all 0."""
    return 0x80 <= raw[MON_NATURE] <= 0x80 + NUM_NATURES - 1 and not any(raw[MON_RESERVED:MON_RESERVED + 3])


def is_v4(raw):
    """The migration's struct test, "already converted" (IsV5BoxMon since the B9.3 review, docs/save-v5.md): 8.0's
    strict test, with byte 24 at 0 or EVERSTONE, the one item a migration writes. Written from the rule, not from the
    ROM, so that a migration test sees the ROM skip a struct the rule converts."""
    return (0x80 <= raw[MON_NATURE] <= 0x80 + NUM_NATURES - 1 and raw[MON_ITEM] in (0, EVERSTONE)
            and raw[MON_BALL] == 0 and raw[MON_SPARE] == 0)


def is_v5_struct(raw):
    """A well-formed v5 struct, as InitMonGXBytes writes it (not the migration's test): the nature byte, the ability
    slot (bits 5-6) masked, is $80-$98; the item byte (24) is 0-NUM_ITEMS, the ball byte (25) 0-15, byte 26 is 0."""
    return (0x80 <= (raw[MON_NATURE] & ~ABILITY_SLOT_MASK & 0xFF) <= 0x80 + NUM_NATURES - 1 and raw[MON_ITEM] <= NUM_ITEMS
            and raw[MON_BALL] <= BALL_MASK and raw[MON_SPARE] == 0)


def convert_struct(raw):
    """A v3 box struct (33 or 44 bytes) as the migration makes it v4: EV = min(252, ceil(sqrt(stat exp)))
    for HP, Atk, Def, Spe and Sp. Atk, Sp. Def = the Special's, the derived nature with the marker, 0 reserved.
    A struct that passes the migration's test (is_v4) is returned as it is."""
    raw = bytearray(raw)
    if is_v4(raw):
        return bytes(raw)
    exp = [raw[MON_EVS + 2 * i] << 8 | raw[MON_EVS + 2 * i + 1] for i in range(5)]
    evs = [ev_of_statexp(x) for x in exp]
    raw[MON_EVS:MON_EVS + 6] = bytes(evs + [evs[4]])
    raw[MON_NATURE] = V4_MARK | derived_nature(raw[MON_DVS:MON_DVS + 2], raw[MON_OTID:MON_OTID + 2])
    raw[MON_RESERVED:MON_RESERVED + 3] = bytes(3)
    return bytes(raw)


def nature_effect(nature_byte, which):
    """What a nature byte does to a stat, as NatureEffectOnStat decides: 0 nothing, 1 raised (x 11 / 10), 2 lowered
    (x 9 / 10). `which` is the stat in the NATURE_STAT_* order (0 Atk, 1 Def, 2 Spe, 3 SpA, 4 SpD), None for HP. A byte
    that is not a nature (no marker in bit 7, or bits 0-4 of 25 and above) is a neutral nature; the same stat raised
    and lowered is neutral too. Raised = nature // 5, lowered = nature % 5."""
    if which is None or not nature_byte & V4_MARK or nature_byte & 0x1F >= NUM_NATURES:
        return 0
    n = nature_byte & 0x1F
    up, down = n // 5, n % 5
    if up == down:
        return 0
    return 1 if which == up else 2 if which == down else 0


def apply_nature(v, nature_byte, which):
    """A stat value (after the +5) with the nature applied, then the cap of 999: the end of CalcStat."""
    e = nature_effect(nature_byte, which)
    if e:
        v = v * (11 if e == 1 else 9) // 10
    return min(v, 999)


def stat(base, dv, ev, level, hp=False, nature=0, which=None):
    """The stat of Gen 1's formula with an EV in place of the stat exp and, from B7.4, the nature: after the +5 and
    before the cap of 999, a raised stat is floor(s * 11 / 10), a lowered one floor(s * 9 / 10), HP never changes.
    `nature` is the nature byte (0 or any invalid byte: neutral), `which` the NATURE_STAT_* index of the stat."""
    v = ((base + dv) * 2 + ev // 4) * level // 100 + (level + 10 if hp else 5)
    return apply_nature(v, nature, None if hp else which)


def party_stats(raw, base_stats):
    """The Attack, Defense, Speed and Special a v4 party struct (44 bytes) holds after RecalcPartyStats: its level (byte 33),
    DVs, EVs and nature byte with `base_stats(species)` = (hp, atk, def, spd, spc). HP and max HP are not part of it."""
    dv0, dv1 = raw[MON_DVS], raw[MON_DVS + 1]
    dvs = (dv0 >> 4, dv0 & 15, dv1 >> 4, dv1 & 15)
    base, level, nat = base_stats(raw[0]), raw[MON_LEVEL], raw[MON_NATURE]
    return [stat(base[1 + i], dvs[i], raw[MON_EVS + 1 + i], level, False, nat, i) for i in range(4)]


class BaseTable:
    """base_stats(species index) -> (hp, atk, def, spd, spc) of the ROM the harness runs; .types(species index) -> its two type bytes."""

    def __init__(self, rom):
        self.rom = rom

    def __call__(self, idx):
        return self.rom.base_stats(idx)

    def valid(self, idx):
        """True for a species index that has base data (what IsRealSpecies tests): 1 to NUM_POKEMON_INDEXES with a Pokédex number."""
        return 1 <= idx <= self.rom.c("NUM_POKEMON_INDEXES") and self.rom.dex(idx) > 0

    def types(self, idx):
        r = self.rom
        o = r.off("BaseStats", (r.dex(idx) - 1) * r.c("BASE_DATA_SIZE") + r.c("BASE_TYPES"))
        return tuple(r.rom[o:o + 2])


def rom_base_stats(gx):
    """base_stats(species index) -> (hp, atk, def, spd, spc) read from the ROM the harness `gx` runs (breeding_tools.Rom); the
    result also has `.types(species index)`, which recalc_party_struct uses (B10.6c: a loaded party gets the species' types)."""
    import breeding_tools as B
    return BaseTable(B.Rom(gx, rom=str(gx.rom_path)))


def recalc_party_struct(raw, base_stats, egg=False):
    """A party struct (44 bytes) as RecalcPartyStats / RefreshPartyMon leaves it: Attack, Defense, Speed and Special recomputed with
    the nature, the two types the species' (B10.6c, when `base_stats` has `.types`); HP, max HP and every other byte untouched.
    Left byte for byte as it is: an `egg` (the species list says EGG) and a struct whose species has no base data (0, past the
    last species, $FF, the egg's own index: `base_stats.valid`), as a Pokémon received by trade or loaded by CONTINUE."""
    if egg or raw[MON_SPARE] or (hasattr(base_stats, "valid") and not base_stats.valid(raw[0])):
        return bytes(raw)
    raw = bytearray(raw)
    for i, v in enumerate(party_stats(raw, base_stats)):
        raw[MON_MAXHP + 2 + 2 * i], raw[MON_MAXHP + 3 + 2 * i] = v >> 8, v & 255
    if hasattr(base_stats, "types"):
        raw[5], raw[6] = base_stats.types(raw[0])
    return bytes(raw)


def yields_of(rom, dex):
    """The EV yield (HP, Atk, Def, Spe, SpA, SpD) of a Pokédex number from the ROM's EVYields table, by an
    unpacking independent of the code under test (byte 0: HP, Atk, Def, Spe, 2 bits each, high first;
    byte 1: SpA, SpD, 4 zero bits). `rom` is a breeding_tools.Rom."""
    b0, b1 = rom.byte("EVYields", 2 * (dex - 1)), rom.byte("EVYields", 2 * (dex - 1) + 1)
    return [(b0 >> 6) & 3, (b0 >> 4) & 3, (b0 >> 2) & 3, b0 & 3, (b1 >> 6) & 3, (b1 >> 4) & 3]


def gain(evs, yields):
    """The EV gain of one battle: in the order HP, Atk, Def, Spe, SpA, SpD, min(yield, 252 - EV, 510 - total)."""
    evs = list(evs)
    for i, y in enumerate(yields):
        g = max(0, min(y, MAX_EV - evs[i], MAX_TOTAL - sum(evs)))
        evs[i] += g
    return evs


def vitamin(evs, stat_index):
    """+10 EVs on one stat: min(10, 252 - EV, 510 - total). Returns (new EVs, the gain)."""
    evs = list(evs)
    g = max(0, min(VITAMIN_EVS, MAX_EV - evs[stat_index], MAX_TOTAL - sum(evs)))
    evs[stat_index] += g
    return evs, g


def run_in_wram(gx, source, where, name="prog"):
    """Assemble `source` (SECTION "t", ROM0[0]) and write it at `where` in WRAM; registers the label
    "Prog_<name>" in gx.sym so gx.call("Prog_<name>") runs it (thousands of calls through gx.call would
    take hours: a loop in the program does the repeating). The program must `ret`."""
    src, obj, binf = gx.work / f"{name}.asm", gx.work / f"{name}.o", gx.work / f"{name}.bin"
    src.write_text(source)
    subprocess.run(["rgbasm", "-o", str(obj), str(src)], check=True)
    subprocess.run(["rgblink", "-x", "-o", str(binf), str(obj)], check=True)
    for i, byte in enumerate(binf.read_bytes().rstrip(b"\0")):
        gx.pb.memory[where + i] = byte
    gx.sym[f"Prog_{name}"] = (0, where)


def refreshed_regions(regions, base_stats):
    """B10.6c: the `regions` of a fixtures/*.json made by a v4 / v5 build (no conversion needed) as this build holds them after CONTINUE:
    the party structs with the species' types and the stats of the base data (recalc_party_struct), the rest as it was.
    Returns [(region, bytes)]."""
    by = {r["name"]: r["bytes"] for r in regions}
    head = by.get("party count + species", [0])
    n = head[0]
    egg = getattr(base_stats, "rom", None) and base_stats.rom.c("EGG")
    out = []
    for r in regions:
        data = bytearray(r["bytes"])
        start = {"party structs": 0, "party (whole area)": 8}.get(r["name"])  # (count, 7 species, then the structs)
        if start is not None:
            for k in range(min(n, 6)):
                o = start + k * 44
                # a party egg (its list entry is EGG) stays as it is after CONTINUE
                data[o:o + 44] = recalc_party_struct(bytes(data[o:o + 44]), base_stats, egg=bool(egg) and head[1 + k] == egg)
        out.append((r, bytes(data)))
    return out


def converted_regions(regions, base_stats=None):
    """The `regions` of a fixtures/*.json ({"name", "sym", "bytes"}: bytes of WRAM as the build that made the fixture held
    them) as a v4 build holds them after the migration: the Pokémon structs they contain converted (convert_struct), the
    rest as it was. Returns [(region, bytes)]. Only the Pokémon the lists count are converted (the unused slots of a
    box are left as they are); with `base_stats` (species index -> (hp, atk, def, spd, spc), the ROM's table) the party structs also
    get their Attack, Defense, Speed and Special recomputed with the derived nature (B7.4). Region names: "party structs" (44-byte structs), "box structs" / "current box structs"
    (33), "day care" / "day care slot 1" (a 56-byte Day Care slot: in use, name, OT, then a 33-byte struct)."""
    by = {r["name"]: r["bytes"] for r in regions}
    party_n = by.get("party count + species", [0])[0]
    box_n = (by.get("box count + species") or by.get("current box count + species") or [0])[0]
    out = []
    for r in regions:
        data = bytearray(r["bytes"])
        name = r["name"]
        if name == "party structs":
            size, start, n = 44, 0, party_n
        elif name in ("box structs", "current box structs"):
            size, start, n = 33, 0, box_n
        elif name in ("day care", "day care slot 1"):
            size, start, n = 33, 23, 1 if data[0] else 0
        else:
            size, start, n = 0, 0, 0
        for k in range(min(n, 6 if size == 44 else 20)):
            o = start + k * size
            data[o:o + 33] = convert_struct(bytes(data[o:o + 33]))
            if size == 44 and base_stats:  # B7.4: the party's stored stats follow the derived nature
                data[o:o + 44] = recalc_party_struct(bytes(data[o:o + 44]), base_stats)
        out.append((r, bytes(data)))
    return out
