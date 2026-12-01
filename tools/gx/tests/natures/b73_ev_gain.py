"""B7.3: EV gain (GainEVs, called by GainExperience in place of the stat exp loop; docs/natures.md).

  U. GainEVs alone, by direct calls: the yield of every one of the 193 species (the ROM's EVYields table
     unpacked here independently) added to zero EVs; 700 random (species, EVs) pairs, many at the caps,
     against the model (min(yield, 252 - EV, 510 - total) in the order HP, Atk, Def, Spe, SpA, SpD; a total
     of 510 or more gains nothing, a migrated 1 512 included); the species read is wEnemyMonSpecies2, not
     wEnemyMonSpecies (a transformed Ditto); de comes back at struct + MON_DVS - 1, where GainExperience
     expects it; wPokedexNum is kept; GainExperience returns without a gain in a link battle.
  B. real battles: a wild PIDGEY (1 Spe), GEODUDE (1 Def) and GASTLY (1 SpA) KO'd: the fighter gets them; two
     participants both get the full yield (not divided: Gen 1 stat exp was); EXP. SHARE recipients get the full
     yield (their experience is halved), a fainted one nothing; ALAKAZAM (3 SpA) at 250 SpA gets 2, at a total of
     509 gets 1; a Pokémon above 510 gets nothing; a level 100 Pokémon still gains; the party mons that did
     not fight stay as they were;
  I. the EXP. ALL item (review I1 of B7.3: its second GainExperience pass for the whole party gave the fighters the
     yield twice): with the MULTI EXP. option off, every party mon gets the yield exactly once (a fighter, two
     fighters, a fainted one nothing, a 3-point yield, the caps); with the option on, the item is ignored and the
     result is the same; and the capture path (GiveCatchExperience, the same GiveExpForEnemyMon) the same."""
import random
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import breeding_tools as B
import nature_tools as N

gx = GX("b73_ev_gain", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


rom = B.Rom(gx)
rng = random.Random(0x73)
species = [i for i in range(1, C("NUM_POKEMON_INDEXES") + 1) if rom.dex(i) and rom.dex(i) <= C("NUM_POKEMON")]
MON_EVS, MON_DVS = C("MON_EVS"), C("MON_DVS")
S = gx.addr("wLoadedMon")  # a party struct, free on the overworld
check("193 species", len(species) == 193, len(species))
yields = {sp: N.yields_of(rom, rom.dex(sp)) for sp in species}
check("every yield sum is 1-3", all(1 <= sum(y) <= 3 for y in yields.values()), [sp for sp, y in yields.items() if not 1 <= sum(y) <= 3][:3])


def call_gain(sp, evs, other_species=0x01):
    for i, v in enumerate(evs):
        gx.set_mem(S + MON_EVS + i, v)
    gx.w8("wEnemyMonSpecies2", sp)
    gx.w8("wEnemyMonSpecies", other_species)  # the species before a Transform is the one that counts
    gx.w8("wPokedexNum", 77)
    r = gx.call("GainEVs", {"D": (S + MON_EVS) >> 8, "E": (S + MON_EVS) & 0xFF})
    return [gx.mem(S + MON_EVS + i) for i in range(6)], r["D"] << 8 | r["E"], gx.r8("wPokedexNum")


# ---------------------------------------------------------------- U
bad, bad_de, bad_dex = [], [], []
for sp in species:
    got, de, dex = call_gain(sp, [0] * 6)
    if got != yields[sp]:
        bad.append((sp, got, yields[sp]))
    if de != S + MON_DVS - 1:
        bad_de.append((sp, hex(de)))
    if dex != 77:
        bad_dex.append(sp)
check("U: the yield of each of the 193 species added to zero EVs", not bad, bad[:3])
check("U: de returns struct + MON_DVS - 1", not bad_de, bad_de[:3])
check("U: wPokedexNum kept", not bad_dex, bad_dex[:3])
check("U: known yields (Pidgey 1 Spe, Geodude 1 Def, Gastly 1 SpA, Alakazam 3 SpA, Machop 1 Atk, Blissey 3 HP)",
      [yields[C(n)] for n in ("PIDGEY", "GEODUDE", "GASTLY", "ALAKAZAM", "MACHOP", "BLISSEY")] ==
      [[0, 0, 0, 1, 0, 0], [0, 0, 1, 0, 0, 0], [0, 0, 0, 0, 1, 0], [0, 0, 0, 0, 3, 0], [0, 1, 0, 0, 0, 0], [3, 0, 0, 0, 0, 0]],
      [yields[C(n)] for n in ("PIDGEY", "GEODUDE", "GASTLY", "ALAKAZAM", "MACHOP", "BLISSEY")])


def random_evs():
    kind = rng.randrange(5)
    if kind == 0:
        return [rng.randrange(253) for _ in range(6)]
    if kind == 1:  # near the per-stat cap
        return [rng.choice((248, 249, 250, 251, 252, 0, 100)) for _ in range(6)]
    if kind == 2:  # near the total cap
        evs = [rng.randrange(0, 90) for _ in range(6)]
        extra = 509 - rng.randrange(0, 3) - sum(evs)
        evs[rng.randrange(6)] += max(0, extra)
        return [min(252, v) for v in evs]
    if kind == 3:  # a migrated Pokémon above 510
        return [rng.randrange(150, 253) for _ in range(6)]
    return [0] * 6


bad = []
for _ in range(700):
    sp, evs = rng.choice(species), random_evs()[:6]
    evs += [0] * (6 - len(evs))
    got, de, _ = call_gain(sp, evs, rng.choice(species))
    want = N.gain(evs, yields[sp])
    if got != want:
        bad.append((sp, evs, got, want))
check("U: 700 random (species, EVs) pairs equal the model (caps 252 and 510, order of the stats)", not bad, bad[:2])
for sp, evs, want in ((C("ALAKAZAM"), [0, 0, 0, 0, 250, 0], [0, 0, 0, 0, 252, 0]),
                      (C("ALAKAZAM"), [252, 252, 0, 0, 0, 5], [252, 252, 0, 0, 1, 5]),
                      (C("BLISSEY"), [250, 0, 0, 0, 0, 0], [252, 0, 0, 0, 0, 0]),
                      (C("BLISSEY"), [0, 0, 0, 0, 0, 0], [3, 0, 0, 0, 0, 0]),
                      (C("PIDGEY"), [252, 252, 0, 6, 0, 0], [252, 252, 0, 6, 0, 0]),
                      (C("PIDGEY"), [252, 252, 6, 0, 0, 0], [252, 252, 6, 0, 0, 0])):
    got, _, _ = call_gain(sp, evs)
    check(f"U: {gx.species[sp]} on {evs}: {want}", got == want, got)
got, _, _ = call_gain(C("PIDGEY"), [252, 252, 252, 0, 0, 0])
check("U: a Pokémon with 756 EVs gains nothing", got == [252, 252, 252, 0, 0, 0], got)
got, _, _ = call_gain(C("PIDGEY"), [252, 252, 252, 252, 252, 252])
check("U: a Pokémon with 1 512 EVs gains nothing and keeps them", got == [252] * 6, got)

# a link battle: GainExperience returns first, EVs untouched
for i, v in enumerate([5, 6, 7, 8, 9, 10]):
    gx.set_mem(gx.mon_addr(0) + MON_EVS + i, v)
gx.w8("wLinkState", C("LINK_STATE_BATTLING"))
gx.w8("wEnemyMonSpecies2", C("PIDGEY"))
gx.call("GainExperience")
gx.w8("wLinkState", 0)
check("U: no EV gain in a link battle (GainExperience returns first)", gx.evs(0) == [5, 6, 7, 8, 9, 10], gx.evs(0))


# ---------------------------------------------------------------- B
def battle(enemy, fighters, share=False, level=5, evs=None, party_evs=None, hp=None):
    gx.set_bit("wOptions2", C("BIT_EXP_SHARE"), share)
    for slot in range(6):
        gx.set_evs(slot, (party_evs or {}).get(slot, [0] * 6))
    if evs is not None:
        gx.set_evs(0, evs)
    for slot, v in (hp or {}).items():
        gx.w16("wPartyMon1HP", v, slot * 44)
    gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
    gx.w8("wCurEnemyLevel", level)
    gx.w8("wCurOpponent", C(enemy))
    assert gx.battle_menu(), "no battle"
    gx.w8("wPartyGainExpFlags", fighters)
    before = [gx.evs(s) for s in range(6)]
    gx.win_battle()
    gx.settle()
    return before, [gx.evs(s) for s in range(6)]


# the debug party: Mewtwo first, a level 5 Pidgey last
n = gx.r8("wPartyCount")
check("the debug party has 6 mons", n == 6, n)
b, a = battle("PIDGEY", 0b000001)
check("B: PIDGEY KO'd: the fighter gets +1 Spe", a[0] == [0, 0, 0, 1, 0, 0], a[0])
check("B: the others untouched", all(a[s] == [0] * 6 for s in range(1, 6)), a[1:])
check("B: all structs still v4", gx.assert_v4_structs())
b, a = battle("GEODUDE", 0b100001)
check("B: GEODUDE with two participants: both get the full +1 Def (not divided)", a[0] == [0, 0, 1, 0, 0, 0] and a[5] == [0, 0, 1, 0, 0, 0], (a[0], a[5]))
check("B: the non-fighters got nothing (EXP. SHARE off)", all(a[s] == [0] * 6 for s in range(1, 5)), a[1:5])
b, a = battle("GASTLY", 0b000001, share=True, hp={4: 0})
check("B: GASTLY with EXP. SHARE: the fighter and the recipients get +1 SpA", all(a[s][4] == 1 for s in (0, 1, 2, 3, 5)), [a[s] for s in range(6)])
check("B: ...a fainted one gets nothing", a[4] == [0] * 6, a[4])
gx.w16("wPartyMon1HP", 100, 4 * 44)
b, a = battle("ALAKAZAM", 0b000001, level=5, evs=[0, 0, 0, 0, 250, 0])
check("B: ALAKAZAM (3 SpA) at 250 SpA: 252", a[0] == [0, 0, 0, 0, 252, 0], a[0])
b, a = battle("ALAKAZAM", 0b000001, evs=[252, 252, 0, 0, 0, 5])
check("B: ALAKAZAM at a total of 509: +1 only", a[0] == [252, 252, 0, 0, 1, 5], a[0])
b, a = battle("PIDGEY", 0b000001, evs=[252, 252, 252, 0, 0, 0])
check("B: a Pokémon above 510 gets nothing", a[0] == [252, 252, 252, 0, 0, 0], a[0])
gx.w8("wPartyMon1Level", 100)
b, a = battle("PIDGEY", 0b000001)
check("B: a level 100 Pokémon still gains", gx.r8("wPartyMon1Level") == 100 and a[0] == [0, 0, 0, 1, 0, 0], (gx.r8("wPartyMon1Level"), a[0]))
check("B: every struct of WRAM is v4 at the end", gx.assert_v4_structs())

# ---------------------------------------------------------------- I: the EXP. ALL item
gx.w8("wPartyMon1Level", 50)
gx.give_item("EXP_ALL")
check("I: the bag holds EXP. ALL", gx.bag_index("EXP_ALL") is not None)
for slot in range(6):
    gx.w16("wPartyMon1HP", 100, slot * 44)
b, a = battle("PIDGEY", 0b000001)
check("I: EXP. ALL, option off, PIDGEY KO'd: the fighter gets +1 Spe once (it got 2 before the fix)", a[0] == [0, 0, 0, 1, 0, 0], a[0])
check("I: ...and each of the 5 others +1 Spe", all(a[s] == [0, 0, 0, 1, 0, 0] for s in range(1, 6)), a[1:])
b, a = battle("ALAKAZAM", 0b000001)
check("I: ALAKAZAM (3 SpA): the fighter 3, the others 3 (6 for the fighter before the fix)", all(a[s] == [0, 0, 0, 0, 3, 0] for s in range(6)), a)
b, a = battle("GEODUDE", 0b100001)
check("I: two fighters (slots 0 and 5): everybody +1 Def once", all(a[s] == [0, 0, 1, 0, 0, 0] for s in range(6)), a)
gx.w16("wPartyMon1HP", 0, 3 * 44)
b, a = battle("GASTLY", 0b000010, hp={3: 0})
check("I: a fainted party mon gets nothing, the others +1 SpA", a[3] == [0] * 6 and all(a[s] == [0, 0, 0, 0, 1, 0] for s in (0, 1, 2, 4, 5)), a)
gx.w16("wPartyMon1HP", 100, 3 * 44)
b, a = battle("ALAKAZAM", 0b000001, evs=[252, 252, 0, 0, 0, 5], party_evs={2: [0, 0, 0, 0, 252, 0]})
check("I: the caps still hold (a fighter at a total of 509 gets 1 SpA once, a mon with a full SpA stays, the others 3)",
      a[0] == [252, 252, 0, 0, 1, 5] and a[2] == [0, 0, 0, 0, 252, 0] and a[1] == [0, 0, 0, 0, 3, 0], (a[0], a[1], a[2]))
b, a = battle("PIDGEY", 0b000001, share=True)
check("I: EXP. ALL and the MULTI EXP. option both: the option wins, everybody +1 Spe once", all(a[s] == [0, 0, 0, 1, 0, 0] for s in range(6)), a)
check("I: every struct of WRAM is v4", gx.assert_v4_structs())


def catch_gain(enemy, fighters, share=False):
    """GiveCatchExperience (what ItemUseBall calls on a capture) from the battle menu of a wild `enemy`."""
    gx.set_bit("wOptions2", C("BIT_EXP_SHARE"), share)
    for slot in range(6):
        gx.set_evs(slot, [0] * 6)
    gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
    gx.w8("wCurEnemyLevel", 5)
    gx.w8("wCurOpponent", C(enemy))
    assert gx.battle_menu(), "no battle"
    gx.w8("wPartyGainExpFlags", fighters)
    gx.call("GiveCatchExperience", max_frames=3000)
    out = [gx.evs(s) for s in range(6)]
    gx.run_away()
    gx.settle()
    return out


a = catch_gain("PIDGEY", 0b000001)
check("I: a capture with EXP. ALL (option off): the fighter +1 Spe once, the others +1", all(a[s] == [0, 0, 0, 1, 0, 0] for s in range(6)), a)
a = catch_gain("GEODUDE", 0b100001, share=True)
check("I: a capture with the option on: everybody +1 Def once", all(a[s] == [0, 0, 1, 0, 0, 0] for s in range(6)), a)
idx = gx.bag_index("EXP_ALL")
gx.w8("wBagItems", 0xFF, 2 * idx)  # drop EXP. ALL from the bag again
gx.w8("wNumBagItems", idx)
a = catch_gain("PIDGEY", 0b000001)
check("I: without the item a capture gives the fighter alone +1 Spe", a[0] == [0, 0, 0, 1, 0, 0] and all(a[s] == [0] * 6 for s in range(1, 6)), a)
# ---------------------------------------------------------------- M: a move prompt in the middle of the passes
# (B7.4 review I1 / I2: the yes / no menu of "Trying to learn ..." overwrites wBuffer + 0..29, where the fighters' mask and
# the EXP. SHARE scratch used to live.) a PIDGEY of level 11 learns QUICK ATTACK at level 12.
MON = 44
prompts = []
b_, a_ = gx.sym["TwoOptionMenu_SaveScreenTiles"]
gx.pb.hook_register(b_, a_, lambda _: prompts.append(1), None)


def exp_of(slot):
    base = gx.mon_addr(slot) + C("MON_EXP")
    return gx.mem(base) << 16 | gx.mem(base + 1) << 8 | gx.mem(base + 2)


def make_pidgey(slot, level, short=0):
    """The party slot `slot` as a PIDGEY of `level` with `short` experience points missing for the next level."""
    base = gx.mon_addr(slot)
    gx.set_mem(gx.addr("wPartySpecies") + slot, C("PIDGEY"))
    gx.set_mem(base + C("MON_SPECIES"), C("PIDGEY"))
    for i, m in enumerate(("TACKLE", "GUST", "SAND_ATTACK", "GROWL")):
        gx.set_mem(base + C("MON_MOVES") + i, C(m))
        gx.set_mem(base + C("MON_PP") + i, 20)
    gx.w8("wCurSpecies", C("PIDGEY"))
    gx.call("GetMonHeader")
    gx.call("CalcExperience", {"D": level + (1 if short else 0)})
    exp = (gx.mem(gx.addr("hExperience")) << 16 | gx.mem(gx.addr("hExperience") + 1) << 8 | gx.mem(gx.addr("hExperience") + 2)) - short
    gx.set_mem(base + C("MON_LEVEL"), level)
    gx.set_mem(base + C("MON_BOX_LEVEL"), level)
    for i in range(3):
        gx.set_mem(base + C("MON_EXP") + i, (exp >> (16 - 8 * i)) & 0xFF)


def prompt_battle(fighters, levelers, share):
    """A PIDGEY KO'd, the party being 6 PIDGEY of level 30 but the `levelers` (level 11, 1 point under level 12 with 4 moves: a move prompt): (EVs, gained exp, levels, prompts)."""
    for slot in range(6):
        gx.w16("wPartyMon1HP", 100, slot * MON)
        make_pidgey(slot, 11 if slot in levelers else 30, short=1 if slot in levelers else 0)
    exp0 = [exp_of(s) for s in range(6)]
    gx.set_bit("wOptions2", C("BIT_EXP_SHARE"), share)
    for slot in range(6):
        gx.set_evs(slot, [0] * 6)
    gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
    gx.w8("wCurEnemyLevel", 5)
    gx.w8("wCurOpponent", C("PIDGEY"))
    assert gx.battle_menu(), "no battle"
    gx.w8("wPartyGainExpFlags", fighters)
    prompts.clear()
    gx.win_battle(max_presses=300)
    gx.settle()
    return ([gx.evs(s) for s in range(6)], [exp_of(s) - e for s, e in enumerate(exp0)],
            [gx.r8("wPartyMon1Level", s * MON) for s in range(6)], len(prompts))


SPE = [0, 0, 0, 1, 0, 0]
gx.give_item("EXP_ALL")
e, g, lv, np_ = prompt_battle(0b100000, [5], share=False)
check("M: EXP. ALL, the fighter levels up into a move prompt: +1 Spe once for each of the 6 slots (3 slots lost it)", np_ >= 1 and lv[5] == 12 and e == [SPE] * 6, (np_, lv, e))
check("M: ...and every slot gained experience", all(x > 0 for x in g), g)
e, g, lv, np_ = prompt_battle(0b000001, [1, 3], share=False)
check("M: EXP. ALL, two non-fighters of the second pass level up into prompts: +1 Spe once for each slot", np_ >= 2 and lv[1] == 12 and lv[3] == 12 and e == [SPE] * 6, (np_, lv, e))
check("M: ...and every slot gained experience", all(x > 0 for x in g), g)
idx = gx.bag_index("EXP_ALL")
gx.w8("wBagItems", 0xFF, 2 * idx)
gx.w8("wNumBagItems", idx)
e, g, lv, np_ = prompt_battle(0b100000, [5], share=True)
check("M: the MULTI EXP. option, the fighter levels up into a prompt: the 5 recipients still get their experience and +1 Spe",
      np_ >= 1 and lv[5] == 12 and e == [SPE] * 6 and all(x > 0 for x in g), (np_, lv, e, g))
e, g, lv, np_ = prompt_battle(0b000001, [2, 3], share=True)
check("M: the MULTI EXP. option, two recipients (slots 2, 3) level up into prompts: the slots after them are still served",
      np_ >= 2 and lv[2] == 12 and lv[3] == 12 and e == [SPE] * 6 and all(x > 0 for x in g), (np_, lv, e, g))
check("M: every struct of WRAM is v4", gx.assert_v4_structs())
gx.set_bit("wOptions2", C("BIT_EXP_SHARE"), False)
gx.give_item("EXP_ALL")
idx = gx.bag_index("EXP_ALL")
gx.w8("wBagItems", 0xFF, 2 * idx)
gx.w8("wNumBagItems", idx)

gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
