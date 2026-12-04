"""M1 (10.0): the modern type immunities of the status effects and of the fixed-damage moves (docs/battle-rules.md, docs/types.md).

MODERN rules: a Steel type cannot be poisoned, an Electric type cannot be paralysed (status moves, side effects, the abilities
that pass them on: STATIK / POINT POISON / SYNCHRO go through AbilityCanInflict), and SUPER FANG, SEISMIC TOSS, NIGHT SHADE,
SONICBOOM, DRAGON RAGE, PSYWAVE respect the type chart (Dragon on Fairy, Normal / Fighting on Ghost, Ghost on Normal, Psychic on
Dark are "Pas d'effet sur"). GEN 1 rules and link battles: nothing changes (Gen 1 partners do not have these rules).

  1. PoisonEffect (TOXIC, POISONPOWDER, a side effect of 40 %), on both sides, Steel / non-Steel targets, both rule sets and a link battle
  2. ParalyzeEffect (STUN SPORE, THUNDER WAVE) and the paralysis side effect of FreezeBurnParalyzeEffect (BODY SLAM), both sides
  3. AbilityCanInflict (and AbilityInflict, the status SYNCHRO passes back) for the same types
  4. FixedDamageTypeImmune for the six fixed-damage moves, both sides, immune and not immune types, both rule sets, a link battle
  5. a real turn: DRAGON RAGE on a Clefairy (MODERN: no damage and "Pas d'effet sur"; GEN 1: 40 damage)
  6. the trainer AI (AISmartMoveAdjustment): useless moves under MODERN, unchanged under GEN 1
  7. the stack the new paths use"""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail != '' else ''}")


gx = GX("m1_status_type_immunity", video=False, feature="m1")
gx.boot_debug()
gx.encounters = False
C = gx.const
GEN1 = C("BIT_GEN1_BATTLE_RULES")
PSN, PAR = 1 << C("PSN"), 1 << C("PAR")
gx.watch("PrintDidntAffectText", "PrintDoesntAffectText", "PrintMoveFailureText")

# ---- a real wild battle to have the battle state, the text box and the banks as in the game
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.w8("wCurEnemyLevel", 50)
gx.w8("wCurOpponent", C("CLEFAIRY"))
assert gx.battle_menu(), "no battle"

TYPES = {  # a species of the game for each type set, the types the battle code reads
    "STEEL": ("STEEL", "STEEL"), "STEELIX": ("STEEL", "GROUND"), "MAGNEMITE": ("ELECTRIC", "STEEL"),
    "ELECTRIC": ("ELECTRIC", "ELECTRIC"), "NORMAL": ("NORMAL", "NORMAL"),
    "POISON": ("POISON", "POISON"), "GHOST": ("GHOST", "POISON"), "FAIRY": ("FAIRY", "FAIRY"), "DARK": ("DARK", "DARK"),
    "STEEL_GROUND": ("STEEL", "GROUND"), "DRAGON": ("DRAGON", "DRAGON"), "FLYING_ELEC": ("FLYING", "ELECTRIC"),
    "GRASS_PSN": ("GRASS", "POISON"), "WATER": ("WATER", "WATER"), "PSYCHIC": ("PSYCHIC_TYPE", "PSYCHIC_TYPE"),
    "GHOST_ONLY": ("GHOST", "GHOST"), "NORMAL_GHOST": ("NORMAL", "GHOST")}


def rules(modern, link=False):
    gx.set_bit("wOptions2", GEN1, not modern)
    gx.w8("wLinkState", C("LINK_STATE_BATTLING") if link else 0)


def setup(side, target_types, move, status=0):
    """side = whose turn it is (0 player, 1 enemy). The target is the other one."""
    gx.w8("hWhoseTurn", side)
    tgt = ("wEnemyMon", "wBattleMon") if side == 0 else ("wBattleMon", "wEnemyMon")
    att = ("wPlayerMove", "wEnemyMove")[side]
    gx.w8(tgt[0] + "Type1", C(TYPES[target_types][0]))
    gx.w8(tgt[0] + "Type2", C(TYPES[target_types][1]))
    gx.w8(tgt[0] + "Status", status)
    gx.w8(att + "Num", C(move))
    # the move data of ROM: effect, power, type, accuracy
    gx.w8(att + "Effect", MOVES[move][0])
    gx.w8(att + "Power", MOVES[move][1])
    gx.w8(att + "Type", MOVES[move][2])
    gx.w8(att + "Accuracy", 255)
    # X ACCURACY on both sides: MoveHitTest returns at once (the status moves roll no accuracy)
    gx.w8("wPlayerBattleStatus2", 1 << C("USING_X_ACCURACY"))
    gx.w8("wEnemyBattleStatus2", 1 << C("USING_X_ACCURACY"))
    for n in ("wPlayerBattleStatus1", "wEnemyBattleStatus1", "wPlayerBattleStatus3", "wEnemyBattleStatus3"):
        gx.w8(n, 0)
    gx.w8("wPlayerAbility", 0)
    gx.w8("wEnemyAbility", 0)
    gx.w8("wMoveMissed", 0)
    gx.w16("wDamage", 0)
    return tgt[0]


# (effect, power, type) of the moves used here, read from the ROM move table
def read_moves():
    bank, addr = gx.sym["Moves"]
    rom = gx.rom_path.read_bytes()
    out = {}
    for name in ("TOXIC", "POISONPOWDER", "POISON_STING", "SMOG", "STUN_SPORE", "THUNDER_WAVE", "BODY_SLAM", "SONICBOOM",
                 "SEISMIC_TOSS", "DRAGON_RAGE", "NIGHT_SHADE", "PSYWAVE", "SUPER_FANG", "TACKLE", "GLARE", "THUNDERBOLT",
                 "EARTHQUAKE", "LICK"):
        row = bank * 0x4000 + (addr - 0x4000 if bank else addr) + 6 * (C(name) - 1)
        out[name] = (rom[row + 1], rom[row + 2], rom[row + 3])  # effect, power, type
    return out


MOVES = read_moves()
check("move table read", MOVES["TOXIC"][0] == C("POISON_EFFECT") and MOVES["DRAGON_RAGE"][2] == C("DRAGON"), MOVES["TOXIC"])


def status_of(prefix):
    return gx.r8(prefix + "Status")


def call_effect(label, n=1):
    for _ in range(n):
        gx.call(label)


# ================================================================ 1. poison
print("--- poison")
POISON_CASES = [  # target, immune under MODERN
    ("STEEL", True), ("STEELIX", True), ("MAGNEMITE", True), ("NORMAL", False), ("ELECTRIC", False), ("GHOST_ONLY", False)]
for side in (0, 1):
    who = "player" if side == 0 else "enemy"
    for tname, immune in POISON_CASES:
        for modern, link in ((True, False), (False, False), (True, True)):
            rules(modern, link)
            tgt = setup(side, tname, "TOXIC")
            gx.hits["PrintDidntAffectText"] = 0
            gx.call("PoisonEffect")
            got = bool(status_of(tgt) & PSN)
            want = not (immune and modern and not link)
            if modern and not link and immune:
                # the text the Poison types already use
                check(f"TOXIC by the {who} on {tname}, MODERN: no poison and 'Aucun effet sur'",
                      not got and gx.hits["PrintDidntAffectText"] == 1, (got, gx.hits["PrintDidntAffectText"]))
            else:
                label = "GEN 1" if not modern else "link battle"
                check(f"TOXIC by the {who} on {tname}, {label if not modern or link else 'MODERN'}: poisoned = {want}", got == want, got)
# POISONPOWDER (the same effect) and a 40 % side effect (SMOG), many draws
for side in (0, 1):
    who = "player" if side == 0 else "enemy"
    for tname, immune in (("STEEL", True), ("NORMAL", False)):
        for modern in (True, False):
            rules(modern)
            tgt = setup(side, tname, "SMOG")
            n_status = 0
            for _ in range(40):
                gx.w8(tgt + "Status", 0)
                gx.call("PoisonEffect")
                n_status += bool(status_of(tgt) & PSN)
            want_none = immune and modern
            check(f"SMOG (40 %) by the {who} on {tname}, {'MODERN' if modern else 'GEN 1'}: {n_status}/40 poisoned",
                  (n_status == 0) if want_none else (n_status > 0), n_status)

# ================================================================ 2. paralysis
print("--- paralysis")
PAR_CASES = [("ELECTRIC", True), ("MAGNEMITE", True), ("FLYING_ELEC", True), ("NORMAL", False), ("STEEL", False), ("GHOST_ONLY", False)]
for side in (0, 1):
    who = "player" if side == 0 else "enemy"
    for move in ("STUN_SPORE", "THUNDER_WAVE", "GLARE"):
        for tname, immune in PAR_CASES:
            for modern, link in ((True, False), (False, False), (True, True)):
                rules(modern, link)
                tgt = setup(side, tname, move)
                gx.hits["PrintDoesntAffectText"] = 0
                gx.call("ParalyzeEffect")
                got = bool(status_of(tgt) & PAR)
                blocked = immune and modern and not link
                label = "link battle" if link else ("MODERN" if modern else "GEN 1")
                if blocked:
                    check(f"{move} by the {who} on {tname}, MODERN: no paralysis and 'Pas d'effet sur'",
                          not got and gx.hits["PrintDoesntAffectText"] == 1, (got, gx.hits["PrintDoesntAffectText"]))
                else:
                    check(f"{move} by the {who} on {tname}, {label}: paralysed", got, got)
    # the paralysis side effect: BODY SLAM (30 %) on a non-Normal target, 40 draws
    for tname, immune in (("ELECTRIC", True), ("MAGNEMITE", True), ("STEEL", False), ("WATER", False)):
        for modern in (True, False):
            rules(modern)
            tgt = setup(side, tname, "BODY_SLAM")
            n_status = 0
            for _ in range(40):
                gx.w8(tgt + "Status", 0)
                gx.call("FreezeBurnParalyzeEffect")
                n_status += bool(status_of(tgt) & PAR)
            check(f"BODY SLAM side effect by the {who} on {tname}, {'MODERN' if modern else 'GEN 1'}: {n_status}/40 paralysed",
                  (n_status == 0) if (immune and modern) else (n_status > 0), n_status)

# ================================================================ 3. abilities
print("--- abilities")
for side in (0, 1):
    who = "player" if side == 0 else "enemy"
    for tname, status, label, immune in (
            ("STEEL", PSN, "poison", True), ("MAGNEMITE", PSN, "poison", True), ("POISON", PSN, "poison", True),
            ("NORMAL", PSN, "poison", False), ("ELECTRIC", PAR, "paralysis", True), ("MAGNEMITE", PAR, "paralysis", True),
            ("FLYING_ELEC", PAR, "paralysis", True), ("STEEL", PAR, "paralysis", False), ("NORMAL", PAR, "paralysis", False),
            ("ELECTRIC", PSN, "poison", False)):
        rules(True)
        tgt = setup(1 - side, tname, "TACKLE")  # hWhoseTurn irrelevant: AbilityCanInflict takes the side of the victim
        # the victim is `side`: put its types and clear its status
        pre = ("wBattleMon", "wEnemyMon")[side]
        gx.w8(pre + "Type1", C(TYPES[tname][0]))
        gx.w8(pre + "Type2", C(TYPES[tname][1]))
        gx.w8(pre + "Status", 0)
        r = gx.call("AbilityCanInflict", regs={"D": side, "E": status})
        can = bool(r["F"] & 0x10)
        check(f"AbilityCanInflict (STATIK / POINT POISON / SYNCHRO / POSE SPORE) on the {who}'s {tname}, {label}, MODERN: can = {not immune}",
              can == (not immune), can)
    # the whole inflict: STATIK on an Electric attacker
for side in (0, 1):
    pre = ("wBattleMon", "wEnemyMon")[side]
    for tname, expect in (("ELECTRIC", False), ("NORMAL", True)):
        rules(True)
        setup(1 - side, tname, "TACKLE")
        gx.w8(pre + "Type1", C(TYPES[tname][0]))
        gx.w8(pre + "Type2", C(TYPES[tname][1]))
        gx.w8(pre + "Status", 0)
        gx.call("AbilityInflict", regs={"D": side, "E": PAR, "B": 0})
        check(f"AbilityInflict (paralysis) on the {'player' if side == 0 else 'enemy'}'s {tname}: paralysed = {expect}",
              bool(gx.r8(pre + "Status") & PAR) == expect, hex(gx.r8(pre + "Status")))

# ================================================================ 4. fixed damage
print("--- fixed damage")
FIXED = [  # move, defender, immune under MODERN
    ("DRAGON_RAGE", "FAIRY", True), ("DRAGON_RAGE", "DRAGON", False), ("DRAGON_RAGE", "STEEL", False),
    ("DRAGON_RAGE", "NORMAL", False),
    ("SONICBOOM", "GHOST", True), ("SONICBOOM", "NORMAL_GHOST", True), ("SONICBOOM", "STEEL", False),
    ("SEISMIC_TOSS", "GHOST", True), ("SEISMIC_TOSS", "GHOST_ONLY", True), ("SEISMIC_TOSS", "NORMAL", False),
    ("SEISMIC_TOSS", "FLYING_ELEC", False),
    ("NIGHT_SHADE", "NORMAL", True), ("NIGHT_SHADE", "NORMAL_GHOST", True), ("NIGHT_SHADE", "GHOST", False),
    ("NIGHT_SHADE", "DARK", False),
    ("SUPER_FANG", "GHOST", True), ("SUPER_FANG", "NORMAL", False), ("SUPER_FANG", "STEEL", False),
    ("PSYWAVE", "DARK", True), ("PSYWAVE", "PSYCHIC", False), ("PSYWAVE", "STEEL", False),
    # not fixed damage: the damage formula applies the chart itself, the helper stays out of it
    ("TACKLE", "GHOST", False), ("EARTHQUAKE", "FLYING_ELEC", False),
]
for side in (0, 1):
    who = "player" if side == 0 else "enemy"
    for move, tname, immune in FIXED:
        for modern, link in ((True, False), (False, False), (True, True)):
            rules(modern, link)
            setup(side, tname, move)
            gx.w8("wDamageMultipliers", 0x55)
            r = gx.call("FixedDamageTypeImmune")
            carry = bool(r["F"] & 0x10)
            want = immune and modern and not link
            label = "link battle" if link else ("MODERN" if modern else "GEN 1")
            check(f"{move} by the {who} on {tname}, {label}: immune = {want}", carry == want, carry)
            if want:
                check(f"  wDamageMultipliers = 0 (the text is 'Pas d'effet sur')", gx.r8("wDamageMultipliers") == 0)

# ================================================================ 5. a real turn
print("--- a real turn: DRAGON RAGE on CLEFAIRY")
for modern in (True, False):
    rules(modern)
    gx.w8("wBattleMonMoves", C("DRAGON_RAGE"))
    for i in (1, 2, 3):
        gx.w8("wBattleMonMoves", 0, i)
    gx.w8("wBattleMonPP", 10)
    gx.w8("wBattleMonLevel", 100)
    gx.w8("wEnemyMonType1", C("FAIRY"))
    gx.w8("wEnemyMonType2", C("FAIRY"))
    gx.w16("wEnemyMonHP", 150)
    gx.w16("wEnemyMonMaxHP", 150)
    gx.w16("wBattleMonHP", 400)
    gx.w16("wBattleMonMaxHP", 400)
    gx.w8("wEnemyMonStatus", 0)
    gx.hits["PrintMoveFailureText"] = 0
    gx.battle_turn(0)
    hp = gx.r16("wEnemyMonHP")
    if modern:
        check("MODERN: DRAGON RAGE on a Fairy does no damage and prints its failure text",
              hp == 150 and gx.hits["PrintMoveFailureText"] >= 1, (hp, gx.hits["PrintMoveFailureText"]))
    else:
        check("GEN 1: DRAGON RAGE on a Fairy does 40", hp == 110, hp)

# ================================================================ 6. the trainer AI
print("--- trainer AI")
AI_CASES = [  # enemy move, the player's types, useless (+10) under MODERN
    ("DRAGON_RAGE", "FAIRY", True), ("DRAGON_RAGE", "DRAGON", False), ("SONICBOOM", "GHOST", True),
    ("SEISMIC_TOSS", "NORMAL_GHOST", True), ("NIGHT_SHADE", "NORMAL", True), ("NIGHT_SHADE", "GHOST", False),
    ("SUPER_FANG", "GHOST", True), ("SUPER_FANG", "NORMAL", False), ("PSYWAVE", "DARK", True),
    ("TOXIC", "STEEL", True), ("TOXIC", "STEEL_GROUND", True), ("TOXIC", "NORMAL", False),
    ("STUN_SPORE", "ELECTRIC", True), ("THUNDER_WAVE", "MAGNEMITE", True), ("STUN_SPORE", "NORMAL", False),
    ("THUNDER_WAVE", "NORMAL", False),
]
for move, tname, useless in AI_CASES:
    for modern in (True, False):
        rules(modern)
        setup(1, "NORMAL", move)  # (the enemy's move fields; the player's types follow)
        gx.w8("wBattleMonType1", C(TYPES[tname][0]))
        gx.w8("wBattleMonType2", C(TYPES[tname][1]))
        gx.w8("wBattleMonStatus", 0)
        gx.w8("wPlayerBattleStatus1", 0)
        gx.w8("wPlayerAbility", 0)
        gx.w8("wEnemyAbility", 0)
        gx.w8("wBattleMonSpecies", C("BULBASAUR"))
        r = gx.call("AISmartMoveAdjustment")
        a = r["A"]
        # Gen 1 rules: the only legal "useless" are the chart's own immunities for the status moves (Thunder Wave vs Ground...)
        want = useless and modern
        if not modern and move in ("TOXIC", "STUN_SPORE", "THUNDER_WAVE"):
            want = False  # the type chart alone: Poison on Steel (x0) is useless in both rule sets
            if move == "TOXIC" and tname in ("STEEL", "STEEL_GROUND"):
                want = True  # Poison vs Steel is a x0 of the chart itself
        check(f"AI {move} vs {tname}, {'MODERN' if modern else 'GEN 1'}: useless = {want}", (a == 10) == want, a)

# ================================================================ 7. the stack
print("--- stack")
worst = 0
rules(True)
for label, setup_args, regs in (
        ("PoisonEffect on Steel", ("STEEL", "TOXIC"), None),
        ("ParalyzeEffect on Electric", ("ELECTRIC", "STUN_SPORE"), None)):
    setup(0, *setup_args)
    gx.stack_paint()
    gx.call("PoisonEffect" if "Poison" in label else "ParalyzeEffect")
    d = gx.stack_depth()
    worst = max(worst, d)
    print(f"     {label}: {d} bytes")
setup(0, "GHOST", "SEISMIC_TOSS")
gx.stack_paint()
gx.call("MoveHitTest")
d = gx.stack_depth()
print(f"     MoveHitTest (fixed damage, immune): {d} bytes")
check("the new paths stay shallow", worst <= 120 and d <= 120, (worst, d))

print("ALL OK" if ok else "FAILED")
sys.exit(0 if ok else 1)
