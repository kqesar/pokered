"""B7.7: the PIERRE STASE (Everstone), debug ROM, real scripts and CreateEgg (docs/breeding.md "Everstone").

  - the old man of Route 5 gives the stone once: first talk -> in the bag (1) and BIT_BREED_EVERSTONE_GIVEN, a full bag ->
    "trop chargé", nothing given, the bit stays off, then the stone comes with the next talk; never a second one;
  - the keepers' prompt: only with the stone in the bag and held by neither parent (not without the stone, not once a
    slot holds it, whichever keeper), NON leaves the bits alone, OUI sets the keeper's own bit (gentleman 3, old woman 4);
    the withdrawal clears it (both keepers) and nothing else;
  - CreateEgg, thousands of calls with the real `Random`: the egg always has the holder's nature (slot 1, slot 2, a Ditto
    in either slot, the partner of a Ditto), slot 1 wins when both bits are set; without a holder the nature is uniform
    over the 25 (every nature, within 5 sigma); a holder byte that is not a nature (marker missing, 25, bits 5-6) is
    ignored: random, never an invalid byte;
  - the whole flow: the egg given by the old man has the holder's nature in its struct;
  - the save: bits 3-5 in the saved copy and the block checksum right after START > SAVE; a reset without saving brings
    back the saved bits (the withdrawal is undone); CONTINUE keeps them;
  - captures: the prompt and the old man's gift text (and the keeper's answer) in ~/Images/pokemon-gx-tests/everstone/."""
import os, sys, pathlib, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import breeding_tools as B
import daycare_tools as D
import save_tools as S

TMP = pathlib.Path(tempfile.mkdtemp(prefix="b77_", dir=os.environ.get("GX_WORKDIR")))
gx = GX("b77_everstone", video=False, feature="everstone")
gx.boot_debug()
gx.encounters = False
D.watch(gx)
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


NAT = C("MON_NATURE")
EVERSTONE = C("EVERSTONE")
MARK = 0x80
NEW = 5
SLOT_NATURE = 1 + 11 + 11 + NAT     # offset of the nature byte in a 56-byte Day Care slot
male, female = (0xFF, 0xFF), (0x00, 0x00)


def set_nature(who, n):
    if who == 1:
        gx.set_mem(gx.addr("wDayCareInUse") + SLOT_NATURE, n)
    else:
        gx.set_sram(1, gx.addr("sGXDayCare2InUse") + SLOT_NATURE, bytes([n]))


def pair(s1, s2, n1, n2, held, **kw):
    B.clear_slots(gx)
    B.put_slot(gx, 1, s1, dvs=male, otid=0x1111)
    B.put_slot(gx, 2, s2, dvs=female, otid=0x2222)
    set_nature(1, n1)
    set_nature(2, n2)
    B.set_flags(gx, held=held, **kw)


def make_egg():
    B.set_party_size(gx, NEW)
    gx.call("CreateEgg")
    return B.party_mon(gx, NEW)[NAT]


# ---------------------------------------------------------------- CreateEgg: the holder's nature
N = 600
for label, s1, s2, n1, n2, held, want in [
        ("slot 1 holds", "PIDGEOTTO", "PIDGEY", MARK | 3, MARK | 19, 1, MARK | 3),
        ("slot 2 holds", "PIDGEOTTO", "PIDGEY", MARK | 3, MARK | 19, 2, MARK | 19),
        ("slot 1 holds, the mother is in slot 2", "PIDGEY", "PIDGEOTTO", MARK | 24, MARK | 0, 1, MARK | 24),
        ("slot 2 holds nature 0", "PIDGEOTTO", "PIDGEY", MARK | 3, MARK | 0, 2, MARK | 0),
        ("a Ditto in slot 1 holds", "DITTO", "PIDGEY", MARK | 12, MARK | 7, 1, MARK | 12),
        ("a Ditto in slot 2 holds", "PIDGEY", "DITTO", MARK | 7, MARK | 21, 2, MARK | 21),
        ("the partner of a Ditto holds", "DITTO", "PIDGEY", MARK | 12, MARK | 7, 2, MARK | 7),
        # bits 5-6 are not looked at, as in NatureEffectOnStat: the nature is passed on, the stray bits are not
        ("slot 1 holds $a3 (bit 5 set): nature 3, clean byte", "PIDGEOTTO", "PIDGEY", MARK | 0x20 | 3, MARK | 19, 1, MARK | 3),
        ("slot 2 holds $d3 (bit 6 set): nature 19, clean byte", "PIDGEOTTO", "PIDGEY", MARK | 3, MARK | 0x40 | 19, 2, MARK | 19),
        ("both bits set (a damaged byte): slot 1 wins", "PIDGEOTTO", "PIDGEY", MARK | 3, MARK | 19, 3, MARK | 3)]:
    pair(s1, s2, n1, n2, held)
    got = [make_egg() for _ in range(N)]
    check(f"{label}: {N} eggs, always {want & 31} (and the marker)", set(got) == {want}, sorted(set(got)))
check("the parents and the flags are untouched by CreateEgg", B.raw_flags(gx) >> 3 & 3 == 3 and D.slot1(gx)["in_use"] == 1 and D.slot2(gx)["in_use"] == 1)

# no holder: the nature stays a draw of _AddPartyMon, uniform over the 25
pair("PIDGEOTTO", "PIDGEY", MARK | 3, MARK | 19, 0)
M = 5000
got = [make_egg() for _ in range(M)]
counts = [got.count(MARK | n) for n in range(25)]
mean, sd = M / 25, (M * (1 / 25) * (24 / 25)) ** 0.5
check(f"no holder: {M} eggs, every nature 0-24 (marker set, nothing else), counts within 5 sigma of {mean:.0f}",
      sum(counts) == M and all(abs(c - mean) <= 5 * sd for c in counts), (min(counts), max(counts), round(sd, 1)))
for label, byte in (("no marker (3)", 3), ("25", MARK | 25), ("bits 0-4 = 31", MARK | 31), ("$ff", 0xFF), ("0", 0)):
    pair("PIDGEOTTO", "PIDGEY", byte, byte, 1)
    got = [make_egg() for _ in range(200)]
    check(f"a holder byte that is not a nature ({label}): ignored, the egg's own draw (varied, always a valid nature byte)",
          all(MARK <= g < MARK + 25 for g in got) and len(set(got)) > 10, (len(set(got)), sorted(set(got))[:5]))

# ---------------------------------------------------------------- the old man
D.enter(gx)
D.set_money(gx, 99999)
D.go_outside(gx)
B.clear_slots(gx)
B.set_flags(gx, given=False)
n_items0 = gx.r8("wNumBagItems")


def stones():
    return sum(gx.r8("wBagItems", 2 * i + 1) for i in range(gx.r8("wNumBagItems")) if gx.r8("wBagItems", 2 * i) == EVERSTONE)


def talk(answers=(), shots=None, **kw):
    return D.joined(D.converse(gx, "oldman", answers, shots=shots, learn_wait=False, **kw))


for i in range(20 - n_items0):               # a full bag (20 entries)
    gx.give_item("POTION")
check("the bag is full", gx.r8("wNumBagItems") == 20)
t = talk()
check("a full bag: 'trop chargé', no stone, the 'given' bit stays off", "chargé" in t and stones() == 0 and not B.raw_flags(gx) >> 5 & 1, t)
gx.w8("wNumBagItems", n_items0)
gx.w8("wBagItems", 0xFF, 2 * n_items0)
t = talk(shots={"cadeau": "oldman_gift", "reçoit": "oldman_received", "PENSION": "oldman_use"})
check("the next talk: the stone is given (1), the bit is on, and the text names PIERRE STASE and the NATURE",
      stones() == 1 and B.raw_flags(gx) >> 5 & 1 and "PIERRE STASE" in t and "NATURE" in t, t)
check("the bag lost no entry: n + 1", gx.r8("wNumBagItems") == n_items0 + 1)
t = talk()
check("a second talk: no second stone, the usual remark", stones() == 1 and "Ma femme" in t and "cadeau" not in t, t)
gx.w8("wBagItems", 0xFF, 2 * n_items0)       # the stone leaves the bag (a test only: it cannot be tossed)
gx.w8("wNumBagItems", n_items0)
t = talk()
check("the stone gone from the bag (an edit): he does not give another (once and for all)", stones() == 0 and "cadeau" not in t, t)

# a full bag does not hide a waiting egg (B7.7 review I1): the gift is refused, the script goes on with the egg
for i in range(20 - gx.r8("wNumBagItems")):
    gx.give_item("POTION")
pair("PIDGEOTTO", "PIDGEY", MARK | 3, MARK | 19, 0)
B.set_flags(gx, egg=True, compatible=False, steps=0, compat=254, given=False)
B.set_party_size(gx, 5)
t = talk(["yes"])
check("a full bag, an egg waiting, the stone not given: 'trop chargé' then the egg in the same talk",
      "chargé" in t and gx.r8("wNumBagItems") == 20 and stones() == 0 and gx.r8("wPartyCount") == 6
      and gx.r8("wPartySpecies", 5) == C("EGG") and not B.raw_flags(gx) >> 5 & 1 and not B.raw_flags(gx) & 1, t)
gx.w8("wNumBagItems", n_items0)
gx.w8("wBagItems", 0xFF, 2 * n_items0)
pair("PIDGEOTTO", "PIDGEY", MARK | 3, MARK | 19, 0)
B.set_flags(gx, egg=True, compatible=False, steps=0, compat=254, given=False)
B.set_party_size(gx, 5)
t = talk(["yes"], shots={"cadeau": "oldman_gift_egg"})
check("room in the bag, an egg waiting, the stone not given: the stone, then the egg in the same talk",
      stones() == 1 and B.raw_flags(gx) >> 5 & 1 and gx.r8("wPartyCount") == 6 and gx.r8("wPartySpecies", 5) == C("EGG")
      and "PIERRE STASE" in t and "OEUF" in t, t)
gx.w8("wBagItems", 0xFF, 2 * n_items0)
gx.w8("wNumBagItems", n_items0)

# ---------------------------------------------------------------- the keepers
def setup_party():
    """Six plain mons (no HM move): row 2 PIDGEY (male), row 3 PIDGEOTTO (female), natures 3 and 4."""
    B.set_party_size(gx, 6)
    for i in range(6):
        gx.w8("wPartyMon1Moves", C("TACKLE"), i * 44)
        for k in (1, 2, 3):
            gx.w8("wPartyMon1Moves", 0, i * 44 + k)
        gx.w8("wPartyMon1PP", 35, i * 44)
    make_party_mon(2, "PIDGEY", male)
    make_party_mon(3, "PIDGEOTTO", female)


def make_party_mon(i, species, dvs, otid=0x1111):
    gx.w8("wPartySpecies", C(species), i)
    gx.w8("wPartyMon1", C(species), i * 44)
    gx.w8("wPartyMon1DVs", dvs[0], i * 44)
    gx.w8("wPartyMon1DVs", dvs[1], i * 44 + 1)
    gx.w16("wPartyMon1OTID", otid, i * 44)
    gx.w8("wPartyMon1Nature", MARK | (i + 1), i * 44)


ROW = {"PIDGEY": 2, "PIDGEOTTO": 3}


def held():
    return B.raw_flags(gx) >> 3 & 3


def deposit(who, species, *answers, **kw):
    """The keeper `who` is given the mon `species` of a fresh party; `answers`: the answers to the questions after
    the choice of the mon (the PIERRE STASE one)."""
    setup_party()
    return D.joined(D.converse(gx, who, ["yes", ROW[species], *answers], learn_wait=False, **kw))


def withdraw(who):
    B.set_party_size(gx, 5)
    return D.joined(D.converse(gx, who, ["yes"], learn_wait=False))


def asked(t):
    return "PIERRE STASE" in t


D.go_inside(gx)
B.clear_slots(gx)
# no stone in the bag: no prompt
t = deposit("gentleman", "PIDGEY")
check("no stone in the bag: the gentleman keeps the mon without a question, nothing held", D.slot1(gx)["in_use"] == 1 and not asked(t) and held() == 0, t)
withdraw("gentleman")
check("PIDGEY taken back", D.slot1(gx)["in_use"] == 0 and held() == 0)

gx.give_item("EVERSTONE")
check("the stone is in the bag", stones() == 1)
t = deposit("gentleman", "PIDGEY", "no", shots={"Lui faire": "prompt_gentleman"})
check("the stone in the bag, unassigned: the gentleman asks; NON: kept without the stone", asked(t) and D.slot1(gx)["in_use"] == 1 and held() == 0, t)
withdraw("gentleman")
check("taken back, still nothing held", D.slot1(gx)["in_use"] == 0 and held() == 0)

# a bit left on an empty slot (a damaged block, a power cut) is stale: the keeper asks anyway, NON leaves nothing held
B.set_flags(gx, held=1)
t = deposit("gentleman", "PIDGEY", "no")
check("a stale bit on the empty slot 1: the gentleman asks, NON clears it (nothing held, no unasked stone)",
      asked(t) and D.slot1(gx)["in_use"] == 1 and held() == 0, (held(), t))
withdraw("gentleman")
B.set_flags(gx, held=2)
t = deposit("granny", "PIDGEOTTO", "no")
check("a stale bit on the empty slot 2: the old woman asks, NON clears it", asked(t) and D.slot2(gx)["in_use"] == 1 and held() == 0, (held(), t))
withdraw("granny")

t = deposit("gentleman", "PIDGEY", "yes", shots={"Lui faire": "prompt_gentleman2", "NATURE": "answer_gentleman"})
check("OUI: slot 1 holds the stone (bit 3 only), the keeper answers about the NATURE", held() == 1 and "NATURE" in t, (held(), t[-120:]))
nature1 = D.slot1(gx)["raw"][SLOT_NATURE]
check("the Pokémon in slot 1 has its own nature byte (the stone does not touch it)", nature1 == MARK | 3, hex(nature1))

t = deposit("granny", "PIDGEOTTO")
check("the stone is held by slot 1: the old woman asks nothing, her bit stays off", D.slot2(gx)["in_use"] == 1 and not asked(t) and held() == 1, t)
withdraw("granny")
check("PIDGEOTTO taken back from the old woman: the gentleman's bit untouched", D.slot2(gx)["in_use"] == 0 and held() == 1, held())

withdraw("gentleman")
check("the withdrawal at the gentleman clears his bit", D.slot1(gx)["in_use"] == 0 and held() == 0, held())

t = deposit("granny", "PIDGEOTTO", "yes", shots={"Lui faire": "prompt_granny", "NATURE": "answer_granny"})
check("the old woman asks too; OUI: slot 2 holds it (bit 4 only)", asked(t) and D.slot2(gx)["in_use"] == 1 and held() == 2, (held(), t[-100:]))
t = deposit("gentleman", "PIDGEY")
check("slot 2 holds the stone: the gentleman asks nothing, his bit stays off", D.slot1(gx)["in_use"] == 1 and not asked(t) and held() == 2, t)
check("the pair breeds (Pidgey, Pidgeotto): the draw runs", B.flags(gx)[1], B.flags(gx))
withdraw("gentleman")
check("the gentleman's withdrawal does not touch the old woman's bit", D.slot1(gx)["in_use"] == 0 and held() == 2, held())
withdraw("granny")
check("the old woman's withdrawal clears bit 4", D.slot2(gx)["in_use"] == 0 and held() == 0, held())

# ---------------------------------------------------------------- the whole flow: the egg of a pair with a holder
deposit("gentleman", "PIDGEY", "no")
deposit("granny", "PIDGEOTTO", "yes")
check("PIDGEY (slot 1, no stone) and PIDGEOTTO (slot 2, the stone) are kept", D.slot1(gx)["in_use"] == 1 and D.slot2(gx)["in_use"] == 1 and held() == 2, held())
want = D.slot2(gx)["raw"][SLOT_NATURE]
check("the holder's nature byte is PIDGEOTTO's (4)", want == MARK | 4, hex(want))
B.set_flags(gx, egg=True, compatible=False, steps=0, compat=254, held=held())
D.go_outside(gx)
B.set_party_size(gx, 5)
t = talk(["yes"])
egg = B.party_mon(gx, 5)
check("the old man gives the egg: its nature is the holder's (slot 2)", gx.r8("wPartySpecies", 5) == C("EGG") and egg[NAT] == want,
      (hex(egg[NAT]), hex(want), t[-60:]))
check("the pair is still there, the stone still held", D.slot1(gx)["in_use"] == 1 and D.slot2(gx)["in_use"] == 1 and held() == 2)
D.go_inside(gx)

# ---------------------------------------------------------------- the save and the block checksum
def dump():
    return bytes(gx.pb.memory[bank, a] for bank in range(4) for a in range(0xA000, 0xC000))


gx.settle()
check("START > SAVE", gx.save_game())
d = dump()
saved = S.ext_saved(d)
flag_off = gx.addr("sGXBreedFlags") - gx.addr("sGXExtPlay")
check("the saved copy holds bit 4 and the 'given' bit, the block checksum and the main checksum are right",
      saved[flag_off] >> 3 & 7 == 0b110 and S.ext_sum_ok(d) and S.main_sum_ok(d), (hex(saved[flag_off]), S.ext_sum_ok(d)))
sav, rtc = TMP / "a.sav", TMP / "a.rtc"      # the file is loaded by the release ROM (the debug ROM has no title screen)
gx.stop_save(sav, rtc)
gx.close()
gx = GX("b77_everstone_reload", debug=False, sav=sav, rtc=rtc, feature="everstone")
gx.encounters = False
assert gx.continue_game()
gx.settle(stable=20)
D.watch(gx)
check("CONTINUE: the stone is still held by slot 2 and given", held() == 2 and B.raw_flags(gx) >> 5 & 1, hex(B.raw_flags(gx)))
check("CONTINUE: the stone is in the bag (1)", stones() == 1, stones())
check("the game loads in the Day Care room", gx.cur_map() == C("DAYCARE"), gx.cur_map())
withdraw("granny")
check("the old woman gave her Pokémon back: the bit is cleared in the play copy", held() == 0 and D.slot2(gx)["in_use"] == 0, held())
gx.reboot()
assert gx.continue_game()
gx.settle(stable=20)
check("a reset without saving: the saved state is back, the Pokémon in her slot and the bit with it",
      D.slot2(gx)["in_use"] == 1 and held() == 2, (D.slot2(gx)["in_use"], held()))
d = dump()
check("the saved copy and its checksum are as saved", S.ext_saved(d)[flag_off] >> 3 & 7 == 0b110 and S.ext_sum_ok(d))

gx.close()
print("ALL OK" if ok else "FAILURES")
raise SystemExit(0 if ok else 1)
