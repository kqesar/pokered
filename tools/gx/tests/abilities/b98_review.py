"""B9.8 review fixes (docs/abilities.md "In battle"): one check per finding of the Opus review.

  C1  HOOK_ABILITY_MEGA: the cache of each side takes the ability of its Mega form (player alone, enemy alone, both),
      the entry effect runs only if the ability changed
  I1  TWINEEDLE hits twice against IMMUNITY / ECRAN POUDRE
  I2  shift style: the enemy's entry waits for the player's switch (it must hit the new Pokémon)
  I3  double KO: the player's entry waits for the next foe
  I4  FUITE and BOULE FUMEE beat PIEGE SABLE / MAGNEPIEGE (Gen 3 order); a trapped run does not cost the turn
  M1  RECOLTE: only the holder's own berry (the record is cleared at send-out)
  M2  BATTANT does not react to HAZE          M3  a substitute stops PUANTEUR and the contact abilities
  M4  the Smart AI sees sound moves and status immunities
  M5  GUTS on a burned critical hit is x1.5   M6  ROCHE ROYALE vs ATTENTION / ECRAN POUDRE
  M8  MATINAL shortens REPOS and POSE SPORE's sleep    M9  TRANSFORM copies the ability of its target"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from ability_battle import AbilityRun, SIDES

ok = True


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


r = AbilityRun("b98_review")
gx = r.gx
C = r.C
CARRY = 0x10
SIDE = ("player", "enemy")
play = r.play


def live(kind="trainer", **kw):
    r.setup_ab(kind, True, **kw)
    gx.w8("wLinkState", 0)
    gx.w8("hWhoseTurn", 0)


def cache(side):
    return gx.r8("wPlayerAbility" if side == 0 else "wEnemyAbility")


# ---------------------------------------------------------------- C1: HOOK_ABILITY_MEGA
_bank, _addr = gx.sym["MegaAbilities"]
TABLE = list(gx.rom_path.read_bytes()[_bank * 0x4000 + _addr - 0x4000:][:C("NUM_MEGA_FORMS")])
TRACE = C("ABILITY_TRACE")
FORMS = [(i + 1, a) for i, a in enumerate(TABLE) if 0 < a <= C("ABILITY_LAST_ACTIVE")]
_FORMS = ["THICK_FAT", "TOUGH_CLAWS", "DROUGHT", "MEGA_LAUNCHER", "ADAPTABILITY", "NO_GUARD", "TRACE", "SHELL_ARMOR", "SHADOW_TAG", "PARENTAL_BOND", "AERILATE",
          "MOLD_BREAKER", "TOUGH_CLAWS", "STEADFAST", "INSOMNIA", "SAND_FORCE", "TECHNICIAN", "SAND_STREAM", "FILTER", "AERILATE"]  # stage 4: every form
WANT_FORMS = [(i + 1, C("ABILITY_" + n)) for i, n in enumerate(_FORMS)]
report(FORMS == WANT_FORMS, f"the Mega forms (form, ability): {FORMS}")


def mega(side, forms):
    """Both sides' Mega slots are set as a Mega Evolution does; AbilityMega runs for `side`."""
    live("wild", p_ab="OVERGROW", e_ab="BLAZE")
    for s in SIDES:
        form = forms[s]
        gx.w8("wPlayerMegaForm" if s == 0 else "wEnemyMegaForm", form)
        pos = (gx.r8("wPlayerMonNumber") if s == 0 else gx.r8("wEnemyMonPartyPos")) + 1
        gx.w8("wPlayerMegaSlot" if s == 0 else "wEnemyMegaSlot", pos if form else 0)
    gx.w8("hWhoseTurn", side)
    gx.call("AbilityMega")


for form, ab in FORMS:
    for side in SIDES:
        for other in (0, FORMS[0][0] if form != FORMS[0][0] else FORMS[1][0]):
            forms = [0, 0]
            forms[side] = form
            forms[1 - side] = other
            mega(side, forms)
            got = cache(side)
            want = ab
            if ab == TRACE:   # CALQUE copies the foe (BLAZE / OVERGROW) on entry
                want = C("ABILITY_BLAZE") if side == 0 else C("ABILITY_OVERGROW")
            report(got == want, f"Mega form {form} ({ab}) on the {SIDE[side]} side, the other side form {other}: "
                                f"cache {got} (want {want})")
            untouched = cache(1 - side) == (C("ABILITY_BLAZE") if side == 0 else C("ABILITY_OVERGROW"))
            report(untouched, f"  the other side's cache is not written ({cache(1 - side)})")
# both sides Mega, each one in turn
f1, a1 = next(x for x in FORMS if x[1] != TRACE)
f2, a2 = next(x for x in FORMS if x[1] != TRACE and x[1] != a1)
mega(0, [f1, f2])
mega_p = cache(0)
gx.w8("hWhoseTurn", 1)
gx.call("AbilityMega")
report(mega_p == a1 and cache(0) == a1 and cache(1) == a2,
       f"both Mega: player {cache(0)} (want {a1}), enemy {cache(1)} (want {a2})")
# the entry effect only if the ability changed: CALQUE already there is not run again (it would copy the foe)
form_trace = next(f for f, a in FORMS if a == TRACE)
for side in SIDES:
    live("wild", p_ab="OVERGROW", e_ab="BLAZE")
    gx.w8("wPlayerMegaForm" if side == 0 else "wEnemyMegaForm", form_trace)
    pos = (gx.r8("wPlayerMonNumber") if side == 0 else gx.r8("wEnemyMonPartyPos")) + 1
    gx.w8("wPlayerMegaSlot" if side == 0 else "wEnemyMegaSlot", pos)
    gx.w8("wPlayerAbility" if side == 0 else "wEnemyAbility", TRACE)
    gx.w8("hWhoseTurn", side)
    gx.call("AbilityMega")
    report(cache(side) == TRACE, f"CALQUE already held, {SIDE[side]} Mega: no second entry (cache {cache(side)}, want {TRACE})")
# rules off (a link battle): nothing is written
live("wild", p_ab=0, e_ab=0)
gx.w8("wLinkState", C("LINK_STATE_BATTLING"))
gx.w8("wPlayerMegaForm", FORMS[0][0])
gx.w8("hWhoseTurn", 0)
gx.call("AbilityMega")
report(cache(0) == 0, "AbilityMega in a link battle writes nothing")

# ---------------------------------------------------------------- I1: TWINEEDLE
for side in SIDES:
    base = play("trainer", side, 0, atk=1 - side, move="TWINEEDLE")
    for ab in ("IMMUNITY", "SHIELD_DUST"):
        got = play("trainer", side, ab, atk=1 - side, move="TWINEEDLE")
        report(base.dmg(side) > 40 and got.dmg(side) == base.dmg(side),
               f"TWINEEDLE vs {ab}, {SIDE[side]} holds: damage {got.dmg(side)} (no ability: {base.dmg(side)}), two hits")
        report(not got.status[side] & (1 << C("PSN")), f"  no poison ({got.status[side]:02X})")

# ---------------------------------------------------------------- I2: shift style
for foe_item in (0,):
    live(e_ab="INTIMIDATE")
    gx.w8("wCurrentMenuItem", 0)
    gx.call("AbilityEntryEnemy")
    report(gx.r8("wPlayerMonAttackMod") == 7 and gx.r8("wCurrentMenuItem") == 0
           and gx.r8("wBattleGXFlags") >> C("BIT_BATTLE_ENEMY_ENTRY") & 1,
           f"shift style: the enemy's INTIMIDATE waits (Attack stage {gx.r8('wPlayerMonAttackMod')}, flags ${gx.r8('wBattleGXFlags'):02X})")
    gx.call("AbilityEntryPlayer")   # SwitchPlayerMon -> SendOutMon: the new Pokémon is out
    report(gx.r8("wPlayerMonAttackMod") == 6 and not gx.r8("wBattleGXFlags") >> C("BIT_BATTLE_ENEMY_ENTRY") & 1,
           f"  the switched-in Pokémon is intimidated (stage {gx.r8('wPlayerMonAttackMod')})")
    live(e_ab="INTIMIDATE")
    gx.w8("wCurrentMenuItem", 1)   # SET style, or the switch was refused
    gx.call("AbilityEntryEnemy")
    report(gx.r8("wPlayerMonAttackMod") == 6, f"SET style: the enemy's INTIMIDATE works at once ({gx.r8('wPlayerMonAttackMod')})")

# ---------------------------------------------------------------- I3: double KO
live(p_ab="INTIMIDATE", e_ab="HYPER_CUTTER")
gx.w16("wEnemyMonHP", 0)
gx.call("AbilityEntryPlayer")
report(gx.r8("wEnemyMonAttackMod") == 7 and gx.r8("wBattleGXFlags") >> C("BIT_BATTLE_PLAYER_ENTRY") & 1,
       f"double KO: INTIMIDATE does not hit a fainted foe (stage {gx.r8('wEnemyMonAttackMod')}), it waits (${gx.r8('wBattleGXFlags'):02X})")
live(p_ab="TRACE", e_ab="LEVITATE")
gx.w16("wEnemyMonHP", 0)
gx.call("AbilityEntryPlayer")
report(cache(0) == C("ABILITY_TRACE"), f"double KO: CALQUE does not copy a fainted foe ({cache(0)})")
# the next foe comes: its own entry, then the player's
live(p_ab="TRACE", e_ab="LEVITATE")
gx.w8("wBattleGXFlags", 1 << C("BIT_BATTLE_PLAYER_ENTRY"))
gx.w8("wCurrentMenuItem", 1)
gx.call("AbilityEntryEnemy")
report(cache(0) == C("ABILITY_LEVITATE") and not gx.r8("wBattleGXFlags") >> C("BIT_BATTLE_PLAYER_ENTRY") & 1,
       f"  the next foe is out: CALQUE copies it ({cache(0)}), the flag is gone")
live(p_ab="INTIMIDATE", e_ab="INTIMIDATE")
gx.w8("wBattleGXFlags", 1 << C("BIT_BATTLE_PLAYER_ENTRY"))
gx.w8("wCurrentMenuItem", 1)
gx.call("AbilityEntryEnemy")
report(gx.r8("wPlayerMonAttackMod") == 6 and gx.r8("wEnemyMonAttackMod") == 6,
       f"  both INTIMIDATE after a double KO: player {gx.r8('wPlayerMonAttackMod')}, enemy {gx.r8('wEnemyMonAttackMod')}")

# ---------------------------------------------------------------- I4: escape and trap, Gen 3 order
_de = gx.sym["wEnemyMonSpeed"][1]
SPEED = {"HL": gx.sym["wBattleMonSpeed"][1], "D": _de >> 8, "E": _de & 0xFF}


def run(p_ab, e_ab, p_item=0, p_types=("NORMAL", "NORMAL")):
    live("wild", p_ab=p_ab, e_ab=e_ab, p_item=p_item, p_types=p_types)
    gx.w8("wActionResultOrTookBattleTurn", 0)
    gx.w8("wNumRunAttempts", 0)
    gx.w8("wBattleResult", 0)
    got = gx.call("TryRunningFromBattle", regs=SPEED, max_frames=3000)
    return bool(got["F"] & CARRY), gx.r8("wActionResultOrTookBattleTurn")


for p_ab, e_ab, item, types, want_escape, what in (
        ("RUN_AWAY", "ARENA_TRAP", 0, ("NORMAL", "NORMAL"), True, "FUITE vs PIEGE SABLE"),
        (0, "ARENA_TRAP", "SMOKE_BALL", ("NORMAL", "NORMAL"), True, "BOULE FUMEE vs PIEGE SABLE"),
        (0, "MAGNET_PULL", "SMOKE_BALL", ("STEEL", "STEEL"), True, "BOULE FUMEE vs MAGNEPIEGE"),
        ("RUN_AWAY", "MAGNET_PULL", 0, ("STEEL", "STEEL"), True, "FUITE vs MAGNEPIEGE"),
        (0, "ARENA_TRAP", 0, ("NORMAL", "NORMAL"), False, "no way out of PIEGE SABLE"),
        (0, "MAGNET_PULL", 0, ("STEEL", "STEEL"), False, "no way out of MAGNEPIEGE")):
    escaped, turn = run(p_ab, e_ab, item, types)
    report(escaped == want_escape and (want_escape or turn == 0),
           f"{what}: escaped {escaped} (want {want_escape}), turn lost flag {turn} (a trapped run keeps the turn: 0)")

# ---------------------------------------------------------------- M1: RECOLTE, only the holder's berry
for side in SIDES:
    live("wild")
    mask_own = 0b11 << (2 * side)
    gx.w8("wBattleGXFlags2", 0b1111)
    gx.call("AbilityLoadPlayer" if side == 0 else "AbilityLoadEnemy")
    got = gx.r8("wBattleGXFlags2")
    report(got == 0b1111 & ~mask_own, f"send-out of the {SIDE[side]} side clears its berry record only (${got:02X})")
live("wild", p_ab="HARVEST", p_moves=("SPLASH",), e_moves=("SPLASH",))
gx.w8("wBattleGXFlags2", 1)   # the team-mate's BERRY
gx.call("AbilityLoadPlayer")
gx.w8("wPlayerAbility", C("ABILITY_HARVEST"))
r.turn(held_rnd=[0] * 4)
report(r.item(0) == 0, f"HARVEST never had a berry: nothing comes back (item {r.item(0)})")

# ---------------------------------------------------------------- M2: BATTANT and HAZE
for side in SIDES:
    got = play("wild", side, "COMPETITIVE", atk=1 - side, move="HAZE")
    report(got.mods[side][3] == 7, f"COMPETITIVE vs HAZE, {SIDE[side]} holds: Sp. Atk stage {got.mods[side][3]} (want 7)")
    got = play("wild", side, "COMPETITIVE", move="GROWL")
    report(got.mods[side][3] == 9, f"  COMPETITIVE vs GROWL still works ({got.mods[side][3]})")


# ---------------------------------------------------------------- M3: a substitute stops the reactions
def substitute(side):
    def f(g):
        g.w8("wPlayerBattleStatus2" if side == 0 else "wEnemyBattleStatus2", 1 << C("HAS_SUBSTITUTE_UP"))
        g.w8("wPlayerSubstituteHP" if side == 0 else "wEnemySubstituteHP", 250)
    return f


for side in SIDES:
    foe = 1 - side
    for ab, st in (("STATIC", "PAR"), ("POISON_POINT", "PSN"), ("FLAME_BODY", "BRN")):
        got = play("wild", side, ab, move="TACKLE", held_rnd=(0,), before=substitute(side))
        report(not got.status[foe] and got.dmg(side) == 0,
               f"{ab} behind a substitute, {SIDE[side]} holds: attacker status ${got.status[foe]:02X}, HP lost {got.dmg(side)}")
    got = play("wild", side, "EFFECT_SPORE", move="TACKLE", held_rnd=(0, 0), before=substitute(side))
    report(not got.status[foe], f"EFFECT SPORE behind a substitute: nothing (${got.status[foe]:02X})")
    got = play("wild", side, "CURSED_BODY", move="TACKLE", held_rnd=(0,), before=substitute(side))
    report(not gx.r8("wPlayerDisabledMove" if foe == 0 else "wEnemyDisabledMove"), "CURSED BODY behind a substitute: nothing")
    # PUANTEUR: the holder hits a foe behind a substitute: the foe replies
    got = play("wild", side, "STENCH", atk=side, move="TACKLE", held_rnd=(0,), foe_move="TACKLE", before=substitute(foe))
    report(got.dmg(side) > 0, f"STENCH into a substitute, {SIDE[side]} holds: the foe replies ({got.dmg(side)})")

# ---------------------------------------------------------------- M4: the AI sees status immunities and sound
MOVES = gx.sym["Moves"]
RAW = gx.rom_path.read_bytes()


def ai(p_ab, move):
    live(p_ab=p_ab)
    base = MOVES[0] * 0x4000 + MOVES[1] - 0x4000 + (C(move) - 1) * 6
    raw = RAW[base:base + 6]
    gx.w8("wEnemyMoveNum", raw[0])
    gx.w8("wEnemyMoveEffect", raw[1])
    gx.w8("wEnemyMovePower", raw[2])
    gx.w8("wEnemyMoveType", raw[3])
    return bool(gx.call("AbilityAI")["F"] & CARRY)


for p_ab, mv, want in (("LIMBER", "THUNDER_WAVE", True), ("IMMUNITY", "TOXIC", True), ("INSOMNIA", "HYPNOSIS", True),
                       ("VITAL_SPIRIT", "SLEEP_POWDER", True), ("OWN_TEMPO", "CONFUSE_RAY", True),
                       ("SOUNDPROOF", "SING", True), ("SOUNDPROOF", "SUPERSONIC", True), ("SOUNDPROOF", "GROWL", True),
                       ("CLEAR_BODY", "GROWL", True), ("LEVITATE", "EARTHQUAKE", True),
                       (0, "THUNDER_WAVE", False), ("IMMUNITY", "THUNDER_WAVE", False), ("LIMBER", "TOXIC", False),
                       ("SOUNDPROOF", "HYPNOSIS", False), ("LEVITATE", "TACKLE", False), ("LIMBER", "THUNDERBOLT", False)):
    got = ai(p_ab, mv)
    report(got == want, f"the AI rates {mv} into {p_ab or 'no ability'}: useless {got} (want {want})")
live(p_ab="LIMBER")
gx.w8("wLinkState", C("LINK_STATE_BATTLING"))
gx.w8("wEnemyMoveEffect", C("PARALYZE_EFFECT"))
gx.w8("wEnemyMovePower", 0)
report(not gx.call("AbilityAI")["F"] & CARRY, "the AI in a link battle sees nothing")

# ---------------------------------------------------------------- M5: GUTS on a burned critical hit
for side in SIDES:
    for crit, mult in ((0, 3), (1, 1.5)):
        live("wild", p_ab="GUTS" if side == 0 else 0, e_ab="GUTS" if side == 1 else 0)
        gx.w8("hWhoseTurn", side)
        gx.w8("wBattleMonStatus" if side == 0 else "wEnemyMonStatus", 1 << C("BRN"))
        gx.w8("wMoveType", C("NORMAL"))
        gx.w8("wCriticalHitOrOHKO", crit)
        gx.w8("wPlayerMoveNum" if side == 0 else "wEnemyMoveNum", C("TACKLE"))  # HeldMoveIsSpecial reads it
        gx.w16("wDamage", 100)
        gx.call("AbilityDamage")
        got = gx.r8("wDamage") * 256 + gx.r8("wDamage", 1)
        report(abs(got - 100 * mult) <= 1, f"GUTS burned, critical {crit}, {SIDE[side]}: 100 -> {got} (want {100 * mult:.0f})")

# ---------------------------------------------------------------- M6: ROCHE ROYALE vs ATTENTION / ECRAN POUDRE
for side in SIDES:
    pre = "p_" if side == 1 else "e_"   # the attacker, the foe of the holder
    base = play("wild", side, 0, move="TACKLE", foe_move="TACKLE", held_rnd=(0,), **{pre + "item": "KINGS_ROCK"})
    report(base.dmg(1 - side) == 0 and base.dmg(side) > 0,
           f"ROCHE ROYALE, draw 0, no ability: the holder flinched ({SIDE[side]} holds; reply {base.dmg(1 - side)})")
    for ab in ("INNER_FOCUS", "SHIELD_DUST"):
        got = play("wild", side, ab, move="TACKLE", foe_move="TACKLE", held_rnd=(0,), **{pre + "item": "KINGS_ROCK"})
        report(got.dmg(1 - side) > 0, f"  {ab} stops it: the holder replies ({got.dmg(1 - side)})")

# ---------------------------------------------------------------- M8: MATINAL and the other sleeps
for side in SIDES:
    foe = 1 - side
    hp = {("p_hp" if side == 0 else "e_hp"): 100}
    base = play("wild", side, 0, atk=side, move="REST", **hp)
    got = play("wild", side, "EARLY_BIRD", atk=side, move="REST", **hp)
    a, b = base.status[side] & C("SLP_MASK"), got.status[side] & C("SLP_MASK")
    report(a == 3 and b == 2, f"MATINAL with REPOS, {SIDE[side]} holds: sleep counter {a} -> {b} (want 3 -> 2)")
    base = play("wild", side, "EFFECT_SPORE", move="TACKLE", held_rnd=(0, 200, 3))
    got = play("wild", side, "EFFECT_SPORE", move="TACKLE", held_rnd=(0, 200, 3), foe_ab="EARLY_BIRD")
    a, b = base.status[foe] & C("SLP_MASK"), got.status[foe] & C("SLP_MASK")
    report(a == 4 and b == 2, f"MATINAL on the attacker put to sleep by POSE SPORE, {SIDE[foe]} attacks: counter {a} -> {b} (want 4 -> 2)")

# ---------------------------------------------------------------- M9: TRANSFORM copies the ability of its target
for side in SIDES:
    play("wild", side, "STENCH", atk=side, move="TRANSFORM", foe_ab="LEVITATE")
    report(cache(side) == C("ABILITY_LEVITATE"),
           f"TRANSFORM, {SIDE[side]} side: the ability is the target's ({cache(side)}, want {C('ABILITY_LEVITATE')})")

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
