"""B5.10 Return / Frustration and Transform: a Transformed mon keeps its own happiness, as in
Crystal (docs/happiness.md). Gen 1's Transform copies the target's types, "catch rate" byte
and moves in one block; that byte is the happiness now, so it must not be copied: the player's
transformed mon would use the foe's happiness for Return (and the reverse for the enemy), and a
transformed wild mon caught into a box would carry the player's happiness (SendNewMonToBox
copies the battle struct).

Both sides, by a unit call of TransformEffect_ in a real wild battle (animations off): the
happiness byte, what Transform must still copy (species, types, moves, DVs, PP 5), and the
power of Return / Frustration loaded right after it."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import happiness_tools as H

gx = GX("r4_return_transform")
gx.boot_debug()
gx.encounters = False
check, verdict = H.checker()
C = gx.const
RETURN, FRUSTRATION, TRANSFORM = C("RETURN"), C("FRUSTRATION"), C("TRANSFORM")
TRANSFORMED = C("TRANSFORMED")
ret_power = lambda h: max(1, h * 10 // 25)
fru_power = lambda h: max(1, (255 - h) * 10 // 25)


def need(cond, what):
    if not cond:
        gx.snap("fail")
        gx.close()
        raise SystemExit(f"FAIL {what}")


def battle(species):
    gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
    gx.w8("wCurEnemyLevel", 50)
    gx.w8("wCurOpponent", C(species))
    need(gx.battle_menu(), "no battle")
    gx.set_bit("wOptions", C("BIT_BATTLE_ANIMATION"), True)  # animations off


def struct(prefix):
    return {
        "species": gx.r8(f"w{prefix}MonSpecies"),
        "types": (gx.r8(f"w{prefix}MonType1"), gx.r8(f"w{prefix}MonType2")),
        "happiness": gx.r8(f"w{prefix}MonHappiness"),
        "moves": [gx.r8(f"w{prefix}MonMoves", i) for i in range(4)],
        "dvs": gx.r16(f"w{prefix}MonDVs"),
        "pp": [gx.r8(f"w{prefix}MonPP", i) & 0x3F for i in range(4)],
    }


def power_after(side, move):
    gx.w8("hWhoseTurn", 0 if side == "player" else 1)
    gx.w8("wPlayerSelectedMove" if side == "player" else "wEnemySelectedMove", move)
    gx.call("GetCurrentMove")
    return gx.r8("wPlayerMovePower" if side == "player" else "wEnemyMovePower")


# ---------------------------------------------------------------- the player transforms
gx.caption = "Transform: the player"
battle("SNORLAX")
OWN = 250
gx.w8("wPartyMon1Happiness", OWN, gx.r8("wPlayerMonNumber") * H.PARTY_STRUCT)
gx.w8("wBattleMonHappiness", OWN)
gx.w8("wEnemyMonHappiness", 70)
for i, mv in enumerate((RETURN, FRUSTRATION, C("TACKLE"), C("SURF"))):
    gx.w8("wEnemyMonMoves", mv, i)
gx.w8("wBattleMonMoves", TRANSFORM)
gx.w8("wPlayerMoveNum", TRANSFORM)
foe = struct("Enemy")
gx.w8("hWhoseTurn", 0)
gx.call("TransformEffect_")
me = struct("Battle")
check("player: TRANSFORMED is set", gx.r8("wPlayerBattleStatus3") >> TRANSFORMED & 1)
check("player: species, types, moves and DVs copied from the foe",
      (me["species"], me["types"], me["moves"], me["dvs"]) == (foe["species"], foe["types"], foe["moves"], foe["dvs"]),
      (me, foe))
check("player: every copied move has 5 PP", me["pp"] == [5, 5, 5, 5], me["pp"])
check(f"player: keeps its own happiness {OWN} (not the foe's 70)", me["happiness"] == OWN, me["happiness"])
check("player: the foe is untouched", struct("Enemy") == foe, struct("Enemy"))
p = power_after("player", RETURN)
check(f"player: Return copied by Transform has power {ret_power(OWN)} (own happiness)", p == ret_power(OWN), p)
p = power_after("player", FRUSTRATION)
check(f"player: Frustration copied by Transform has power {fru_power(OWN)}", p == fru_power(OWN), p)
gx.snap("player_transformed")
gx.run_away()
gx.settle()
gx.wait_ready(extra=20)

# ---------------------------------------------------------------- the enemy transforms
gx.caption = "Transform: the enemy"
battle("DITTO")
for own in (0, 255):
    gx.w8("wPartyMon1Happiness", own, gx.r8("wPlayerMonNumber") * H.PARTY_STRUCT)
    gx.w8("wBattleMonHappiness", own)
    gx.w8("wEnemyMonHappiness", 70)
    gx.w8("wEnemyBattleStatus3", gx.r8("wEnemyBattleStatus3") & ~(1 << TRANSFORMED))
    for i, mv in enumerate((RETURN, FRUSTRATION, C("TACKLE"), C("SURF"))):
        gx.w8("wBattleMonMoves", mv, i)
    gx.w8("wEnemyMoveNum", TRANSFORM)
    mine = struct("Battle")
    gx.w8("hWhoseTurn", 1)
    gx.call("TransformEffect_")
    foe = struct("Enemy")
    check(f"enemy (player at {own}): TRANSFORMED is set", gx.r8("wEnemyBattleStatus3") >> TRANSFORMED & 1)
    check(f"enemy (player at {own}): species, types and moves copied",
          (foe["species"], foe["types"], foe["moves"]) == (mine["species"], mine["types"], mine["moves"]), (foe, mine))
    check(f"enemy (player at {own}): keeps its own 70 (a box capture would get it too)", foe["happiness"] == 70, foe["happiness"])
    check(f"enemy (player at {own}): the player's mon is untouched", struct("Battle") == mine, struct("Battle"))
    p = power_after("enemy", RETURN)
    check(f"enemy (player at {own}): Return power {ret_power(70)}", p == ret_power(70), p)
    p = power_after("enemy", FRUSTRATION)
    check(f"enemy (player at {own}): Frustration power {fru_power(70)}", p == fru_power(70), p)
gx.snap("enemy_transformed")
gx.run_away()

gx.close()
ok = verdict()
sys.exit(0 if ok else 1)
