"""11.4 (d), model H: the TM / HM compatibility, the Move Tutors, the Move Reminder and the level-up learnsets of a species of 256 and above
(debug ROM, GX_HI_GUARD=1; the test species $0101-$0103 have the data of BULBASAUR, CHARIZARD and MEWTWO, and the low bytes of RHYDON,
KANGASKHAN and NIDORAN_M, so an access that reads 8 bits gives another answer).

  - CanLearnTM, for every TM and HM move and every test species: the answer of its clone, and not the one of the species its low byte
    names where that differs (the TM case's APTE / PAS APTE, the party menu of a TM, the egg move check use it);
  - the Move Reminder's list (MoveReminderBuildList) for a test species at several levels, against the list computed here from the source's
    learnset and the base moves of the clone, and equal to the clone's own list for the Kanto species;
  - the real Saffron NPCs with $0101 in the party: the Tutor teaches HIDDEN_POWER (a universal move) and refuses MOONBLAST (APTE
    / PAS APTE: the bit of the word's slot), money taken once; the Reminder lists the learnset moves of $0101 and teaches the first;
  - the level-up learnset (LearnMoveFromLevelUp) of the word, its word handed back, and that a Rare Candy teaches the move of the
    word's learnset (it read the Pokédex byte unset until 11.4 d)."""
import os
import sys
import pathlib

os.environ.setdefault("GX_HI_GUARD", "1")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "happiness"))
from harness import GX, REPO
import happiness_tools as H
import evolution_tools as E
from battle16_tools import Battle16
import evolution16_tools as V

gx = GX("b114j_tutor16", feature="species16")
gx.boot_debug()
gx.encounters = False
C = gx.const
YESNO, LIST, PARTY, MOVES = "DisplayTwoOptionMenu", "DisplayListMenuID", "DisplayPartyMenu", "ChooseMoveFromMoveList"
gx.watch(YESNO, LIST, PARTY, MOVES, "HandleMenuInput", "DisplayBattleMenu")
b = Battle16(gx)
ev = V.Evo16(gx, b)
T = [C("TEST_MON_1"), C("TEST_MON_2"), C("TEST_MON_3")]
SRC = [C("BULBASAUR"), C("CHARIZARD"), C("MEWTWO")]
TRUNC = [C("RHYDON"), C("KANGASKHAN"), C("NIDORAN_M")]
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


def rom_bytes(label, off, n):
    bank, addr = gx.sym[label]
    a = addr + off
    return bytes(gx.pb.memory[a + i] if a < 0x4000 else gx.pb.memory[bank, a + i] for i in range(n))


# ---------------------------------------------------------------- TM / HM compatibility, by word
ev.make([("TEST_MON_1", 20)])
tms = [rom_bytes("TechnicalMachines", i, 1)[0] for i in range(C("NUM_TM_HM"))]


def can_learn(word, move):
    gx.w8("wCurPartySpecies", word & 0xFF)
    gx.w8("wCurPartySpeciesHi", word >> 8)
    gx.w8("wMoveNum", move)
    r = gx.call("CanLearnTM")
    gx.w8("wCurPartySpeciesHi", 0)
    return r["C"]


bad, differ = [], 0
for k in range(3):
    for mv in tms:
        mine, clone, trunc = can_learn(T[k], mv), can_learn(SRC[k], mv), can_learn(TRUNC[k], mv)
        if mine != clone:
            bad.append((k, mv, mine, clone))
        differ += mine != trunc
check(f"CanLearnTM: {len(tms)} TM and HM moves, 3 test species: the clone's answer", not bad, bad[:5])
check("CanLearnTM: the species its low byte names would answer differently somewhere (an 8-bit read is seen)", differ > 0, differ)

# ---------------------------------------------------------------- the Move Reminder's list
MAX = 27  # MAX_REMINDER_MOVES (engine/events/move_tutor.asm): the wBuffer list


def base_moves_of(sp):
    return E.base_moves(V.CLONE.get(sp, sp))


def expected_reminder(sp, level, known):
    out = []
    for m in base_moves_of(sp) + [mv for lv, mv in V.learnset(sp) if lv <= level]:
        if m not in known and m not in out and len(out) < MAX:
            out.append(m)
    return out


def reminder(sp, level, moves):
    ev.make([(sp, level)], moves=moves)
    gx.w8("wWhichPokemon", 0)
    gx.w8("wCurPartySpecies", C(sp) & 0xFF)
    gx.w8("wCurPartySpeciesHi", C(sp) >> 8)
    gx.call("MoveReminderBuildList")
    gx.w8("wCurPartySpeciesHi", 0)
    names = {C(m): m for m in {m for _, (_, learn) in E.source_evos().items() for _, m in learn} | {"TACKLE", "GROWL", "SCRATCH", "POUND"}}
    return [names.get(gx.r8("wBuffer", 2 + i), gx.r8("wBuffer", 2 + i)) for i in range(gx.r8("wBuffer", 1))]


for sp, level, moves in (("TEST_MON_1", 20, ("TACKLE",)), ("TEST_MON_1", 35, ("TACKLE", "LEECH_SEED", "VINE_WHIP", "RAZOR_LEAF")),
                         ("TEST_MON_2", 40, ("EMBER",)), ("TEST_MON_3", 70, ("CONFUSION",)), ("TEST_MON_1", 5, ("TACKLE",))):
    got = reminder(sp, level, moves)
    want = expected_reminder(sp, level, list(moves))
    check(f"Move Reminder: {sp} at {level} knowing {list(moves)}: {want}", got == want, got)
for sp, kanto in (("TEST_MON_1", "BULBASAUR"), ("TEST_MON_2", "CHARIZARD"), ("TEST_MON_3", "MEWTWO")):
    check(f"Move Reminder: {sp} lists what {kanto} lists at level 50", reminder(sp, 50, ("TACKLE",)) == reminder(kanto, 50, ("TACKLE",)))

# ---------------------------------------------------------------- the level-up learnset: the word's, handed back
ev.make([("TEST_MON_1", 7)], moves=("TACKLE",))
gx.w8("wCurEnemyLevel", 13)
gx.w8("wMonDataLocation", 0)
gx.w8("wWhichPokemon", 0)
back = {}


def enter():  # the word is set at the entry of the routine and taken back at its return: the guard must not see it in between
    gx.w8("wPokedexNum", T[0] & 0xFF)
    gx.w8("wPokedexNumHi", T[0] >> 8)


def leave():
    back["word"] = (gx.r8("wPokedexNum"), gx.r8("wPokedexNumHi"))
    gx.w8("wPokedexNumHi", 0)


gx.call("LearnMoveFromLevelUp", on_start=enter, on_return=leave)
check("LearnMoveFromLevelUp($0101, level 13): VINE_WHIP (its clone's), not a move of RHYDON", ev.moves(0) == ["TACKLE", "VINE_WHIP"], ev.moves(0))
check("... and the word comes back in wPokedexNum / Hi (the caller clears the high byte)", back.get("word") == (T[0] & 0xFF, T[0] >> 8), back)

# the Rare Candy: level 6 -> 7 teaches LEECH_SEED from the word's learnset (it read an unset byte before)
for sp, level, move in (("TEST_MON_1", 7, "LEECH_SEED"), ("TEST_MON_2", 9, "EMBER"), ("TEST_MON_3", 63, "BARRIER")):
    ev.make([(sp, level - 1)], moves=("TACKLE",))
    gx.set_mem(gx.mon_addr(0) + C("MON_ITEM"), C("EVERSTONE"))  # (the debug chain evolves $0103 from level 20 by its stats)
    E.use_item_on(gx, "RARE_CANDY", 0)
    check(f"Rare Candy: {sp} reaches level {level} and learns {move}", ev.level(0) == level and move in ev.moves(0) and ev.species(0) == sp,
          (ev.species(0), ev.level(0), ev.moves(0)))
    gx.settle(stable=30, button="b")

# ---------------------------------------------------------------- the real NPCs of Saffron (Mr. Psychic's house)
MOVE = {}
for line in open(REPO / "constants/move_constants.asm"):
    import re
    m = re.match(r"\s*const (\w+)\s*; ([0-9a-f]{2})$", line)
    if m:
        MOVE[int(m.group(2), 16)] = m.group(1)


def moves():
    return [MOVE.get(gx.r8("wPartyMon1Moves", i), "-") for i in range(4) if gx.r8("wPartyMon1Moves", i)]


def money():
    return "".join(f"{gx.r8('wPlayerMoney', i):02x}" for i in range(3))


def talk(cell, face):
    gx.walk_to(*cell)
    gx.press(face)
    gx.press("a", after=30)


def wait(label, button="a", blind=False):
    if not gx.until_called(label, button, blind):
        gx.snap("fail")
        raise SystemExit(f"{label} never opened")


def party_pick(slot):
    gx.tick(30)
    gx.menu_select(slot)
    gx.tick(10)
    gx.press("a", after=30)


ev.make([("TEST_MON_1", 20)], moves=("TACKLE",))
gx.w8("wPlayerMoney", 0x02)
gx.w8("wPlayerMoney", 0x00, 1)
gx.w8("wPlayerMoney", 0x00, 2)
gx.fly_to("SAFFRON_CITY")
gx.walk_to(29, 29)
gx.wait_ready(extra=30)
hp_index = C("HIDDEN_POWER") - C("FIRST_TUTOR_MOVE")
mb_index = C("MOONBLAST") - C("FIRST_TUTOR_MOVE")
talk((2, 2), "up")
wait(YESNO)
gx.press("a")
wait(LIST, None)
gx.list_select(hp_index)
gx.tick(20)
gx.press("a")
wait(YESNO)
gx.press("a")
wait(PARTY, None)
before = money()
party_pick(0)
gx.tick(200)
gx.until_called(LIST, "a", max_frames=900)
check("the Tutor: $0101 learns HIDDEN_POWER (a universal move)", "HIDDEN_POWER" in moves(), moves())
check("the Tutor: 3000 yen taken, once", int(before) - int(money()) == 3000, (before, money()))
gx.list_select(mb_index)
gx.press("a")
wait(YESNO)
gx.press("a")
wait(PARTY, None)
before = money()
moves_before = moves()
party_pick(0)
gx.tick(90)
wait(PARTY)
check("the Tutor: $0101 is PAS APTE for MOONBLAST (the bit of the word's slot): nothing learnt, no money taken",
      moves() == moves_before and money() == before, (moves(), before, money()))
wait(LIST, "b", blind=True)
gx.press("b")
gx.settle()

# the Move Reminder (the Saffron house's other man)
talk((1, 4), "left")
wait(YESNO)
gx.press("a")
wait(PARTY, None)
party_pick(0)
wait(LIST, None)
listed = [MOVE.get(gx.r8("wBuffer", 2 + i)) for i in range(gx.r8("wBuffer", 1))]
want = expected_reminder("TEST_MON_1", 20, moves())
check("the Reminder: the list of $0101 at level 20 is its clone's moves up to level 20, minus the known ones", listed == want, (listed, want))
first = listed[0]
gx.press("a")
gx.tick(200)
gx.settle(stable=30, button="a")
check(f"the Reminder: $0101 remembers {first}", first in moves(), (first, moves()))

gx.settle(stable=30, button="b")
gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
