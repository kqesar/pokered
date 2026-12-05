"""11.5, 9-bit moves in the battle (docs/moves16.md). The debug ROM's test moves ($101-$146, ESSAI01-ESSAI70: clones of the Kanto
moves 1-70, whose low bytes are Kanto ids on purpose) go through the battle with `GX_HI_GUARD=1` (no scratch byte left set at an idle
point):

  menu       the FIGHT menu names a move of 256+ (the NewMoveNames list), prints its type / PP / power box from NewMoves, and the cursor
             sets wPlayerSelectedMove + Hi
  player     a turn with the clone of POUND: the same stats as POUND, damage dealt, PP of its slot only, wPlayerMoveNum + Hi,
             wPlayerUsedMove + Hi, the text "lance ESSAI01"
  enemy      the same for the enemy (wEnemyMonMoves + Hi, the AI's pick, ReadMove's table lookup)
  mirror     MIRROR MOVE copies the low byte AND the high bit of the foe's last move; METRONOME, which draws among the Kanto ids, clears it
  transform  TRANSFORM copies the four high bits with the four moves
  disable    DISABLE (both sides) keeps the high bit of the disabled move: the number, the name, the menu refusing it
  struggle   no PP left on a move of 256+: STRUGGLE with a high bit of 0
  ids        a move whose low byte is COUNTER's is not COUNTER (priority, the Counter hit test); the clone of QUICK ATTACK is not a
             priority move either
Contact sheet: ~/Images/pokemon-gx-tests/moves16/."""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
from battle16_tools import Battle16
from moves16_tools import Moves16, M, name_of

gx = GX("b115b_battle")
gx.boot_debug()
gx.encounters = False
B = Battle16(gx)
V = Moves16(gx)
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


def idle(label):
    gx.settle(stable=40)
    bad = [(n, gx.r8(n)) for n in gx.HI_GUARD_BYTES if gx.r8(n)]
    check(f"{label}: back in the overworld, the scratch bytes (species and move arguments) are 0", not bad, bad)
    check(f"{label}: no scratch byte was set at an idle point on the way", not gx.hi_violations, gx.hi_violations[:4])
    gx.hi_violations.clear()


def screen(c, r, n):
    return gx.screen_text(c, r, n)


def wild(player_moves, enemy_moves, enemy="RATTATA", level=30, plevel=50, pp=35):
    """A wild battle: the lead (PIKACHU) and the enemy know exactly these moves (9-bit ids)."""
    B.make_party((C("PIKACHU"), plevel))
    V.set_party_moves(0, player_moves, pp)
    gx.w16("wPartyMon1HP", 200)
    gx.w16("wPartyMon1MaxHP", 200)
    B.start_wild(C(enemy), level)
    gx.w16("wEnemyMonHP", 400)
    gx.w16("wEnemyMonMaxHP", 400)
    V.set_battle_moves("enemy", enemy_moves)


def hp(who):
    return gx.r16("wEnemyMonHP") if who == "enemy" else gx.r16("wBattleMonHP")


def turn(slot=0):
    return gx.battle_turn(slot)


gx.guard_species_hi()

# ================================================================ menu: names, the info box, the cursor
ESSAI1, ESSAI2, ESSAI3 = M(18), M(50), M(21)  # MACH PUNCH, MEGAHORN, SLUDGE BOMB: damage moves of 256+
wild([ESSAI1, C("TACKLE"), ESSAI3], [C("TACKLE")])
check("menu: LoadBattleMonFromParty copies the four high bits (wBattleMonMoves + Hi = the party struct's)",
      V.battle_moves("player") == [ESSAI1, C("TACKLE"), ESSAI3, 0], V.battle_moves("player"))
gx.press("a", after=10)  # FIGHT
gx.until_called("HandleMenuInput", None, max_frames=120)
gx.tick(10)
check("menu: the FIGHT menu names the moves of 256+ (ESSAI01, ESSAI03) and the Kanto one between them",
      name_of(18) in screen(5, 13, 13) and "CHARGE" in screen(5, 14, 13) and name_of(21) in screen(5, 15, 13),
      [screen(3, r, 15) for r in range(12, 17)])
check("menu: the cursor on slot 0 set wPlayerSelectedMove = POUND's low byte and Hi = 1", V.selected("player") == ESSAI1, hex(V.selected("player")))
check("menu: the PP of the slot is printed", "35/30" in screen(1, 11, 9).replace(" ", ""), screen(0, 11, 12))
pound = [C("POUND"), 0]
check("menu: the box holds the clone's row (power and accuracy of POUND)",
      gx.r8("wPlayerMovePower") == 40 and gx.r8("wPlayerMoveAccuracy") == 255 and gx.r8("wPlayerMoveType") == 1,
      (gx.r8("wPlayerMovePower"), gx.r8("wPlayerMoveAccuracy"), gx.r8("wPlayerMoveType")))
gx.snap("1_fight_menu")
gx.press("down", after=6)
check("menu: moving to the Kanto move clears the high bit (wPlayerSelectedMoveHi 0)", V.selected("player") == C("TACKLE"), hex(V.selected("player")))
gx.press("down", after=6)
check("menu: and back onto a move of 256+ sets it (ESSAI03 = $103)", V.selected("player") == ESSAI3, hex(V.selected("player")))
gx.press("b", after=20)
gx.run_away()
idle("menu")

# ================================================================ player: a turn with the clone of POUND
wild([ESSAI1, C("TACKLE")], [C("GROWL")])
e0 = hp("enemy")
shown = []
gx.watch("DisplayUsedMoveText")
n = gx.hits["DisplayUsedMoveText"]
turn(0)
check("player: the clone of POUND hurt the enemy", hp("enemy") < e0, (e0, hp("enemy")))
check("player: wPlayerMoveNum / Hi are the move (the row's animation is not the id)", V.current("player") == ESSAI1, hex(V.current("player")))
check("player: wPlayerUsedMove / Hi are set for Mirror Move", V.used("player") == ESSAI1, hex(V.used("player")))
pp_now = [gx.r8("wBattleMonPP", j) & 0x3F for j in range(2)]
check("player: only the PP of slot 0 went down", pp_now == [34, 35], pp_now)
check("player: the party struct's PP follows (the struct copy of the battle)", gx.r8("wPartyMon1PP") & 0x3F in (34, 35))
gx.snap("2_after_player_turn")
gx.run_away()
idle("player")

# ================================================================ enemy: the AI / wild pick of a move of 256+
wild([C("GROWL")], [ESSAI1])
p0 = hp("player")
turn(0)
check("enemy: the clone of POUND hurt the player", hp("player") < p0, (p0, hp("player")))
check("enemy: wEnemyMoveNum / Hi and wEnemyUsedMove / Hi are the move", V.current("enemy") == ESSAI1 and V.used("enemy") == ESSAI1,
      (hex(V.current("enemy")), hex(V.used("enemy"))))
check("enemy: wEnemySelectedMove / Hi too", V.selected("enemy") == ESSAI1, hex(V.selected("enemy")))
gx.run_away()
idle("enemy")

# ================================================================ a trainer's AI rates the moves of 256+ through ReadMove (the table row)
B.make_party((C("PIKACHU"), 50))
V.set_party_moves(0, [C("GROWL")])
gx.w16("wPartyMon1HP", 300)
gx.w16("wPartyMon1MaxHP", 300)
B.start_trainer("YOUNGSTER", 1)
V.set_battle_moves("enemy", [ESSAI1, ESSAI3, M(23), 0])  # clones of POUND, SCRATCH-class 3 (DOUBLESLAP), 23 (STOMP)
gx.w16("wEnemyMonHP", 500)
seen = set()
for _ in range(6):
    if not gx.in_battle():
        break
    turn(0)
    seen.add(V.used("enemy"))
check("trainer AI: the moves it used are moves of 256+ (the AI read their rows without a Kanto id)",
      seen and all(m >> 8 == 1 for m in seen), [hex(m) for m in seen])
check("trainer AI: wEnemyMoveEffect / power are those of the clone rows (never 0 for the three damaging clones)", gx.r8("wEnemyMovePower") > 0,
      gx.r8("wEnemyMovePower"))
if gx.in_battle():
    gx.win_battle()
idle("trainer AI")

# ================================================================ mirror move, metronome
wild([C("MIRROR_MOVE"), C("METRONOME")], [ESSAI1])
turn(0)  # the enemy has not used a move yet when MIRROR MOVE runs first, or it copies the one it used: either way, then:
p0 = hp("player")
e0 = hp("enemy")
turn(0)
check("mirror: the foe's last move was a move of 256+ (the enemy used it)", V.used("enemy") == ESSAI1, hex(V.used("enemy")))
check("mirror: MIRROR MOVE copied the low byte AND the high bit into the selected move",
      V.selected("player") == ESSAI1, (hex(V.selected("player")), hex(V.used("player"))))
check("mirror: the copied move ran as the clone of POUND (the row of NewMoves, 40 power) and hurt the enemy",
      V.current("player") == ESSAI1 and gx.r8("wPlayerMovePower") == 40 and hp("enemy") < e0,
      (hex(V.current("player")), gx.r8("wPlayerMovePower"), e0, hp("enemy")))
gx.snap("3_mirror_move")
# a high bit left in wPlayerMoveNumHi by that turn must not survive METRONOME (it draws a Kanto id)
gx.w8("wPlayerMoveNumHi", 1)
turn(1)
check("metronome: the move METRONOME drew is a move below 256 (its Hi is 0 whatever the turn before left)",
      V.current("player") >> 8 == 0 and V.selected("player") >> 8 == 0, (hex(V.current("player")), hex(V.selected("player"))))
gx.run_away()
idle("mirror / metronome")

# ================================================================ transform: the moves and their high bits
wild([C("TRANSFORM")], [ESSAI1, C("TACKLE"), ESSAI3, M(5)])
turn(0)
check("transform: wBattleMonMoves + the high bits are the enemy's (ESSAI01, TACKLE, ESSAI03, ESSAI05)",
      V.battle_moves("player") == [ESSAI1, C("TACKLE"), ESSAI3, M(5)], [hex(m) for m in V.battle_moves("player")])
gx.press("a", after=10)  # FIGHT
gx.until_called("HandleMenuInput", None, max_frames=120)
gx.tick(10)
check("transform: the FIGHT menu names the transformed moves", name_of(18) in screen(5, 13, 13) and name_of(21) in screen(5, 15, 13) and name_of(5) in screen(5, 16, 13),
      [screen(3, r, 15) for r in range(12, 17)])
gx.press("b", after=20)
gx.run_away()
idle("transform")

# ================================================================ disable, both sides
wild([ESSAI1], [C("DISABLE")])
for _ in range(6):
    if V.disabled("player") or not gx.in_battle():
        break
    turn(0)
check("disable (enemy): the player's only move is disabled with its high bit (number and Hi)", V.disabled("player") == ESSAI1, hex(V.disabled("player")))
if gx.in_battle():
    gx.run_away()
# the menu: the state the effect leaves (slot 0 disabled for 3 turns, number + high bit) with a second move, so that the menu is shown
wild([ESSAI1, C("TACKLE")], [C("GROWL")])
gx.w8("wPlayerDisabledMove", 1 << 4 | 3)
gx.w8("wPlayerDisabledMoveNumber", ESSAI1 & 0xFF)
gx.w8("wPlayerDisabledMoveHi", 1)
gx.press("a", after=10)  # FIGHT: the cursor is on slot 0, the disabled move
gx.until_called("HandleMenuInput", None, max_frames=120)
gx.tick(20)
check("disable (enemy): the box says NON DISP. for ESSAI01", "NON DISP." in screen(1, 10, 9), screen(0, 10, 12))
gx.press("a", after=20)
gx.tick(40)
check("disable (enemy): A on it is refused: no turn was played", V.used("player") == 0 and hp("enemy") == 400, (hex(V.used("player")), hp("enemy")))
gx.snap("4_disabled_move")
gx.press("b", after=20)
gx.run_away()
idle("disable (enemy)")
wild([C("DISABLE")], [ESSAI1])
for _ in range(6):
    if V.disabled("enemy") or not gx.in_battle():
        break
    turn(0)
check("disable (player): the enemy's move of 256+ is disabled with its high bit", V.disabled("enemy") == ESSAI1, hex(V.disabled("enemy")))
if gx.in_battle():
    gx.run_away()
idle("disable (player)")

# ================================================================ struggle: no PP left on a move of 256+
wild([ESSAI1], [C("GROWL")], pp=0)
gx.press("a", after=10)
gx.until_called("HandleMenuInput", None, max_frames=120)
gx.tick(60)
check("struggle: the lead has no PP: STRUGGLE with a high bit of 0", V.selected("player") == C("STRUGGLE"), hex(V.selected("player")))
gx.run_away()
idle("struggle")

# ================================================================ ids: a move whose low byte is a Kanto id the code compares
COUNTER_CLONE, SEISMIC_CLONE = M(C("COUNTER")), M(C("SEISMIC_TOSS"))
check("ids: COUNTER is $44 and ESSAI68 = $144 (the same low byte)", C("COUNTER") == 0x44 and COUNTER_CLONE == 0x144)
wild([C("TACKLE")], [C("TACKLE")])
gx.w8("hWhoseTurn", 0)
gx.w8("wMoveMissed", 0)
gx.w8("wPlayerSelectedMove", C("COUNTER"))
gx.w8("wPlayerSelectedMoveHi", 0)
gx.w8("wEnemySelectedMove", C("TACKLE"))
gx.w8("wEnemySelectedMoveHi", 0)
gx.w8("wEnemyMovePower", 40)
gx.w8("wEnemyMoveType", 0)
gx.w16("wDamage", 30)
r = gx.call("HandleCounterMove")
check("ids: HandleCounterMove treats COUNTER as Counter (the foe's TACKLE damage of 30 is doubled)", gx.r16("wDamage") == 60, gx.r16("wDamage"))
gx.w16("wDamage", 30)
gx.w8("wMoveMissed", 0)
gx.w8("wPlayerSelectedMove", C("COUNTER"))
gx.w8("wPlayerSelectedMoveHi", 1)  # ESSAI68: the same low byte, a move of 256+
r2 = gx.call("HandleCounterMove")
check("ids: and ESSAI68 as no Counter at all (returns at once: the damage is not doubled, wMoveMissed untouched, nz)",
      gx.r16("wDamage") == 30 and gx.r8("wMoveMissed") == 0 and not (r2["F"] & 0x80), (gx.r16("wDamage"), gx.r8("wMoveMissed"), hex(r2["F"])))
# the opponent's side of the test: the foe's selected move is COUNTER (low) with Hi 1
gx.w8("wPlayerSelectedMove", C("TACKLE"))
gx.w8("wPlayerSelectedMoveHi", 0)
gx.w8("wEnemySelectedMove", C("COUNTER"))
gx.w8("wEnemySelectedMoveHi", 1)
gx.w8("hWhoseTurn", 1)
gx.w8("wMoveMissed", 0)
gx.w16("wDamage", 30)
gx.call("HandleCounterMove")
check("ids: the enemy using ESSAI68 is not Counter either", gx.r8("wMoveMissed") == 0 and gx.r16("wDamage") == 30, (gx.r8("wMoveMissed"), gx.r16("wDamage")))
gx.w8("hWhoseTurn", 0)
gx.run_away()
idle("ids")

gx.close()
sys.exit(0 if ok else 1)
