"""B9.8: the stage I abilities work in battle (docs/abilities.md "In battle").

One scripted battle (a turn of FIGHT) per ability family, for each side as the holder, in a trainer battle (the wild
battle is played for the families whose code differs: entry, escape, trap) under MODERN rules. The ability caches are
written after the Pokémon are, so the species does not matter. Secondary effects that BattleRandom decides (a status
from a move, a stat drop, a flinch) are played with the same fixed draw sequence with and without the ability: the
ability must turn the effect off on a seed where it happens. Damage factors compare the same turn with and without the
ability (both rolls come from the same sequence). The abilities that have no turn to play (entry, escape, accuracy)
are called one by one.

GEN 1 and link battles: b98_gen1_off.py, b98_link_off.py."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from ability_battle import AbilityRun, BIG, SIDES

ok = True


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


r = AbilityRun("b98_families")
gx = r.gx
C = r.C
SIDE = ("player", "enemy")
CARRY = 0x10


play = r.play


def label(kind, side, what):
    return f"{kind}, {SIDE[side]} holds: {what}"


KIND = "trainer"


# ---------------------------------------------------------------- type immunities and absorbs
IMM = (("LEVITATE", "EARTHQUAKE"), ("WATER_ABSORB", "SURF"), ("VOLT_ABSORB", "THUNDERSHOCK"),
       ("FLASH_FIRE", "EMBER"), ("LIGHTNING_ROD", "THUNDERSHOCK"), ("MOTOR_DRIVE", "THUNDERSHOCK"))
for side in SIDES:
    for ab, mv in IMM:
        base = play(KIND, side, 0, move=mv)
        got = play(KIND, side, ab, move=mv, **{("p_hp" if side == 0 else "e_hp"): 150})
        dealt = base.dmg(side)
        heal = {"WATER_ABSORB", "VOLT_ABSORB"}
        if ab in heal:
            hp = got.hp[side]
            want = 150 + 75
            report(base.dmg(side) > 20 and hp == want,
                   label(KIND, side, f"{ab} vs {mv}: HP {got.hp0[side]} -> {hp} (want {want}; no ability {dealt} damage)"))
        else:
            report(dealt > 20 and got.dmg(side) == 0 and got.said("de"),
                   label(KIND, side, f"{ab} vs {mv}: no damage (without it {dealt}), announced {got.texts[:1]}"))
        if ab == "LIGHTNING_ROD":
            report(got.mods[side][3] == 8, label(KIND, side, f"{ab}: Sp. Atk +1 (stage {got.mods[side][3]})"))
        if ab == "MOTOR_DRIVE":
            report(got.mods[side][2] == 8, label(KIND, side, f"{ab}: Speed +1 (stage {got.mods[side][2]})"))
        if ab == "FLASH_FIRE":
            bit = C("BIT_BATTLE_FLASH_FIRE_PLAYER") + side
            report(got.gx >> bit & 1, label(KIND, side, f"{ab}: the fire bit is set (${got.gx:02X})"))
    # a move of another type goes through
    got = play(KIND, side, "LEVITATE", move="TACKLE")
    report(got.dmg(side) > 20, label(KIND, side, f"LEVITATE vs TACKLE still hits ({got.dmg(side)})"))

# ---------------------------------------------------------------- the Flash Fire boost, the damage abilities
for side in SIDES:
    # FLASH FIRE: after the immunity the holder's fire moves are x1.5; played as two turns of the holder's side
    pre = "p_" if side == 0 else "e_"
    base = play(KIND, side, 0, atk=side, move="EMBER")
    gx.w8("wBattleGXFlags", gx.r8("wBattleGXFlags"))
    r.setup_ab(KIND, True, p_ab="FLASH_FIRE" if side == 0 else 0, e_ab="FLASH_FIRE" if side == 1 else 0,
               **{pre + "moves": ("EMBER",), pre + "speed": 200, pre + "attack": 300, pre + "special": 300,
                  ("e_" if side == 0 else "p_") + "types": ("NORMAL", "NORMAL"),
                  ("e_" if side == 0 else "p_") + "max": BIG, ("e_" if side == 0 else "p_") + "hp": BIG})
    gx.w8("wBattleGXFlags", 1 << (C("BIT_BATTLE_FLASH_FIRE_PLAYER") + side))
    hp0 = r.hp(1 - side)
    r.turn()
    got = hp0 - r.hp(1 - side)
    want = base.dmg(1 - side) * 3 // 2
    report(base.dmg(1 - side) > 20 and abs(got - want) <= 3,
           label(KIND, side, f"FLASH FIRE boost: {base.dmg(1 - side)} -> {got} (want {want})"))

PINCH = (("OVERGROW", "VINE_WHIP"), ("BLAZE", "EMBER"), ("TORRENT", "WATER_GUN"), ("SWARM", "TWINEEDLE"))
for side in SIDES:
    for ab, mv in PINCH:
        hp_key = "p_hp" if side == 0 else "e_hp"
        low = {hp_key: 100}
        base = play(KIND, side, 0, atk=side, move=mv, **low)
        # the same Pokémon, above a third of its HP
        high = play(KIND, side, ab, atk=side, move=mv, **{hp_key: 150})
        got = play(KIND, side, ab, atk=side, move=mv, **low)
        foe = 1 - side
        want = base.dmg(foe) * 3 // 2
        report(base.dmg(foe) > 20 and abs(got.dmg(foe) - want) <= 3 and high.dmg(foe) == base.dmg(foe),
               label(KIND, side, f"{ab} with {mv}: {base.dmg(foe)} -> {got.dmg(foe)} at 1/3 HP (want {want}), "
                                 f"{high.dmg(foe)} above"))
    # GUTS, ADAPTABILITY, SNIPER, THICK FAT, PIXILATE
    foe = 1 - side
    sp = "p_status" if side == 0 else "e_status"
    base = play("wild", side, 0, atk=side, move="TACKLE", **{sp: 1 << C("PSN")})
    got = play("wild", side, "GUTS", atk=side, move="TACKLE", **{sp: 1 << C("PSN")})
    report(base.dmg(foe) > 20 and abs(got.dmg(foe) - base.dmg(foe) * 3 // 2) <= 3,
           label(KIND, side, f"GUTS with a status: {base.dmg(foe)} -> {got.dmg(foe)}"))
    got = play("wild", side, "GUTS", atk=side, move="TACKLE")
    base = play("wild", side, 0, atk=side, move="TACKLE")
    report(got.dmg(foe) == base.dmg(foe), label(KIND, side, f"GUTS without a status unchanged ({got.dmg(foe)})"))
    # a burned GUTS user: the burn's halving is undone for a physical hit
    base = play("wild", side, 0, atk=side, move="TACKLE", **{sp: 1 << C("BRN"), ("p_attack" if side == 0 else "e_attack"): 150})
    burned = play("wild", side, "GUTS", atk=side, move="TACKLE",
                  **{sp: 1 << C("BRN"), ("p_attack" if side == 0 else "e_attack"): 150})
    report(abs(burned.dmg(foe) - base.dmg(foe) * 3) <= 4,
           label(KIND, side, f"GUTS burned: {base.dmg(foe)} -> {burned.dmg(foe)} (x3: x1.5 and the burn undone)"))
    # ADAPTABILITY: STAB x2 instead of x1.5
    ty = "p_types" if side == 0 else "e_types"
    stab = play("wild", side, 0, atk=side, move="TACKLE")
    got = play("wild", side, "ADAPTABILITY", atk=side, move="TACKLE")
    report(abs(got.dmg(foe) - stab.dmg(foe) * 4 // 3) <= 3,
           label(KIND, side, f"ADAPTABILITY with STAB: {stab.dmg(foe)} -> {got.dmg(foe)} (x4/3)"))
    # THICK FAT: the holder is the target
    base = play("wild", side, 0, move="EMBER")
    got = play("wild", side, "THICK_FAT", move="EMBER")
    report(base.dmg(side) > 20 and abs(got.dmg(side) - base.dmg(side) // 2) <= 2,
           label(KIND, side, f"THICK FAT vs EMBER: {base.dmg(side)} -> {got.dmg(side)}"))
    got = play("wild", side, "THICK_FAT", move="TACKLE")
    base = play("wild", side, 0, move="TACKLE")
    report(got.dmg(side) == base.dmg(side), label(KIND, side, f"THICK FAT vs TACKLE unchanged ({got.dmg(side)})"))

# ---------------------------------------------------------------- the infliction immunities
IMMUNE = (("LIMBER", "THUNDER_WAVE", "PAR"), ("INSOMNIA", "SLEEP_POWDER", "SLP"), ("VITAL_SPIRIT", "SLEEP_POWDER", "SLP"),
          ("IMMUNITY", "POISONPOWDER", "PSN"), ("IMMUNITY", "TOXIC", "PSN"))
for side in SIDES:
    for ab, mv, st in IMMUNE:
        # the move always hits (accuracy 255 / 255 in the fixed draws is not sure: scan some seeds)
        done = False
        for seed in range(0, 40, 3):
            base = play("wild", side, 0, move=mv, seed=seed)
            mask = C("SLP_MASK") if st == "SLP" else 1 << C(st)
            if base.status[side] & mask:
                got = play("wild", side, ab, move=mv, seed=seed)
                report(not got.status[side] & mask and got.said("de"),
                       label(KIND, side, f"{ab} vs {mv} (seed {seed}): status ${base.status[side]:02X} -> ${got.status[side]:02X}"))
                done = True
                break
        report(done, label(KIND, side, f"{ab}: a seed where {mv} lands exists"))

for side in SIDES:
    # CONFUSE RAY / OWN TEMPO
    for seed in range(0, 40, 3):
        base = play("wild", side, 0, move="CONFUSE_RAY", seed=seed)
        conf = lambda x: x.said("dingue")
        if conf(base):
            got = play("wild", side, "OWN_TEMPO", move="CONFUSE_RAY", seed=seed)
            report(not conf(got), label(KIND, side, f"OWN TEMPO vs CONFUSE RAY: {base.texts[-2:]} -> {got.texts[-2:]}"))
            break
    else:
        report(False, label(KIND, side, "OWN TEMPO: no seed confuses"))

# ---------------------------------------------------------------- stats: CLEAR BODY, HYPER CUTTER, KEEN EYE
for side in SIDES:
    for ab, mv, idx, drop in (("CLEAR_BODY", "GROWL", 0, True), ("HYPER_CUTTER", "GROWL", 0, True),
                              ("HYPER_CUTTER", "LEER", 1, False), ("KEEN_EYE", "SAND_ATTACK", 4, True),
                              ("CLEAR_BODY", "LEER", 1, True)):
        seed = 0
        base = play("wild", side, 0, move=mv, seed=seed)
        got = play("wild", side, ab, move=mv, seed=seed)
        want_base = base.mods[side][idx]
        report(want_base == 6 and (got.mods[side][idx] == 7 if drop else got.mods[side][idx] == 6),
               label(KIND, side, f"{ab} vs {mv}: stage {want_base} -> {got.mods[side][idx]} ({'blocked' if drop else 'not blocked'})"))
    # COMPETITIVE: the drop is followed by Sp. Atk +2 (a drop that happened)
    got = play(KIND, side, "COMPETITIVE", move="GROWL")
    report(got.mods[side][0] == 6 and got.mods[side][3] == 9,
           label(KIND, side, f"COMPETITIVE vs GROWL: Atk {got.mods[side][0]}, Sp. Atk {got.mods[side][3]} (want 6 / 9)"))
    # RATTLED
    got = play(KIND, side, "RATTLED", move="LICK")
    report(got.mods[side][2] == 8 or got.dmg(side) == 0,
           label(KIND, side, f"RATTLED hit by a Ghost move: Speed stage {got.mods[side][2]}, damage {got.dmg(side)}"))

# ---------------------------------------------------------------- contact, STENCH, CURSED BODY
for side in SIDES:
    foe = 1 - side
    for ab, st in (("STATIC", "PAR"), ("POISON_POINT", "PSN"), ("FLAME_BODY", "BRN")):
        mask = 1 << C(st)
        got = play("wild", side, ab, move="TACKLE", held_rnd=(0,))
        report(got.status[foe] & mask, label(KIND, side, f"{ab} vs a contact move: attacker ${got.status[foe]:02X}"))
        got = play("wild", side, ab, move="TACKLE", held_rnd=(255,))
        report(not got.status[foe], label(KIND, side, f"{ab}: draw 255 -> nothing"))
        got = play("wild", side, ab, move="WATER_GUN", held_rnd=(0,))
        report(not got.status[foe], label(KIND, side, f"{ab} vs a non-contact move: nothing"))
    got = play("wild", side, "EFFECT_SPORE", move="TACKLE", held_rnd=(0, 0))
    report(got.status[foe] & (1 << C("PSN")), label(KIND, side, f"EFFECT SPORE, draws 0 0: poison ${got.status[foe]:02X}"))
    got = play("wild", side, "EFFECT_SPORE", move="TACKLE", held_rnd=(0, 100))
    report(got.status[foe] & (1 << C("PAR")), label(KIND, side, f"EFFECT SPORE, draws 0 100: paralysis ${got.status[foe]:02X}"))
    got = play("wild", side, "EFFECT_SPORE", move="TACKLE", held_rnd=(0, 200))
    report(got.status[foe] & C("SLP_MASK"), label(KIND, side, f"EFFECT SPORE, draws 0 200: sleep ${got.status[foe]:02X}"))
    # a poisoned attacker cannot be poisoned again by POISON POINT; STATIC is blocked by IMMUNITY of the attacker
    got = play("wild", side, "STATIC", move="TACKLE", held_rnd=(0,), foe_ab="LIMBER")
    report(not got.status[foe], label(KIND, side, "STATIC vs a LIMBER attacker: nothing"))
    # PUANTEUR: the holder's hit can flinch the foe, which would move second
    for draw, want_hit in ((0, False), (255, True)):
        got = play("wild", side, "STENCH", atk=side, move="TACKLE", held_rnd=(draw,), foe_move="TACKLE")
        report((got.dmg(side) > 0) == want_hit,
               label(KIND, side, f"STENCH, draw {draw}: the foe's reply deals {got.dmg(side)} (hits: {want_hit})"))

# ---------------------------------------------------------------- STURDY
for side in SIDES:
    big = {"e_attack": 2000, "e_level": 100} if side == 0 else {"p_attack": 2000, "p_level": 100}
    for ab, want in (("STURDY", 1), (0, 0)):
        got = play(KIND, side, ab, move="TACKLE", **big)
        report(got.hp[side] == want, label(KIND, side, f"{ab or 'no ability'}: lethal hit at full HP leaves {got.hp[side]}"))
    low = {"p_hp": 200} if side == 0 else {"e_hp": 200}
    got = play(KIND, side, "STURDY", move="TACKLE", **big, **low)
    report(got.hp[side] == 0, label(KIND, side, f"STURDY below full HP: faints ({got.hp[side]})"))
    got = play(KIND, side, "STURDY", move="FISSURE")
    report(got.dmg(side) == 0, label(KIND, side, f"STURDY vs FISSURE: no damage ({got.dmg(side)}), {got.texts[:2]}"))

# ---------------------------------------------------------------- MOITEUR, ANTI-BRUIT, MAGIC GUARD, end of turn
for side in SIDES:
    foe = 1 - side
    got = play(KIND, side, "DAMP", atk=side, move="EXPLOSION")
    report(got.hp[side] > 0 and got.dmg(foe) == 0, label(KIND, side, f"DAMP: its own EXPLOSION fails ({got.texts[:2]})"))
    got = play(KIND, side, "DAMP", move="EXPLOSION")
    report(got.hp[foe] > 0 and got.dmg(side) == 0, label(KIND, side, f"DAMP: the foe's EXPLOSION fails ({got.texts[:2]})"))
    got = play(KIND, side, 0, move="EXPLOSION")
    report(got.dmg(side) > 20, label(KIND, side, f"EXPLOSION without DAMP hits ({got.dmg(side)})"))
    got = play(KIND, side, "SOUNDPROOF", move="SING")
    base = play(KIND, side, 0, move="SING")
    report(not got.status[side] & C("SLP_MASK"), label(KIND, side, f"SOUNDPROOF vs SING: status ${got.status[side]:02X}"))

    sp = "p_status" if side == 0 else "e_status"
    mx = "p_hp" if side == 0 else "e_hp"
    hp = {mx: 160, ("p_max" if side == 0 else "e_max"): 160}
    base = play("wild", side, 0, move="SPLASH", **{sp: 1 << C("PSN")}, **hp)
    got = play("wild", side, "MAGIC_GUARD", move="SPLASH", **{sp: 1 << C("PSN")}, **hp)
    report(base.hp[side] < 160 and got.hp[side] == 160,
           label(KIND, side, f"MAGIC GUARD: poison {base.hp[side]} -> {got.hp[side]} (max 160)"))


# ================================================================ routines called one by one on a live battle
def live(kind="trainer", **kw):
    r.setup_ab(kind, True, **kw)
    gx.w8("wLinkState", 0)
    gx.w8("hWhoseTurn", 0)


def call(label, held_rnd=(), **regs):
    r.held_rnd = list(held_rnd)
    r.held_draws = []
    if label == "AbilityEntryEnemy":
        gx.w8("wCurrentMenuItem", 1)   # 0 = the player switches (shift style): the foe's entry waits, see b98_review.py
    return gx.call(label, regs=regs or None)


# ---------------------------------------------------------------- entry: INTIMIDATE, CALQUE, PRESSION, TENSION
for side, hook in ((0, "AbilityEntryPlayer"), (1, "AbilityEntryEnemy")):
    foe = 1 - side
    modn = "wPlayerMonAttackMod" if foe == 0 else "wEnemyMonAttackMod"
    mine = {"p_ab": "INTIMIDATE"} if side == 0 else {"e_ab": "INTIMIDATE"}
    theirs = lambda ab: {"e_ab": ab} if foe == 1 else {"p_ab": ab}
    for foe_ab, want in ((0, 6), ("HYPER_CUTTER", 7), ("CLEAR_BODY", 7), ("INNER_FOCUS", 7), ("OWN_TEMPO", 7),
                         ("OBLIVIOUS", 7), ("LEVITATE", 6)):
        live(**mine, **theirs(foe_ab))
        call(hook)
        got = gx.r8(modn)
        report(got == want, label(KIND, side, f"INTIMIDATE enters against {foe_ab or 'no ability'}: Attack stage {got} (want {want})"))
    live(**mine)
    gx.w8("wEnemyBattleStatus2" if foe == 1 else "wPlayerBattleStatus2", 1 << C("HAS_SUBSTITUTE_UP"))
    call(hook)
    report(gx.r8(modn) == 7, label(KIND, side, "INTIMIDATE: a substitute stops it"))
    live(**mine)
    gx.w8(modn, 1)
    call(hook)
    report(gx.r8(modn) == 1, label(KIND, side, "INTIMIDATE: Attack at -6 stays"))
    for foe_ab in ("COMPETITIVE", "RATTLED"):
        live(**mine, **theirs(foe_ab))
        call(hook)
        st = gx.r8("wEnemyMonSpecialMod" if foe == 1 else "wPlayerMonSpecialMod")
        sp = gx.r8("wEnemyMonSpeedMod" if foe == 1 else "wPlayerMonSpeedMod")
        report((st == 9) if foe_ab == "COMPETITIVE" else (sp == 8),
               label(KIND, side, f"INTIMIDATE on {foe_ab}: Sp. Atk stage {st}, Speed stage {sp}"))
    # TRACE
    cache = "wPlayerAbility" if side == 0 else "wEnemyAbility"
    tr = {"p_ab": "TRACE"} if side == 0 else {"e_ab": "TRACE"}
    for foe_ab, want in (("LEVITATE", "LEVITATE"), ("TRACE", "TRACE"), (0, "TRACE"), ("INTIMIDATE", "INTIMIDATE")):
        live(**tr, **theirs(foe_ab))
        call(hook)
        got = gx.r8(cache)
        report(got == C("ABILITY_" + want), label(KIND, side, f"TRACE next to {foe_ab or 'nothing'}: ability {got} (want {want})"))
    live(**tr, **theirs("INTIMIDATE"))
    call(hook)
    report(gx.r8("wPlayerMonAttackMod" if side == 1 else "wEnemyMonAttackMod") == 6,
           label(KIND, side, "TRACE copies INTIMIDATE and it works"))
    # PRESSURE, UNNERVE: the text only
    for ab in ("PRESSURE", "UNNERVE"):
        live(**({"p_ab": ab} if side == 0 else {"e_ab": ab}))
        call(hook)
        report(True, label(KIND, side, f"{ab} enters without a crash"))

# ---------------------------------------------------------------- PRESSURE: the player's move costs one more PP
for ab, want in (("PRESSURE", 28), (0, 29)):
    play(KIND, 0, 0, atk=0, move="TACKLE", foe_ab=ab)
    report(gx.r8("wBattleMonPP") == want, f"PRESSURE on the foe: TACKLE PP {gx.r8('wBattleMonPP')} (want {want})")

# ---------------------------------------------------------------- escape and trap
for foe_ab, mine_ab, mytypes, want in (
        (0, "RUN_AWAY", ("NORMAL", "NORMAL"), 1), (0, 0, ("NORMAL", "NORMAL"), 0),
        ("ARENA_TRAP", 0, ("NORMAL", "NORMAL"), 2), ("ARENA_TRAP", 0, ("FLYING", "FLYING"), 0),
        ("ARENA_TRAP", "LEVITATE", ("NORMAL", "NORMAL"), 0), ("MAGNET_PULL", 0, ("STEEL", "STEEL"), 2),
        ("MAGNET_PULL", 0, ("NORMAL", "NORMAL"), 0), ("ARENA_TRAP", "RUN_AWAY", ("NORMAL", "NORMAL"), 1)):
    live("wild", p_ab=mine_ab, e_ab=foe_ab, p_types=mytypes)
    got = call("AbilityEscape")
    report(got["A"] == want, f"escape: foe {foe_ab or '-'}, player {mine_ab or '-'} {mytypes[0]}: a = {got['A']} (want {want})")
    live("wild", p_ab=mine_ab, e_ab=foe_ab, p_types=mytypes)
    got = call("AbilityTrap")
    # FUITE only helps to run: a Pokemon that runs away is still held back when it is switched (Gen 3)
    report(bool(got["F"] & CARRY) == (want == 2 or (foe_ab == "ARENA_TRAP" and mine_ab == "RUN_AWAY")), f"switch: foe {foe_ab or '-'}, player {mine_ab or '-'} {mytypes[0]}: trapped {bool(got['F'] & CARRY)}")
live("wild", p_ab="RUN_AWAY", e_ab=0)
gx.w8("wLinkState", C("LINK_STATE_BATTLING"))
report(call("AbilityEscape")["A"] == 0, "escape: nothing in a link battle")

# ---------------------------------------------------------------- withdrawing: MEDIC NATURE, REGE-FORCE
live(p_ab="NATURAL_CURE", p_status=1 << C("PSN"))
gx.w8("wPartyMon1Status", 1 << C("PSN"))
call("AbilityWithdrawPlayer")
report(gx.r8("wPartyMon1Status") == 0 and r.status(0) == 0, "NATURAL CURE: the status is gone when it leaves")
live(p_ab="REGENERATOR", p_hp=90)
gx.w16("wPartyMon1HP", 90)
gx.w16("wPartyMon1MaxHP", 300)
call("AbilityWithdrawPlayer")
report(gx.r16("wPartyMon1HP") == 190, f"REGENERATOR: 90 -> {gx.r16('wPartyMon1HP')} (+100)")
live(p_ab="REGENERATOR", p_hp=250)
gx.w16("wPartyMon1HP", 250)
gx.w16("wPartyMon1MaxHP", 300)
call("AbilityWithdrawPlayer")
report(gx.r16("wPartyMon1HP") == 300, f"REGENERATOR: capped at max ({gx.r16('wPartyMon1HP')})")
live(p_ab=0, p_hp=90)
gx.w16("wPartyMon1HP", 90)
call("AbilityWithdrawPlayer")
report(gx.r16("wPartyMon1HP") == 90, "no ability: nothing when it leaves")

# ---------------------------------------------------------------- accuracy, critical hits, the move loader
for ab, b, want in (("COMPOUND_EYES", 100, 131), ("COMPOUND_EYES", 255, 255), ("COMPOUND_EYES", 0, 0), (0, 100, 100),
                    ("KEEN_EYE", 100, 100)):
    for turn in (0, 1):
        live(**({"p_ab": ab} if turn == 0 else {"e_ab": ab}))
        gx.w8("hWhoseTurn", turn)
        got = call("HeldAccuracy", B=b, C=0x12, D=0x34, E=0x56, HL=0xC123)
        report(got["B"] == want and (got["C"], got["D"], got["E"], got["HL"]) == (0x12, 0x34, 0x56, 0xC123),
               f"accuracy, turn {turn}, {ab or 'no ability'}: {b} -> {got['B']} (want {want}), registers kept")
for ab, crit in (("BATTLE_ARMOR", True), ("SHELL_ARMOR", True), ("SNIPER", False), (0, False)):
    for turn in (0, 1):
        live(**({"e_ab": ab} if turn == 0 else {"p_ab": ab}))
        gx.w8("hWhoseTurn", turn)
        got = call("AbilityCritBlock", HL=0x1234)
        report(bool(got["F"] & CARRY) == crit and got["HL"] == 0x1234,
               f"critical hit blocked by the target's {ab or 'nothing'}, turn {turn}: {bool(got['F'] & CARRY)}")
for turn in (0, 1):
    for ab, mtype, want_type, want_power in (("PIXILATE", "NORMAL", "FAIRY", 54), ("PIXILATE", "FIRE", "FIRE", 45), (0, "NORMAL", "NORMAL", 45)):
        live(**({"p_ab": ab} if turn == 0 else {"e_ab": ab}))
        pre = "wPlayerMove" if turn == 0 else "wEnemyMove"
        gx.w8("hWhoseTurn", turn)
        gx.w8(pre + "Num", C("TACKLE"))
        gx.w8(pre + "Power", 45)
        gx.w8(pre + "Type", C(mtype))
        call("AbilityMoveLoad")
        report(gx.r8(pre + "Type") == C(want_type) and gx.r8(pre + "Power") == want_power,
               f"PIXILATE, turn {turn}, {ab or 'none'} {mtype}: type {gx.r8(pre + 'Type')}, power {gx.r8(pre + 'Power')} (want {want_type} / {want_power})")
    live(**({"p_ab": "PIXILATE"} if turn == 0 else {"e_ab": "PIXILATE"}))
    pre = "wPlayerMove" if turn == 0 else "wEnemyMove"
    gx.w8("hWhoseTurn", turn)
    gx.w8(pre + "Power", 0)
    gx.w8(pre + "Type", C("NORMAL"))
    call("AbilityMoveLoad")
    report(gx.r8(pre + "Type") == C("NORMAL"), f"PIXILATE leaves a status move alone, turn {turn}")

# ---------------------------------------------------------------- end of turn, recoil, SYNCHRONIZE, EARLY BIRD
for side in SIDES:
    sp = "p_status" if side == 0 else "e_status"
    got = play("wild", side, "SHED_SKIN", move="SPLASH", held_rnd=(0,), **{sp: 1 << C("PSN")})
    report(got.status[side] == 0, label(KIND, side, f"SHED SKIN, draw 0: status ${got.status[side]:02X}"))
    got = play("wild", side, "SHED_SKIN", move="SPLASH", held_rnd=(255,), **{sp: 1 << C("PSN")})
    report(got.status[side] == 1 << C("PSN"), label(KIND, side, f"SHED SKIN, draw 255: status ${got.status[side]:02X}"))
    # ROCK HEAD: no recoil
    base = play("wild", side, 0, atk=side, move="TAKE_DOWN")
    got = play("wild", side, "ROCK_HEAD", atk=side, move="TAKE_DOWN")
    report(base.dmg(side) > 0 and got.dmg(side) == 0, label(KIND, side, f"ROCK HEAD: recoil {base.dmg(side)} -> {got.dmg(side)}"))
    # MAGIC GUARD also stops the Life Orb recoil
    got = play("wild", side, "MAGIC_GUARD", atk=side, move="TACKLE", **{("p_item" if side == 0 else "e_item"): "LIFE_ORB"})
    report(got.dmg(side) == 0 and got.dmg(1 - side) > 0, label(KIND, side, f"MAGIC GUARD: no Life Orb recoil ({got.dmg(side)})"))
    # SYNCHRONIZE: a status the holder got goes back to the attacker
    got = play("wild", side, "SYNCHRONIZE", move="THUNDER_WAVE")
    report(got.status[1 - side] & (1 << C("PAR")) and got.status[side] & (1 << C("PAR")),
           label(KIND, side, f"SYNCHRONIZE: both paralysed (${got.status[side]:02X} / ${got.status[1 - side]:02X})"))
    # EARLY BIRD: the sleep is shorter
    for seed in range(0, 60, 3):
        base = play("wild", side, 0, move="SLEEP_POWDER", seed=seed)
        if base.status[side] & C("SLP_MASK"):
            got = play("wild", side, "EARLY_BIRD", move="SLEEP_POWDER", seed=seed)
            a, b = base.status[side] & C("SLP_MASK"), got.status[side] & C("SLP_MASK")
            report(0 < b <= (a + 1) // 2 and b < a or (a == 1 and b == 1),
                   label(KIND, side, f"EARLY BIRD: sleep counter {a} -> {b} (seed {seed})"))
            break
    else:
        report(False, label(KIND, side, "EARLY BIRD: no seed puts it to sleep"))

# ---------------------------------------------------------------- UNNERVE: the foe cannot eat its berry
for side in SIDES:
    pre = "p_" if side == 0 else "e_"
    hp = 100
    base = play("wild", side, 0, move="SPLASH", **{pre + "item": "BERRY", pre + "hp": hp})
    got = play("wild", side, 0, move="SPLASH", foe_ab="UNNERVE", **{pre + "item": "BERRY", pre + "hp": hp})
    report(base.hp[side] > hp and got.hp[side] == hp,
           label(KIND, side, f"UNNERVE: the berry stays uneaten ({base.hp[side]} -> {got.hp[side]})"))


# ---------------------------------------------------------------- the secondary effects: SHIELD DUST, INNER FOCUS, WATER VEIL, LIMBER
for side in SIDES:
    foe = 1 - side
    for ab, mv, st in (("SHIELD_DUST", "THUNDERBOLT", "PAR"), ("SHIELD_DUST", "FLAMETHROWER", "BRN"),
                       ("LIMBER", "THUNDERBOLT", "PAR"), ("WATER_VEIL", "FLAMETHROWER", "BRN")):
        done = False
        for seed in range(0, 120):
            base = play("wild", side, 0, move=mv, seed=seed)
            if base.status[side] & (1 << C(st)):
                got = play("wild", side, ab, move=mv, seed=seed)
                report(not got.status[side] and got.dmg(side) > 0,
                       label(KIND, side, f"{ab} vs the {st} of {mv} (seed {seed}): ${base.status[side]:02X} -> ${got.status[side]:02X}, damage {got.dmg(side)}"))
                done = True
                break
        report(done, label(KIND, side, f"{ab}: a seed where {mv} gives {st} exists"))
    for ab in ("INNER_FOCUS", "SHIELD_DUST"):
        done = False
        for seed in range(0, 120):
            base = play("wild", side, 0, move="HEADBUTT", seed=seed, foe_move="TACKLE")
            if base.dmg(side) > 0 and base.dmg(foe) == 0:   # the holder flinched and did not reply
                got = play("wild", side, ab, move="HEADBUTT", seed=seed, foe_move="TACKLE")
                report(got.dmg(foe) > 0, label(KIND, side, f"{ab} vs HEADBUTT's flinch (seed {seed}): the holder replies ({got.dmg(foe)})"))
                done = True
                break
        report(done, label(KIND, side, f"{ab}: a seed where HEADBUTT flinches exists"))

# ---------------------------------------------------------------- CURSED BODY, HARVEST
for side in SIDES:
    foe = 1 - side
    got = play("wild", side, "CURSED_BODY", move="TACKLE", held_rnd=(0,))
    dis = gx.r8("wPlayerDisabledMove" if foe == 0 else "wEnemyDisabledMove")
    report(dis != 0 and got.said("entrav"), label(KIND, side, f"CURSED BODY, draw 0: the attacker's move is disabled (${dis:02X}) {got.texts[-2:]}"))
    got = play("wild", side, "CURSED_BODY", move="TACKLE", held_rnd=(255,))
    report(not gx.r8("wPlayerDisabledMove" if foe == 0 else "wEnemyDisabledMove"), label(KIND, side, "CURSED BODY, draw 255: nothing"))
    pre = "p_" if side == 0 else "e_"
    for draw, back in ((0, True), (255, False)):
        # the MIRACLEBERRY cures the poison when it is eaten, so the berry that comes back stays (a BERRY would be
        # eaten again at once: the Pokemon is still under half HP)
        play("wild", side, "HARVEST", move="SPLASH", **{pre + "item": "MIRACLEBERRY", pre + "status": 1 << C("PSN")})
        eaten = r.item(side) == 0
        r.turn(held_rnd=[draw] * 4)
        got_back = r.item(side) == C("MIRACLEBERRY")
        report(eaten and got_back == back, label(KIND, side, f"HARVEST, draw {draw}: berry eaten {eaten}, back after the next turn {got_back}"))

# ---------------------------------------------------------------- evasion: KEEN EYE and ILLUMINATE ignore it
for ab, want in (("KEEN_EYE", 7), ("ILLUMINATE", 7), ("LEVITATE", 4), (0, 4)):
    for turn in (0, 1):
        live(**({"p_ab": ab} if turn == 0 else {"e_ab": ab}))
        gx.w8("hWhoseTurn", turn)
        got = call("AbilityEvasion", C=4, HL=0x4321)
        report(got["C"] == want and got["HL"] == 0x4321, f"evasion, turn {turn}, {ab or 'no ability'}: c 4 -> {got['C']} (want {want})")


# ---------------------------------------------------------------- the cache: the ability of the species, the Mega form's
_bank, _addr = gx.sym["MegaAbilities"]
MEGA_TABLE = list(gx.rom_path.read_bytes()[_bank * 0x4000 + _addr - 0x4000:][:C("NUM_MEGA_FORMS")])
form = next(i + 1 for i, a in enumerate(MEGA_TABLE) if 0 < a <= C("ABILITY_LAST_ACTIVE"))
want_mega = MEGA_TABLE[form - 1]


def cached(side, mega_on, slot_ok):
    live("wild")
    gx.w8("wPlayerMegaForm", form if mega_on and side == 0 else 0)
    gx.w8("wEnemyMegaForm", form if mega_on and side == 1 else 0)
    pos = (gx.r8("wPlayerMonNumber") if side == 0 else gx.r8("wEnemyMonPartyPos")) + 1
    gx.w8("wPlayerMegaSlot" if side == 0 else "wEnemyMegaSlot", pos if slot_ok else pos + 1)
    gx.w8("wPlayerAbility", 0xEE)
    gx.w8("wEnemyAbility", 0xEE)
    call("CacheBattleAbility", E=side)
    return gx.r8("wPlayerAbility" if side == 0 else "wEnemyAbility")


for side in SIDES:
    plain = cached(side, False, True)
    report(plain <= C("ABILITY_LAST_ACTIVE"), label(KIND, side, f"CacheBattleAbility without a Mega: {plain}"))
    got = cached(side, True, True)
    report(got == want_mega, label(KIND, side, f"CacheBattleAbility with a Mega (form {form}): ability {got} (want {want_mega})"))
    got = cached(side, True, False)
    report(got == plain, label(KIND, side, f"CacheBattleAbility, a Mega in another slot: {got} (want {plain})"))

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
