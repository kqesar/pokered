"""B5.9 evolution data, read from the built ROM (not from the source): the new type and
its constants, the restored lines (Golbat, Chansey, Pichu, Cleffa, Igglybuff, Munchlax
by happiness; Eevee: Espeon by day, Umbreon by night, no Sun / Moon Stone), and the
whole evolution table still well formed: every entry is walked with its size (4 bytes
for level / trade / happiness, 5 for item / stat: the species is a word since 11.4 d) and ends exactly where the naive
"skip to the next 0 byte" of the learnset code stops, so no learnset is misread."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import happiness_tools as H
import evolution_tools as E

gx = GX("b59_evolution_data")
check, verdict = H.checker()
C = gx.const
rom = gx.rom_path.read_bytes()


def rom_offset(bank, addr):
    return addr if addr < 0x4000 else bank * 0x4000 + addr - 0x4000


bank, table = gx.sym["EvosMovesPointerTable"]


def entries_of(species):
    """(evolutions, learnset) of one species walked by entry size in the ROM image."""
    idx = species - 1
    off = rom_offset(bank, table) + 2 * idx
    p = rom_offset(bank, rom[off] | rom[off + 1] << 8)
    evos = []
    while rom[p]:
        t = rom[p]
        size = 5 if t in (E_ITEM, E_STAT) else 4  # 11.4 d: the species is a word, its high byte plus one
        assert all(rom[p:p + size]), "no byte of an entry is 0"
        evos.append(tuple(rom[p:p + size - 2]) + (rom[p + size - 2] | (rom[p + size - 1] - 1) << 8,))
        p += size
    p += 1
    learn = []
    while rom[p]:
        learn.append((rom[p], rom[p + 1]))
        p += 2
    return evos, learn, p + 1


E_LEVEL, E_ITEM, E_TRADE, E_STAT, E_HAPPY = C("EVOLVE_LEVEL", "EVOLVE_ITEM", "EVOLVE_TRADE", "EVOLVE_STAT",
                                            "EVOLVE_HAPPINESS")
check("EVOLVE_LEVEL / ITEM / TRADE / STAT unchanged (1-4)", (E_LEVEL, E_ITEM, E_TRADE, E_STAT) == (1, 2, 3, 4),
      (E_LEVEL, E_ITEM, E_TRADE, E_STAT))
check("EVOLVE_HAPPINESS = 5 (a new type, no 0 byte)", E_HAPPY == 5, E_HAPPY)
check("TR_ANYTIME / TR_MORNDAY / TR_NITE = 1 / 2 / 3 (Crystal order, never 0)",
      C("TR_ANYTIME", "TR_MORNDAY", "TR_NITE") == [1, 2, 3], C("TR_ANYTIME", "TR_MORNDAY", "TR_NITE"))
check("HAPPINESS_TO_EVOLVE = 220 (Crystal)", C("HAPPINESS_TO_EVOLVE") == 220, C("HAPPINESS_TO_EVOLVE"))
check("the test copy of the constants agrees", (E.HAPPINESS_TO_EVOLVE, E.TR_ANYTIME, E.TR_MORNDAY, E.TR_NITE)
      == (220, 1, 2, 3))

# ---------------------------------------------------------------- the restored lines
for base, target in (("GOLBAT", "CROBAT"), ("CHANSEY", "BLISSEY"), ("PICHU", "PIKACHU"),
                     ("CLEFFA", "CLEFAIRY"), ("IGGLYBUFF", "JIGGLYPUFF"), ("MUNCHLAX", "SNORLAX")):
    evos, _, _ = entries_of(C(base))
    check(f"{base}: one entry, happiness, any time, into {target}",
          evos == [(E_HAPPY, E.TR_ANYTIME, C(target))], evos)
    check(f"{base}: no level evolution left", all(e[0] != E_LEVEL for e in evos))

evos, _, _ = entries_of(C("EEVEE"))
stones = {C(s): (s, t) for s, t in (("FIRE_STONE", "FLAREON"), ("THUNDER_STONE", "JOLTEON"),
                                    ("WATER_STONE", "VAPOREON"), ("LEAF_STONE", "LEAFEON"),
                                    ("ICE_STONE", "GLACEON"), ("SHINY_STONE", "SYLVEON"))}
check("Eevee: 8 entries (6 stones + Espeon + Umbreon)", len(evos) == 8, len(evos))
by_item = {e[1]: e for e in evos if e[0] == E_ITEM}
check("Eevee: the 6 stone evolutions are intact (4 bytes: type, item, 1, species)",
      all(by_item.get(i) == (E_ITEM, i, 1, C(t)) for i, (_, t) in stones.items()), by_item)
check("Eevee: no Sun Stone, no Moon Stone", C("SUN_STONE") not in by_item and C("MOON_STONE") not in by_item,
      sorted(by_item))
check("Eevee: Espeon by happiness, morning or day", (E_HAPPY, E.TR_MORNDAY, C("ESPEON")) in evos, evos)
check("Eevee: Umbreon by happiness, night", (E_HAPPY, E.TR_NITE, C("UMBREON")) in evos, evos)

src = E.source_evos()
REAL = [sp for sp in sorted(gx.species) if gx.species[sp] in src]   # not the MissingNo slots

# ---------------------------------------------------------------- everything else unchanged
by_stone = {}
happy_total = 0
for sp in REAL:
    evos, learn, _ = entries_of(sp)
    for e in evos:
        if e[0] == E_ITEM:
            by_stone.setdefault(e[1], []).append(gx.species[sp])
        if e[0] == E_HAPPY:
            happy_total += 1
check("Sun Stone: only Gloom -> Bellossom is left (other uses of the stone kept)",
      by_stone.get(C("SUN_STONE")) == ["GLOOM"], by_stone.get(C("SUN_STONE")))
check("Moon Stone: Clefairy, Jigglypuff, Nidorina, Nidorino (4 uses kept)",
      sorted(by_stone.get(C("MOON_STONE"), [])) == ["CLEFAIRY", "JIGGLYPUFF", "NIDORINA", "NIDORINO"],
      by_stone.get(C("MOON_STONE")))
check("8 happiness entries in the whole table (6 lines + 2 Eevee branches; the debug ROM adds FARFETCHD's night entry)",
      happy_total == 8 + 1, happy_total)

# ---------------------------------------------------------------- the whole table is well formed
bad_zero, bad_skip, bad_type, bad_species, bad_time = [], [], [], [], []
for sp in REAL:
    idx = sp - 1
    off = rom_offset(bank, table) + 2 * idx
    start = rom_offset(bank, rom[off] | rom[off + 1] << 8)
    evos, learn, end = entries_of(sp)
    naive = start                       # what LearnMoveFromLevelUp, WriteMonMoves, the Day Care
    while rom[naive]:                   # and the Move Tutor do: skip bytes up to the first 0
        naive += 1
    walked = start + sum(5 if e[0] in (E_ITEM, E_STAT) else 4 for e in evos)
    if naive != walked:
        bad_skip.append((gx.species[sp], naive - start, walked - start))
    for e in evos:
        if 0 in e:
            bad_zero.append((gx.species[sp], e))
        if e[0] not in (E_LEVEL, E_ITEM, E_TRADE, E_STAT, E_HAPPY):
            bad_type.append((gx.species[sp], e))
        if e[-1] not in gx.species and e[-1] not in C("TEST_MON_1", "TEST_MON_2", "TEST_MON_3"):
            bad_species.append((gx.species[sp], e))
        if e[0] == E_HAPPY and e[1] not in (1, 2, 3):
            bad_time.append((gx.species[sp], e))
n = len(REAL)
check(f"{n} species: no 0 byte inside an evolution entry", not bad_zero, bad_zero)
check(f"{n} species: skipping to the first 0 lands where the entry sizes land", not bad_skip, bad_skip)
check(f"{n} species: only known evolution types", not bad_type, bad_type)
check(f"{n} species: every evolution targets a real species", not bad_species, bad_species)
check("every happiness entry has a valid time condition", not bad_time, bad_time)

# the learnsets after the evolution data (what the engine reads next) match the source
mismatch = []
for sp in REAL:
    name = gx.species[sp]
    _, learn, _ = entries_of(sp)
    expected = [(lv, C(mv)) for lv, mv in src[name][1]]
    if learn != expected:
        mismatch.append(name)
check("every learnset read after its evolutions equals the source's", not mismatch, mismatch)
DEBUG_EXTRA = {"FARFETCHD": 5}   # the debug ROM's chain across 255 starts on it (data/pokemon/evos_moves_test.asm)
check("the source and the ROM list the same evolutions for every species (the debug chain's entries aside)",
      all(len(entries_of(sp)[0]) == len(src[gx.species[sp]][0]) + DEBUG_EXTRA.get(gx.species[sp], 0) for sp in REAL))

gx.close()
sys.exit(0 if verdict() else 1)
