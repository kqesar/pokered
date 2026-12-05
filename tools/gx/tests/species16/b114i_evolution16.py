"""11.4 (d), model H: evolution across the 255 boundary, on the debug chain of data/pokemon/evos_moves_test.asm (FARFETCHD -> $0101 -> $0102 ->
CHARIZARD, $0101 -> IVYSAUR, ... every method in both directions: level, stone, the cable item, trade, happiness by night, Attack against
Defense). Real flows, the real evolution screen, GX_HI_GUARD=1 (a scratch high byte left set at rest fails the test).

For every evolution it checks the whole result, the expected values being computed here from the source (never read back from the ROM):
  - the species word in the list, struct byte 0 and byte 26 (the three agree), the level, the experience kept;
  - the default nickname follows the species (a nickname of the player's own is kept), found a bug since 8.0: RenameEvolvedMon compared the
    nickname with the NEW species' name (the night screen loads its header last);
  - the stats and types of the new species' base data, the HP raised by the difference of the maximum;
  - the learnset of the old species at the new level, then the new species' at the evolution level;
  - the evolution screen: the cries, the header and picture lookups, the names, with the right high bytes (an access that reads 8 bits
    finds RHYDON, KANGASKHAN or NIDORAN_M), the colours' high byte before each palette (the palette itself is step (g));
  - the Pokédex owned / seen bits of the new species (numbers below 256: the others are step (e)).
Flows: Rare Candy, stones from the bag, the cable item, a won battle, the Day Care (DaycareLearnAndEvolve), a trade evolution (the debug
hook: TryEvolvingMon in the trading state), B pressed during the animation (cancelled, then evolves at the next level), an EVERSTONE
(blocks level and happiness, not a stone), the stone menu's APTE / PAS APTE of a 256+ Pokémon, and the Pokédex evolution page of $0101."""
import os
import re
import sys
import pathlib

os.environ.setdefault("GX_HI_GUARD", "1")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "happiness"))
from harness import GX, REPO
import happiness_tools as H
import evolution_tools as E
import nature_tools as N
from battle16_tools import Battle16
import evolution16_tools as V

gx = GX("b114i_evolution16", feature="species16")
gx.boot_debug()
gx.encounters = False
C = gx.const
gx.watch("DisplayListMenuID", "DisplayPartyMenu", "HandleMenuInput", "DisplayBattleMenu")
b = Battle16(gx)
ev = V.Evo16(gx, b)
b.record()
rom = gx.rom_path.read_bytes()
ok = True
T1, T2, T3 = C("TEST_MON_1", "TEST_MON_2", "TEST_MON_3")
S, HI = V.S, V.HI
CANDY = "RARE_CANDY"
NAMES = E.display_names(gx)  # French names of the Kanto species
NAMES.update(V.DISPLAY)
log = {"palette": [], "headers": [], "names": [], "cries": [], "pics": []}


def hook(label, fn):
    bank, addr = gx.sym[label]
    gx.pb.hook_register(bank, addr, fn, None)


hook("NightSetSpeciesPalette", lambda _: log["palette"].append((gx.pb.register_file.A, gx.r8("wWholeScreenPaletteMonSpeciesHi"))))
hook("GetMonHeader", lambda _: log["headers"].append((gx.r8("wCurSpecies"), gx.r8("wCurSpeciesHi"))))
hook("LoadFlippedFrontSpriteByMonIndex", lambda _: log["pics"].append((gx.r8("wMonHIndex"), gx.r8("wMonHIndexHi"), gx.r8("wCurPartySpecies"), gx.r8("wCurPartySpeciesHi"))))
hook("GetName", lambda _: log["names"].append((gx.r8("wNameListType"), gx.r8("wNameListIndex"), gx.r8("wNamedObjectIndexHi"))))


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


def forget():
    b.forget()
    for k in log.values():
        k.clear()


def lo_hi(sp):
    return (C(sp) & 0xFF, C(sp) >> 8)


def base_of(sp):
    """(hp, atk, def, spd, spc), the types, the exp growth of a species or a test species (its clone's data)."""
    if sp in V.CLONE:
        w = C(sp)
        return b.base[w], b.base[w, "types"]
    text = (REPO / f"data/pokemon/base_stats/{sp.lower().replace('_', '')}.asm").read_text()
    stats = [int(x) for x in re.search(r"db\s+(\d+),\s+(\d+),\s+(\d+),\s+(\d+),\s+(\d+)\n", text).groups()]
    types = tuple(C(t if t != "PSYCHIC" else "PSYCHIC_TYPE") for t in re.search(r"db (\w+), (\w+) ; type", text).groups())
    return stats, types


def exp_at(sp, level):
    return E.exp_at(V.CLONE.get(sp, sp), level)


def dex_of(word):
    if word >= 0x100:
        return word - C("NEW_SPECIES_DEX_SHIFT")
    bank, addr = gx.sym["PokedexOrder"]
    return rom[bank * 0x4000 + (addr - 0x4000 if bank else addr) + word - 1]


def dex_bit(array, word):  # (11.4 e: a number past DEX_WRAM_FLAGS is a bit of the GX block in SRAM)
    return gx.dex_flag(array, dex_of(word))


def clear_dex(word):
    for a in ("wPokedexOwned", "wPokedexSeen"):
        gx.set_dex_flag(a, dex_of(word), False)


def expected_stats(sp, level, dvs=(0x88, 0x88)):
    """MaxHP, Attack, Defense, Speed, Special of a Pokémon of `sp` (no EVs, HARDY), by the rules of nature_tools (written again here)."""
    base, _ = base_of(sp)
    d = (dvs[0] >> 4, dvs[0] & 15, dvs[1] >> 4, dvs[1] & 15)
    hp_dv = (d[0] & 1) << 3 | (d[1] & 1) << 2 | (d[2] & 1) << 1 | (d[3] & 1)
    return [N.stat(base[0], hp_dv, 0, level, True)] + [N.stat(base[1 + i], d[i], 0, level, False, 0, i) for i in range(4)]


def struct_stats(slot=0):
    a = gx.mon_addr(slot)
    return [gx.mem(a + C("MON_MAXHP") + 2 * i) << 8 | gx.mem(a + C("MON_MAXHP") + 2 * i + 1) for i in range(5)]


def hp_of(slot=0):
    a = gx.mon_addr(slot) + C("MON_HP")
    return gx.mem(a) << 8 | gx.mem(a + 1)


def types_of(slot=0):
    a = gx.mon_addr(slot) + C("MON_TYPE")
    return (gx.mem(a), gx.mem(a + 1))


def verify(label, start, target, level, moves_before=("TACKLE",), learnt=None, nick_before=None, cry=True):
    """The whole result of an evolution of party slot 0 from `start` to `target` at `level`."""
    got = ev.species(0)  # asserts the list, byte 0 and byte 26 agree
    check(f"{label}: {start} -> {target} (list, struct byte 0 and byte 26 agree)", got == target, got)
    check(f"{label}: level {level}, experience kept", ev.level(0) == level)
    want_nick = NAMES[target] if nick_before is None else nick_before
    check(f"{label}: the nickname {want_nick!r}", ev.nick(0) == want_nick, ev.nick(0))
    if got != target:
        return
    check(f"{label}: stats of {target}'s base data", struct_stats() == expected_stats(target, level), (struct_stats(), expected_stats(target, level)))
    check(f"{label}: HP at the new maximum", hp_of() == struct_stats()[0], (hp_of(), struct_stats()[0]))
    check(f"{label}: types of {target}", types_of() == base_of(target)[1], (types_of(), base_of(target)[1]))
    if learnt is not None:
        want = list(moves_before)
        for m in learnt:
            if m not in want:
                want.append(m)
        check(f"{label}: moves {want}", ev.moves(0) == want, ev.moves(0))
    l, h = lo_hi(target)
    if cry:
        check(f"{label}: the cry of the new species with its high byte {(l, h)}", (l, h) in b.cries, b.cries)
        if h:
            check(f"{label}: no cry of the species its low byte names", (l, 0) not in b.cries, b.cries)
    check(f"{label}: the picture of the new species (front sprite lookups)", (l, h) in b.fronts, b.fronts[-4:])
    check(f"{label}: the header of the new species (Evolution_LoadPic: wCurSpeciesHi set)", (l, h) in log["headers"], log["headers"][-6:])
    # the picture of the evolution screen is drawn from the header that Evolution_LoadPic has just loaded: the header index is the word
    check(f"{label}: the evolution screen draws the new species' picture from the new species' header", (l, h, l, h) in log["pics"], log["pics"][-6:])
    ol, oh = lo_hi(start)
    check(f"{label}: ... and the old species' from the old header", (ol, oh, ol, oh) in log["pics"], log["pics"][-6:])
    if cry:
        check(f"{label}: the old species' cry with its high byte {(ol, oh)}", (ol, oh) in b.cries, b.cries)
    check(f"{label}: the new name asked with its high byte", (1, l, h) in log["names"], [n for n in log["names"] if n[0] == 1][-6:])
    check(f"{label}: the colours are asked for the new species' high byte", (l, h) in log["palette"], log["palette"])
    d = dex_of(C(target))
    if d < 256:
        check(f"{label}: Pokédex owned and seen bits of #{d}", dex_bit("wPokedexOwned", C(target)) and dex_bit("wPokedexSeen", C(target)))


def dex_clear_for(target):
    if dex_of(C(target)) < 256:
        clear_dex(C(target))


def level_of_candy(start, target, level, happy=0, time=12, moves=("TACKLE",), nick=None, button="a"):
    """A Rare Candy on a `start` at `level` - 1 (it reaches `level`)."""
    forget()
    ev.make([(start, level - 1)], moves=moves, happy=happy, time=time)
    if nick is not None:
        ev.set_nick(0, nick)
    dex_clear_for(target)
    E.use_item_on(gx, CANDY, 0, button=button)


# the candy's own happiness gain is +5 / +3 / +2 (below 100, 200, 220...): the thresholds below are met with margin
HAPPY_OK = 240


def learned(sp_old, sp_new, level):
    return V.moves_at(sp_old, level) + V.moves_at(sp_new, level)


# ---------------------------------------------------------------- level evolutions by Rare Candy, in every direction
print("--- Rare Candy: level")
for start, target, level in (("FARFETCHD", "TEST_MON_1", 13), ("TEST_MON_1", "TEST_MON_2", 15), ("TEST_MON_2", "CHARIZARD", 36)):
    level_of_candy(start, target, level)
    verify(f"candy {start}", start, target, level, learnt=learned(start, target, level))
    gx.settle(stable=30, button="b")

# a Kanto level evolution is unchanged (and renames now: the bug fixed above)
level_of_candy("BULBASAUR", "IVYSAUR", 16)
verify("candy BULBASAUR", "BULBASAUR", "IVYSAUR", 16, learnt=learned("BULBASAUR", "IVYSAUR", 16))

# a nickname of the player's own is kept, a default one is replaced
level_of_candy("FARFETCHD", "TEST_MON_1", 13, nick="COCO")
verify("candy FARFETCHD (own nickname)", "FARFETCHD", "TEST_MON_1", 13, nick_before="COCO")

# below the level nothing happens, the next level evolves
level_of_candy("TEST_MON_1", "TEST_MON_1", 14)
check("candy $0101 at 14: still $0101 (level 15 is needed)", ev.species(0) == "TEST_MON_1" and ev.level(0) == 14)

# ---------------------------------------------------------------- stones from the bag (item entries, forced: the level entries are skipped)
print("--- stones")
for start, item, target, level in (("FARFETCHD", "WATER_STONE", "TEST_MON_2", 24), ("TEST_MON_1", "LEAF_STONE", "IVYSAUR", 22),
                                   ("TEST_MON_1", "THUNDER_STONE", "TEST_MON_3", 20), ("TEST_MON_2", "MOON_STONE", "TEST_MON_3", 30),
                                   ("FARFETCHD", "CABLE_LINK", "TEST_MON_1", 27), ("TEST_MON_2", "CABLE_LINK", "ALAKAZAM", 38)):
    forget()
    ev.make([(start, level)], happy=0, time=12)
    dex_clear_for(target)
    E.use_item_on(gx, item, 0)
    verify(f"{item} on {start}", start, target, level, learnt=V.moves_at(target, level))
    check(f"{item} on {start}: the stone is used up", gx.bag_index(item) is None)
    gx.settle(stable=30, button="b")

# the wrong stone does nothing, and keeps the stone
forget()
ev.make([("TEST_MON_1", 20)])
E.use_item_on(gx, "FIRE_STONE", 0)
check("FIRE_STONE on $0101: no effect, the stone is kept", ev.species(0) == "TEST_MON_1" and gx.bag_index("FIRE_STONE") is not None)
forget()
ev.make([("TEST_MON_3", 40)])
E.use_item_on(gx, "THUNDER_STONE", 0)
check("THUNDER_STONE on $0103 (no evolution): no effect", ev.species(0) == "TEST_MON_3")

# the stone menu: APTE for the stone of an entry, PAS APTE for the rest, for a species of 256 and above (entries of 5 bytes, a word)
ev.make([("TEST_MON_1", 20), ("FARFETCHD", 20), ("TEST_MON_2", 20), ("TEST_MON_3", 20)])
for item, rows_want in (("LEAF_STONE", ["APTE", "PAS APTE", "PAS APTE", "PAS APTE"]), ("WATER_STONE", ["PAS APTE", "APTE", "PAS APTE", "PAS APTE"]),
                        ("MOON_STONE", ["PAS APTE", "PAS APTE", "APTE", "PAS APTE"]), ("CABLE_LINK", ["PAS APTE", "APTE", "APTE", "PAS APTE"]),
                        ("THUNDER_STONE", ["APTE", "PAS APTE", "PAS APTE", "PAS APTE"])):
    rows = E.party_menu_rows(gx, item)
    check(f"stone menu with {item}: {rows_want}", rows[:4] == rows_want, rows)

# ---------------------------------------------------------------- happiness (by night: the clock decides), through Rare Candy
print("--- happiness")
for start, target, level, hour, happy in (("FARFETCHD", "TEST_MON_3", 7, 23, HAPPY_OK), ("TEST_MON_2", "TEST_MON_3", 24, 23, HAPPY_OK),
                                          ("TEST_MON_1", "VENUSAUR", 13, 12, HAPPY_OK)):
    level_of_candy(start, target, level, happy=happy, time=hour)
    verify(f"happiness {start} at {hour}h", start, target, level, learnt=learned(start, target, level))
    gx.settle(stable=30, button="b")
# the same, by day: a night entry does not fire, the any-time one does
level_of_candy("FARFETCHD", "FARFETCHD", 7, happy=HAPPY_OK, time=12)
check("FARFETCHD with happiness by day: no night evolution", ev.species(0) == "FARFETCHD")
level_of_candy("TEST_MON_2", "TEST_MON_2", 24, happy=HAPPY_OK, time=12)
check("$0102 with happiness by day: no night evolution", ev.species(0) == "TEST_MON_2")
level_of_candy("TEST_MON_1", "TEST_MON_1", 13, happy=100, time=12)
check("$0101 with happiness 100: no evolution (the threshold is 220)", ev.species(0) == "TEST_MON_1")

# ---------------------------------------------------------------- Attack against Defense, straight to TryEvolvingMon (the stats are written)
print("--- stat evolutions")
for start, atk, dfn, target, level in (("TEST_MON_3", 100, 100, "TEST_MON_1", 30), ("TEST_MON_3", 90, 100, "IVYSAUR", 30),
                                       ("TEST_MON_3", 110, 100, "TEST_MON_2", 30), ("FARFETCHD", 50, 60, "TEST_MON_2", 8)):
    forget()
    ev.make([(start, level)])
    ev.set_stats(0, atk, dfn)
    dex_clear_for(target)
    gx.w8("wCurEnemyLevel", level)
    did = ev.try_evolving(0)
    verify(f"stat {start} Atk {atk} / Def {dfn}", start, target, level, learnt=V.moves_at(target, level) if start != "FARFETCHD" else None)
    check(f"stat {start} {atk}/{dfn}: wEvolutionOccurred", did == 1)
    gx.settle(stable=30, button="b")
for start, atk, dfn, level in (("FARFETCHD", 60, 60, 8), ("FARFETCHD", 70, 60, 8), ("TEST_MON_3", 100, 100, 19)):
    forget()
    ev.make([(start, level)])
    ev.set_stats(0, atk, dfn)
    did = ev.try_evolving(0)
    check(f"stat {start} Atk {atk} / Def {dfn} at {level}: no evolution", did == 0 and ev.species(0) == start)

# ---------------------------------------------------------------- a trade evolution (the trading state, as InGameTrade_CheckForTradeEvo sets it)
print("--- trade")
forget()
ev.make([("TEST_MON_2", 25)])
dex_clear_for("TEST_MON_3")
did = ev.try_evolving(0, force=True, trading=True)
verify("trade $0102", "TEST_MON_2", "TEST_MON_3", 25, learnt=[])
check("trade $0102: wEvolutionOccurred", did == 1)
forget()
ev.make([("TEST_MON_1", 25)])
did = ev.try_evolving(0, force=True, trading=True)
check("trade $0101 (no trade entry): nothing, the stone and level entries do not count while trading", did == 0 and ev.species(0) == "TEST_MON_1")
gx.settle(stable=30, button="b")

# ---------------------------------------------------------------- B cancels the evolution of a level up; the next level evolves
print("--- cancel")
for start, target, level in (("FARFETCHD", "TEST_MON_1", 13), ("TEST_MON_1", "TEST_MON_2", 15)):
    level_of_candy(start, target, level, button="b")
    check(f"B during the evolution of {start}: cancelled, still {start}, level {level}", ev.species(0) == start and ev.level(0) == level,
          (ev.species(0), ev.level(0)))
    check(f"B on {start}: the nickname kept, the moves unchanged", ev.nick(0) == NAMES[start] and ev.moves(0) == ["TACKLE"], (ev.nick(0), ev.moves(0)))
    E.use_item_on(gx, CANDY, 0)
    check(f"after the cancel, the next level up evolves {start}", ev.species(0) == target and ev.level(0) == level + 1, (ev.species(0), ev.level(0)))
    gx.settle(stable=30, button="b")
# a stone cannot be cancelled
forget()
ev.make([("TEST_MON_1", 22)])
E.use_item_on(gx, "LEAF_STONE", 0, button="b")
check("B during a stone evolution does not cancel it", ev.species(0) == "IVYSAUR", ev.species(0))
gx.settle(stable=30, button="b")

# ---------------------------------------------------------------- the EVERSTONE
print("--- everstone")
MON_ITEM = C("MON_ITEM")
for start, target, level, happy, hour in (("FARFETCHD", "TEST_MON_1", 13, 0, 12), ("TEST_MON_1", "TEST_MON_2", 15, 0, 12),
                                          ("TEST_MON_1", "VENUSAUR", 13, HAPPY_OK, 12)):
    forget()
    ev.make([(start, level - 1)], happy=happy, time=hour)
    gx.set_mem(gx.mon_addr(0) + MON_ITEM, C("EVERSTONE"))
    E.use_item_on(gx, CANDY, 0)
    check(f"EVERSTONE on {start} at {level}: no evolution", ev.species(0) == start and ev.level(0) == level, (ev.species(0), ev.level(0)))
    gx.settle(stable=30, button="b")
forget()
ev.make([("TEST_MON_1", 22)])
gx.set_mem(gx.mon_addr(0) + MON_ITEM, C("EVERSTONE"))
E.use_item_on(gx, "LEAF_STONE", 0)
verify("LEAF_STONE on an EVERSTONE holder", "TEST_MON_1", "IVYSAUR", 22, learnt=V.moves_at("IVYSAUR", 22))
check("... the held EVERSTONE is kept", gx.mem(gx.mon_addr(0) + MON_ITEM) == C("EVERSTONE"))
gx.settle(stable=30, button="b")

# ---------------------------------------------------------------- after a won battle
print("--- battle")
for start, target, level in (("TEST_MON_1", "TEST_MON_2", 15), ("TEST_MON_2", "CHARIZARD", 36), ("FARFETCHD", "TEST_MON_1", 13)):
    forget()
    ev.make([(start, level - 1)], moves=("TACKLE",), time=12)
    H.set_exp(gx, 0, exp_at(start, level) - 1)
    dex_clear_for(target)
    gx.w8("wGameSettings", 0)
    b.start_wild(C("RATTATA"), 3)
    gx.w8("wPartyGainExpFlags", 1)
    gx.win_battle()
    gx.settle(stable=30, button="a")
    verify(f"battle {start}", start, target, level, learnt=learned(start, target, level))
    gx.settle(stable=30, button="b")
# a level up that does not reach the level: no evolution
forget()
ev.make([("TEST_MON_1", 10)])
H.set_exp(gx, 0, exp_at("TEST_MON_1", 11) - 1)
b.start_wild(C("RATTATA"), 3)
gx.w8("wPartyGainExpFlags", 1)
gx.win_battle()
gx.settle(stable=30, button="a")
check("battle: $0101 reaches level 11 (the evolution needs 15): no evolution", ev.species(0) == "TEST_MON_1" and ev.level(0) == 11, (ev.species(0), ev.level(0)))

# ---------------------------------------------------------------- the Day Care (DaycareLearnAndEvolve: its missed moves, then TryEvolvingMon)
print("--- day care")


def daycare_call():
    """DaycareLearnAndEvolve for the last party member, as the keeper's script calls it (the withdrawal has just put the mon there and
    left its species word in wCurPartySpecies / Hi)."""
    gx.w8("wCurPartySpecies", gx.r8("wPartySpecies"))
    gx.w8("wCurPartySpeciesHi", gx.r8("wPartyMon1", HI))
    gx.call("DaycareLearnAndEvolve", max_frames=6000)
    gx.w8("wCurPartySpeciesHi", 0)


forget()
ev.make([("TEST_MON_1", 15)], moves=("TACKLE",))
gx.w8("wDayCareStartLevel", 10)
dex_clear_for("TEST_MON_2")
daycare_call()
verify("Day Care $0101 (level 15, deposited at 10)", "TEST_MON_1", "TEST_MON_2", 15,
       learnt=[m for lv, m in V.learnset("TEST_MON_1") if 10 < lv <= 15] + [m for lv, m in V.learnset("TEST_MON_2") if lv == 15])
forget()
ev.make([("TEST_MON_1", 15)], moves=("TACKLE",))
gx.set_mem(gx.mon_addr(0) + MON_ITEM, C("EVERSTONE"))
gx.w8("wDayCareStartLevel", 10)
daycare_call()
check("Day Care with an EVERSTONE: it learns its moves and does not evolve", ev.species(0) == "TEST_MON_1" and "VINE_WHIP" in ev.moves(0), (ev.species(0), ev.moves(0)))
forget()
ev.make([("FARFETCHD", 13)], moves=("TACKLE",))
gx.w8("wDayCareStartLevel", 5)
daycare_call()
verify("Day Care FARFETCHD (level 13, deposited at 5)", "FARFETCHD", "TEST_MON_1", 13,
       learnt=[m for lv, m in V.learnset("FARFETCHD") if 5 < lv <= 13] + [m for lv, m in V.learnset("TEST_MON_1") if lv == 13])

# ---------------------------------------------------------------- the Pokédex evolution page of a species of 256 and above
print("--- Pokédex")
dex = C("FIRST_NEW_DEX")
for flags in ("wPokedexOwned", "wPokedexSeen"):
    gx.w8(flags, gx.r8(flags, (dex - 1) // 8) | 1 << ((dex - 1) % 8), (dex - 1) // 8)
ev.make([("TEST_MON_1", 5)])


def _args():  # at the instant the routine is entered: the frame the game finishes first may use wPokedexNum as a scratch byte
    gx.w8("wPokedexNum", T1 & 0xFF)
    gx.w8("wPokedexNumHi", T1 >> 8)
    gx.w8("wCurPartySpecies", T1 & 0xFF)
    gx.w8("wCurPartySpeciesHi", T1 >> 8)


done = gx.call_async("ShowPokedexData", on_start=_args)
pages = []
gx.watch("PokedexGXShowPage")
last = gx.hits["PokedexGXShowPage"]
for _ in range(2500):
    gx.tick()
    if gx.hits["PokedexGXShowPage"] > last:
        last = gx.hits["PokedexGXShowPage"]
        gx.tick(20)
        pages.append([gx.screen_text(0, r) for r in range(18)])
    if done():
        break
    if _ % 40 == 39:
        gx.press("a", after=4)
text = "\n".join("\n".join(p) for p in pages)
for needle, what in (("ESSAI2", "LEVEL 15 -> ESSAI2"), ("IVYSAUR".replace("IVYSAUR", NAMES["IVYSAUR"]), "LEAF_STONE -> IVYSAUR"),
                     ("ESSAI3", "THUNDER_STONE -> ESSAI3"), (NAMES["VENUSAUR"], "happiness -> VENUSAUR")):
    check(f"the Pokédex evolution page of $0101 lists {what}", needle in text, text[-300:])
check("the Pokédex page returns", done())
gx.settle(stable=30, button="b")

gx.settle(stable=30, button="b")
gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
