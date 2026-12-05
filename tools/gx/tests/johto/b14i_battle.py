"""Lot 14i: the new held items in battle and the Lure Ball (docs/johto-items.md), debug ROM, built on held_battle.BattleRun.

  boosters   CHARCOAL .. PINK_BOW and (Lot 15d) BLACKBELT_I .. SPELL_TAG: x11/10 on a move of the item's type, nothing on another type, for each side as the holder, in a
             trainer battle, under GEN 1 and MODERN rules (the exact factor, as b95's CEINTURE PRO: the 217-255 roll comes after it)
  berries    PSNCUREBERRY .. BITTER_BERRY: each cures its own status (and only it), is eaten (the party struct too for the player),
             prints the recovery text; PRZCUREBERRY recomputes the Speed of a paralysed holder; a berry with nothing to cure is kept;
             a holder that poison has just fainted keeps it; BAIE MIRACLE still cures anything (the refactor kept its behaviour)
  lure       the MODERN catch odds of the LURE_BALL (x3 on a Water type, x1 otherwise; POKE, GREAT and ULTRA are unchanged), by the exact
             roll of t12; the Gen 1 formula treats it as a POKE BALL (the range of Rand1 and the ball factor)
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from held_battle import BattleRun  # noqa: E402

ok = True


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


r = BattleRun("b14i_battle")
C = r.C
RULES = (False, True)
BIG = 999


def rule(modern):
    return "MODERN" if modern else "GEN 1"


def duel(modern, side, item, move, kind="trainer", seed=0, **kw):
    """The holder (`side`) attacks with `move`, the other side splashes: the damage dealt to the other. Both are slow: the critical rate of
    the Gen 1 formula follows the Speed, and a critical hit has its own roll (the item's extra cycles move the frame the draw is made on)."""
    mine, other = ("p_", "e_") if side == 0 else ("e_", "p_")
    args = {mine + "item": item, mine + "moves": (move,), mine + "speed": 20, other + "speed": 10, other + "max": BIG, other + "hp": BIG,
            mine + "max": 300, other + "types": ("NORMAL", "NORMAL"), mine + "attack": 400, mine + "special": 400, mine + "hp": 300,
            mine + "level": 50, other + "level": 50}
    args.update(kw)
    r.setup(kind, modern, **args)
    texts, _ = r.turn(seed=seed)
    return BIG - r.hp(1 - side), any("critique" in t for t in texts)


def pair(modern, side, item, move, **kw):
    """(damage without the item, damage with it) of the same turn, from the first seed where neither turn is a critical hit (a critical hit
    has its own damage roll, which the item's extra cycles move: the factor is measured on turns that have none)."""
    for seed in range(8):
        base, crit1 = duel(modern, side, 0, move, seed=seed, **kw)
        got, crit2 = duel(modern, side, item, move, seed=seed, **kw)
        if not (crit1 or crit2):
            return base, got
    raise SystemExit(f"a critical hit on 8 seeds: {modern} {side} {item} {move}")


def near(got, want):
    return abs(got - want) <= 3


# ---------------------------------------------------------------- the type boosters
BOOSTERS = [("CHARCOAL", "EMBER"), ("HARD_STONE", "ROCK_THROW"), ("MAGNET", "THUNDERSHOCK"), ("MIRACLE_SEED", "VINE_WHIP"),
            ("MYSTIC_WATER", "WATER_GUN"), ("POISON_BARB", "SLUDGE"), ("SHARP_BEAK", "WING_ATTACK"), ("SOFT_SAND", "EARTHQUAKE"),
            ("PINK_BOW", "TACKLE"),
            # Lot 15d: the second range, after the two treasures (BLACKBELT_I .. SPELL_TAG)
            ("BLACKBELT_I", "SUBMISSION"), ("BLACKGLASSES", "CRUNCH"), ("DRAGON_FANG", "DRAGON_CLAW"), ("NEVERMELTICE", "ICE_BEAM"),
            ("SPELL_TAG", "SHADOW_BALL")]
# a Poison move poisons its target (the poison tick is counted in the damage dealt): a Poison-type target cannot be, and resists, so the hit is made harder
KW = {"POISON_BARB": {side: {("e_" if side == 0 else "p_") + "types": ("POISON", "POISON"), ("p_" if side == 0 else "e_") + "level": 100,
                             ("p_" if side == 0 else "e_") + "attack": 900, ("p_" if side == 0 else "e_") + "special": 900} for side in (0, 1)}}
# a Ghost move cannot hit the Normal-type target of the duel: SPELL_TAG's target is a Water type (Lot 15d)
KW["SPELL_TAG"] = {side: {("e_" if side == 0 else "p_") + "types": ("WATER", "WATER")} for side in (0, 1)}
OTHER = {"PINK_BOW": "EMBER", "NEVERMELTICE": "EMBER"}  # a move of another type for the control turn (TACKLE is Normal: PINK_BOW's own type; an Ice item is Fire-resisted...)
for item, move in BOOSTERS:
    off_move = OTHER.get(item, "TACKLE")
    for modern in RULES:
        for side in (0, 1):
            tag = f"{rule(modern)}, {'player' if side == 0 else 'enemy'} holds {item}"
            base, got = pair(modern, side, item, move, **KW.get(item, {}).get(side, {}))
            report(base > 60 and near(got, base * 11 // 10), f"{tag}: a {move} hit {base} -> {got} (want {base * 11 // 10})")
            base, got = pair(modern, side, item, off_move)
            report(base > 60 and got == base, f"{tag}: a {off_move} hit is unchanged ({base} -> {got})")

# the boost stacks with the older items (LIFE_ORB is x13/10 on its own): not both at once, one item is held; a no-damage move is no hit
for modern in RULES:
    report(duel(modern, 0, "CHARCOAL", "SPLASH")[0] == 0, f"{rule(modern)}: CHARCOAL with SPLASH: no damage, nothing happens")

# ---------------------------------------------------------------- the status berries
# berry, status of the holder (a byte of the status register), what the berry leaves, text
PSN, PAR, FRZ, BRN = (1 << C(n) for n in ("PSN", "PAR", "FRZ", "BRN"))
SLP = 3  # a sleep counter
BERRIES = [("PSNCUREBERRY", PSN), ("PRZCUREBERRY", PAR), ("BURNT_BERRY", FRZ), ("ICE_BERRY", BRN), ("MINT_BERRY", SLP)]


def holder_state(side):
    pre = "wBattleMon" if side == 0 else "wEnemyMon"
    return r.gx.r8(pre + "Status")


for kind in ("wild", "trainer"):
    for modern in RULES:
        for side in (0, 1):
            hold = "p_" if side == 0 else "e_"
            tag = f"{kind}, {rule(modern)}, {'player' if side == 0 else 'enemy'}"
            for berry, status in BERRIES:
                # the matching status: cured, eaten
                r.setup(kind, modern, **{hold + "item": berry, hold + "status": status})
                texts, _ = r.turn()
                report(holder_state(side) == 0 and r.item(side) == 0 and any("récupère" in t for t in texts),
                       f"{tag}: {berry} cures status ${status:02X}: status {holder_state(side)}, item {r.item(side)}, texts {texts[-2:]}")
                if side == 0:
                    report(r.gx.r8("wPartyMon1Item") == 0, f"{tag}: {berry} eaten: the party struct is cleared too")
                # another status: untouched, kept (a trainer's own AI cures its Pokémon's status with its items: wild foes, or the player's side)
                if kind == "wild" or side == 0:
                    other = [s for b, s in BERRIES if b != berry][0]
                    r.setup(kind, modern, **{hold + "item": berry, hold + "status": other})
                    r.turn()
                    still = holder_state(side)
                    report(r.item(side) == C(berry) and (still & other if other != SLP else still), f"{tag}: {berry} does nothing for status ${other:02X}: kept, status ${still:02X}")
            # a berry with nothing to cure: kept
            r.setup(kind, modern, **{hold + "item": "PSNCUREBERRY"})
            r.turn()
            report(r.item(side) == C("PSNCUREBERRY"), f"{tag}: PSNCUREBERRY with no status: kept")

# BITTER_BERRY: confusion (the bit of BattleStatus1 and its counter), nothing else
for kind in ("wild", "trainer"):
    for modern in RULES:
        for side in (0, 1):
            hold = "p_" if side == 0 else "e_"
            st1 = "wPlayerBattleStatus1" if side == 0 else "wEnemyBattleStatus1"
            ctr = "wPlayerConfusedCounter" if side == 0 else "wEnemyConfusedCounter"
            tag = f"{kind}, {rule(modern)}, {'player' if side == 0 else 'enemy'}"
            r.setup(kind, modern, **{hold + "item": "BITTER_BERRY", hold + "moves": ("SPLASH",)})
            r.gx.w8(st1, r.gx.r8(st1) | 1 << C("CONFUSED"))
            r.gx.w8(ctr, 5)
            texts, _ = r.turn()
            report(not r.gx.r8(st1) >> C("CONFUSED") & 1 and r.item(side) == 0, f"{tag}: BITTER_BERRY cures confusion and is eaten ({texts[-2:]})")
            if kind == "wild" or side == 0:
                r.setup(kind, modern, **{hold + "item": "BITTER_BERRY", hold + "status": PSN})
                r.turn()
                report(r.item(side) == C("BITTER_BERRY") and holder_state(side) & PSN, f"{tag}: BITTER_BERRY does not cure poison")
            r.setup(kind, modern, **{hold + "item": "PSNCUREBERRY"})
            r.gx.w8(st1, r.gx.r8(st1) | 1 << C("CONFUSED"))
            r.gx.w8(ctr, 5)
            r.turn()
            report(r.item(side) == C("PSNCUREBERRY"), f"{tag}: PSNCUREBERRY does not cure confusion")

# PRZCUREBERRY recomputes the Speed the paralysis cut (as BAIE MIRACLE does)
for kind in ("wild", "trainer"):
    for modern in RULES:
        for side in (0, 1):
            hold = "p_" if side == 0 else "e_"
            unmod = "wPlayerMonUnmodified" if side == 0 else "wEnemyMonUnmodified"
            cur = "wBattleMon" if side == 0 else "wEnemyMon"
            badge = (lambda v: v + v // 8) if side == 0 else (lambda v: v)
            r.setup(kind, modern, **{hold + "item": "PRZCUREBERRY", hold + "status": PAR, hold + "speed": 25})
            r.gx.w16(unmod + "Speed", 100)
            r.turn()
            speed = r.gx.r16(cur + "Speed")
            report(holder_state(side) == 0 and speed == badge(100), f"{kind}, {rule(modern)}, side {side}: PRZCUREBERRY restores the Speed ({speed}, want {badge(100)})")
            r.setup(kind, modern, **{hold + "item": "ICE_BERRY", hold + "status": BRN, hold + "attack": 40})
            r.gx.w16(unmod + "Attack", 80)
            r.turn()
            attack = r.gx.r16(cur + "Attack")
            report(holder_state(side) == 0 and attack == badge(80), f"{kind}, {rule(modern)}, side {side}: ICE_BERRY restores the Attack the burn halved ({attack}, want {badge(80)})")

# a holder that poison has just fainted keeps its berry
for modern in RULES:
    r.setup("wild", modern, p_item="PSNCUREBERRY", p_status=PSN, p_hp=1, p_speed=200, e_speed=10)
    r.turn(stop_on_faint=True)
    report(r.hp(0) == 0 and r.gx.r8("wPartyMon1Item") == C("PSNCUREBERRY"), f"{rule(modern)}: a holder that fainted from poison keeps its PSNCUREBERRY")

# BAIE MIRACLE (the refactored routine): any status, confusion, nothing, and the toxic counter
for kind in ("wild", "trainer"):
    for modern in RULES:
        for side in (0, 1):
            hold = "p_" if side == 0 else "e_"
            tag = f"{kind}, {rule(modern)}, side {side}"
            for status in (PSN, PAR, FRZ, BRN, SLP):
                r.setup(kind, modern, **{hold + "item": "MIRACLEBERRY", hold + "status": status})
                r.turn()
                report(holder_state(side) == 0 and r.item(side) == 0, f"{tag}: BAIE MIRACLE cures ${status:02X}")
            st1 = "wPlayerBattleStatus1" if side == 0 else "wEnemyBattleStatus1"
            r.setup(kind, modern, **{hold + "item": "MIRACLEBERRY"})
            r.gx.w8(st1, r.gx.r8(st1) | 1 << C("CONFUSED"))
            r.gx.w8("wPlayerConfusedCounter" if side == 0 else "wEnemyConfusedCounter", 5)
            r.turn()
            report(not r.gx.r8(st1) >> C("CONFUSED") & 1 and r.item(side) == 0, f"{tag}: BAIE MIRACLE cures confusion")
            r.setup(kind, modern, **{hold + "item": "MIRACLEBERRY"})
            r.turn()
            report(r.item(side) == C("MIRACLEBERRY"), f"{tag}: BAIE MIRACLE with nothing to cure: kept")

# ---------------------------------------------------------------- the Lure Ball, by the exact roll of the catch formula
gx = r.gx
CALC = gx.sym["ModernCatchCalc"][1]
RANDOM_BANK, RANDOM_ADDR = gx.sym["Random"]
rf = gx.pb.register_file
forced = {"r": 0}


def forced_random(_):
    sp = rf.SP
    ret = gx.pb.memory[sp] | gx.pb.memory[sp + 1] << 8
    if CALC <= ret < CALC + 0x300:
        rf.A = forced["r"]
        rf.PC = ret
        rf.SP = sp + 2


gx.pb.hook_register(RANDOM_BANK, RANDOM_ADDR, forced_random, None)


def formula(ball, rate, maxhp, hp, status, water):
    if maxhp > 255:
        maxhp, hp = maxhp >> 2, hp >> 2
    maxhp = maxhp or 1
    halves = {"POKE_BALL": 2, "ULTRA_BALL": 4, "LURE_BALL": 6 if water else 2}.get(ball, 3)
    a = (3 * maxhp - 2 * hp) * rate * halves // maxhp // 3
    return a * (2 if not status else 5 if status & (FRZ | 7) else 3) // 4


CASES = [("LURE_BALL", 45, 300, 300, 0, ("WATER", "WATER")), ("LURE_BALL", 45, 300, 300, 0, ("WATER", "FLYING")), ("LURE_BALL", 45, 300, 300, 0, ("GRASS", "WATER")),
         ("LURE_BALL", 45, 300, 300, 0, ("NORMAL", "NORMAL")), ("LURE_BALL", 45, 300, 300, 0, ("FIRE", "FLYING")), ("LURE_BALL", 120, 120, 60, PAR, ("WATER", "WATER")),
         ("LURE_BALL", 30, 200, 20, 0, ("NORMAL", "NORMAL")), ("POKE_BALL", 45, 300, 300, 0, ("WATER", "WATER")), ("GREAT_BALL", 45, 300, 300, 0, ("WATER", "WATER")),
         ("ULTRA_BALL", 45, 300, 300, 0, ("WATER", "WATER"))]
r.gx.w8("wOptions2", gx.r8("wOptions2") & ~(1 << C("BIT_GEN1_BATTLE_RULES")))
for ball, rate, maxhp, hp, status, types in CASES:
    gx.w8("wCurItem", C(ball))
    gx.w8("wEnemyMonActualCatchRate", rate)
    gx.w16("wEnemyMonMaxHP", maxhp)
    gx.w16("wEnemyMonHP", hp)
    gx.w8("wEnemyMonStatus", status)
    gx.w8("wEnemyMonType1", C(types[0]))
    gx.w8("wEnemyMonType2", C(types[1]))
    caught = 0
    for roll in range(256):
        forced["r"] = roll
        caught += bool(gx.call("ModernCatchCalc")["F"] & 0x10)
    a = formula(ball, rate, maxhp, hp, status, "WATER" in types)
    want = 256 if a >= 255 else max(a, 1)
    report(caught == want, f"MODERN catch: {ball} rate {rate} HP {hp}/{maxhp} status ${status:02X} types {types}: caught {caught}/256 (a = {a}, want {want})")
gx.pb.hook_deregister(RANDOM_BANK, RANDOM_ADDR)

# the Gen 1 formula: ItemUseBall's tests treat the LURE_BALL as the POKE_BALL (the ranges, the ball factor 12): the code, not the odds
rom = pathlib.Path(__file__).resolve().parents[4]
src = (rom / "engine/items/item_effects.asm").read_text()
report(src.count("cp LURE_BALL") == 2 and "cp GREAT_BALL" in src, "Gen 1: the Rand1 range and BallFactor2 test LURE_BALL beside POKE_BALL (BallFactor is 12 for every ball but the GREAT_BALL)")

gx.close()
print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
