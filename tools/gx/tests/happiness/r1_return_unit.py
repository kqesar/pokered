"""B5.10 Return / Frustration, unit level: the data of the two moves, the power routine
for every happiness value (0-255, both sides), the move loaders (GetCurrentMove,
ReloadMoveData: Mirror Move and Metronome), the damage maths against an independent
copy of the formula, and the physical split (GEN 1 and MODERN rules).

The expected power is Crystal's (happiness * 10 / 25, 255 - happiness for Frustration)
with one change: never below 1 (Crystal deals no damage at 0 / 255, a documented bug)."""
import re
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO
import happiness_tools as H

gx = GX("r1_return_unit")
gx.boot_debug()
check, verdict = H.checker()
C = gx.const
RETURN, FRUSTRATION = C("RETURN"), C("FRUSTRATION")
TACKLE, ZEN, NUM_ATTACKS = C("TACKLE"), C("ZEN_HEADBUTT"), C("NUM_ATTACKS")


def ret_power(h):
    return max(1, h * 10 // 25)


def fru_power(h):
    return max(1, (255 - h) * 10 // 25)


def damage(level, power, atk, dfn):
    """Gen 1 neutral damage before the random factor (the engine's CalculateDamage)."""
    return min((2 * level // 5 + 2) * power * atk // dfn // 50, 997) + 2


# ---------------------------------------------------------------- the data
check("IDs follow ZEN HEADBUTT (Hidden Power, B8.3, comes after)", (ZEN, RETURN, FRUSTRATION, NUM_ATTACKS) == (0xBD, 0xBE, 0xBF, 0xC5),  # B9.12: HIDDEN_POWER $C0, then 5 moves
      (ZEN, RETURN, FRUSTRATION, NUM_ATTACKS))
bank, base = gx.sym["Moves"]
for name, mid in (("RETURN", RETURN), ("FRUSTRATION", FRUSTRATION)):
    d = [gx.pb.memory[bank, base + (mid - 1) * 6 + i] for i in range(6)]
    check(f"{name}: animation = move id", d[0] == mid, d[0])
    check(f"{name}: no additional effect", d[1] == C("NO_ADDITIONAL_EFFECT"), d[1])
    check(f"{name}: table power 1 (variable)", d[2] == 1, d[2])
    check(f"{name}: Normal type", d[3] == C("NORMAL"), d[3])
    check(f"{name}: accuracy 100 %", d[4] == 255, d[4])
    check(f"{name}: PP 20", d[5] == 20, d[5])
gx.screen_text(0, 0)  # builds the charmap


def move_name(mid):
    b, a = gx.sym["MoveNames"]
    i = 0
    for _ in range(mid - 1):
        while gx.pb.memory[b, a + i] != 0x50:
            i += 1
        i += 1
    out = ""
    while gx.pb.memory[b, a + i] != 0x50:
        out += gx._chars.get(gx.pb.memory[b, a + i], "?")
        i += 1
    return out


check("French name RETOUR", move_name(RETURN) == "RETOUR", move_name(RETURN))
check("French name FRUSTRATION", move_name(FRUSTRATION) == "FRUSTRATION", move_name(FRUSTRATION))
check("the name before is ZEN HEADBUTT's French name", move_name(ZEN) == "PSYKOUD'BOUL", move_name(ZEN))
check("move names fit the list (<= 12)", len(move_name(RETURN)) <= 12 and len(move_name(FRUSTRATION)) <= 12)

# animation and sound tables carry both entries (assert_table_length checks the sizes at build)
abank, aaddr = gx.sym["AttackAnimationPointers"]
anim = lambda mid: gx.pb.memory[abank, aaddr + (mid - 1) * 2] | gx.pb.memory[abank, aaddr + (mid - 1) * 2 + 1] << 8
check("Return animation = Tackle's", anim(RETURN) == anim(TACKLE), hex(anim(RETURN)))
check("Frustration animation = Thrash's", anim(FRUSTRATION) == anim(C("THRASH")), hex(anim(FRUSTRATION)))

# special-split flag bits: both physical
sbank, saddr = gx.sym["SpecialMoveFlags"]
for name, mid in (("RETURN", RETURN), ("FRUSTRATION", FRUSTRATION)):
    bit = gx.pb.memory[sbank, saddr + (mid - 1) // 8] >> ((mid - 1) % 8) & 1
    check(f"{name}: physical in the split table", bit == 0, bit)
check("the flag table still holds NUM_ATTACKS bits",
      gx.addr("SpecialMoveFlags") != 0 and (NUM_ATTACKS + 7) // 8 == 25)  # 24 until B9.12

# ---------------------------------------------------------------- the power routine
gx.w8("hWhoseTurn", 0)


def run_power(move, happiness, enemy, start=77):
    """SetHappinessMovePower for the player (battle mon) or the enemy; returns
    (own power byte, other side's power byte)."""
    gx.w8("wPlayerMovePower", start)
    gx.w8("wEnemyMovePower", start)
    gx.w8("wBattleMonHappiness", 11 if enemy else happiness)
    gx.w8("wEnemyMonHappiness", happiness if enemy else 222)
    gx.w8("wPlayerMoveNum", 0 if enemy else move)
    gx.w8("wEnemyMoveNum", move if enemy else 0)
    gx.w8("hWhoseTurn", 1 if enemy else 0)
    gx.call("SetHappinessMovePower")
    own, other = ("wEnemyMovePower", "wPlayerMovePower") if enemy else ("wPlayerMovePower", "wEnemyMovePower")
    return gx.r8(own), gx.r8(other)


bad = []
for enemy in (False, True):
    for move, f in ((RETURN, ret_power), (FRUSTRATION, fru_power)):
        for h in range(256):
            own, other = run_power(move, h, enemy)
            if own != f(h) or other != 77:
                bad.append((enemy, move, h, own, other))
check("every happiness 0-255, both moves, both sides: Crystal's power, other side untouched",
      not bad, bad[:5] or "2048 calls")

for enemy in (False, True):
    side = "enemy" if enemy else "player"
    got = [run_power(RETURN, h, enemy)[0] for h in (0, 70, 255)]
    check(f"{side}: Return at 0 / 70 / 255 = 1 / 28 / 102", got == [1, 28, 102], got)
    got = [run_power(FRUSTRATION, h, enemy)[0] for h in (0, 70, 255)]
    check(f"{side}: Frustration at 0 / 70 / 255 = 102 / 74 / 1", got == [102, 74, 1], got)
    check(f"{side}: minimum power 1 (Return 0-4, Frustration 251-255)",
          all(run_power(RETURN, h, enemy)[0] == 1 for h in range(0, 5)) and
          all(run_power(FRUSTRATION, h, enemy)[0] == 1 for h in range(251, 256)))
    check(f"{side}: first steps (Return at 5 = 2, at 12 = 4, at 13 = 5)",
          [run_power(RETURN, h, enemy)[0] for h in (5, 12, 13)] == [2, 4, 5])

# other moves keep the power of their data; so do the IDs around the two
for move in (TACKLE, C("SURF"), ZEN, 0, 1, 0xC1, 0xFF, C("STRUGGLE"), C("METRONOME")):
    check(f"move ${move:02x} keeps its power", run_power(move, 200, False)[0] == 77 and run_power(move, 200, True)[0] == 77)

# ---------------------------------------------------------------- the loaders
# GetCurrentMove: the whole move data lands in the right side, from the right happiness
for happiness, rp, fp in ((0, 1, 102), (70, 28, 74), (255, 102, 1)):
    gx.w8("wBattleMonHappiness", happiness)
    gx.w8("wEnemyMonHappiness", 255 - happiness)  # the other side differs: must be ignored
    gx.w8("hWhoseTurn", 0)
    gx.w8("wPlayerSelectedMove", RETURN)
    gx.call("GetCurrentMove")
    check(f"GetCurrentMove player Return at {happiness}: power {rp}", gx.r8("wPlayerMovePower") == rp, gx.r8("wPlayerMovePower"))
    gx.w8("wPlayerSelectedMove", FRUSTRATION)
    gx.call("GetCurrentMove")
    check(f"GetCurrentMove player Frustration at {happiness}: power {fp}", gx.r8("wPlayerMovePower") == fp, gx.r8("wPlayerMovePower"))
    gx.w8("hWhoseTurn", 1)
    gx.w8("wEnemySelectedMove", RETURN)
    gx.call("GetCurrentMove")
    rp_e = ret_power(255 - happiness)
    check(f"GetCurrentMove enemy Return at {255 - happiness}: power {rp_e}", gx.r8("wEnemyMovePower") == rp_e, gx.r8("wEnemyMovePower"))
gx.w8("hWhoseTurn", 0)
gx.w8("wBattleMonHappiness", 70)
gx.w8("wPlayerSelectedMove", RETURN)
gx.call("GetCurrentMove")
move_data = [gx.r8("wPlayerMoveNum", i) for i in range(6)]
check("GetCurrentMove: the rest of the move is the table's", move_data == [RETURN, C("NO_ADDITIONAL_EFFECT"), 28, C("NORMAL"), 255, 20], move_data)
name_buf = "".join(gx._chars.get(gx.r8("wStringBuffer", i), "?") for i in range(7))
check("GetCurrentMove: the name is RETOUR", name_buf.startswith("RETOUR"), name_buf)
gx.w8("wPlayerSelectedMove", TACKLE)
gx.call("GetCurrentMove")
check("GetCurrentMove: Tackle stays 40", gx.r8("wPlayerMovePower") == 40, gx.r8("wPlayerMovePower"))

# ReloadMoveData (Mirror Move, Metronome): A = move, DE = the side's move buffer
for happiness in (0, 70, 255):
    gx.w8("hWhoseTurn", 0)
    gx.w8("wBattleMonHappiness", happiness)
    gx.w8("wPlayerMonNumber", 0)
    gx.call("ReloadMoveData", {"A": RETURN, "D": gx.addr("wPlayerMoveNum") >> 8, "E": gx.addr("wPlayerMoveNum") & 0xFF})
    check(f"ReloadMoveData player Return at {happiness}", gx.r8("wPlayerMovePower") == ret_power(happiness) and
          gx.r8("wPlayerMoveNum") == RETURN, gx.r8("wPlayerMovePower"))
    gx.w8("hWhoseTurn", 1)
    gx.w8("wEnemyMonHappiness", happiness)
    gx.w8("wEnemyMonPartyPos", 0)
    gx.call("ReloadMoveData", {"A": FRUSTRATION, "D": gx.addr("wEnemyMoveNum") >> 8, "E": gx.addr("wEnemyMoveNum") & 0xFF})
    check(f"ReloadMoveData enemy Frustration at {happiness}", gx.r8("wEnemyMovePower") == fru_power(happiness) and
          gx.r8("wEnemyMoveNum") == FRUSTRATION, gx.r8("wEnemyMovePower"))
gx.w8("hWhoseTurn", 0)

# ---------------------------------------------------------------- damage maths
# Neutral Normal-vs-Normal setup: no STAB, no Reflect, no critical hit; stats under 256 so no scaling.
gx.w8("wBattleMonLevel", 50)
gx.w16("wBattleMonAttack", 120)
gx.w16("wBattleMonDefense", 90)
gx.w8("wEnemyMonLevel", 40)
gx.w16("wEnemyMonAttack", 110)
gx.w16("wEnemyMonDefense", 100)
gx.w8("wBattleMonType1", C("PSYCHIC_TYPE"))
gx.w8("wBattleMonType2", C("PSYCHIC_TYPE"))
gx.w8("wEnemyBattleStatus3", 0)
gx.w8("wPlayerBattleStatus3", 0)
gx.w8("wCriticalHitOrOHKO", 0)
GEN1 = C("BIT_GEN1_BATTLE_RULES")


def run_damage(side, move, happiness):
    """GetCurrentMove + GetDamageVarsFor<side>Attack + CalculateDamage; returns wDamage."""
    enemy = side == "enemy"
    gx.w8("hWhoseTurn", 1 if enemy else 0)
    gx.w8("wBattleMonHappiness", happiness if not enemy else 70)
    gx.w8("wEnemyMonHappiness", happiness if enemy else 70)
    gx.w8("wEnemySelectedMove" if enemy else "wPlayerSelectedMove", move)
    gx.call("GetCurrentMove")
    r = gx.call("GetDamageVarsForEnemyAttack" if enemy else "GetDamageVarsForPlayerAttack")
    gx.call("CalculateDamage", {k: r[k] for k in "BCDE"})
    return gx.r16("wDamage"), r["D"]


for rules, label in ((0, "MODERN"), (1, "GEN 1")):
    gx.set_bit("wOptions2", GEN1, bool(rules))
    # control: Tackle (power 40) validates the independent formula
    for side, L, A, D in (("player", 50, 120, 100), ("enemy", 40, 110, 90)):
        got, _ = run_damage(side, TACKLE, 70)
        check(f"{label} {side}: control Tackle = formula", got == damage(L, 40, A, D), (got, damage(L, 40, A, D)))
        for happiness in (0, 70, 255):
            for move, f in ((RETURN, ret_power), (FRUSTRATION, fru_power)):
                got, power_in_d = run_damage(side, move, happiness)
                want = damage(L, f(happiness), A, D)
                check(f"{label} {side} {'Return' if move == RETURN else 'Frustration'} at {happiness}: power {f(happiness)}, damage {want}",
                      got == want and power_in_d == f(happiness), (got, power_in_d))
    # both moves are physical (Normal type, physical in the table): the attack stat is used, not Special
    gx.w16("wBattleMonSpecial", 250)
    gx.w16("wEnemyMonSpecial", 250)
    gx.w16("wEnemyMonSpDef", 250)
    gx.w16("wBattleMonSpDef", 250)
    got, _ = run_damage("player", RETURN, 255)
    check(f"{label}: Return uses Attack / Defense (specials set to 250 change nothing)", got == damage(50, 102, 120, 100), got)
    gx.w16("wBattleMonSpecial", 0)
    gx.w16("wEnemyMonSpecial", 0)
    gx.w16("wBattleMonSpDef", 0)
    gx.w16("wEnemyMonSpDef", 0)

# IsSpecialAttack: carry set = special
for rules, label in ((0, "MODERN"), (1, "GEN 1")):
    gx.set_bit("wOptions2", GEN1, bool(rules))
    for move, name in ((RETURN, "Return"), (FRUSTRATION, "Frustration")):
        gx.w8("wPlayerMoveType", C("NORMAL"))
        r = gx.call("IsSpecialAttack", {"A": move, "HL": gx.addr("wPlayerMoveType")})
        check(f"{label}: {name} is physical", not r["F"] & 0x10, hex(r["F"]))
gx.set_bit("wOptions2", GEN1, False)

# the Metronome pool: IDs 1..NUM_ATTACKS, Return and Frustration included (and nothing above)
src = (REPO / "engine/battle/core.asm").read_text()
check("Metronome keeps its cap on NUM_ATTACKS (new IDs inside the pool)", "cp NUM_ATTACKS + 1" in src)

gx.close()
ok = verdict()
sys.exit(0 if ok else 1)
