"""11.4 (c): 16-bit species in the battle (model H, docs/species16.md "11.4 (c)"). The debug ROM's test species ($0101-$0103: clones of
BULBASAUR, CHARIZARD, MEWTWO whose low bytes are RHYDON, KANGASKHAN, NIDORAN_M) go through the battle, with the guard on: no scratch
high byte may be left set at an idle point, and the battle's own words (wBattleMonSpeciesHi, wEnemyMonSpeciesHi,
wEnemyMonSpecies2Hi, wCurOpponentHi) are 0 once the battle is over.

  wild         a wild battle against a 256+ species: its words, name, base data, types, Pokédex seen flag, the enemy HUD
  trainer      the debug YOUNGSTER party (two test species): the send-out of each, cries and pictures, the exp of the first
  player       a 256+ lead: send out, switch to another 256+ member, faint, forced switch
  level-up     a 256+ lead levels up in a battle and learns the move of its own learnset
  exp / EV     exp and EVs from the base data of the defeated 256+ species
(b114g2_battle_special.py: Transform, Mega, catch, held items, link.)"""
import re
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO
import happiness_tools as H
from battle16_tools import Battle16
from evolution_tools import source_evos

gx = GX("b114g_battle")
gx.boot_debug()
gx.encounters = False
B = Battle16(gx)
C, S, HI, T1, T2, T3, lo, word = gx.const, B.S, B.HI, B.T1, B.T2, B.T3, B.lo, B.word
BATTLE_WORDS = ("wBattleMonSpeciesHi", "wEnemyMonSpeciesHi", "wEnemyMonSpecies2Hi", "wCurOpponentHi", "wCapturedMonSpeciesHi")
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


def idle(label):
    """Overworld again: the scratch bytes were 0 at every idle point on the way, and the battle's words are 0."""
    gx.settle(stable=40)
    bad = [(n, gx.r8(n)) for n in gx.HI_GUARD_BYTES + BATTLE_WORDS if gx.r8(n)]
    check(f"{label}: back in the overworld, the scratch bytes and the battle's words are 0", not bad, bad)
    check(f"{label}: no scratch byte was set at an idle point on the way", not gx.hi_violations, gx.hi_violations[:4])
    gx.hi_violations.clear()


def screen(c, r, n):
    return gx.screen_text(c, r, n)


# ================================================================ wild: a 256+ species
B.make_party((C("PIKACHU"), 60))
gx.guard_species_hi()
B.record()
B.start_wild(T2, 25)
check("wild: wEnemyMonSpecies / Hi and wEnemyMonSpecies2 / Hi are the word of TEST_MON_2",
      word("wEnemyMonSpecies", "wEnemyMonSpeciesHi") == T2 and word("wEnemyMonSpecies2", "wEnemyMonSpecies2Hi") == T2,
      (hex(word("wEnemyMonSpecies", "wEnemyMonSpeciesHi")), hex(word("wEnemyMonSpecies2", "wEnemyMonSpecies2Hi"))))
check("wild: the opponent's word is still there during the battle (wCurOpponentHi)", gx.r8("wCurOpponentHi") == 1)
check("wild: the enemy HUD names it ESSAI2", "ESSAI2" in screen(1, 0, 10), screen(0, 0, 20))
check("wild: its types are CHARIZARD's (the header of the word, not RHYDON's)",
      (gx.r8("wEnemyMonType1"), gx.r8("wEnemyMonType2")) == B.base[T2, "types"], (gx.r8("wEnemyMonType1"), gx.r8("wEnemyMonType2")))
check("wild: its base stats and base exp are the clone's",
      [gx.r8("wEnemyMonBaseStats", i) for i in range(5)] == B.base[T2] and gx.r8("wEnemyMonBaseExp") == B.base[T2, "exp"],
      ([gx.r8("wEnemyMonBaseStats", i) for i in range(5)], gx.r8("wEnemyMonBaseExp")))
check("wild: the Pokédex seen flag of its number (195) is set", B.dex_flag("wPokedexSeen", B.dex_of(T2)) == 1, B.dex_of(T2))
check("wild: its cry and picture are the word's, never RHYDON's or KANGASKHAN's",
      (lo(T2), 1) in B.cries and (lo(T2), 1) in B.fronts and (lo(T2), 0) not in B.cries, (B.cries, B.fronts))
gx.snap("1_wild_test_species")
gx.run_away()
idle("wild")

# ================================================================ trainer: the debug YOUNGSTER party, two test species
parties = (REPO / "data/trainers/parties.asm").read_text()
youngsters = parties.split("YoungsterData:")[1].split("IF DEF(_DEBUG)")[0]
n_youngster = len(re.findall(r"^\s+(?:party_flat|trainer_party)\b", youngsters, re.M))
B.make_party((C("PIKACHU"), 60))
B.forget()
B.start_trainer("YOUNGSTER", n_youngster + 1)
check("trainer: the party is two Pokémon, the list holds the low bytes", gx.r8("wEnemyPartyCount") == 2 and
      [gx.r8("wEnemyPartySpecies", i) for i in (0, 1)] == [lo(T1), lo(T2)], [gx.r8("wEnemyPartySpecies", i) for i in (0, 1, 2)])
check("trainer: struct byte 26 of each is the high byte (ReadTrainer -> AddPartyMon)",
      [gx.r8("wEnemyMon1", HI + i * S) for i in (0, 1)] == [1, 1])
check("trainer: the first one is out as the word of TEST_MON_1 in all four bytes",
      word("wEnemyMonSpecies", "wEnemyMonSpeciesHi") == T1 and word("wEnemyMonSpecies2", "wEnemyMonSpecies2Hi") == T1,
      (hex(word("wEnemyMonSpecies", "wEnemyMonSpeciesHi")), hex(word("wEnemyMonSpecies2", "wEnemyMonSpecies2Hi"))))
check("trainer: its cry and picture are the word's, never RHYDON's", (lo(T1), 1) in B.cries and (lo(T1), 1) in B.fronts and
      (C("RHYDON"), 0) not in B.cries and (C("RHYDON"), 0) not in B.fronts, (B.cries, B.fronts))
check("trainer: the HUD names it ESSAI1 and its types are BULBASAUR's", "ESSAI1" in screen(1, 0, 10) and
      (gx.r8("wEnemyMonType1"), gx.r8("wEnemyMonType2")) == B.base[T1, "types"], screen(0, 0, 20))
# the first has 1 HP left: the player's move faints it, then the second is sent out
B.forget()
gx.w16("wEnemyMonHP", 1)
gx.w16("wEnemyMon1HP", 1)
B.enemy_only("GROWL")
exp0 = B.exp_of()
gx.set_bit("wOptions", C("BIT_BATTLE_SHIFT"), True)  # SET style: no "will you switch?" question between two enemy mons
n = gx.hits["DisplayBattleMenu"]
B.fire_move()
sent = gx.until(lambda: gx.hits["DisplayBattleMenu"] > n or not gx.in_battle(), "a", max_frames=6000)
gx.until_called("HandleMenuInput", None, max_frames=300)
gx.tick(10)
check("trainer: after the first faints, the second is sent out: its word in all four bytes", sent and
      word("wEnemyMonSpecies", "wEnemyMonSpeciesHi") == T2 and word("wEnemyMonSpecies2", "wEnemyMonSpecies2Hi") == T2,
      (sent, hex(word("wEnemyMonSpecies", "wEnemyMonSpeciesHi")), hex(word("wEnemyMonSpecies2", "wEnemyMonSpecies2Hi"))))
check("trainer: its name, cry and picture are the word's, its types CHARIZARD's", (lo(T2), 1) in B.names and (lo(T2), 1) in B.cries and
      (lo(T2), 1) in B.fronts and (gx.r8("wEnemyMonType1"), gx.r8("wEnemyMonType2")) == B.base[T2, "types"], (B.names[-6:], B.cries, B.fronts))
gained = B.exp_of() - exp0
want = B.base[T1, "exp"] * 30 // 7
want += want // 2  # a trainer's Pokémon: 1.5x
check("trainer: the exp of the first one comes from TEST_MON_1's base exp (BULBASAUR's), with the trainer's 1.5", gained == want, (gained, want))
# the second falls too: the battle ends, every word is 0
gx.w16("wEnemyMonHP", 1)
gx.w16("wEnemyMon1HP", 1, S)
B.fire_move()
B.mash(lambda: not gx.in_battle(), presses=300)
idle("trainer")

# ================================================================ player: a 256+ lead, a switch, a faint and the forced switch
learn_rhydon = dict(source_evos()["RHYDON"][1])
check("player: the test means something: RHYDON (the low byte of TEST_MON_1) learns no LEECH_SEED at 7", learn_rhydon.get(7) != "LEECH_SEED", learn_rhydon.get(7))
B.make_party((T1, 30), (T2, 30))
B.forget()
B.start_wild(C("RATTATA"), 5)
check("player: the lead is sent out as TEST_MON_1 (wBattleMonSpecies / Hi, wBattleMonSpecies2 / Hi)",
      word("wBattleMonSpecies", "wBattleMonSpeciesHi") == T1 and word("wBattleMonSpecies2", "wBattleMonSpecies2Hi") == T1,
      (hex(word("wBattleMonSpecies", "wBattleMonSpeciesHi")), hex(word("wBattleMonSpecies2", "wBattleMonSpecies2Hi"))))
check("player: its cry and back picture are the word's, the HUD names it ESSAI1",
      (lo(T1), 1) in B.cries and (lo(T1), 1) in B.backs and "ESSAI1" in screen(10, 7, 10), (B.cries, B.backs, screen(9, 7, 11)))
gx.w8("wWhichPokemon", 0)
gx.w8("wMonDataLocation", 0)
gx.call("LoadMonData")
gx.call("CalcLoadedMonSpDef")  # the status screen's route (11.4 b), through the struct's byte 26
check("player: its Sp. Def in battle (LoadBattleMonSpDef) is the one the status screen computes for the word",
      gx.r16("wPlayerMonUnmodifiedSpDef") == gx.r16("wLoadedMonSpDef") > 0, (gx.r16("wPlayerMonUnmodifiedSpDef"), gx.r16("wLoadedMonSpDef")))
B.enemy_only("TACKLE")
B.forget()
B.switch_to(1)
check("player: after the switch the battle mon is TEST_MON_2 in the four bytes", gx.r8("wPlayerMonNumber") == 1 and
      word("wBattleMonSpecies", "wBattleMonSpeciesHi") == T2 and word("wBattleMonSpecies2", "wBattleMonSpecies2Hi") == T2,
      (gx.r8("wPlayerMonNumber"), hex(word("wBattleMonSpecies", "wBattleMonSpeciesHi"))))
check("player: its cry and back picture are the word's, its types CHARIZARD's", (lo(T2), 1) in B.cries and (lo(T2), 1) in B.backs and
      (gx.r8("wBattleMonType1"), gx.r8("wBattleMonType2")) == B.base[T2, "types"], (B.cries, B.backs))
B.forget()
B.player_only("GROWL")  # the Rattata survives; its TACKLE takes the last HP (it may miss: again)
fainted = False
for attempt in range(6):
    gx.w16("wBattleMonHP", 1)
    gx.w16("wPartyMon1HP", 1, S)
    n_menu = gx.hits["DisplayBattleMenu"]
    B.fire_move()
    gx.until(lambda: gx.hits["DisplayBattleMenu"] > n_menu or gx.on_screen("Appeler un autre"), "a", max_frames=3000)
    if gx.on_screen("Appeler un autre"):  # "use the next POKéMON?": OUI, the party menu (the cursor starts on the fainted TEST_MON_2), up, A
        gx.press("a", after=40)
        gx.until_called("HandleMenuInput", None, max_frames=300)
        gx.tick(20)
        gx.press("up", after=20)
        n_menu = gx.hits["DisplayBattleMenu"]
        gx.press("a", after=30)
        fainted = True
        break
    gx.until_called("HandleMenuInput", None, max_frames=300)
    gx.tick(10)
B.to_menu(n_menu)
gx.tick(10)
check("player: TEST_MON_2 faints (its cry is the word's), the forced switch brings TEST_MON_1 back", fainted and (lo(T2), 1) in B.cries and
      word("wBattleMonSpecies", "wBattleMonSpeciesHi") == T1 and word("wBattleMonSpecies2", "wBattleMonSpecies2Hi") == T1,
      (fainted, B.cries, gx.r8("wPlayerMonNumber"), hex(word("wBattleMonSpecies", "wBattleMonSpeciesHi"))))
gx.run_away()
idle("player")

# ================================================================ a level-up that teaches a move, exp from the base exp
B.make_party((T1, 6), (C("PIKACHU"), 50))
check("level-up: the clone's growth rate is medium slow", B.base[T1, "growth"] == "GROWTH_MEDIUM_SLOW", B.base[T1, "growth"])
exp7 = H.exp_for(7, "medium_slow")
H.set_exp(gx, 0, exp7 - 1)
B.forget()
B.start_wild(C("RATTATA"), 5)
rattata_exp = int(re.search(r"db (\d+) ; base exp", (REPO / "data/pokemon/base_stats/rattata.asm").read_text()).group(1))
gx.w16("wEnemyMonHP", 1)
B.enemy_only("GROWL")
B.fire_move()
B.mash(lambda: not gx.in_battle(), presses=400)
lead = lambda k: gx.r8("wPartyMon1", k)
moves = [lead(C("MON_MOVES") + k) for k in range(4)]
check("level-up: TEST_MON_1 is level 7 and learnt LEECH_SEED (the learnset of the word, not RHYDON's)",
      lead(C("MON_LEVEL")) == 7 and C("LEECH_SEED") in moves, (lead(C("MON_LEVEL")), moves))
check("level-up: the exp gained is the enemy's base exp x level / 7", B.exp_of() - (exp7 - 1) == rattata_exp * 5 // 7, (B.exp_of() - exp7 + 1, rattata_exp * 5 // 7))
check("level-up: struct bytes 0 and 26 are still the word", lead(0) == lo(T1) and lead(HI) == 1, (lead(0), lead(HI)))
idle("level-up")

# ================================================================ exp and EV yield of a 256+ species (TEST_MON_3: MEWTWO's, 3 SpA; NIDORAN_M's would be 1 Atk)
B.make_party((C("PIKACHU"), 50))
gx.set_evs(0, [0] * 6)
exp0 = B.exp_of()
B.start_wild(T3, 20)
B.enemy_only("GROWL")
gx.w16("wEnemyMonHP", 1)
B.fire_move()
B.mash(lambda: not gx.in_battle(), presses=300)
check("exp / EV: the exp is TEST_MON_3's base exp x level / 7", B.exp_of() - exp0 == B.base[T3, "exp"] * 20 // 7, (B.exp_of() - exp0, B.base[T3, "exp"] * 20 // 7))
check("exp / EV: the EVs are TEST_MON_3's yield (3 SpA), not NIDORAN_M's (1 Atk)", gx.evs(0) == [0, 0, 0, 0, 3, 0], gx.evs(0))
idle("exp / EV")

gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
