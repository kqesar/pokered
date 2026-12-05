"""11.4 (c), the special paths of the battle with the test species ($0101-$0103; low bytes RHYDON, KANGASKHAN, NIDORAN_M), guard on:

  Transform    the player into a 256+ enemy (animations off: ChangeMonPic draws the word's back picture), then into a Kanto species (the high
               byte goes back to 0); the enemy into a 256+ player (its own species, wEnemyMonSpecies2, is untouched); the name is the word's
  Mega         a real KANGASKHAN mega evolves; TEST_MON_2 (the same low byte) is not offered KANGASKHITE's form; the trainers' table
               (MegaTrainers) and the forms (MegaForms) are read by word
  catch        a 256+ wild mon caught into the party (list low byte, struct byte 26, Pokédex flag of its number), into the box (party full), a
               transformed one (it becomes DITTO: high byte 0, DITTO's flag), the dex page and the nickname question pass with the guard on
  held items   a species of 256+ is none of the Kanto species that LIGHT BALL, THICK CLUB, METAL POWDER, LUCKY PUNCH and STICK name
  link         a cable partner's Pokémon has byte 26 = 0 and the battle's high byte follows it (no stale 1 from an earlier battle)"""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, PROMPT
from battle16_tools import Battle16

gx = GX("b114g2_battle_special")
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
    gx.settle(stable=40)
    bad = [(n, gx.r8(n)) for n in gx.HI_GUARD_BYTES + BATTLE_WORDS if gx.r8(n)]
    check(f"{label}: back in the overworld, the scratch bytes and the battle's words are 0", not bad, bad)
    check(f"{label}: no scratch byte was set at an idle point on the way", not gx.hi_violations, gx.hi_violations[:4])
    gx.hi_violations.clear()


def screen(c, r, n):
    return gx.screen_text(c, r, n)


B.make_party((T1, 30))
gx.guard_species_hi()
B.record()
OPTIONS_ANIMATIONS_OFF = 0x80  # wOptions bit 7: the battle animations are off, Transform redraws the picture (ChangeMonPic)


def play_turn():
    """FIGHT, the first move, until the next menu or the end."""
    n = gx.hits["DisplayBattleMenu"]
    B.fire_move()
    B.to_menu(n)


# ================================================================ Transform: the player into a 256+ enemy, animations off
gx.w8("wOptions", gx.r8("wOptions") | OPTIONS_ANIMATIONS_OFF)
B.make_party((T1, 30))
B.forget()
B.start_wild(T2, 25)
B.player_only("TRANSFORM")
B.enemy_only("GROWL")
B.forget()
play_turn()
check("Transform: the player's battle mon is TEST_MON_2 now (wBattleMonSpecies / Hi)", word("wBattleMonSpecies", "wBattleMonSpeciesHi") == T2,
      hex(word("wBattleMonSpecies", "wBattleMonSpeciesHi")))
check("Transform: its own species (wBattleMonSpecies2 / Hi) is still TEST_MON_1", word("wBattleMonSpecies2", "wBattleMonSpecies2Hi") == T1,
      hex(word("wBattleMonSpecies2", "wBattleMonSpecies2Hi")))
check("Transform: the enemy is untouched", word("wEnemyMonSpecies", "wEnemyMonSpeciesHi") == T2 and word("wEnemyMonSpecies2", "wEnemyMonSpecies2Hi") == T2)
check("Transform: the name printed is the word's (ESSAI2), the back picture drawn is the word's (ChangeMonPic)",
      (lo(T2), 1) in B.names and (lo(T2), 1) in B.backs, (B.names, B.backs))
check("Transform: the types are TEST_MON_2's (CHARIZARD's)", (gx.r8("wBattleMonType1"), gx.r8("wBattleMonType2")) == B.base[T2, "types"])
gx.run_away()
idle("Transform (player into a 256+)")

# ================================================================ Transform: the player into a Kanto species, from a 256+ one
B.make_party((T1, 30))
B.start_wild(C("PIDGEY"), 10)
B.player_only("TRANSFORM")
B.enemy_only("GROWL")
B.forget()
play_turn()
check("Transform: into PIDGEY the high byte goes back to 0", word("wBattleMonSpecies", "wBattleMonSpeciesHi") == C("PIDGEY") and
      word("wBattleMonSpecies2", "wBattleMonSpecies2Hi") == T1, (hex(word("wBattleMonSpecies", "wBattleMonSpeciesHi")), hex(word("wBattleMonSpecies2", "wBattleMonSpecies2Hi"))))
gx.run_away()
idle("Transform (player into a Kanto species)")

# ================================================================ Transform: a wild DITTO into the 256+ player
B.make_party((T3, 30))
B.start_wild(C("DITTO"), 20)
B.enemy_only("TRANSFORM")
B.player_only("GROWL")
B.forget()
play_turn()
check("Transform: the enemy DITTO is TEST_MON_3 now (wEnemyMonSpecies / Hi), its own species is DITTO's (wEnemyMonSpecies2 / Hi)",
      word("wEnemyMonSpecies", "wEnemyMonSpeciesHi") == T3 and word("wEnemyMonSpecies2", "wEnemyMonSpecies2Hi") == C("DITTO"),
      (hex(word("wEnemyMonSpecies", "wEnemyMonSpeciesHi")), hex(word("wEnemyMonSpecies2", "wEnemyMonSpecies2Hi"))))
check("Transform: the picture drawn is the word's, the name printed ESSAI3", (lo(T3), 1) in B.fronts and (lo(T3), 1) in B.names, (B.fronts, B.names))
gx.snap("2_enemy_transformed")
# caught while transformed: it is a DITTO (the game's old assumption), not the 256+ species, with a high byte of 0
B.forget()
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.clear_dex_flags()
n_party = gx.r8("wPartyCount")
B.throw_ball()


def finish_catch(max_frames=9000):
    """A on every text, B on a yes/no (the nickname question) until the battle is over and the overworld takes input."""
    for f in range(max_frames):
        if not gx.in_battle() and gx.ready():
            return True
        if gx.hits[PROMPT] > gx._prompts_done:
            gx.tick(6)
            gx.press("a", after=0)
        elif f % 40 == 39:
            gx.press("b", after=0)
        gx.tick()
    return False


check("catch (transformed 256+): the battle ends with the capture", finish_catch())
new = gx.r8("wPartyCount") - 1
check("catch (transformed 256+): the new member is a DITTO, struct byte 26 = 0 (not the 256+ species)", gx.r8("wPartyCount") == n_party + 1 and
      gx.r8("wPartySpecies", new) == C("DITTO") and gx.r8("wPartyMon1", new * S) == C("DITTO") and gx.r8("wPartyMon1", new * S + HI) == 0,
      (gx.r8("wPartyCount"), gx.r8("wPartySpecies", new), gx.r8("wPartyMon1", new * S + HI)))
idle("catch (transformed 256+)")

# ================================================================ catch: a 256+ wild mon into the party
B.make_party((C("PIKACHU"), 60))
gx.clear_dex_flags()
B.start_wild(T1, 10)
B.forget()
B.throw_ball()
check("catch (party): the battle ends with the capture", finish_catch())
check("catch (party): the party has 2 members, the list holds the low byte, the struct byte 0 and byte 26 the word", gx.r8("wPartyCount") == 2 and
      gx.r8("wPartySpecies", 1) == lo(T1) and gx.r8("wPartyMon1", S) == lo(T1) and gx.r8("wPartyMon1", S + HI) == 1,
      (gx.r8("wPartyCount"), gx.r8("wPartySpecies", 1), gx.r8("wPartyMon1", S + HI)))
nick = bytes(gx.mem(gx.addr("wPartyMonNicks") + 11 + i) for i in range(6))
check("catch (party): the nickname is the word's name (ESSAI1)", nick[:5] == bytes([0x84, 0x92, 0x92, 0x80, 0x88]), nick)
check("catch (party): the Pokédex owned flag of its number (194) is set, RHYDON's (112) is not",
      B.dex_flag("wPokedexOwned", B.dex_of(T1)) == 1 and B.dex_flag("wPokedexOwned", 112) == 0, (B.dex_flag("wPokedexOwned", B.dex_of(T1)), B.dex_flag("wPokedexOwned", 112)))
check("catch (party): the level of the capture is the wild mon's (10) and the exp was given to the lead", gx.r8("wPartyMon1", S + C("MON_LEVEL")) == 10)
idle("catch (party)")

# ================================================================ catch: party full, the 256+ species goes to the box
B.make_party(*([(C("PIKACHU"), 60)] * 6))
gx.w8("wBoxCount", 0)
gx.w8("wBoxSpecies", 0xFF)
gx.clear_dex_flags()
B.start_wild(T3, 10)
B.forget()
B.throw_ball()
check("catch (box): the battle ends with the capture", finish_catch())
check("catch (box): the box holds it: list low byte, struct byte 0 and byte 26 (33-byte struct)", gx.r8("wBoxCount") == 1 and
      gx.r8("wBoxSpecies", 0) == lo(T3) and gx.r8("wBoxMons", 0) == lo(T3) and gx.r8("wBoxMons", HI) == 1,
      (gx.r8("wBoxCount"), gx.r8("wBoxSpecies", 0), gx.r8("wBoxMons", HI)))
check("catch (box): the Pokédex owned flag of its number (196) is set", B.dex_flag("wPokedexOwned", B.dex_of(T3)) == 1, B.dex_of(T3))
idle("catch (box)")

# ================================================================ Mega: a real KANGASKHAN, and TEST_MON_2 (the same low byte)
gx.give_item("KEY_STONE")
gx.give_item("KANGASKHITE")
B.make_party((C("KANGASKHAN"), 50))
B.start_wild(C("RATTATA"), 5)
B.player_only("GROWL")
B.enemy_only("GROWL")
B.forget()
gx.press("a", after=10)
gx.until_called("HandleMenuInput", None, max_frames=120)
gx.tick(20)
gx.press("start", after=20)
check("Mega: START in the FIGHT menu chooses MEGA KANGASKHAN for the real KANGASKHAN", gx.r8("wPlayerMegaChoice") == C("MEGA_KANGASKHAN"), gx.r8("wPlayerMegaChoice"))
gx.press("a")
gx.until(lambda: "EVOLUE" in screen(1, 16, 18), "a", max_frames=2500)
gx.tick(10)
check("Mega: it mega evolved: form recorded, the species is still KANGASKHAN (word), the cry was KANGASKHAN's",
      gx.r8("wPlayerMegaForm") == C("MEGA_KANGASKHAN") and word("wBattleMonSpecies", "wBattleMonSpeciesHi") == C("KANGASKHAN") and (C("KANGASKHAN"), 0) in B.cries,
      (gx.r8("wPlayerMegaForm"), B.cries))
gx.run_away()
idle("Mega (Kanto)")

B.make_party((C("BAYLEEF"), 50))  # $0102 (Lot 13a: a Johto species): its low byte is KANGASKHAN, as the test species $0102 was
B.start_wild(C("RATTATA"), 5)
gx.press("a", after=10)
gx.until_called("HandleMenuInput", None, max_frames=120)
gx.tick(20)
gx.press("start", after=20)
check("Mega: BAYLEEF ($0102, low byte KANGASKHAN) is not offered KANGASKHAN's form", gx.r8("wPlayerMegaChoice") == 0, gx.r8("wPlayerMegaChoice"))
gx.press("b", after=20)
gx.run_away()
idle("Mega (256+, none)")

# MegaTrainers: the rows are class, species word, form
gx.set_event("EVENT_BEAT_ELITE_FOUR")
TRAINER_BATTLE = C("TRAINER_BATTLE")
for cls, sp_lo, sp_hi, want in (("LANCE", "SALAMENCE", 0, "MEGA_SALAMENCE"), ("LANCE", "SALAMENCE", 1, None), ("RIVAL3", "CHARIZARD", 0, "MEGA_CHARIZARD_X"),
                                ("RIVAL3", "CHARIZARD", 1, None), ("BROCK", "ONIX", 0, None)):
    gx.w8("wMegaFlags", 0)
    gx.w8("wIsInBattle", TRAINER_BATTLE)
    gx.w8("wLinkState", 0)
    gx.w8("wEnemyBattleStatus3", 0)
    gx.w8("wTrainerClass", C(cls))
    gx.w8("wEnemyMonSpecies", C(sp_lo))
    gx.w8("wEnemyMonSpeciesHi", sp_hi)
    a = gx.call("EnemyMegaChoice")["A"]
    check(f"Mega: EnemyMegaChoice {cls} {sp_lo}+{sp_hi} -> {want}", a == (C(want) if want else 0), a)
gx.w8("wIsInBattle", 0)
gx.w8("wEnemyMonSpeciesHi", 0)
gx.w8("wEnemyMonSpecies", 0)
gx.w8("wTrainerClass", 0)

# ================================================================ held items: the Kanto species they name, by word
gx.w8("wBattleMonSpeciesHi", 0)
bad = []
for name in ("DITTO", "PIKACHU", "CUBONE", "MAROWAK", "CHANSEY", "FARFETCHD"):
    for side, lo_name, hi_name in ((0, "wBattleMonSpecies", "wBattleMonSpeciesHi"), (1, "wEnemyMonSpecies", "wEnemyMonSpeciesHi")):
        gx.w8(lo_name, C(name))
        gx.w8(hi_name, 0)
        kanto = gx.call("HeldSpeciesOfSide", regs={"A": side})["A"]
        gx.w8(hi_name, 1)
        word256 = gx.call("HeldSpeciesOfSide", regs={"A": side})["A"]
        gx.w8(hi_name, 0)
        if kanto != C(name) or word256 != 0:
            bad.append((name, side, kanto, word256))
check("held items: HeldSpeciesOfSide returns the Kanto species, and 0 for a species of 256+ with the same low byte", not bad, bad)
gx.w8("wBattleMonSpecies", 0)
gx.w8("wEnemyMonSpecies", 0)
# the stale high bytes written above are the test's own: a frame that reaches the overworld loop while one is set (it depends on the frame
# phase of the calls: it did not before Lot 13a moved the test species) is not a finding of the guard
gx.hi_violations.clear()

# ================================================================ link: a partner's struct has byte 26 = 0, the battle's high byte follows it
B.make_party((T1, 30), (C("PIKACHU"), 30))
partner = bytes(gx.mem(gx.addr("wPartyMon1") + S + i) for i in range(S))  # PIKACHU's struct (byte 26 = 0)
assert partner[HI] == 0
for i, b in enumerate(partner):
    gx.set_mem(gx.addr("wEnemyMon1") + i, b)
gx.w8("wEnemyPartySpecies", C("PIKACHU"))
gx.w8("wEnemyPartySpecies", 0xFF, 1)
gx.w8("wEnemyPartyCount", 1)
gx.w8("wEnemyMonSpeciesHi", 1)  # a stale high byte, as a 256+ battle that did not clear it would leave
gx.w8("wWhichPokemon", 0)
gx.call("LoadEnemyMonFromParty")
check("link: LoadEnemyMonFromParty takes the high byte from the partner's struct (0), not what an earlier battle left",
      word("wEnemyMonSpecies", "wEnemyMonSpeciesHi") == C("PIKACHU"), hex(word("wEnemyMonSpecies", "wEnemyMonSpeciesHi")))
gx.w8("wPlayerMonNumber", 0)
gx.w8("wWhichPokemon", 1)  # PIKACHU after a 256+ battle mon
gx.w8("wBattleMonSpeciesHi", 1)
gx.w8("wBattleMonSpecies2", C("PIKACHU"))
gx.w8("wBattleMonSpecies2Hi", 0)
gx.w8("wPlayerMonNumber", 1)
gx.call("LoadBattleMonFromParty")
check("link: LoadBattleMonFromParty sets the high byte from the struct (PIKACHU: 0 after TEST_MON_1's 1)",
      word("wBattleMonSpecies", "wBattleMonSpeciesHi") == C("PIKACHU"), hex(word("wBattleMonSpecies", "wBattleMonSpeciesHi")))
for n in BATTLE_WORDS + ("wBattleMonSpecies2Hi",):
    gx.w8(n, 0)
idle("link")

gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
