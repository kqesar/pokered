"""B9.14: Low Kick by weight, HEAVY METAL / LIGHT METAL, AMOUR FILIAL, INFILTRATION, INCONSCIENT, MIROIR MAGIK, GAZ INHIBIT.
and the entry abilities IMPOSTEUR, FOUILLE, PREDICTION, ANTICIPATION (docs/abilities.md "The last abilities").
Every check compares a battle with the ability to the same battle without it (the fixed draw sequence of the harness
makes the two turns identical otherwise)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from ability_battle import AbilityRun

ok = True


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


r = AbilityRun("b914_abilities")
gx = r.gx
C = r.C
CARRY = 0x10
play = r.play
NORMAL = ("NORMAL", "NORMAL")


def printed(label, regs=None, max_frames=3000):
    """The text pointers a routine prints (PrintText's hl), in order. The prompts are answered by gx.call."""
    seen = []
    bank, addr = gx.sym["PrintText"]
    gx.pb.hook_register(bank, addr, lambda _: seen.append(gx.pb.register_file.HL), None)
    try:
        gx.call(label, regs=regs, max_frames=max_frames)
    finally:
        gx.pb.hook_deregister(bank, addr)
    return seen


def sym(name):
    return gx.sym[name][1]

report(C("ABILITIES_STAGE") == 5 and C("LAST_STAGE_IV_ABILITY") == 127 and C("ABILITY_LAST_ACTIVE") == C("LAST_STAGE_V_ABILITY") == 144 == C("NUM_ABILITIES"),
       f"stage {C('ABILITIES_STAGE')}: the 144 abilities are active (Lot 13c built the 17 of stage V; stages I-IV end at 127)")

# ---------------------------------------------------------------- Low Kick by weight
# (species, weight in 0.1 kg from the Pokédex, the power)
LOW_KICK = [("PIKACHU", 60, 20), ("SQUIRTLE", 90, 20), ("PRIMEAPE", 320, 60), ("KADABRA", 565, 80),
            ("GENGAR", 405, 60), ("MACHAMP", 1300, 100), ("ONIX", 2100, 120), ("SNORLAX", 4600, 120)]


def kick_power(species, foe_ab=0, modern=True):
    res = play("wild", 1, foe_ab, atk=0, move="LOW_KICK", modern=modern, e_species=species)
    return gx.r8("wPlayerMovePower")


for species, weight, want in LOW_KICK:
    got = kick_power(species)
    report(got == want, f"LOW KICK on {species} ({weight / 10} kg): power {got} (want {want})")
got = kick_power("SNORLAX", modern=False)
report(got == 50, f"LOW KICK under GEN 1 rules keeps the table power: {got} (want 50)")
for ab, species, want in (("HEAVY_METAL", "GENGAR", 80), ("LIGHT_METAL", "ONIX", 100), ("HEAVY_METAL", "ONIX", 120),
                          ("LIGHT_METAL", "PIKACHU", 20)):
    got = kick_power(species, foe_ab=ab)
    report(got == want, f"LOW KICK on {species} with {ab}: power {got} (want {want})")
got = kick_power("GENGAR", foe_ab="HEAVY_METAL")
res = play("wild", 1, "HEAVY_METAL", atk=0, move="LOW_KICK", e_species="GENGAR", foe_ab="MOLD_BREAKER")
report(gx.r8("wPlayerMovePower") == 60, f"BRISE MOULE ignores HEAVY METAL: power {gx.r8('wPlayerMovePower')} (want 60)")
# the 30 % flinch is dropped under MODERN rules and kept under GEN 1 rules
for modern, want in ((True, "NO_ADDITIONAL_EFFECT"), (False, "FLINCH_SIDE_EFFECT2")):
    flinched = 0
    for seed in range(12):
        r.setup_ab("wild", modern, p_moves=("LOW_KICK",), e_moves=("TACKLE",), p_speed=200, e_speed=50,
                   e_species="SNORLAX", e_max=999, e_hp=999)
        gx.w8("wLinkState", 0)
        r.turn(seed=seed)
        flinched += r.hp(0) == 300
        eff = gx.r8("wPlayerMoveEffect")
    report(eff == C(want) and (flinched == 0 if modern else True),
           f"LOW KICK {'MODERN' if modern else 'GEN 1'}: move effect {eff:#04x} (want {want}), the target flinched {flinched} / 12 turns")

# ---------------------------------------------------------------- AMOUR FILIAL
base = play("wild", 1, 0, atk=0, move="TACKLE", p_attack=300)
bond = play("wild", 1, 0, atk=0, move="TACKLE", foe_ab="PARENTAL_BOND", p_attack=300)
d1 = base.dmg(1)
want = d1 + max(1, d1 // 4)
report(bond.dmg(1) == want and bond.said("fois"), f"PARENTAL BOND: {bond.dmg(1)} = {d1} + {max(1, d1 // 4)} ({bond.texts[-3:]})")
res = play("wild", 1, 0, atk=0, move="TACKLE", foe_ab="PARENTAL_BOND", modern=False, p_attack=300)
report(res.dmg(1) == d1, f"PARENTAL BOND under GEN 1 rules: {res.dmg(1)} (one hit: {d1})")
for move in ("DOUBLE_KICK", "FURY_ATTACK", "FISSURE", "SELFDESTRUCT", "SPLASH"):
    plain = play("wild", 1, 0, atk=0, move=move, p_attack=300)
    pb = play("wild", 1, 0, atk=0, move=move, foe_ab="PARENTAL_BOND", p_attack=300)
    report(plain.hp == pb.hp, f"PARENTAL BOND leaves {move} alone: {plain.hp} / {pb.hp}")
res = play("wild", 0, 0, atk=1, move="TACKLE", foe_ab="PARENTAL_BOND", p_attack=300)
report(res.dmg(0) > 0 and res.said("fois"), f"PARENTAL BOND on the enemy side: {res.dmg(0)} {res.texts[-3:]}")



def bond(move, pb, turns=1, e_move="SPLASH", e_speed=50):
    """Damage to a 999-HP target and the recoil on the user over `turns` turns."""
    r.setup_ab("wild", True, p_ab="PARENTAL_BOND" if pb else 0, e_ab=0, p_moves=(move,), e_moves=(e_move,),
               p_types=NORMAL, e_types=NORMAL, p_speed=100, e_speed=e_speed, p_attack=200, e_max=999, e_hp=999, p_max=300)
    gx.w8("wLinkState", 0)
    for _ in range(turns):
        t, alive = r.turn()
        if not alive:
            break
    return 999 - r.hp(1), 300 - r.hp(0)


# a two-turn move and Bide hit once (the addendum); a fixed-damage move hits twice in full; recoil follows each hit
for move, turns in (("SKULL_BASH", 2), ("SOLARBEAM", 2), ("FLY", 2), ("DIG", 2)):
    plain, _ = bond(move, False, turns)
    twice, _ = bond(move, True, turns)
    report(plain == twice and plain > 0, f"AMOUR FILIAL leaves the two-turn {move} alone: {plain} / {twice}")
plain, _ = bond("BIDE", False, 4, e_move="TACKLE", e_speed=200)
twice, _ = bond("BIDE", True, 4, e_move="TACKLE", e_speed=200)
report(plain == twice and plain > 0, f"AMOUR FILIAL leaves the release of BIDE alone: {plain} / {twice}")
plain, _ = bond("SEISMIC_TOSS", False)
twice, _ = bond("SEISMIC_TOSS", True)
report(plain > 0 and twice == 2 * plain, f"AMOUR FILIAL: a fixed-damage move hits twice in full: {plain} -> {twice}")
(plain, rec0), (twice, rec1) = bond("DOUBLE_EDGE", False), bond("DOUBLE_EDGE", True)
report(twice > plain and rec1 > rec0,
       f"AMOUR FILIAL: DOUBLE-EDGE hits twice and the recoil follows each hit: {plain}/{rec0} -> {twice}/{rec1}")

# ---------------------------------------------------------------- INFILTRATION


def substitute(g):
    g.w8("wEnemyBattleStatus2", 1 << C("HAS_SUBSTITUTE_UP"))
    g.w8("wEnemySubstituteHP", 250)


plain = play("wild", 1, 0, atk=0, move="TACKLE", before=substitute)
infil = play("wild", 1, 0, atk=0, move="TACKLE", foe_ab="INFILTRATOR", before=substitute)
report(plain.dmg(1) == 0 and infil.dmg(1) > 0,
       f"INFILTRATION ignores the substitute: {infil.dmg(1)} damage (without: {plain.dmg(1)})")


def mist(g):
    g.w8("wEnemyBattleStatus2", 1 << C("PROTECTED_BY_MIST"))


plain = play("wild", 1, 0, atk=0, move="GROWL", before=mist)
infil = play("wild", 1, 0, atk=0, move="GROWL", foe_ab="INFILTRATOR", before=mist)
report(plain.mods[1][0] == 7 and infil.mods[1][0] == 6,
       f"INFILTRATION ignores BRUME: Attack stage {infil.mods[1][0]} (without: {plain.mods[1][0]})")


def screens(ab, move, screen, modern=True):
    out = []
    for up in (False, True):
        r.setup_ab("wild", modern, p_ab=ab, p_moves=(move,), e_moves=("SPLASH",), p_types=NORMAL, e_types=NORMAL,
                   p_speed=200, e_speed=50, e_max=999, e_hp=999)
        gx.w8("wLinkState", 0)
        gx.set_bit("wEnemyBattleStatus3", C(screen), up)
        r.turn(seed=3)
        out.append(999 - r.hp(1))
    return out


for move, screen in (("TACKLE", "HAS_REFLECT_UP"), ("PSYBEAM", "HAS_LIGHT_SCREEN_UP")):
    free, behind = screens(0, move, screen)
    inf_free, inf_behind = screens("INFILTRATOR", move, screen)
    report(behind < free and inf_free == free and inf_behind == free,
           f"INFILTRATION ignores {screen}'s screen for {move}: without {free}/{behind}, with {inf_free}/{inf_behind}")
free, behind = screens("INFILTRATOR", "TACKLE", "HAS_REFLECT_UP", modern=False)
report(behind < free, f"INFILTRATION does nothing under GEN 1 rules: {free} / {behind}")

# ---------------------------------------------------------------- INCONSCIENT


def boosted_attack(g):   # Attack +6 (the stat), 300 without the stages
    g.w16("wPlayerMonUnmodifiedAttack", 300)
    g.w16("wBattleMonAttack", 900)


def boosted_defence(g):   # the target's Defense +6 (the stat), 100 without
    g.w16("wEnemyMonUnmodifiedDefense", 100)
    g.w16("wEnemyMonDefense", 400)
    g.w16("wPlayerMonUnmodifiedAttack", 300)


control = play("wild", 1, 0, atk=0, move="TACKLE", p_attack=300, before=lambda g: g.w16("wPlayerMonUnmodifiedAttack", 300))
boosted = play("wild", 1, 0, atk=0, move="TACKLE", p_attack=300, before=boosted_attack)
unaware = play("wild", 1, "UNAWARE", atk=0, move="TACKLE", p_attack=300, before=boosted_attack)
report(boosted.dmg(1) > control.dmg(1) and unaware.dmg(1) == control.dmg(1),
       f"INCONSCIENT in the target ignores Attack +6: {unaware.dmg(1)} (stage ignored {control.dmg(1)}, boosted {boosted.dmg(1)})")
walled = play("wild", 1, 0, atk=0, move="TACKLE", p_attack=300, before=boosted_defence)
unaware = play("wild", 1, 0, atk=0, move="TACKLE", p_attack=300, foe_ab="UNAWARE", before=boosted_defence)
report(walled.dmg(1) < control.dmg(1) and unaware.dmg(1) == control.dmg(1),
       f"INCONSCIENT in the attacker ignores Defense +6: {unaware.dmg(1)} (ignored {control.dmg(1)}, walled {walled.dmg(1)})")
unaware = play("wild", 1, "UNAWARE", atk=0, move="TACKLE", p_attack=300, foe_ab="MOLD_BREAKER", before=boosted_attack)
report(unaware.dmg(1) == boosted.dmg(1), f"BRISE MOULE ignores INCONSCIENT: {unaware.dmg(1)} (boosted {boosted.dmg(1)})")
unaware = play("wild", 1, "UNAWARE", atk=0, move="TACKLE", p_attack=300, modern=False, before=boosted_attack)
boosted1 = play("wild", 1, 0, atk=0, move="TACKLE", p_attack=300, modern=False, before=boosted_attack)
report(unaware.dmg(1) == boosted1.dmg(1) and boosted1.dmg(1) > 0,
       f"INCONSCIENT does nothing under GEN 1 rules: {unaware.dmg(1)} (the same turn without it {boosted1.dmg(1)})")


def burned(g):
    boosted_attack(g)
    g.w8("wBattleMonStatus", 1 << C("BRN"))


burn_unaware = play("wild", 1, "UNAWARE", atk=0, move="TACKLE", p_attack=300, before=burned)
report(0 < burn_unaware.dmg(1) and abs(burn_unaware.dmg(1) - control.dmg(1) // 2) <= 3,
       f"INCONSCIENT keeps the attacker's burn: {burn_unaware.dmg(1)} (healthy {control.dmg(1)}, half {control.dmg(1) // 2})")
special_boost = play("wild", 1, "UNAWARE", atk=0, move="SWIFT", p_special=300)
report(special_boost.dmg(1) > 0, "INCONSCIENT: a special move still works")

# evasion: the foe's evasion +6 (c = 14 - stage) is ignored by INCONSCIENT


def evasive(g):
    g.w8("wEnemyMonEvasionMod", 13)


miss = play("wild", 1, 0, atk=0, move="TACKLE", before=evasive)
hit = play("wild", 1, 0, atk=0, move="TACKLE", foe_ab="UNAWARE", before=evasive)
report(hit.dmg(1) > 0, f"INCONSCIENT hits through Evasion +6: {hit.dmg(1)} (without: {miss.dmg(1)})")

# ---------------------------------------------------------------- MIROIR MAGIK
for kind in ("wild", "trainer"):
    plain = play(kind, 0, 0, atk=1, move="GROWL")
    bounce = play(kind, 0, "MAGIC_BOUNCE", atk=1, move="GROWL")
    report(plain.mods[0][0] == 6 and bounce.mods[0][0] == 7 and bounce.mods[1][0] == 6 and bounce.said("renvoie"),
           f"{kind}: GROWL on MIROIR MAGIK is sent back: holder {bounce.mods[0][0]}, user {bounce.mods[1][0]} {bounce.texts}")
both = play("wild", 0, "MAGIC_BOUNCE", atk=1, move="GROWL", foe_ab="MAGIC_BOUNCE")
report(both.mods[0][0] == 7 and both.mods[1][0] == 6, f"never bounced twice: {both.mods[0][0]} / {both.mods[1][0]}")
res = play("wild", 0, "MAGIC_BOUNCE", atk=1, move="GROWL", foe_ab="MOLD_BREAKER")
report(res.mods[0][0] == 6, "BRISE MOULE ignores MIROIR MAGIK")
res = play("wild", 0, "MAGIC_BOUNCE", atk=1, move="GROWL", modern=False)
report(res.mods[0][0] == 6, "MIROIR MAGIK does nothing under GEN 1 rules")
res = play("wild", 0, "MAGIC_BOUNCE", atk=1, move="TACKLE")
report(res.dmg(0) > 0, "MIROIR MAGIK does not bounce a damaging move")
PAR = 1 << C("PAR")
FEMALE_P, MALE_E = "NIDORAN_F", "NIDORAN_M"
LOVE = 1 << C("INFATUATED")


def genders(g):
    g.w8("wPartyMon1Species", C(FEMALE_P))
    g.w8("wPlayerMonNumber", 0)
    g.w8("wBattleMonSpecies", C(FEMALE_P))
    g.w8("wEnemyMonSpecies", C(MALE_E))
    g.w8("wEnemyMonSpecies2", C(MALE_E))


for kind in ("wild", "trainer"):
    for atk in (0, 1):
        holder = 1 - atk
        who = "player" if holder == 0 else "enemy"
        for move, stat in (("LEER", 1), ("TAIL_WHIP", 1), ("SMOKESCREEN", 4), ("GROWL", 0)):
            res = play(kind, holder, "MAGIC_BOUNCE", atk=atk, move=move)
            report(res.mods[atk][stat] == 6 and res.mods[holder][stat] == 7,
                   f"{kind}: {move} on MIROIR MAGIK (the {who} holds it) lands on the user: "
                   f"user {res.mods[atk][stat]}, holder {res.mods[holder][stat]}")
        res = play(kind, holder, "MAGIC_BOUNCE", atk=atk, move="THUNDER_WAVE")
        report(res.status[atk] & PAR and not res.status[holder], f"{kind}: THUNDER WAVE is sent back: status {res.status}")
        res = play(kind, holder, "MAGIC_BOUNCE", atk=atk, move="ATTRACT", before=genders)
        mine = gx.r8("wPlayerBattleStatus2" if atk == 0 else "wEnemyBattleStatus2") & LOVE
        theirs = gx.r8("wEnemyBattleStatus2" if atk == 0 else "wPlayerBattleStatus2") & LOVE
        report(mine and not theirs, f"{kind}: ATTRACTION is sent back: the user is in love ({bool(mine)}), the holder not ({bool(theirs)})")

# ---------------------------------------------------------------- GAZ INHIBIT.


def ability_of(side):
    return gx.call("AbilityOfSide", regs={"A": side})["A"]


r.setup_ab("trainer", True, p_ab="LEVITATE", e_ab="NEUTRALIZING_GAS")
gx.w8("wLinkState", 0)
report(ability_of(0) == 0 and ability_of(1) == C("ABILITY_NEUTRALIZING_GAS"), "GAZ INHIBIT. cancels the foe's ability, not its own")
gx.w16("wEnemyMonHP", 0)
report(ability_of(0) == C("ABILITY_LEVITATE"), "a fainted holder cancels nothing")
gx.w16("wEnemyMonHP", 100)
gx.w8("wEnemyAbility", C("ABILITY_STATIC"))
report(ability_of(0) == C("ABILITY_LEVITATE"), "the holder replaced: the foe's ability is back")
gx.w8("wEnemyAbility", C("ABILITY_NEUTRALIZING_GAS"))
gx.w8("wPlayerAbility", C("ABILITY_NEUTRALIZING_GAS"))
report(ability_of(0) != 0 and ability_of(1) != 0, "two GAZ INHIBIT.: neither is cancelled")
r.setup_ab("trainer", False, p_ab="LEVITATE", e_ab="NEUTRALIZING_GAS")
report(ability_of(0) == 0 and ability_of(1) == 0, "GEN 1 rules: no abilities at all")

# INTIMIDATE under the gas does nothing; when the gas leaves, the entry effect works
r.setup_ab("trainer", True, p_ab="NEUTRALIZING_GAS", e_ab="INTIMIDATE")
gx.w8("wLinkState", 0)
gx.w8("hWhoseTurn", 0)
gx.call("AbilityEntryPlayerIV")
report(gx.r8("wPlayerMonAttackMod") == 7 and gx.r8("wBattleGXFlags4") & (1 << C("BIT_BATTLE_GAS_PLAYER")),
       "GAZ INHIBIT. enters: the foe's INTIMIDATE is cancelled, the bit is set")
gx.w8("wPlayerAbility", 0)   # the holder is replaced
gx.call("AbilityEntryPlayerIV")
report(gx.r8("wPlayerMonAttackMod") == 6 and not gx.r8("wBattleGXFlags4") & (1 << C("BIT_BATTLE_GAS_PLAYER")),
       f"the gas left: INTIMIDATE works now (Attack stage {gx.r8('wPlayerMonAttackMod')})")

# a double KO that takes out the foe's gas holder: the player's replacement waits (BIT_BATTLE_PLAYER_ENTRY), the foe's comes
# out, both entries run once, and GasCheck must not run the player's a second time
for gas_bit, want in ((False, 6), (True, 6)):
    r.setup_ab("trainer", True, p_ab="INTIMIDATE", e_ab=0)
    gx.w8("wLinkState", 0)
    gx.set_bit("wBattleGXFlags", C("BIT_BATTLE_PLAYER_ENTRY"), True)
    gx.set_bit("wBattleGXFlags", C("BIT_BATTLE_ENEMY_ENTRY"), False)
    gx.set_bit("wBattleGXFlags4", C("BIT_BATTLE_GAS_ENEMY"), gas_bit)
    gx.w8("wCurrentMenuItem", 1)
    gx.call("AbilityEntryEnemyIV", max_frames=3000)
    report(gx.r8("wEnemyMonAttackMod") == want,
           f"double KO, the foe's gas bit {'set' if gas_bit else 'clear'}: one INTIMIDATION (Attack stage {gx.r8('wEnemyMonAttackMod')}, want {want})")

# ---------------------------------------------------------------- IMPOSTEUR
r.setup_ab("trainer", True, p_ab="IMPOSTER", e_ab="LEVITATE", e_species="SNORLAX")
gx.w8("wLinkState", 0)
gx.w8("hWhoseTurn", 0)
gx.w8("wBattleMonSpecies", C("PIKACHU"))
gx.call("AbilityEntryPlayerIV", max_frames=3000)
report(gx.r8("wBattleMonSpecies") == C("SNORLAX") and gx.r8("wPlayerBattleStatus3") & (1 << C("TRANSFORMED")),
       f"IMPOSTER transforms into the foe: species {gx.r8('wBattleMonSpecies')}")
report(gx.r8("wPlayerAbility") == C("ABILITY_LEVITATE"), f"IMPOSTER copies the ability: {gx.r8('wPlayerAbility')}")
r.setup_ab("trainer", True, p_ab="IMPOSTER", e_ab="LEVITATE", e_species="SNORLAX")
gx.w8("wLinkState", 0)
gx.w8("hWhoseTurn", 0)
gx.w8("wEnemyBattleStatus3", 1 << C("TRANSFORMED"))
gx.w8("wBattleMonSpecies", C("PIKACHU"))
gx.call("AbilityEntryPlayerIV", max_frames=3000)
report(gx.r8("wBattleMonSpecies") == C("PIKACHU"), "IMPOSTER does not copy a Pokémon that is transformed")
for what, status, byte in (("a substitute", 1 << C("HAS_SUBSTITUTE_UP"), "wEnemyBattleStatus2"),
                           ("a Fly or Dig user", 1 << C("INVULNERABLE"), "wEnemyBattleStatus1")):
    r.setup_ab("trainer", True, p_ab="IMPOSTER", e_ab="LEVITATE", e_species="SNORLAX")
    gx.w8("wLinkState", 0)
    gx.w8("hWhoseTurn", 0)
    gx.w8("wBattleMonSpecies", C("PIKACHU"))
    gx.w8(byte, status)
    texts = printed("AbilityEntryPlayerIV")
    report(gx.r8("wBattleMonSpecies") == C("PIKACHU") and not texts,
           f"IMPOSTER fails silently against {what}: species {gx.r8('wBattleMonSpecies')}, {len(texts)} texts")

# ---------------------------------------------------------------- FOUILLE, PREDICTION, ANTICIPATION (the texts: b914_texts.py)


def entry(ab, e_moves=("SPLASH",), p_types=NORMAL, e_item=0, regs_ab=None):
    r.setup_ab("trainer", True, p_ab=ab, e_ab=0, e_moves=e_moves, p_types=p_types, e_item=e_item)
    gx.w8("wLinkState", 0)
    gx.w8("hWhoseTurn", 0)
    gx.w8("wNamedObjectIndex", 0)
    return printed("AbilityEntryPlayerIV")


texts = entry("FRISK", e_item="MOON_STONE")
report(sym("AbilityFriskText") in texts and gx.r8("wNamedObjectIndex") == C("MOON_STONE"),
       f"FOUILLE names the foe's item (index {gx.r8('wNamedObjectIndex')}, want {C('MOON_STONE')})")
texts = entry("FRISK")
report(sym("AbilityFriskText") not in texts, "FOUILLE says nothing when the foe holds nothing")
texts = entry("ANTICIPATION", e_moves=("KARATE_CHOP", "TACKLE"))
report(sym("AbilityShudderText") in texts, "ANTICIPATION: a super-effective move shudders (KARATE CHOP on a Normal type)")
texts = entry("ANTICIPATION", e_moves=("FISSURE", "TACKLE"))
report(sym("AbilityShudderText") in texts, "ANTICIPATION: an OHKO move shudders")
texts = entry("ANTICIPATION", e_moves=("TACKLE", "SPLASH"))
report(sym("AbilityShudderText") not in texts, "ANTICIPATION: a neutral move and a status move do not")
texts = entry("ANTICIPATION", e_moves=("KARATE_CHOP", "TACKLE"), p_types=("GHOST", "GHOST"))
report(sym("AbilityShudderText") not in texts, "ANTICIPATION: KARATE CHOP on a Ghost type is no danger")

# PREDICTION: OHKO 150, RIPOSTE 120, fixed or variable damage 80, the others their power, a status move 0, a tie drawn
NAMES = {C(m): m for m in ("TACKLE", "COUNTER", "SEISMIC_TOSS", "NIGHT_SHADE", "QUICK_ATTACK", "SCRATCH", "LOW_KICK", "RETURN",
                           "BITE", "PSYWAVE", "SUPER_FANG", "FISSURE", "SELFDESTRUCT", "SPLASH", "DRAGON_RAGE", "SONICBOOM",
                           "FRUSTRATION", "GROWL", "EARTHQUAKE")}


def forewarn(moves, draws=()):
    r.setup_ab("trainer", True, p_ab="FOREWARN", e_ab=0, e_moves=moves)
    gx.w8("wLinkState", 0)
    gx.w8("hWhoseTurn", 0)
    gx.w8("wNamedObjectIndex", 0)
    r.held_rnd = list(draws)
    printed("AbilityEntryIVHook", regs={"A": C("ABILITY_FOREWARN")})
    return NAMES.get(gx.r8("wNamedObjectIndex"), gx.r8("wNamedObjectIndex"))


for moves, want in ((("TACKLE", "COUNTER"), "COUNTER"), (("TACKLE", "SEISMIC_TOSS"), "SEISMIC_TOSS"),
                    (("TACKLE", "NIGHT_SHADE"), "NIGHT_SHADE"), (("BITE", "SUPER_FANG"), "SUPER_FANG"),
                    (("BITE", "RETURN"), "RETURN"), (("BITE", "PSYWAVE"), "PSYWAVE"), (("BITE", "DRAGON_RAGE"), "DRAGON_RAGE"),
                    (("BITE", "SONICBOOM"), "SONICBOOM"), (("BITE", "FRUSTRATION"), "FRUSTRATION"),
                    (("BITE", "LOW_KICK"), "LOW_KICK"),                    # table power 50, counted 80
                    (("EARTHQUAKE", "FISSURE"), "FISSURE"),               # 150 over 100
                    (("COUNTER", "FISSURE"), "FISSURE"),
                    (("EARTHQUAKE", "SELFDESTRUCT"), "SELFDESTRUCT"),     # power 130 over 100
                    (("EARTHQUAKE", "COUNTER"), "COUNTER"),               # 120 over 100
                    ):
    got = forewarn(moves)
    report(got == want, f"PREDICTION: the foe has {moves}: {got} (want {want})")
got = forewarn(("GROWL", "SPLASH"))
report(got == 0, f"PREDICTION: only status moves: nothing is named ({got})")
first = forewarn(("QUICK_ATTACK", "SCRATCH", "TACKLE"), draws=(0, 0))
second = forewarn(("QUICK_ATTACK", "SCRATCH", "TACKLE"), draws=(255, 0))
report(first == "QUICK_ATTACK" and second == "SCRATCH",
       f"PREDICTION: a tie is drawn with BattleRandom (draws 0, 0 keep {first}; draw 255 then 0 gives {second})")
r.held_rnd = []

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
