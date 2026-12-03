"""B7.3: every way to make a Pokémon writes a valid nature byte (docs/natures.md, "Nature sources"), 6 EVs at 0
and 3 reserved bytes at 0; the nature itself has no effect on the stats yet (B7.4). `Random` is forced where the
draw must be known (tools/gx/breeding_tools.py), so the checks are exact; one block uses the real RNG with loose
bounds.

  wild        PickEnemyMonDVsAndNature (LoadEnemyMonData): the nature is a uniform draw (a byte of 250 or more is drawn
              again): for the 256 values of the draw the nature is value mod 25 below 250 and the next value otherwise;
              each nature comes 10 times in 250; an alpha encounter (DVs all 15) and the Shiny Charm rolls still draw
              one after the DVs; the real RNG over 300 loads gives a reasonable spread; the marker bit is kept.
  trainer     ReadTrainer: TrainerNatureHash of (class, trainer no, species, slot), the same at a second read (a rematch);
              the Python model equals the ROM for 8 non-boss trainers (the bosses: b85_boss_natures.py); fixed DVs; 0 EVs; the battle mon takes the stored one.
  mirror      the post-game mirror match copies the player's natures (eggs are skipped).
  caught      AddPartyMon (party) and SendNewMonToBox (a full party) keep the nature of the battle, with 0 EVs and the
              battle's DVs.
  gift        a gift for a party with room (AddPartyMon: DVs then nature drawn; a starter and an in-game trade take this
              path too), for a full party (_GivePokemon: the wild path, a box struct).
  egg         CreateEgg: a random nature, EVs 0; hatching (HatchMakeMon) keeps it and the DVs.
  guard       a nature byte that is not a nature (a union byte overwritten) is written as nature 0 with the marker.
Since B9.3 the nature byte also holds the ability slot (bits 5-6, docs/save-v5.md): the nature checks mask it (nat),
and a wild Pokémon, a gift, an egg draw it with one more Random after the nature (wild: Random & 1 -> slot 1 or 2,
PIDGEY has both), so the forced lists get one more value and `used` one more; a capture keeps the battle's slot."""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import breeding_tools as B
import nature_tools as N

gx = GX("b73_creation", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


MARK = 0x80
SLOT = 0x60  # ABILITY_SLOT_MASK
nat = lambda n: n & ~SLOT & 0xFF
slot_of = lambda n: n >> 5 & 3
NAT = C("MON_NATURE")
CLEAR = ("wIsInBattle", "wCurOpponent", "wEnemyBattleStatus3", "wMonDataLocation")


def valid(raw):
    """A well-formed v5 struct with 0 EVs."""
    return N.is_v5_struct(raw) and raw[N.MON_EVS:N.MON_EVS + 6] == bytes(6)


def draw_expect(values):
    """The nature the code under test must draw from a list of Random values: a value of 250 or more is drawn again."""
    for v in values:
        if v < 250:
            return v % 25
    raise AssertionError


def run(label, values, state, read=(), regs=None):
    """gx.call(label) with `Random` forced to `values`. `state` [(name, value, offset)] is written at the entry of
    the routine and wIsInBattle / wCurOpponent... are cleared at its return, where the bytes of `read` are read
    too: the game runs frames of its own around the call, and with wCurOpponent set its overworld would start a
    battle. Returns (snapshot, ForcedRandom, registers)."""
    snap = {}
    with B.ForcedRandom(gx, values) as r:
        def start():
            for name, v, off in state:
                gx.w8(name, v, off)
            r.start()

        def stop():
            r.stop()
            for name in read:
                snap[name] = gx.r8(name)
            snap["DVs"] = (gx.r8("wEnemyMonDVs"), gx.r8("wEnemyMonDVs", 1))
            for name in CLEAR:
                gx.w8(name, 0)
        out = gx.call(label, regs, on_start=start, on_return=stop)
    return snap, r, out


def wild(values, opponent="PIDGEY", dvs=None):
    state = [("wIsInBattle", 1, 0), ("wCurOpponent", C(opponent) if opponent else 0, 0), ("wEnemyBattleStatus3", 0, 0),
             ("wCurEnemyLevel", 7, 0), ("wEnemyMonSpecies2", C("PIDGEY"), 0), ("wEnemyMonNature", 0xFF, 0)]
    if dvs:
        state += [("wEnemyMonDVs", dvs[0], 0), ("wEnemyMonDVs", dvs[1], 1)]
    snap, r, _ = run("LoadEnemyMonData", values, state, read=("wEnemyMonNature",))
    return snap["wEnemyMonNature"], snap["DVs"], r


# ---------------------------------------------------------------- wild
bad, counts = [], [0] * 25
for v in range(256):
    n, dvs, r = wild([0x11, 0x22, v, 13, 0])  # the value after the nature's draws is the slot's
    want = draw_expect([v, 13])
    if n != MARK | want | (2 if v < 250 else 1) << 5 or dvs != (0x11, 0x22) or r.used != (4 if v < 250 else 5):
        bad.append((v, hex(n), want, dvs, r.used))
    if v < 250:
        counts[v % 25] += 1
check("wild: for each of the 256 draws the nature is the model's (marker kept, DVs drawn first, then the slot: 13 -> 2, 0 -> 1)", not bad, bad[:3])
check("wild: 10 draws of each nature in 0-249", counts == [10] * 25, counts)
n, dvs, r = wild([0xFF, 0xF0, 0xFB, 0x07, 0])  # 251 is drawn again
check("wild: a draw of 250 or more is drawn again (251 then 7 -> nature 7), then slot 1", n == MARK | 7 | 1 << 5 and r.used == 5, (hex(n), r.used))
n, dvs, r = wild([12, 1], opponent=None, dvs=(0xFF, 0xFF))  # an alpha: DVs all 15, kept, no draw for them
check("wild: an alpha (DVs 15, random encounter) keeps its DVs and still draws a nature, and its slot is the hidden ability (3, no draw) since B9.10",
      dvs == (0xFF, 0xFF) and n == MARK | 12 | 3 << 5 and r.used == 1,
      (dvs, hex(n), r.used))
gx.give_item("SHINY_CHARM")
n, dvs, r = wild([0x2A, 0xAA, 24, 1])  # shiny DVs on the first roll (Def, Spd, Spc 10, Atk 2: the Gen 2 rule) stop the rolls
check("wild: a Shiny Charm roll that is shiny stops the rolls, then a nature (24), a slot (2)", dvs == (0x2A, 0xAA) and n == MARK | 24 | 2 << 5 and r.used == 4,
      (dvs, hex(n), r.used))
n, dvs, r = wild([1, 2, 3, 4, 5, 6, 7, 0])  # three rolls, none shiny: the last DVs are kept, then nature 7, slot 1
check("wild: three Shiny Charm rolls, the last DVs kept, then a nature, a slot", dvs == (5, 6) and n == MARK | 7 | 1 << 5 and r.used == 8, (dvs, hex(n), r.used))
gx.w8("wNumBagItems", 0)
gx.w8("wBagItems", 0xFF)
cnt = [0] * 25
for _ in range(300):
    snap = {}

    def stop():
        snap["n"] = gx.r8("wEnemyMonNature")
        for name in CLEAR:
            gx.w8(name, 0)

    def start():
        gx.w8("wIsInBattle", 1)
        gx.w8("wCurOpponent", C("PIDGEY"))
        gx.w8("wEnemyBattleStatus3", 0)
        gx.w8("wCurEnemyLevel", 7)
        gx.w8("wEnemyMonSpecies2", C("PIDGEY"))
    gx.call("LoadEnemyMonData", on_start=start, on_return=stop)
    cnt[snap["n"] & 0x1F] += 1
    assert snap["n"] & 0x80 == MARK and slot_of(snap["n"]) in (1, 2)
    gx.tick(3)
check("wild, real RNG (300 loads): all with the marker, a reasonable spread", sum(cnt) == 300 and sum(1 for c in cnt if c) >= 15 and max(cnt) <= 36, cnt)

# ---------------------------------------------------------------- trainer
CLASSES = [("YOUNGSTER", 1), ("BUG_CATCHER", 2), ("LASS", 3), ("HIKER", 2), ("ROCKET", 1), ("SCIENTIST", 1), ("COOLTRAINER_M", 1), ("CHANNELER", 3)]  # (bosses have their own table: b85)
bad, first = [], {}
for cls, no in CLASSES:
    runs = []
    for _ in range(2):  # a second read is a rematch: the same natures
        gx.call("ReadTrainer", on_start=lambda: (gx.w8("wCurOpponent", C("OPP_" + cls)), gx.w8("wTrainerNo", no), gx.w8("wLinkState", 0)),
                on_return=lambda: gx.w8("wCurOpponent", 0))
        runs.append([(gx.r8("wEnemyPartySpecies", i), gx.nature_byte(i, "enemy"), gx.struct33(i, "enemy"))
                     for i in range(gx.r8("wEnemyPartyCount"))])
    if runs[0] != runs[1]:
        bad.append((cls, "rematch differs"))
    for slot, (sp, nb, raw) in enumerate(runs[0]):
        want = N.trainer_nature(C(cls), no, sp, slot)
        if nat(nb) != MARK | want or slot_of(nb) not in (1, 2) or not valid(raw) or (raw[27], raw[28]) != (0x98, 0x88):
            bad.append((cls, slot, hex(nb), want))
    first[cls] = [r[1] & 0x1F for r in runs[0]]
check("trainer: nature = TrainerNatureHash(class, no, species, slot) for 8 trainers, the same on a rematch, 0 EVs, fixed DVs", not bad, bad[:3])
check("trainer: the natures of these teams vary", len({n for v in first.values() for n in v}) >= 4, first)

# a trainer's mon sent out: LoadEnemyMonData takes the stored nature
gx.call("ReadTrainer", on_start=lambda: (gx.w8("wCurOpponent", C("OPP_BROCK")), gx.w8("wTrainerNo", 1), gx.w8("wLinkState", 0)),
        on_return=lambda: gx.w8("wCurOpponent", 0))
snap, r, _ = run("LoadEnemyMonData", [], [("wIsInBattle", 2, 0), ("wWhichPokemon", 1, 0), ("wEnemyMonSpecies2", gx.r8("wEnemyPartySpecies", 1), 0),
                                           ("wEnemyBattleStatus3", 0, 0), ("wCurEnemyLevel", gx.r8("wEnemyMon1Level", 44), 0)],
                 read=("wEnemyMonNature",))
check("trainer battle mon: wEnemyMonNature = the nature stored in its party data, fixed DVs",
      snap["wEnemyMonNature"] == gx.nature_byte(1, "enemy") and snap["DVs"] == (0x98, 0x88), (hex(snap["wEnemyMonNature"]), snap["DVs"]))

# ---------------------------------------------------------------- mirror match
for slot in range(6):
    gx.set_mem(gx.mon_addr(slot) + NAT, MARK | (slot * 4 + 3) % 25)
gx.make_egg(2, cycles=20, species="PIKACHU")
gx.call("ReadTrainer", on_start=lambda: (gx.w8("wCurOpponent", C("OPP_RIVAL1")), gx.w8("wTrainerNo", C("MIRROR_TRAINER_NO")), gx.w8("wLinkState", 0)),
        on_return=lambda: gx.w8("wCurOpponent", 0))
want = [MARK | (s * 4 + 3) % 25 for s in range(6) if s != 2]
got = [nat(gx.nature_byte(i, "enemy")) for i in range(gx.r8("wEnemyPartyCount"))]
check("mirror match: the natures of the player's Pokémon, in order, the egg left out", got == want, (got, want))


# ---------------------------------------------------------------- caught and gifts
def add_party(species, values, in_battle=False, nature=0):
    state = [("wPartyCount", 5, 0), ("wPartySpecies", 0xFF, 5), ("wCurPartySpecies", species, 0), ("wCurEnemyLevel", 5, 0),
             ("wMonDataLocation", 0, 0), ("wIsInBattle", 1 if in_battle else 0, 0)]
    if in_battle:
        state += [("wEnemyMonNature", nature, 0), ("wEnemyMonDVs", 0x5A, 0), ("wEnemyMonDVs", 0xC3, 1), ("wEnemyMonHP", 0, 0),
                  ("wEnemyMonHP", 20, 1), ("wEnemyMonSpecies", species, 0), ("wEnemyMonStatus", 0, 0), ("wEnemyMonLevel", 5, 0)]
        state += [("wEnemyMonMaxHP", 20 + k, k) for k in range(10)]
    with gx.stub("AskName"):  # (the nickname question of a gift or a capture)
        snap, r, _ = run("AddPartyMon", values, state)
    return gx.struct33(5), r


raw, r = add_party(C("PIDGEY"), [1, 2, 3], in_battle=True, nature=MARK | 2 << 5 | 17)
check("caught (AddPartyMon in a wild battle): the nature and slot of the battle, 0 EVs, the battle's DVs, no draw",
      raw[NAT] == MARK | 2 << 5 | 17 and valid(raw) and (raw[27], raw[28]) == (0x5A, 0xC3) and r.used == 0, (hex(raw[NAT]), r.used))
raw, r = add_party(C("PIDGEY"), [0x33, 0x44, 0x1D, 0])
check("gift to the party (DVs, then a nature: 0x1D = 29 -> 4, then slot 1)", raw[NAT] == MARK | 1 << 5 | 4 and valid(raw) and (raw[27], raw[28]) == (0x44, 0x33)
      and r.used == 4,
      (hex(raw[NAT]), r.used))
raw, r = add_party(C("PIDGEY"), [0x33, 0x44, 0xFA, 0xFF, 0x18, 1])
check("gift: a draw of 250 or more is drawn again, then slot 2", raw[NAT] == MARK | 2 << 5 | 24 and r.used == 6, (hex(raw[NAT]), r.used))
raw, r = add_party(C("PIDGEY"), [1, 2, 3], in_battle=True, nature=0x1F)
check("guard: a nature byte that is not a nature (31) is written as nature 0 with the marker", nat(raw[NAT]) == MARK and valid(raw), hex(raw[NAT]))

# the box: SendNewMonToBox (caught with a full party) and _GivePokemon (a gift for a full party)
with gx.stub("AskName"):
    snap, r, _ = run("SendNewMonToBox", [], [("wIsInBattle", 1, 0), ("wEnemyMonNature", MARK | 1 << 5 | 9, 0), ("wEnemyMonDVs", 0x5A, 0), ("wEnemyMonDVs", 0xC3, 1),
                                             ("wEnemyMonLevel", 7, 0), ("wCurEnemyLevel", 7, 0), ("wCurPartySpecies", C("PIDGEY"), 0),
                                             ("wEnemyMonSpecies", C("PIDGEY"), 0), ("wBoxCount", 3, 0)])
raw = gx.struct33(0, "box")
check("caught with a full party (SendNewMonToBox): the battle's nature and slot, 0 EVs, in the first box slot", raw[NAT] == MARK | 1 << 5 | 9 and valid(raw), hex(raw[NAT]))
with gx.stub("AskName"):
    snap, r, _ = run("_GivePokemon", [0x10, 0x20, 0x0B, 1], [("wPartyCount", 6, 0), ("wBoxCount", 4, 0), ("wCurPartySpecies", C("PIDGEY"), 0),
                                                           ("wIsInBattle", 0, 0), ("wCurEnemyLevel", 5, 0)])
raw = gx.struct33(0, "box")
check("gift for a full party (_GivePokemon: the wild path): DVs drawn, then a nature (0x0B = 11), slot 2, a box struct, 0 EVs",
      raw[NAT] == MARK | 2 << 5 | 11 and valid(raw) and r.used == 4 and gx.r8("wBoxCount") == 5, (hex(raw[NAT]), r.used, gx.r8("wBoxCount")))
gx.w8("wPartyCount", 5)
gx.w8("wPartySpecies", 0xFF, 5)

# ---------------------------------------------------------------- eggs
B.clear_slots(gx)
B.put_slot(gx, 1, "PIDGEY", dvs=(0xFF, 0xFF))
B.put_slot(gx, 2, "PIDGEY", dvs=(0x00, 0x00))
B.set_party_size(gx, 5)
regs, r = B.call_forced(gx, "CreateEgg", [0x35, 0x62, 0x0E, 1, 2, 3])
egg = B.party_mon(gx, 5)
check("CreateEgg: a random nature (0x0E = 14), 0 EVs, 3 reserved zeros", nat(egg[NAT]) == MARK | 14 and valid(egg[:33]), (hex(egg[NAT]), egg[17:27].hex()))
gx.w8("wWhichPokemon", 5)
gx.call("HatchMakeMon")
after = B.party_mon(gx, 5)
check("HatchMakeMon: the nature, the EVs and the DVs of the egg are kept", after[17:29] == egg[17:29] and nat(after[NAT]) == MARK | 14, after[17:29].hex())
gx.w8("wBoxCount", 1)  # (the box holds the Pokémon of the gift test)
B.clear_slots(gx)  # (the Day Care test mons are bare structs)
check("every WRAM struct is v4", gx.assert_v4_structs())
gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
