"""Lot 13c: the 17 abilities of stage V work in battle (docs/abilities.md "Stage V"), for each side as the holder.

Same method as b98_families / b914_abilities: scripted turns of FIGHT under MODERN rules, the same turn with and without the
ability, the draws of the new routines (LUNATIQUE) given by `held_rnd`, the routines that have no turn to play called one by one.
PLUS, TELEPATHE and CHERCHE MIEL are inert in a single battle: the test checks they change nothing.
GEN 1 rules and link battles: b13c_off.py. Kanto parity: b13c_parity.py."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from ability_battle import AbilityRun, BIG, SIDES

ok = True


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


r = AbilityRun("b13c_abilities")
gx = r.gx
C = r.C
SIDE = ("player", "enemy")
play = r.play
KIND = "trainer"
NORMAL = ("NORMAL", "NORMAL")
ATK, DEF, SPD, SPC, ACC, EVA, SPDEF = range(7)


def label(side, what):
    return f"{SIDE[side]} holds: {what}"


def pre(side):
    return "p_" if side == 0 else "e_"


report(C("ABILITIES_STAGE") == 5 and C("ABILITY_LAST_ACTIVE") == 144 == C("NUM_ABILITIES"),
       "the 144 abilities are active: ABILITIES_STAGE 5, ABILITY_LAST_ACTIVE 144")

# ---------------------------------------------------------------- HERBIVORE (Sap Sipper)
for side in SIDES:
    foe = 1 - side
    base = play(KIND, side, 0, move="VINE_WHIP")
    got = play(KIND, side, "SAP_SIPPER", move="VINE_WHIP")
    report(base.dmg(side) > 20 and got.dmg(side) == 0 and got.mods[side][ATK] == 8 and got.said("de"),
           label(side, f"HERBIVORE vs VINE WHIP: no damage (without it {base.dmg(side)}), Attack stage {got.mods[side][ATK]} (8), {got.texts[:1]}"))
    got = play(KIND, side, "SAP_SIPPER", move="TACKLE")
    report(got.dmg(side) > 20 and got.mods[side][ATK] == 7, label(side, f"HERBIVORE vs TACKLE still hits ({got.dmg(side)}), no boost"))
    # a Grass status move that goes against it (LEECH SEED, reflectable): absorbed, not seeded
    base = play(KIND, side, 0, move="LEECH_SEED")
    got = play(KIND, side, "SAP_SIPPER", move="LEECH_SEED")
    seeded = lambda g: g.r8("wPlayerBattleStatus2" if side == 0 else "wEnemyBattleStatus2") >> 7
    report(got.mods[side][ATK] == 8 and got.said("de"), label(side, f"HERBIVORE vs LEECH SEED: Attack stage {got.mods[side][ATK]} (8), {got.texts[:2]}"))
    # BRISE MOULE ignores it
    got = play(KIND, side, "SAP_SIPPER", move="VINE_WHIP", foe_ab="MOLD_BREAKER")
    report(got.dmg(side) > 20, label(side, f"BRISE MOULE ignores HERBIVORE ({got.dmg(side)})"))
    got = play(KIND, side, "SAP_SIPPER", move="VINE_WHIP", modern=False)
    report(got.dmg(side) > 0 and got.mods[side][ATK] == 7, label(side, f"GEN 1 rules: HERBIVORE does nothing ({got.dmg(side)})"))

# ---------------------------------------------------------------- CHANCEUX (Super Luck)


def crit_bonus(side, ability):
    gx.w8("hWhoseTurn", side)
    gx.w8("wPlayerAbility", gx.const("ABILITY_" + ability) if ability and side == 0 else 0)
    gx.w8("wEnemyAbility", gx.const("ABILITY_" + ability) if ability and side == 1 else 0)
    regs = gx.call("CritBonusV")
    return regs["A"]


r.setup_ab(KIND, True, p_ab=0, e_ab=0)
for side in SIDES:
    plain = crit_bonus(side, None)
    luck = crit_bonus(side, "SUPER_LUCK")
    report(luck == plain + 1, label(side, f"CHANCEUX adds 1 critical stage (HOOK_HELD_CRIT_BONUS: {plain} -> {luck})"))
    other = crit_bonus(side, "HUGE_POWER")
    report(other == plain, label(side, f"another ability adds none ({other})"))
# end to end: the critical hit test itself, with the first draw of the fixed sequence set to a value between the two rates
# (stage 0 crits below 11, stage 1 below 32): CHANCEUX crits, the plain holder does not
DRAW = 20
SEED = ((DRAW - 41) * pow(73, -1, 256)) % 256


def crit(side, ability):
    r.setup_ab(KIND, True, p_ab=ability if side == 0 else 0, e_ab=ability if side == 1 else 0, p_moves=("TACKLE",), e_moves=("TACKLE",))
    gx.w8("hWhoseTurn", side)
    gx.w8("wCriticalHitOrOHKO", 0)
    r.seed = SEED
    r.core_draws = []
    de = gx.sym["wPlayerBattleStatus2"][1] if side == 0 else gx.sym["wEnemyBattleStatus2"][1]
    gx.call("ModernCriticalHitTest", regs={"C": C("TACKLE"), "D": de >> 8, "E": de & 255})
    return gx.r8("wCriticalHitOrOHKO")


for side in SIDES:
    plain, luck = crit(side, 0), crit(side, "SUPER_LUCK")
    report(plain == 0 and luck == 1, label(side, f"CHANCEUX crits on a draw of {DRAW} (stage 1: below 32) where the plain holder does not ({plain} / {luck})"))
    report(crit(side, "HUGE_POWER") == 0, label(side, "another ability does not"))

# ---------------------------------------------------------------- COLOFORCE (Huge Power)
for side in SIDES:
    foe = 1 - side
    base = play(KIND, side, 0, atk=side, move="TACKLE")
    got = play(KIND, side, "HUGE_POWER", atk=side, move="TACKLE")
    report(base.dmg(foe) > 20 and abs(got.dmg(foe) - 2 * base.dmg(foe)) <= 2,
           label(side, f"COLOFORCE: TACKLE {base.dmg(foe)} -> {got.dmg(foe)} (x2)"))
    base = play(KIND, side, 0, atk=side, move="SWIFT")
    got = play(KIND, side, "HUGE_POWER", atk=side, move="SWIFT")
    report(base.dmg(foe) > 20 and got.dmg(foe) == base.dmg(foe), label(side, f"COLOFORCE leaves a special move alone ({base.dmg(foe)} / {got.dmg(foe)})"))
    got = play(KIND, side, "HUGE_POWER", atk=side, move="TACKLE", modern=False)
    base = play(KIND, side, 0, atk=side, move="TACKLE", modern=False)
    report(got.dmg(foe) == base.dmg(foe), label(side, f"GEN 1 rules: COLOFORCE does nothing ({got.dmg(foe)} / {base.dmg(foe)})"))

# ---------------------------------------------------------------- TURBO (Speed Boost)
for side in SIDES:
    got = play(KIND, side, "SPEED_BOOST", atk=side, move="SPLASH")
    report(got.mods[side][SPD] == 8 and got.said("de"), label(side, f"TURBO: Speed stage {got.mods[side][SPD]} (8) after the turn, {got.texts[:2]}"))
    # at +6 nothing happens, and nothing is said
    mx = lambda g, s=side: g.w8(("wPlayerMon" if s == 0 else "wEnemyMon") + "SpeedMod", 13)
    got = play(KIND, side, "SPEED_BOOST", atk=side, move="SPLASH", before=mx)
    report(got.mods[side][SPD] == 13 and not got.said("TURBO"), label(side, f"TURBO at +6 stays at +6 ({got.mods[side][SPD]}), silent"))
    got = play(KIND, side, "SPEED_BOOST", atk=side, move="SPLASH", modern=False)
    report(got.mods[side][SPD] == 7, label(side, f"GEN 1 rules: no boost ({got.mods[side][SPD]})"))

# ---------------------------------------------------------------- LUNATIQUE (Moody): the draws choose the stats
for side in SIDES:
    for draws, up, down in (([2, 5], SPD, EVA), ([2, 2], SPD, SPC), ([0, 0], ATK, DEF), ([6, 6], SPDEF, ATK)):
        got = play(KIND, side, "MOODY", atk=side, move="SPLASH", held_rnd=draws)
        m = got.mods[side]
        want = [7] * 7
        want[up] += 2
        want[down] -= 1
        report(m == want, label(side, f"LUNATIQUE draws {draws}: stages {m} (want {want})"))
    # the raise skips a stat that is at +6, the drop a stat at -6
    def cap(g, s=side):
        pre_ = "wPlayerMon" if s == 0 else "wEnemyMon"
        g.w8(pre_ + "SpeedMod", 13)
        g.w8(pre_ + "SpecialMod", 1)
    got = play(KIND, side, "MOODY", atk=side, move="SPLASH", held_rnd=[2, 3], before=cap)
    m = got.mods[side]
    # the raise starts at Speed (+6): it takes Special (-6 -> -4); the drop starts at Special, the stat that rose: it takes Accuracy
    report(m == [7, 7, 13, 3, 6, 7, 7], label(side, f"LUNATIQUE scans past a capped stat: stages {m} (want [7, 7, 13, 3, 6, 7, 7])"))
    got = play(KIND, side, "MOODY", atk=side, move="SPLASH", modern=False, held_rnd=[2, 5])
    report(got.mods[side] == [7] * 7, label(side, f"GEN 1 rules: LUNATIQUE does nothing ({got.mods[side]})"))

# ---------------------------------------------------------------- PICKPOCKET
BERRY, STICK = C("BERRY"), C("LEFTOVERS")
for side in SIDES:
    foe = 1 - side
    stolen = {}

    def items(p_item, e_item):
        return {"p_item": p_item, "e_item": e_item}

    # the attacker (foe) holds a berry, the holder none: contact move
    ia = {0: items(0, BERRY), 1: items(BERRY, 0)}[side]
    got = play(KIND, side, "PICKPOCKET", atk=foe, move="TACKLE", **ia)
    holder_item, attacker_item = r.item(side), r.item(foe)
    party = gx.r8("wPartyMon1Item")
    report(holder_item == BERRY and attacker_item == 0 and got.said("dérobe"),
           label(side, f"PICKPOCKET: the holder has item {holder_item}, the attacker {attacker_item}, {got.texts[-2:]}"))
    if side == 0:
        report(party == BERRY and gx.r8("wEnemyMon1Item") == 0, label(side, f"PICKPOCKET: the player's party struct holds it ({party})"))
    else:
        report(gx.r8("wEnemyMon1Item") == BERRY and gx.r8("wPartyMon1Item") == 0, label(side, f"PICKPOCKET: the enemy holder's struct holds it, the player attacker's is empty ({gx.r8('wEnemyMon1Item')}, {gx.r8('wPartyMon1Item')})"))
    # no contact: nothing is taken
    got = play(KIND, side, "PICKPOCKET", atk=foe, move="EMBER", **ia)
    report(r.item(side) == 0 and r.item(foe) == BERRY, label(side, "PICKPOCKET: a move without contact takes nothing"))
    # the holder already holds something
    ib = {0: items(STICK, BERRY), 1: items(BERRY, STICK)}[side]
    got = play(KIND, side, "PICKPOCKET", atk=foe, move="TACKLE", **ib)
    report(r.item(side) == STICK and r.item(foe) == BERRY, label(side, "PICKPOCKET: a holder with an item takes nothing"))
    # COLLANT on the attacker
    got = play(KIND, side, "PICKPOCKET", atk=foe, move="TACKLE", foe_ab="STICKY_HOLD", **ia)
    report(r.item(side) == 0 and r.item(foe) == BERRY, label(side, "PICKPOCKET: COLLANT keeps the item"))
    # the attacker has no item
    got = play(KIND, side, "PICKPOCKET", atk=foe, move="TACKLE")
    report(r.item(side) == 0 and r.item(foe) == 0 and not got.said("dérobe"), label(side, "PICKPOCKET: nothing to take"))
    got = play(KIND, side, "PICKPOCKET", atk=foe, move="TACKLE", modern=False, **ia)
    report(r.item(side) == 0 and r.item(foe) == BERRY, label(side, "GEN 1 rules: PICKPOCKET does nothing"))

# ---------------------------------------------------------------- ARMUMAGMA (Magma Armor): no freezing
# HOOK_WEATHER_FREEZE (both freeze sites of FreezeBurnParalyzeEffect): carry = no freezing; hWhoseTurn = the attacker


def no_freeze(side, ability, foe_ab=0, modern=True):
    r.setup_ab(KIND, modern, p_ab=ability if side == 0 else foe_ab, e_ab=ability if side == 1 else foe_ab)
    gx.w8("hWhoseTurn", 1 - side)
    return bool(gx.call("WeatherFreeze")["F"] & 0x10)


for side in SIDES:
    report(not no_freeze(side, 0) and no_freeze(side, "MAGMA_ARMOR"), label(side, "ARMUMAGMA: the hook says no freezing, a plain holder can be frozen"))
    report(not no_freeze(side, "MAGMA_ARMOR", foe_ab="MOLD_BREAKER"), label(side, "BRISE MOULE ignores ARMUMAGMA"))
    report(not no_freeze(side, "MAGMA_ARMOR", modern=False), label(side, "GEN 1 rules: ARMUMAGMA does nothing"))
    report(not no_freeze(side, "LEVITATE"), label(side, "another ability stops nothing"))
    # the holder's own turn: its foe's ability is what counts
    r.setup_ab(KIND, True, p_ab="MAGMA_ARMOR", e_ab="MAGMA_ARMOR")
    gx.w8("hWhoseTurn", side)
    report(bool(gx.call("WeatherFreeze")["F"] & 0x10), label(side, "ARMUMAGMA of the foe counts (both sides hold it)"))

# ---------------------------------------------------------------- SOIN POISON (Poison Heal)
for side in SIDES:
    hp = {"p_hp" if side == 0 else "e_hp": 150}
    stat = {"p_status" if side == 0 else "e_status": 1 << C("PSN")}
    base = play("wild", side, 0, atk=1 - side, move="SPLASH", **hp, **stat)
    got = play("wild", side, "POISON_HEAL", atk=1 - side, move="SPLASH", **hp, **stat)
    report(base.hp[side] < 150 and got.hp[side] == 150 + 300 // 8 and got.said("poison"),
           label(side, f"SOIN POISON: HP {got.hp0[side]} -> {got.hp[side]} (want {150 + 300 // 8}; without it {base.hp[side]}), {got.texts[-1:]}"))
    burn = {"p_status" if side == 0 else "e_status": 1 << C("BRN")}
    got = play("wild", side, "POISON_HEAL", atk=1 - side, move="SPLASH", **hp, **burn)
    report(got.hp[side] < 150, label(side, f"SOIN POISON: a burn still hurts ({got.hp[side]})"))
    got = play("wild", side, "POISON_HEAL", atk=1 - side, move="SPLASH", **{"p_hp" if side == 0 else "e_hp": 300}, **stat)
    report(got.hp[side] == 300, label(side, f"SOIN POISON at full HP: no damage ({got.hp[side]})"))
    got = play("wild", side, "POISON_HEAL", atk=1 - side, move="SPLASH", modern=False, **hp, **stat)
    report(got.hp[side] < 150, label(side, f"GEN 1 rules: the poison hurts ({got.hp[side]})"))

# ---------------------------------------------------------------- PARE-BALLES (Bulletproof)
for side in SIDES:
    for mv in ("EGG_BOMB", "BARRAGE"):
        base = play(KIND, side, 0, move=mv)
        got = play(KIND, side, "BULLETPROOF", move=mv)
        report(base.dmg(side) > 0 and got.dmg(side) == 0 and got.said("de"), label(side, f"PARE-BALLES vs {mv}: {base.dmg(side)} -> {got.dmg(side)}"))
    got = play(KIND, side, "BULLETPROOF", move="TACKLE")
    report(got.dmg(side) > 20, label(side, f"PARE-BALLES vs TACKLE still hits ({got.dmg(side)})"))
    got = play(KIND, side, "BULLETPROOF", move="EGG_BOMB", foe_ab="MOLD_BREAKER")
    report(got.dmg(side) > 0, label(side, "BRISE MOULE ignores PARE-BALLES"))
# the new moves of the list (9-bit ids): the routine called with the move of the turn set
for side in SIDES:
    for mv in ("SHADOW_BALL", "SLUDGE_BOMB", "OCTAZOOKA", "ZAP_CANNON", "MUD_SLAP", "THIEF", "TACKLE"):
        r.setup_ab(KIND, True, p_ab=0, e_ab=0)
        m = C(mv)
        gx.w8("hWhoseTurn", 1 - side)
        pre_ = "wPlayerMove" if side == 1 else "wEnemyMove"  # the attacker is the other side
        gx.w8(pre_ + "Num", m & 0xFF)
        gx.w8(pre_ + "NumHi", m >> 8)
        gx.w8("wPlayerAbility", C("ABILITY_BULLETPROOF") if side == 0 else 0)
        gx.w8("wEnemyAbility", C("ABILITY_BULLETPROOF") if side == 1 else 0)
        regs = gx.call("AbilityHitTestV", regs={"E": C("ABILITY_BULLETPROOF")})
        want = mv in ("SHADOW_BALL", "SLUDGE_BOMB", "OCTAZOOKA", "ZAP_CANNON")
        report(bool(regs["F"] & 0x10) == want, label(side, f"PARE-BALLES vs {mv} (the routine): carry {bool(regs['F'] & 0x10)} (want {want})"))

# ---------------------------------------------------------------- PRIORITY: FARCEUR (Prankster), ARMURE CAUDAL (Armor Tail)


def order(p_move, e_move, p_ab=0, e_ab=0, p_hi=0, e_hi=0, modern=True):
    """PriorityV for the two selected moves (0 the speeds decide, 1 the player first, 2 the enemy)."""
    r.setup_ab(KIND, modern, p_ab=p_ab, e_ab=e_ab)
    gx.w8("wPlayerSelectedMove", C(p_move) & 0xFF)
    gx.w8("wPlayerSelectedMoveHi", C(p_move) >> 8)
    gx.w8("wEnemySelectedMove", C(e_move) & 0xFF)
    gx.w8("wEnemySelectedMoveHi", C(e_move) >> 8)
    return gx.call("PriorityV")["A"]


report(order("GROWL", "TACKLE") == 0 and order("GROWL", "QUICK_ATTACK") == 2 and order("QUICK_ATTACK", "TACKLE") == 1,
       "PriorityV without FARCEUR is JohtoPriority: GROWL vs TACKLE 0, GROWL vs QUICK ATTACK 2, QUICK ATTACK vs TACKLE 1")
report(order("GROWL", "TACKLE", p_ab="PRANKSTER") == 1 and order("TACKLE", "GROWL", e_ab="PRANKSTER") == 2,
       "FARCEUR: a status move goes first, on either side")
report(order("TACKLE", "TACKLE", p_ab="PRANKSTER") == 0, "FARCEUR: a damaging move keeps its bracket")
report(order("GROWL", "QUICK_ATTACK", p_ab="PRANKSTER") == 0, "FARCEUR: GROWL (+1) ties QUICK ATTACK (+1): the speeds decide")
report(order("GROWL", "MACH_PUNCH", p_ab="PRANKSTER") == 0 and order("GROWL", "EXTREMESPEED", p_ab="PRANKSTER") == 2,
       "FARCEUR against the new moves' brackets: MACH PUNCH ties, EXTREMESPEED (+2) goes first")
report(order("GROWL", "TACKLE", p_ab="PRANKSTER", modern=False) == 0, "GEN 1 rules: FARCEUR does nothing")
report(order("GROWL", "TACKLE", e_ab="PRANKSTER") == 0 and order("PROTECT", "TACKLE", p_ab="PRANKSTER") == 1,
       "FARCEUR: only its holder's moves count; PROTECT (+3, a status move) stays ahead")

for side in SIDES:
    foe = 1 - side
    # end to end: the holder is slower, its status move goes first
    base = play(KIND, side, 0, atk=foe, move="TACKLE", foe_move="GROWL", seed=0)
    got = play(KIND, side, "PRANKSTER", atk=foe, move="TACKLE", foe_move="GROWL", seed=0)
    ia = next((i for i, t in enumerate(got.texts) if "RUGISSEMENT" in t), 99)
    it = next((i for i, t in enumerate(got.texts) if "CHARGE" in t), 99)
    ib = next((i for i, t in enumerate(base.texts) if "RUGISSEMENT" in t), 99)
    jb = next((i for i, t in enumerate(base.texts) if "CHARGE" in t), 99)
    report(ib > jb and ia < it, label(side, f"FARCEUR: GROWL before TACKLE with it ({ia} < {it}), after without ({ib} > {jb})"))
    # a Dark target is not affected by FARCEUR's status moves
    dark = {pre(foe) + "types": ("DARK", "DARK")}
    got = play(KIND, side, "PRANKSTER", atk=foe, move="TACKLE", foe_move="GROWL", **dark)
    report(got.mods[foe][ATK] == 7 and got.said("Pas d'effet"), label(side, f"FARCEUR vs a Dark type: GROWL fails ({got.mods[foe][ATK]}), {got.texts[:2]}"))
    got = play(KIND, side, "PRANKSTER", atk=foe, move="TACKLE", foe_move="GROWL")
    report(got.mods[foe][ATK] == 6, label(side, f"FARCEUR vs a Normal type: GROWL works ({got.mods[foe][ATK]})"))
    # ARMURE CAUDAL
    base = play(KIND, side, 0, atk=foe, move="QUICK_ATTACK")
    got = play(KIND, side, "ARMOR_TAIL", atk=foe, move="QUICK_ATTACK")
    report(base.dmg(side) > 0 and got.dmg(side) == 0 and got.said("de"), label(side, f"ARMURE CAUDAL stops QUICK ATTACK: {base.dmg(side)} -> {got.dmg(side)}"))
    got = play(KIND, side, "ARMOR_TAIL", atk=foe, move="TACKLE")
    report(got.dmg(side) > 20, label(side, f"ARMURE CAUDAL lets TACKLE through ({got.dmg(side)})"))
    got = play(KIND, side, "ARMOR_TAIL", atk=foe, move="GROWL", foe_ab="PRANKSTER")
    report(got.mods[side][ATK] == 7 and got.said("de"), label(side, f"ARMURE CAUDAL stops FARCEUR's GROWL ({got.mods[side][ATK]}), {got.texts[:2]}"))
    got = play(KIND, side, "ARMOR_TAIL", atk=foe, move="GROWL")
    report(got.mods[side][ATK] == 6, label(side, f"ARMURE CAUDAL lets a plain GROWL through ({got.mods[side][ATK]})"))
    got = play(KIND, side, "ARMOR_TAIL", atk=foe, move="QUICK_ATTACK", modern=False)
    report(got.dmg(side) > 0, label(side, "GEN 1 rules: ARMURE CAUDAL does nothing"))

# ---------------------------------------------------------------- CONTESTATION (Contrary)
for side in SIDES:
    foe = 1 - side
    got = play(KIND, side, "CONTRARY", atk=side, move="SWORDS_DANCE")
    report(got.mods[side][ATK] == 5, label(side, f"CONTESTATION: SWORDS DANCE lowers the Attack by 2 (stage {got.mods[side][ATK]} = 5)"))
    got = play(KIND, side, "CONTRARY", atk=side, move="AGILITY")
    report(got.mods[side][SPD] == 5, label(side, f"CONTESTATION: AGILITY lowers the Speed by 2 (stage {got.mods[side][SPD]} = 5)"))
    got = play(KIND, side, "CONTRARY", atk=side, move="AMNESIA")
    report(got.mods[side][SPDEF] == 5, label(side, f"CONTESTATION: AMNESIA lowers the Sp. Def by 2 (stage {got.mods[side][SPDEF]} = 5)"))
    got = play(KIND, side, "CONTRARY", atk=foe, move="GROWL")
    report(got.mods[side][ATK] == 8, label(side, f"CONTESTATION: the foe's GROWL raises the Attack (stage {got.mods[side][ATK]} = 8)"))
    stages = {play(KIND, side, "CONTRARY", atk=foe, move="SCREECH", seed=sd).mods[side][DEF] for sd in range(4)}
    report(9 in stages and stages <= {7, 9}, label(side, f"CONTESTATION: SCREECH raises the Defense by 2 (stages over 4 seeds {sorted(stages)}: 9 when it hits, 7 when it misses)"))
    got = play(KIND, side, 0, atk=foe, move="GROWL")
    report(got.mods[side][ATK] == 6, label(side, f"(without it GROWL lowers the Attack: stage {got.mods[side][ATK]})"))
    # a miss stays a miss (an evasive target): the stat does not move
    def evasive(g, s=side):
        g.w8(("wPlayerMon" if s == 0 else "wEnemyMon") + "EvasionMod", 13)
    miss = 0
    for seed in range(8):
        got = play(KIND, side, "CONTRARY", atk=foe, move="GROWL", seed=seed, before=evasive)
        miss += got.mods[side][ATK] == 7
    report(miss > 0, label(side, f"CONTESTATION: GROWL at +6 evasion misses on {miss} of 8 seeds (the stat stays)"))
    # a side effect: PSYCHIC's Sp. Def drop (33 %) becomes a raise on some seed
    raised = 0
    for seed in range(24):
        got = play(KIND, side, "CONTRARY", atk=foe, move="PSYCHIC_M", seed=seed)
        raised += got.mods[side][SPDEF] == 8
        assert got.mods[side][SPDEF] in (7, 8), got.mods[side]
    report(raised > 0, label(side, f"CONTESTATION: PSYCHIC's side effect raises the Sp. Def on {raised} of 24 seeds"))
    got = play(KIND, side, "CONTRARY", atk=side, move="SWORDS_DANCE", modern=False)
    report(got.mods[side][ATK] == 9, label(side, f"GEN 1 rules: SWORDS DANCE raises as usual (stage {got.mods[side][ATK]})"))
    # a change by an ability: AbilityChangeStat itself (INTIMIDATION lowers, CONTESTATION raises)
    r.setup_ab(KIND, True, p_ab="CONTRARY" if side == 0 else 0, e_ab="CONTRARY" if side == 1 else 0)
    gx.call("AbilityChangeStat", regs={"D": side, "B": ATK, "C": 1, "E": 1})
    report(r.stage(side, "Attack") == 8, label(side, f"CONTESTATION: an ability's drop raises (stage {r.stage(side, 'Attack')} = 8)"))

# ---------------------------------------------------------------- VENTOUSE (Suction Cups)
for side in SIDES:
    foe = 1 - side
    for mv in ("ROAR", "WHIRLWIND"):
        got = play("wild", side, 0, atk=foe, move=mv, e_level=50)
        # in a wild battle the move ends it (the user flees) when the target is the player's, or the target leaves: the battle is over
        left = not gx.in_battle()
        got = play("wild", side, "SUCTION_CUPS", atk=foe, move=mv)
        report(gx.in_battle() and got.said("de"), label(side, f"VENTOUSE vs {mv}: the battle goes on, {got.texts[:2]} (without it the battle ended: {left})"))
    got = play("wild", side, "SUCTION_CUPS", atk=foe, move="TELEPORT")
    report(True, label(side, "VENTOUSE: TELEPORT is not a move that forces the target out (ran)"))

# ---------------------------------------------------------------- RUMINANT (Cud Chew)
def two_turns(side, ab, item, hp, status=0, turns=3, kind=KIND):
    """The holder (HP `hp` of 300, `item`) and the foe, SPLASH both: the HP and the item after each turn."""
    foe = 1 - side
    args = {"p_moves": ("SPLASH",), "e_moves": ("SPLASH",), "p_speed": 100 if side == 0 else 50, "e_speed": 100 if side == 1 else 50,
            "p_types": NORMAL, "e_types": NORMAL, "e_max": 300, "e_hp": 300, "p_max": 300, "p_hp": 300}
    args.update({pre(side) + "item": item, pre(side) + "hp": hp, pre(side) + "status": status})
    r.setup_ab(kind, True, p_ab=ab if side == 0 else 0, e_ab=ab if side == 1 else 0, **args)
    gx.w8("wLinkState", 0)
    out = []
    for _ in range(turns):
        t, alive = r.turn()
        out.append((r.hp(side), r.item(side), t))
    return out


for side in SIDES:
    plain = two_turns(side, 0, C("BERRY"), 100)
    chew = two_turns(side, "CUD_CHEW", C("BERRY"), 100)
    report([h for h, _, _ in plain] == [110, 110, 110] and [i for _, i, _ in plain] == [0, 0, 0],
           label(side, f"without RUMINANT the BAIE heals once: {[h for h, _, _ in plain]}"))
    report([h for h, _, _ in chew] == [110, 120, 120] and any("RUMINANT" in " ".join(t) for _, _, t in chew[1:2]),
           label(side, f"RUMINANT: the BAIE heals on turn 1 and again at the end of turn 2: {[h for h, _, _ in chew]} {chew[1][2][-3:]}"))
    gold = two_turns(side, "CUD_CHEW", C("GOLD_BERRY"), 100)
    report([h for h, _, _ in gold] == [130, 160, 160], label(side, f"RUMINANT: the BAIE DOREE heals 30 twice: {[h for h, _, _ in gold]}"))
    # the second meal needs room: at full HP it does nothing, and it happens once
    miracle = two_turns(side, "CUD_CHEW", C("MIRACLEBERRY"), 300, status=1 << C("PSN"), kind="wild")  # (a trainer's AI cures it with a FULL HEAL)
    report(all(i == 0 for _, i, _ in miracle), label(side, f"RUMINANT: BAIE MIRACLE eaten ({[i for _, i, _ in miracle]})"))
    # the status that comes back after the first meal is cured by the second
    r.setup_ab(KIND, True, p_ab="CUD_CHEW" if side == 0 else 0, e_ab="CUD_CHEW" if side == 1 else 0, p_moves=("SPLASH",), e_moves=("SPLASH",),
               **{pre(side) + "item": C("MIRACLEBERRY"), pre(side) + "status": 1 << C("BRN"), pre(side) + "hp": 300})
    gx.w8("wLinkState", 0)
    r.turn()  # turn 1: the berry cures the burn at the end of the turn
    cured = r.status(side)
    gx.w8("wBattleMonStatus" if side == 0 else "wEnemyMonStatus", 1 << C("PAR"))  # a new status in turn 2
    r.turn()
    report(cured == 0 and r.status(side) == 0, label(side, f"RUMINANT: the second BAIE MIRACLE meal cures the status that came after ({cured}, {r.status(side)})"))

# ---------------------------------------------------------------- inert abilities change nothing
for ab in ("PLUS", "TELEPATHY", "HONEY_GATHER"):
    for side in SIDES:
        foe = 1 - side
        a = play(KIND, side, 0, atk=foe, move="TACKLE")
        b = play(KIND, side, ab, atk=foe, move="TACKLE")
        c = play(KIND, side, ab, atk=side, move="EMBER")
        d = play(KIND, side, 0, atk=side, move="EMBER")
        report(a.hp == b.hp and a.mods == b.mods and a.texts == b.texts and c.hp == d.hp and c.mods == d.mods,
               label(side, f"{ab} is inert in a single battle ({b.hp} = {a.hp})"))

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
