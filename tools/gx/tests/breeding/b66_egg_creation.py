"""B6.6: the egg that CreateEgg puts in the party (unit, debug ROM, `Random` forced: tools/gx/breeding_tools.py).
CreateEgg reads the two Day Care slots, so any two mons do (compatibility is the Day Care's job, b66_compat_unit);
each case writes the slots, runs it and reads the new party mon back against a model of the rules:

  - the egg: EGG in the species list (and the terminator after it), the base species of the mother's line in the
    struct (Pikachu / Raichu give Pichu, Chansey Happiny, Snorlax Munchlax, Mr. Mime Mime Jr., a Hitmon Tyrogue),
    level 5, 0 HP, the hatch counter = the egg cycles of its species in the happiness byte, OT = the player,
    "OEUF", exp of level 5, the stats of level 5 with its DVs, the Pokédex bits as they were;
  - the mother: the female parent (or the non-Ditto); Nidoran F gives Nidoran F or M, 128 rolls each (exactly);
  - the DVs: Defense and the lower 3 bits of Special from the parent of the opposite gender of the egg (a male
    egg: the mother, a female one: the father), or from the Ditto; the rest drawn: the whole (Attack, Speed)
    grid, mother in either slot; a shiny pair gives 8 shiny eggs out of 512 combinations of the random bits (1/64);
  - the moves: those of a Pokémon of the species at level 5, then the father's (the Ditto's partner's, or the
    Ditto's when the partner is female) moves that are egg moves of the species, or that the mother knows and
    the species learns by level, or TMs / HMs it can learn, in the first free slot or by shifting; their PP;
  - a full party: carry, nothing changed."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import breeding_tools as B
import nature_tools as N

gx = GX("b66_egg_creation", video=False, feature="breeding")
gx.boot_debug()
gx.encounters = False
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


rom = B.Rom(gx)
C = gx.const
EGG, NIDORAN_F, NIDORAN_M, DITTO = C("EGG"), C("NIDORAN_F"), C("NIDORAN_M"), C("DITTO")
male, female = (0xFF, 0xFF), (0x00, 0x00)
MOVE_PP, MOVE_LENGTH = C("MOVE_PP"), C("MOVE_LENGTH")
F = {k: C(k) for k in ("MON_SPECIES", "MON_HP", "MON_BOX_LEVEL", "MON_STATUS", "MON_HAPPINESS", "MON_MOVES", "MON_OTID", "MON_EXP",
                       "MON_DVS", "MON_PP", "MON_LEVEL", "MON_MAXHP", "MON_NATURE")}
NEW = 5      # the egg is added after 5 mons


def exp_l5(idx):
    a, b, c, d, e = {0: (1, 1, 0, 0, 0), 1: (3, 4, 10, 0, 30), 2: (3, 4, 20, 0, 70), 3: (6, 5, -15, 100, 140),
                     4: (4, 5, 0, 0, 0), 5: (5, 4, 0, 0, 0)}[rom.growth(idx)]
    n = 5
    return a * n ** 3 // b + c * n * n + d * n - e


def stats_l5(idx, dvs, nature=0):
    """MaxHP, Attack, Defense, Speed, Special of a level 5 mon with no EVs and this nature byte (B7.4)."""
    base = rom.base_stats(idx)
    atk, df, spd, spc = dvs[0] >> 4, dvs[0] & 15, dvs[1] >> 4, dvs[1] & 15
    hp_dv = (atk & 1) << 3 | (df & 1) << 2 | (spd & 1) << 1 | (spc & 1)
    out = [((base[0] + hp_dv) * 2) * 5 // 100 + 5 + 10]
    for i, (b, dv) in enumerate(zip(base[1:], (atk, df, spd, spc))):
        out.append(N.apply_nature(((b + dv) * 2) * 5 // 100 + 5, nature, i))
    return out


def is_shiny(dvs):
    return dvs[0] & 15 == 10 and dvs[1] >> 4 == 10 and dvs[1] & 15 == 10 and dvs[0] >> 4 in (2, 3, 6, 7, 10, 11, 14, 15)


def mon(species, dvs, otid=0x1111, moves=(0, 0, 0, 0)):
    return dict(species=species if isinstance(species, int) else C(species), dvs=dvs, otid=otid, moves=moves)


def egg_species_model(m1, m2, nidoran_roll=0):
    """Species of the egg for the parents (the mother's line; Nidoran F: by the roll)."""
    mother = (m1, m2)[rom.mother((m1["species"], m1["dvs"]), (m2["species"], m2["dvs"]))]
    e = rom.egg_species(mother["species"]) or mother["species"]
    if e == NIDORAN_F:
        e = NIDORAN_F if nidoran_roll < 128 else NIDORAN_M
    return e


def make(m1, m2, dv_bytes=(0x35, 0x62), roll=0, nature_draw=7, egg_draw=255):
    """Both parents in the slots, 5 mons in the party; runs CreateEgg with the random values: [the Nidoran roll if
    the mother is Nidoran F] + the two bytes of the DVs (the second value drawn is the Attack / Defense byte), then the nature of Batch 7 (a draw
    of 7 by default: nature 7), then the ability slot of B9.3 (1: slot 2 when the species has one, docs/save-v5.md), then the egg's own draw of B9.10
    (GetEggAbilitySlot: 1 = the hidden ability of the parent, when it has one; docs/breeding.md).
    Returns (registers, the 44 bytes of the egg, the forced RNG)."""
    B.clear_slots(gx)
    B.put_slot(gx, 1, m1["species"], dvs=m1["dvs"], otid=m1["otid"], moves=m1["moves"])
    B.put_slot(gx, 2, m2["species"], dvs=m2["dvs"], otid=m2["otid"], moves=m2["moves"])
    B.set_party_size(gx, NEW)
    mother = (m1, m2)[rom.mother((m1["species"], m1["dvs"]), (m2["species"], m2["dvs"]))]
    values = ([roll] if (rom.egg_species(mother["species"]) or 0) == NIDORAN_F else []) + [dv_bytes[1], dv_bytes[0], nature_draw, 1, egg_draw]
    regs, r = B.call_forced(gx, "CreateEgg", values)
    return regs, B.party_mon(gx, NEW), r


def parse(raw):
    g = lambda name, n=1: raw[F[name]:F[name] + n]
    return dict(species=raw[F["MON_SPECIES"]], hp=raw[1] << 8 | raw[2], status=raw[F["MON_STATUS"]], happiness=raw[F["MON_HAPPINESS"]],
                moves=list(g("MON_MOVES", 4)), pp=list(g("MON_PP", 4)), otid=raw[F["MON_OTID"]] << 8 | raw[F["MON_OTID"] + 1],
                exp=int.from_bytes(g("MON_EXP", 3), "big"), dvs=tuple(g("MON_DVS", 2)), level=raw[F["MON_LEVEL"]],
                stats=[raw[F["MON_MAXHP"] + 2 * i] << 8 | raw[F["MON_MAXHP"] + 2 * i + 1] for i in range(5)])


def dex_bits(idx):
    d = rom.dex(idx) - 1
    return (gx.r8("wPokedexOwned", d // 8) >> d % 8 & 1, gx.r8("wPokedexSeen", d // 8) >> d % 8 & 1)


# ---------------------------------------------------------------- the egg, in full
name = bytes(gx.mem(gx.addr("wPlayerName") + i) for i in range(11))
pid = gx.r16("wPlayerID")
CASES = [("PIDGEOTTO", "PIDGEY", "PIDGEY", "a Pidgeotto mother"), ("PIKACHU", "RAICHU", "PICHU", "Pikachu (no incense)"),
         ("RAICHU", "PIKACHU", "PICHU", "Raichu as the female"), ("CHANSEY", "DITTO", "HAPPINY", "Chansey and a Ditto"),
         ("SNORLAX", "DITTO", "MUNCHLAX", "Snorlax and a Ditto"), ("MR_MIME", "DITTO", "MIME_JR", "Mr. Mime and a Ditto"),
         ("HITMONLEE", "DITTO", "TYROGUE", "Hitmonlee and a Ditto"), ("DITTO", "MAGNEMITE", "MAGNEMITE", "a Ditto and Magnemite (genderless)"),
         ("EEVEE", "EEVEE", "EEVEE", "two Eevee"), ("BLISSEY", "DITTO", "HAPPINY", "Blissey and a Ditto"),
         ("NIDORAN_M", "DITTO", "NIDORAN_M", "Nidoran M and a Ditto")]
for a, b, want, label in CASES:
    m1 = mon(a, female if a not in ("DITTO", "NIDORAN_M", "HITMONLEE", "SNORLAX", "MAGNEMITE") else male)
    m2 = mon(b, male if b not in ("DITTO",) else (0x23, 0x45))
    if a == "DITTO":
        m1["dvs"] = (0x23, 0x45)
    owned = dex_bits(C(want))
    regs, raw, r = make(m1, m2)
    e = parse(raw)
    check(f"{label}: the egg hatches as {want}, level 5", e["species"] == C(want) and e["level"] == 5, gx.species.get(e["species"]))
    check(f"{label}: the list holds EGG, the party 6 mons, the terminator after", [gx.r8("wPartySpecies", i) for i in (5, 6)] == [EGG, 0xFF]
          and gx.r8("wPartyCount") == 6 and not regs["F"] & 0x10, regs["F"])
    check(f"{label}: 0 HP, no status, hatch counter {rom.cycles(C(want))} cycles in the happiness byte",
          e["hp"] == 0 and e["status"] == 0 and e["happiness"] == rom.cycles(C(want)) != 0, (e["hp"], e["happiness"]))
    check(f"{label}: exp of level 5, the stats of level 5 with its DVs {e['dvs']}", e["exp"] == exp_l5(C(want)) and e["stats"] == stats_l5(C(want), e["dvs"], raw[F["MON_NATURE"]]),
          (e["exp"], exp_l5(C(want)), e["stats"], stats_l5(C(want), e["dvs"], raw[F["MON_NATURE"]])))
    ot = bytes(gx.mem(gx.addr("wPartyMonOT") + NEW * 11 + i) for i in range(11))
    nick = bytes(gx.mem(gx.addr("wPartyMonNicks") + NEW * 11 + i) for i in range(11))
    check(f"{label}: OT = the player (name and ID), the name OEUF", ot == name and e["otid"] == pid and nick[:5] == bytes([0x8E, 0x84, 0x94, 0x85, 0x50]),
          (ot.hex(), nick.hex(), hex(e["otid"])))
    check(f"{label}: PP = the base PP of each move, nothing for an empty slot", all(
        e["pp"][i] == (rom.byte("Moves", (e["moves"][i] - 1) * MOVE_LENGTH + MOVE_PP) if e["moves"][i] else 0) for i in range(4)),
        (e["moves"], e["pp"]))
    check(f"{label}: no random draw left over, none missing (2 DV bytes, 1 nature, 1 ability slot, 1 egg ability)", r.overrun == 0 and r.used == 5, (r.used, r.overrun))
    check(f"{label}: the egg's nature is the draw (7), with the v4 marker and a slot (1-2), 0 EVs, bytes 24-26 zero",
          raw[C("MON_NATURE")] & 0x9F == 0x80 | 7 and raw[C("MON_NATURE")] >> 5 & 3 in (1, 2) and raw[C("MON_EVS"):C("MON_EVS") + 6] == bytes(6) and raw[C("MON_NATURE") + 1:C("MON_NATURE") + 4] == bytes(3),
          raw[17:27].hex())

# ---------------------------------------------------------------- Pokédex bits, the parents' slots
for lead, want in (("PIDGEY", "PIDGEY"), ("PIKACHU", "PICHU")):
    B.clear_slots(gx)
    idx = C(want)
    d = rom.dex(idx) - 1
    for have in (0, 1):    # the species already owned and seen, or neither
        gx.w8("wPokedexOwned", gx.r8("wPokedexOwned", d // 8) & ~(1 << d % 8) | have << d % 8, d // 8)
        gx.w8("wPokedexSeen", gx.r8("wPokedexSeen", d // 8) & ~(1 << d % 8) | have << d % 8, d // 8)
        before = (list(gx.mem(gx.addr("wPokedexOwned") + i) for i in range(19)), list(gx.mem(gx.addr("wPokedexSeen") + i) for i in range(19)))
        slots = (bytes(gx.mem(gx.addr("wDayCareInUse") + i) for i in range(56)), gx.sram(1, gx.addr("sGXDayCare2InUse"), 56))
        make(mon(lead, female), mon("RAICHU" if lead == "PIKACHU" else "PIDGEY", male))
        after = (list(gx.mem(gx.addr("wPokedexOwned") + i) for i in range(19)), list(gx.mem(gx.addr("wPokedexSeen") + i) for i in range(19)))
        check(f"{want} egg: the Pokédex (owned and seen, all 151 bits) is as it was with the species {'owned' if have else 'unknown'}", before == after, "")
# the parents are not touched
B.clear_slots(gx)
m1, m2 = mon("PIDGEY", male, moves=(33, 0, 0, 0)), mon("PIDGEY", female, moves=(98, 0, 0, 0))
B.put_slot(gx, 1, m1["species"], dvs=m1["dvs"], moves=m1["moves"])
B.put_slot(gx, 2, m2["species"], dvs=m2["dvs"], moves=m2["moves"])
s1 = bytes(gx.mem(gx.addr("wDayCareInUse") + i) for i in range(56))
s2 = gx.sram(1, gx.addr("sGXDayCare2InUse"), 56)
B.set_party_size(gx, NEW)
B.call_forced(gx, "CreateEgg", [1, 2])
check("the two slots are untouched, byte for byte", s1 == bytes(gx.mem(gx.addr("wDayCareInUse") + i) for i in range(56))
      and s2 == gx.sram(1, gx.addr("sGXDayCare2InUse"), 56))

# ---------------------------------------------------------------- a full party
B.set_party_size(gx, 6)
before = [B.party_mon(gx, i) for i in range(6)], [gx.r8("wPartySpecies", i) for i in range(8)]
regs, r = B.call_forced(gx, "CreateEgg", [1, 2])
check("a full party: carry, the six mons and the list as they were, no draw", regs["F"] & 0x10
      and ([B.party_mon(gx, i) for i in range(6)], [gx.r8("wPartySpecies", i) for i in range(8)]) == before and r.used == 0, regs["F"])

# ---------------------------------------------------------------- Nidoran: both genders, 128 rolls each
for lead, other in (("NIDORAN_F", "NIDORAN_M"), ("NIDORAN_F", "DITTO"), ("NIDORAN_M", "NIDORAN_F"), ("DITTO", "NIDORAN_F")):
    counts = {}
    for roll in range(256):
        m1 = mon(lead, female if lead == "NIDORAN_F" else (0x23, 0x45) if lead == "DITTO" else male)
        m2 = mon(other, male if other == "NIDORAN_M" else (0x23, 0x45) if other == "DITTO" else female)
        regs, raw, r = make(m1, m2, roll=roll)
        sp = parse(raw)["species"]
        counts[sp] = counts.get(sp, 0) + 1
        if sp != egg_species_model(m1, m2, roll):
            counts["wrong"] = counts.get("wrong", 0) + 1
    names = {gx.species.get(k, k): v for k, v in counts.items()}
    if "NIDORAN_F" in (lead, other):
        check(f"{lead} x {other}: Nidoran F 128 rolls, Nidoran M 128 (50 %, exactly), as the model", counts == {NIDORAN_F: 128, NIDORAN_M: 128}, names)
    else:
        check(f"{lead} x {other}", False, names)

# ---------------------------------------------------------------- the DVs: the whole (Attack, Speed) grid, the mother in either slot
# Defense 12 / 3 and Special 5 / 6 tell the parents apart; the Attack and Speed decide the gender
mom = mon("PIDGEY", (0x1C, 0x25))    # Atk 1 Def 12 Spd 2 Spc 5: female
dad = mon("PIDGEY", (0xF3, 0xA6))    # Atk 15 Def 3 Spd 10 Spc 6: male
assert rom.gender(C("PIDGEY"), mom["dvs"]) == "F" and rom.gender(C("PIDGEY"), dad["dvs"]) == "M"
wrong, seen = [], {"male": 0, "female": 0}
for order in (0, 1):
    for atk in range(16):
        for spd in range(16):
            d1, d2 = atk << 4 | 0xA, spd << 4 | 0x8    # random Defense 10, Special 8 (bit 3 set): both are replaced
            m1, m2 = (mom, dad) if order == 0 else (dad, mom)
            regs, raw, r = make(m1, m2, dv_bytes=(d1, d2))
            e = parse(raw)
            gender = rom.gender(C("PIDGEY"), (d1, d2))
            src = dad["dvs"] if gender == "F" else mom["dvs"]     # the opposite gender's parent
            want = (d1 & 0xF0 | src[0] & 15, d2 & 0xF8 | src[1] & 7)
            seen["female" if gender == "F" else "male"] += 1
            if e["dvs"] != want:
                wrong.append((order, atk, spd, e["dvs"], want))
check("DVs: Defense and 3 bits of Special from the parent of the opposite gender, the rest as drawn (512 eggs)", not wrong, wrong[:4])
check("the grid has male and female eggs", all(seen.values()), seen)

# a Ditto's DVs, whatever the egg's gender; a genderless egg without a Ditto inherits nothing
wrong = []
for dslot in (1, 2):
    for atk in range(0, 16, 5):
        for spd in range(0, 16, 5):
            d1, d2 = atk << 4 | 0xA, spd << 4 | 0x8
            dit, pid_ = mon("DITTO", (0x77, 0x39)), mon("PIDGEY", female)
            regs, raw, r = make(*((dit, pid_) if dslot == 1 else (pid_, dit)), dv_bytes=(d1, d2))
            want = (d1 & 0xF0 | 0x07, d2 & 0xF8 | 0x39 & 7)
            if parse(raw)["dvs"] != want:
                wrong.append((dslot, atk, spd, parse(raw)["dvs"], want))
check("Ditto in slot 1 or 2: its Defense and Special are inherited", not wrong, wrong[:3])
regs, raw, r = make(mon("MAGNEMITE", (0x1C, 0x25)), mon("MAGNEMITE", (0xF3, 0xA6)), dv_bytes=(0x5A, 0x38))
check("a genderless egg between two genderless parents (no Ditto: not a pair the Day Care makes): the drawn DVs, untouched", parse(raw)["dvs"] == (0x5A, 0x38), parse(raw)["dvs"])

# ---------------------------------------------------------------- shiny: 1 egg in 64 for a shiny pair
shiny_dad, shiny_mom = mon("PIDGEY", (0xAA, 0xAA)), mon("PIDGEY", (0x6A, 0xAA))    # all 10; male (Atk 10), female (Atk 6)
assert is_shiny(shiny_dad["dvs"]) and is_shiny(shiny_mom["dvs"])
assert rom.gender(C("PIDGEY"), shiny_dad["dvs"]) == "M" and rom.gender(C("PIDGEY"), shiny_mom["dvs"]) == "F"
for label, dad_, mom_, per_64 in (("both parents shiny", shiny_dad, shiny_mom, 8), ("the father shiny", shiny_dad, mon("PIDGEY", female), None),
                                  ("the mother shiny", mon("PIDGEY", male), shiny_mom, None)):
    n_shiny = n = 0
    wrong = []
    for atk in range(16):
        for spd in range(16):
            for bit3 in (0, 8):
                d1, d2 = atk << 4, spd << 4 | bit3
                regs, raw, r = make(dad_, mom_, dv_bytes=(d1, d2))
                dvs = parse(raw)["dvs"]
                gender = rom.gender(C("PIDGEY"), (d1, d2))
                src = dad_ if gender == "F" else mom_
                want = (d1 & 0xF0 | src["dvs"][0] & 15, d2 & 0xF8 | src["dvs"][1] & 7)
                n += 1
                n_shiny += is_shiny(dvs)
                if dvs != want:
                    wrong.append((atk, spd, bit3, dvs, want))
    check(f"{label}: {n_shiny} shiny eggs in {n} combinations of the random bits (1/{n // max(n_shiny, 1)}), as inherited", not wrong
          and (per_64 is None or n_shiny == per_64), (n_shiny, wrong[:3]))
    if per_64:
        check("a shiny pair: exactly 1 egg in 64", n_shiny * 64 == n, (n_shiny, n))

# ---------------------------------------------------------------- the moves
TM_LIST = rom.tm_list()


def base_moves(m1, m2):
    """The moves a level 5 mon of the egg's species has (the father knows nothing to pass on)."""
    a, b = dict(m1, moves=(0, 0, 0, 0)), dict(m2, moves=(0, 0, 0, 0))
    regs, raw, r = make(a, b)
    return parse(raw)["moves"]


def parents_moves(m1, m2):
    """(heritable, other) per Crystal: the father's moves and the mother's; a Ditto's partner passes its own moves on,
    unless it is female: then the Ditto's."""
    a, b = (m1["species"], m1["dvs"]), (m2["species"], m2["dvs"])
    if a[0] == DITTO or b[0] == DITTO:
        dit, par = (m1, m2) if a[0] == DITTO else (m2, m1)
        return (dit if rom.gender(par["species"], par["dvs"]) == "F" else par)["moves"], dit["moves"]
    mother_ = rom.mother(a, b)
    return (m2, m1)[mother_]["moves"], (m1, m2)[mother_]["moves"]


def model_moves(m1, m2, egg_sp, base):
    heritable, other = parents_moves(m1, m2)
    moves = list(base)
    for m in heritable:
        if m == 0:
            break
        if m in moves:
            continue
        inherits = (m in rom.egg_moves(egg_sp) or (m in other and m in rom.levelup_moves(egg_sp))
                    or (m in TM_LIST and rom.learns_tm(egg_sp, m)))
        if inherits:
            if 0 in moves:
                moves[moves.index(0)] = m
            else:
                moves = moves[1:] + [m]
    return moves


def check_moves(label, m1, m2):
    egg_sp = egg_species_model(m1, m2)
    base = base_moves(m1, m2)
    regs, raw, r = make(m1, m2)
    got = parse(raw)
    want = model_moves(m1, m2, egg_sp, base)
    pp_ok = all(got["pp"][i] == (rom.byte("Moves", (got["moves"][i] - 1) * MOVE_LENGTH + MOVE_PP) if got["moves"][i] else 0) for i in range(4))
    return got["moves"] == want and pp_ok, (label, gx.species.get(egg_sp), base, got["moves"], want)


egg_species_list = sorted({e for i in range(1, rom.num_idx + 1) if rom.dex(i) and rom.dex(i) <= rom.n for e in [rom.egg_species(i)] if e})
bad, inherited, total = [], 0, 0
tm_total = lvl_total = 0
for e in egg_species_list:
    if e in (NIDORAN_F, DITTO):
        continue
    mother_ = mon(e, female)
    egg_moves = rom.egg_moves(e)
    shared_lvl = [m for m in rom.levelup_moves(e)][:2]
    learnable_tms = [m for m in TM_LIST if rom.learns_tm(e, m)]
    other_tms = [m for m in TM_LIST if not rom.learns_tm(e, m)]
    variants = {
        "egg moves": (egg_moves + [0] * 4)[:4],
        "level-up moves the mother knows": shared_lvl + [0, 0],
        "level-up moves the mother does not know": shared_lvl + [0, 0],
        "TMs it can learn": (learnable_tms + [0] * 4)[:4],
        "TMs it cannot learn, a junk move": (other_tms[:3] + [1])[:4],
        "a mix": ((egg_moves[:1] + learnable_tms[:1] + other_tms[:1] + shared_lvl[:1]) + [0] * 4)[:4],
    }
    for label, moves in variants.items():
        if not any(moves):
            continue
        mom_moves = tuple(shared_lvl + [0, 0])[:4] if "mother knows" in label or label == "a mix" else (0, 0, 0, 0)
        dad_ = mon(e, male, moves=tuple(moves))
        mom_ = mon(e, female, moves=mom_moves)
        if rom.gender(e, female) is None:      # genderless: only a Ditto breeds it (its moves are the "mother's")
            dad_, mom_ = mon(e, male, moves=tuple(moves)), mon("DITTO", (0x23, 0x45), moves=(C("TRANSFORM"), 0, 0, 0))
        for order in (0, 1):
            good, detail = check_moves(label, *((dad_, mom_) if order == 0 else (mom_, dad_)))
            total += 1
            if not good:
                bad.append((order,) + detail)
check(f"moves: {total} eggs of {len(egg_species_list)} species (6 kinds of father, the father in either slot) = the model", not bad and total > 400, (total, bad[:3]))

# named cases, written out: a Ditto and a partner of a species that has egg moves
def moves_of(m1, m2):
    return parse(make(m1, m2)[1])["moves"]


# (a species with both genders and egg moves, so that the partner can be male or female)
sp = next(e for e in egg_species_list if rom.egg_moves(e) and rom.threshold(e) not in (rom.F0, rom.F100, rom.UNKNOWN))
EM = rom.egg_moves(sp)[:2]
dit = mon("DITTO", (0x23, 0x45), moves=(C("TRANSFORM"), 0, 0, 0))
father = (0xFA, 0xA6)
check(f"{gx.species[sp]} has egg moves in the data (the Day Care has something to pass on)", len(EM) > 0, EM)
for slot_of_ditto in (1, 2):
    for who, dvs in (("male", father), ("female", (0x12, 0x25))):
        partner = mon(sp, dvs, moves=tuple(EM) + (0,) * (4 - len(EM)))
        got = moves_of(*((dit, partner) if slot_of_ditto == 1 else (partner, dit)))
        inherited = all(m in got for m in EM)
        check(f"Ditto in slot {slot_of_ditto}, a {who} {gx.species[sp]} knowing {len(EM)} egg move(s): "
              f"{'the egg has them (its partner is the father)' if who == 'male' else 'the egg has none (the Ditto is the father)'}",
              inherited == (who == "male") and (who == "male" or not any(m in got for m in EM)), got)
# the father in either slot, no Ditto: the egg moves of a male parent go down, those of the mother do not
male_p, female_p = mon(sp, father, moves=tuple(EM) + (0,) * (4 - len(EM))), mon(sp, (0x12, 0x25))
for order in (0, 1):
    got = moves_of(*((male_p, female_p) if order == 0 else (female_p, male_p)))
    check(f"the father in slot {order + 1}: the egg has its egg moves", all(m in got for m in EM), got)
mom_knows = mon(sp, (0x12, 0x25), moves=tuple(EM) + (0,) * (4 - len(EM)))
got = moves_of(mom_knows, mon(sp, father))
check("the mother knows the egg moves, the father none: the egg has none of them", not any(m in got for m in EM), got)
gx.close()
print("ALL OK" if ok else "FAILURES")
raise SystemExit(0 if ok else 1)
