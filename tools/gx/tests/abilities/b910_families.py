"""B9.10: the stage II abilities work in battle (docs/abilities.md "Stage II").

One scripted battle (a turn of FIGHT) per ability family, for each side as the holder, in a trainer battle (the wild one for
the families whose code differs) under MODERN rules, with the harness of b98_families: the caches are written after the
Pokémon are, the draws of an ability come from `held_rnd`, the others from the fixed sequence of the seed. Damage factors
compare the same turn with and without the ability; an effect that a draw decides is played over a range of seeds
(the ability must turn it off or on on a seed where it matters). The routines with no turn to play (accuracy, speed order,
trap) are called one by one. The Mega abilities are put on the field by AbilityMega, as a Mega Evolution does.

GEN 1 and link battles: b910_off.py. Stack depth: b910_stack.py."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from ability_battle import AbilityRun, BIG, SIDES

ok = True


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


r = AbilityRun("b910_families")
gx = r.gx
C = r.C
SIDE = ("player", "enemy")
CARRY = 0x10
play = r.play
KIND = "trainer"
HP = ("p_hp", "e_hp")
TYPES = ("p_types", "e_types")


def who(side):
    return SIDE[side]


def factor(side, ab, num, den, move, as_user, kind=KIND, label=None, **kw):
    """The damage of `move` with the ability held by `side` (as the attacker if as_user, else as the target) against the
    same turn without it: the ratio is num/den (within 3 HP, the roll is the same)."""
    atk = side if as_user else 1 - side
    foe = 1 - side if as_user else side
    base = play(kind, side, 0, atk=atk, move=move, **kw)
    got = play(kind, side, ab, atk=atk, move=move, **kw)
    want = base.dmg(foe) * num // den
    report(base.dmg(foe) > 20 and abs(got.dmg(foe) - want) <= 3,
           f"{kind}, {who(side)} holds {ab} ({'user' if as_user else 'target'}) with {label or move}: "
           f"{base.dmg(foe)} -> {got.dmg(foe)} (want x{num}/{den} = {want})")
    return base, got


# ---------------------------------------------------------------- the damage of the holder
for side in SIDES:
    foe = 1 - side
    pre = ("p_", "e_")[side]
    for kind in ("wild", "trainer"):
        factor(side, "TECHNICIAN", 3, 2, "TACKLE", True, kind=kind)
    b, g = factor(side, "TECHNICIAN", 1, 1, "MEGA_PUNCH", True, label="MEGA_PUNCH (power 80: not boosted)")
    factor(side, "HUSTLE", 3, 2, "TACKLE", True)
    factor(side, "HUSTLE", 1, 1, "EMBER", True, label="EMBER (special: not boosted)")
    factor(side, "IRON_FIST", 6, 5, "MEGA_PUNCH", True)
    factor(side, "IRON_FIST", 1, 1, "TACKLE", True, label="TACKLE (no punch)")
    factor(side, "MEGA_LAUNCHER", 3, 2, "DARK_PULSE", True)
    factor(side, "MEGA_LAUNCHER", 1, 1, "TACKLE", True, label="TACKLE (no pulse)")
    factor(side, "TOUGH_CLAWS", 13, 10, "TACKLE", True)
    factor(side, "TOUGH_CLAWS", 1, 1, "WATER_GUN", True, label="WATER_GUN (no contact)")
    factor(side, "RECKLESS", 6, 5, "TAKE_DOWN", True)
    factor(side, "RECKLESS", 1, 1, "TACKLE", True, label="TACKLE (no recoil)")
    # TINTED LENS: a resisted hit (Normal into Rock) does twice as much
    factor(side, "TINTED_LENS", 2, 1, "TACKLE", True, label="a resisted TACKLE", **{TYPES[foe]: ("ROCK", "ROCK")})
    factor(side, "TINTED_LENS", 1, 1, "TACKLE", True, label="a neutral TACKLE")
    # AERILATE: Normal becomes Flying with x1.2 (no STAB on either, a Grass target: x2)
    factor(side, "AERILATE", 12, 5, "TACKLE", True, label="TACKLE as Flying vs Grass",
           **{TYPES[side]: ("WATER", "WATER"), TYPES[foe]: ("GRASS", "GRASS")})
    factor(side, "AERILATE", 1, 1, "WATER_GUN", True, label="WATER_GUN (not Normal)")
    # ANALYTIC: boosted only when the foe has already moved this turn (the holder is the slower one)
    slow = {pre + "speed": 50, ("e_", "p_")[side] + "speed": 200}
    fast = {pre + "speed": 200, ("e_", "p_")[side] + "speed": 50}
    base = play(KIND, side, 0, atk=side, move="TACKLE", foe_move="TACKLE", **slow)
    got = play(KIND, side, "ANALYTIC", atk=side, move="TACKLE", foe_move="TACKLE", **slow)
    want = base.dmg(foe) * 13 // 10
    report(base.dmg(foe) > 20 and abs(got.dmg(foe) - want) <= 3,
           f"{KIND}, {who(side)} holds ANALYTIC and moves last: {base.dmg(foe)} -> {got.dmg(foe)} (want {want})")
    base = play(KIND, side, 0, atk=side, move="TACKLE", foe_move="TACKLE", **fast)
    got = play(KIND, side, "ANALYTIC", atk=side, move="TACKLE", foe_move="TACKLE", **fast)
    report(got.dmg(foe) == base.dmg(foe), f"{KIND}, {who(side)} holds ANALYTIC and moves first: unchanged ({got.dmg(foe)})")

# ---------------------------------------------------------------- RIVALRY: the genders come from the DVs and the species
GENDER = {  # species: (always female, always male, genderless)
    "NIDORAN_F": 0, "NIDORAN_M": 1, "MAGNEMITE": 2}
for side in SIDES:
    foe = 1 - side
    sp = {0: ("NIDORAN_F", "NIDORAN_M", "MAGNEMITE"), 1: ("NIDORAN_F", "NIDORAN_M", "MAGNEMITE")}

    def put(species_user, species_foe):
        def before(g):
            for s, name in ((side, species_user), (foe, species_foe)):
                if s == 0:
                    g.w8("wPartyMon1Species", C(name))
                else:
                    g.w8("wEnemyMonSpecies2", C(name))
        return before

    base = play(KIND, side, 0, atk=side, move="TACKLE")
    for name_user, name_foe, num, den, text in (
            ("NIDORAN_F", "NIDORAN_F", 5, 4, "the same gender"),
            ("NIDORAN_M", "NIDORAN_M", 5, 4, "the same gender"),
            ("NIDORAN_F", "NIDORAN_M", 3, 4, "opposite genders"),
            ("NIDORAN_M", "NIDORAN_F", 3, 4, "opposite genders"),
            ("MAGNEMITE", "NIDORAN_F", 1, 1, "a genderless user"),
            ("NIDORAN_F", "MAGNEMITE", 1, 1, "a genderless target")):
        got = play(KIND, side, "RIVALRY", atk=side, move="TACKLE", before=put(name_user, name_foe))
        ref = play(KIND, side, 0, atk=side, move="TACKLE", before=put(name_user, name_foe))
        want = ref.dmg(foe) * num // den
        report(ref.dmg(foe) > 20 and abs(got.dmg(foe) - want) <= 3,
               f"{KIND}, {who(side)} holds RIVALRY, {name_user} vs {name_foe} ({text}): {ref.dmg(foe)} -> {got.dmg(foe)} (want {want})")

# ---------------------------------------------------------------- the damage of the target
for side in SIDES:
    foe = 1 - side
    factor(side, "DRY_SKIN", 5, 4, "EMBER", False)
    factor(side, "DRY_SKIN", 1, 1, "TACKLE", False, label="TACKLE (not Fire)")
    for ab in ("FILTER", "SOLID_ROCK"):
        factor(side, ab, 3, 4, "EMBER", False, label="a super effective EMBER", **{TYPES[side]: ("GRASS", "GRASS")})
        factor(side, ab, 1, 1, "TACKLE", False, label="a neutral TACKLE")
    base = play(KIND, side, 0, move="TACKLE")
    got = play(KIND, side, "MULTISCALE", move="TACKLE")
    report(base.dmg(side) > 20 and abs(got.dmg(side) - base.dmg(side) // 2) <= 2,
           f"{KIND}, {who(side)} holds MULTISCALE at full HP: {base.dmg(side)} -> {got.dmg(side)}")
    low = {HP[side]: 250}
    base = play(KIND, side, 0, move="TACKLE", **low)
    got = play(KIND, side, "MULTISCALE", move="TACKLE", **low)
    report(got.dmg(side) == base.dmg(side), f"{KIND}, {who(side)} holds MULTISCALE below full HP: unchanged ({got.dmg(side)})")
    stat = {("p_status", "e_status")[side]: 1 << C("PSN")}
    base = play(KIND, side, 0, move="TACKLE", **stat)
    got = play(KIND, side, "MARVEL_SCALE", move="TACKLE", **stat)
    report(base.dmg(side) > 20 and abs(got.dmg(side) - base.dmg(side) * 2 // 3) <= 20,   # (the poison damage is in both)
           f"{KIND}, {who(side)} holds MARVEL_SCALE while poisoned: {base.dmg(side)} -> {got.dmg(side)}")
    got = play(KIND, side, "MARVEL_SCALE", move="EMBER", **stat)
    base = play(KIND, side, 0, move="EMBER", **stat)
    report(got.dmg(side) == base.dmg(side), f"{KIND}, {who(side)} holds MARVEL_SCALE vs a special move: unchanged ({got.dmg(side)})")
    # SCRAPPY: Normal and Fighting hit a Ghost; the others still do not
    ghost = {TYPES[foe]: ("GHOST", "GHOST")}
    base = play(KIND, side, 0, atk=side, move="TACKLE", **ghost)
    got = play(KIND, side, "SCRAPPY", atk=side, move="TACKLE", **ghost)
    report(base.dmg(foe) == 0 and got.dmg(foe) > 20, f"{KIND}, {who(side)} holds SCRAPPY: TACKLE on a Ghost {base.dmg(foe)} -> {got.dmg(foe)}")
    got = play(KIND, side, "SCRAPPY", atk=side, move="KARATE_CHOP", **ghost)
    report(got.dmg(foe) > 20, f"{KIND}, {who(side)} holds SCRAPPY: KARATE_CHOP on a Ghost ({got.dmg(foe)})")
    got = play(KIND, side, "SCRAPPY", atk=side, move="TACKLE", **{TYPES[foe]: ("NORMAL", "NORMAL")})
    base = play(KIND, side, 0, atk=side, move="TACKLE", **{TYPES[foe]: ("NORMAL", "NORMAL")})
    report(got.dmg(foe) == base.dmg(foe), f"{KIND}, {who(side)} holds SCRAPPY: a Normal target is unchanged ({got.dmg(foe)})")

# ---------------------------------------------------------------- SHEER FORCE (a seed where BUBBLE lowers the Speed without it)
for side in SIDES:
    foe = 1 - side
    seed = next((s for s in range(60) if play(KIND, side, 0, atk=side, move="BUBBLE", seed=s).mods[foe][2] < 7), None)
    report(seed is not None, f"{KIND}, BUBBLE lowers the foe's Speed on seed {seed}")
    if seed is None:
        continue
    base = play(KIND, side, 0, atk=side, move="BUBBLE", seed=seed)
    got = play(KIND, side, "SHEER_FORCE", atk=side, move="BUBBLE", seed=seed)
    want = base.dmg(foe) * 13 // 10
    report(got.mods[foe][2] == 7 and abs(got.dmg(foe) - want) <= 3,
           f"{KIND}, {who(side)} holds SHEER_FORCE: no Speed drop, BUBBLE {base.dmg(foe)} -> {got.dmg(foe)} (want {want})")
    got = play(KIND, side, "SHEER_FORCE", atk=side, move="TACKLE", seed=seed)
    base = play(KIND, side, 0, atk=side, move="TACKLE", seed=seed)
    report(got.dmg(foe) == base.dmg(foe),
           f"{KIND}, {who(side)} holds SHEER_FORCE: TACKLE has no secondary effect, unchanged ({base.dmg(foe)} -> {got.dmg(foe)})")

# ---------------------------------------------------------------- SERENE GRACE: the draw of a side effect is halved
for side in SIDES:
    for seed in (0, 1, 2, 3, 4, 5, 6, 7):
        draws = []
        for ab in (0, "SERENE_GRACE"):
            r.setup_ab(KIND, True, p_ab=ab if side == 0 else 0, e_ab=ab if side == 1 else 0)
            gx.w8("wLinkState", 0)
            gx.w8("hWhoseTurn", side)
            r.seed = seed
            draws.append(gx.call("AbilitySideRandom")["A"])
        report(draws[1] == draws[0] >> 1, f"SERENE GRACE, {who(side)} holds it: the draw {draws[0]} becomes {draws[1]} (seed {seed})")
    foe = 1 - side
    seeds = list(range(40))
    plain = [play(KIND, side, 0, atk=side, move="BUBBLE", seed=s).mods[foe][2] < 7 for s in seeds]
    grace = [play(KIND, side, "SERENE_GRACE", atk=side, move="BUBBLE", seed=s).mods[foe][2] < 7 for s in seeds]
    report(all(g for p, g in zip(plain, grace) if p) and sum(grace) > sum(plain),
           f"SERENE GRACE, {who(side)} holds it: BUBBLE lowers the Speed on {sum(plain)} of 40 seeds, {sum(grace)} with the ability (never fewer)")

# ---------------------------------------------------------------- SKILL LINK
for side in SIDES:
    foe = 1 - side
    five = [play(KIND, side, "SKILL_LINK", atk=side, move="FURY_ATTACK", seed=s).said("5 fois") for s in range(6)]
    plain = [play(KIND, side, 0, atk=side, move="FURY_ATTACK", seed=s).said("5 fois") for s in range(6)]
    report(all(five) and not all(plain), f"{KIND}, {who(side)} holds SKILL_LINK: FURY_ATTACK hits 5 times on 6 seeds {five}; without it {plain}")

# ---------------------------------------------------------------- hit reactions of the target
for side in SIDES:
    foe = 1 - side
    res = play(KIND, side, "WEAK_ARMOR", move="TACKLE")
    report(res.mods[side][1] == 6 and res.mods[side][2] == 9, f"{KIND}, {who(side)} holds WEAK_ARMOR: a physical hit, Defense {res.mods[side][1]} (want 6), Speed {res.mods[side][2]} (want 9)")
    res = play(KIND, side, "WEAK_ARMOR", move="EMBER")
    report(res.mods[side][1] == 7 and res.mods[side][2] == 7, f"{KIND}, {who(side)} holds WEAK_ARMOR: a special hit changes nothing")
    res = play(KIND, side, "JUSTIFIED", move="BITE")
    report(res.mods[side][0] == 8, f"{KIND}, {who(side)} holds JUSTIFIED: a Dark hit (BITE), Attack {res.mods[side][0]} (want 8)")
    res = play(KIND, side, "JUSTIFIED", move="TACKLE")
    report(res.mods[side][0] == 7, f"{KIND}, {who(side)} holds JUSTIFIED: a Normal hit changes nothing")
    seen = {True: set(), False: set()}
    for s in range(40):
        res = play(KIND, side, "ANGER_POINT", move="SLASH", seed=s)
        seen[res.said("Coup critique")].add(res.mods[side][0])
    report(seen[True] == {13} and seen[False] == {7},
           f"{KIND}, {who(side)} holds ANGER_POINT: Attack after a critical hit {sorted(seen[True])} (want 13), after a plain hit {sorted(seen[False])} (want 7)")
    # IMPASSIBLE: the holder flinches (the foe's BITE, the foe is faster)
    flinch = {True: set(), False: set()}
    for s in range(40):
        res = play(KIND, side, "STEADFAST", move="BITE", foe_move="TACKLE", **{("p_speed", "e_speed")[side]: 50, ("e_speed", "p_speed")[side]: 200}, seed=s)
        flinch[res.said("a la trouille")].add(res.mods[side][2])
    report(flinch[True] == {8} and flinch[False] == {7},
           f"{KIND}, {who(side)} holds STEADFAST: Speed after a flinch {sorted(flinch[True])} (want 8), without {sorted(flinch[False])} (want 7)")

# ---------------------------------------------------------------- the KO: IMPUDENCE, BOOM FINAL
# The routine is called right after a hit that left the defender at 0 HP (a whole turn is stopped by the faint: the
# harness cannot play past it); one whole turn per ability follows, played on to the end.
def knock_out(atk, move, holder, ab, foe_ab=0, defender_hp=0):
    """hWhoseTurn = atk with `move`, the defender (1 - atk) at `defender_hp` after the hit; AbilityAfterDamage runs."""
    dfn = 1 - atk
    r.setup_ab(KIND, True, p_ab=ab if holder == 0 else foe_ab, e_ab=ab if holder == 1 else foe_ab,
               p_max=BIG, e_max=BIG, p_hp=BIG, e_hp=BIG)
    gx.w8("wLinkState", 0)
    gx.w8("hWhoseTurn", atk)
    gx.w8(("wPlayerMoveNum", "wEnemyMoveNum")[atk], C(move))
    gx.w8(("wPlayerMoveType", "wEnemyMoveType")[atk], C("NORMAL"))
    gx.w16(("wBattleMonHP", "wEnemyMonHP")[dfn], defender_hp)
    gx.w16("wDamage", 50)
    r.held_rnd = []
    gx.call("AbilityAfterDamage")
    return gx.r8(("wPlayerMonAttackMod", "wEnemyMonAttackMod")[atk]), gx.r16(("wBattleMonHP", "wEnemyMonHP")[atk])


for side in SIDES:
    foe = 1 - side
    atk_mod, _ = knock_out(side, "TACKLE", side, "MOXIE")
    report(atk_mod == 8, f"{who(side)} holds MOXIE: it knocks the foe out, Attack {atk_mod} (want 8)")
    atk_mod, _ = knock_out(side, "TACKLE", side, "MOXIE", defender_hp=40)
    report(atk_mod == 7, f"{who(side)} holds MOXIE: no KO, no boost ({atk_mod})")
    atk_mod, _ = knock_out(foe, "TACKLE", side, "MOXIE")
    report(atk_mod == 7, f"{who(side)} holds MOXIE: it is the one knocked out, nothing ({atk_mod})")
    for move, foe_ab, want, text in (("TACKLE", 0, BIG - BIG // 4, "a contact move"), ("EMBER", 0, BIG, "a special move"),
                                     ("TACKLE", "DAMP", BIG, "a contact move with DAMP on the other side"),
                                     ("WATER_GUN", 0, BIG, "a move without contact")):
        _, hp = knock_out(foe, move, side, "AFTERMATH", foe_ab=foe_ab)
        report(hp == want, f"{who(side)} holds AFTERMATH, knocked out by {text}: the attacker is at {hp} (want {want})")
    _, hp = knock_out(foe, "TACKLE", side, "AFTERMATH", defender_hp=40)
    report(hp == BIG, f"{who(side)} holds AFTERMATH but survives: nothing ({hp})")
    # a whole turn: the foe is at 5 HP and falls to the holder's move
    res = play(KIND, side, "MOXIE", atk=side, move="TACKLE", stop=False, **{HP[foe]: 5})
    report(res.mods[side][0] == 8, f"{KIND}, {who(side)} holds MOXIE, a whole turn: Attack {res.mods[side][0]} (want 8)")
    res = play(KIND, side, "AFTERMATH", atk=foe, move="TACKLE", stop=False, **{HP[side]: 5})
    report(res.dmg(foe) == BIG // 4, f"{KIND}, {who(side)} holds AFTERMATH, a whole turn: the attacker loses {res.dmg(foe)} (want {BIG // 4})")

# ---------------------------------------------------------------- TOXITOUCHE (a wild battle: a trainer's AI heals the status)
PSN = 1 << C("PSN")
for side in SIDES:
    foe = 1 - side
    res = play("wild", side, "POISON_TOUCH", atk=side, move="TACKLE", held_rnd=(0,))
    report(res.status[foe] & PSN and res.said("TOXITOUCHE"), f"wild, {who(side)} holds POISON_TOUCH: a contact hit on a draw of 0 poisons the foe (status ${res.status[foe]:02X})")
    res = play("wild", side, "POISON_TOUCH", atk=side, move="TACKLE", held_rnd=(255,))
    report(not res.status[foe] & PSN, f"wild, {who(side)} holds POISON_TOUCH: a draw of 255 does not")
    res = play("wild", side, "POISON_TOUCH", atk=side, move="WATER_GUN", held_rnd=(0,))
    report(not res.status[foe] & PSN, f"wild, {who(side)} holds POISON_TOUCH: no contact, no poison")
    res = play("wild", side, "POISON_TOUCH", atk=side, move="TACKLE", held_rnd=(0,), foe_ab="SHIELD_DUST")
    report(not res.status[foe] & PSN, f"wild, {who(side)} holds POISON_TOUCH against SHIELD_DUST: no poison")
    res = play("wild", side, "POISON_TOUCH", atk=side, move="TACKLE", held_rnd=(0,), **{TYPES[foe]: ("STEEL", "STEEL")})
    report(not res.status[foe] & PSN, f"wild, {who(side)} holds POISON_TOUCH against a Steel target: no poison")

# ---------------------------------------------------------------- SUINTEMENT: drain and leech seed
for side in SIDES:
    foe = 1 - side
    half = {HP[foe]: 500}
    base = play(KIND, side, 0, atk=foe, move="ABSORB", **half)
    got = play(KIND, side, "LIQUID_OOZE", atk=foe, move="ABSORB", **half)
    report(base.hp[foe] > 500 and got.hp[foe] < 500 and abs((500 - got.hp[foe]) - (base.hp[foe] - 500)) <= 2,
           f"{KIND}, {who(side)} holds LIQUID_OOZE: the drainer goes 500 -> {base.hp[foe]} without it, {got.hp[foe]} with it, "
           f"text {got.said('perd des PV')}")
    seeded = ("wPlayerBattleStatus2", "wEnemyBattleStatus2")[side]
    seed_bit = C("SEEDED")

    def before(g, seeded=seeded):
        g.w8(seeded, g.r8(seeded) | 1 << seed_bit)
    base = play(KIND, side, 0, before=before, **half)
    got = play(KIND, side, "LIQUID_OOZE", before=before, **half)
    report(base.hp[foe] > 500 and got.hp[foe] < 500 and got.hp[side] == base.hp[side],
           f"{KIND}, {who(side)} holds LIQUID_OOZE, seeded: the seeder goes 500 -> {base.hp[foe]} without it, {got.hp[foe]} with it; "
           f"the holder loses {got.dmg(side)} either way ({base.dmg(side)})")
    # the drain move against a holder of something else is a normal drain
    got = play(KIND, side, "STURDY", atk=foe, move="ABSORB", **half)
    report(got.hp[foe] > 500, f"{KIND}, {who(side)} holds STURDY: the drain still heals ({got.hp[foe]})")

# ---------------------------------------------------------------- the stat chains: ACHARNE, BIG PECKS, effects the abilities stop
for side in SIDES:
    res = play(KIND, side, "DEFIANT", move="GROWL")
    report(res.mods[side][0] == 8, f"{KIND}, {who(side)} holds DEFIANT: GROWL (Attack -1) then +2: stage {res.mods[side][0]} (want 8)")
    res = play(KIND, side, "DEFIANT", move="TACKLE")
    report(res.mods[side][0] == 7, f"{KIND}, {who(side)} holds DEFIANT: a plain hit changes nothing")
    res = play(KIND, side, "DEFIANT", move="LEER")
    report(res.mods[side][0] == 9 and res.mods[side][1] == 6, f"{KIND}, {who(side)} holds DEFIANT: any drop triggers it, LEER: Attack {res.mods[side][0]} (want 9), Defense {res.mods[side][1]} (want 6)")
    res = play(KIND, side, "BIG_PECKS", move="LEER")
    base = play(KIND, side, 0, move="LEER")
    report(base.mods[side][1] == 6 and res.mods[side][1] == 7, f"{KIND}, {who(side)} holds BIG_PECKS: LEER, Defense {base.mods[side][1]} -> {res.mods[side][1]}")
    res = play(KIND, side, "BIG_PECKS", move="GROWL")
    report(res.mods[side][0] == 6, f"{KIND}, {who(side)} holds BIG_PECKS: GROWL still works ({res.mods[side][0]})")
    for ab, mv in (("OVERCOAT", "SLEEP_POWDER"), ("OVERCOAT", "POISONPOWDER"), ("SOUNDPROOF", "SING")):
        seed = next((sd for sd in range(40) if play("wild", side, 0, move=mv, seed=sd).status[side]), None)
        base = play("wild", side, 0, move=mv, seed=seed or 0)
        res = play("wild", side, ab, move=mv, seed=seed or 0)
        report(seed is not None and res.status[side] == 0, f"wild, {who(side)} holds {ab}: {mv} lands on seed {seed} ({base.status[side]:#x}) and not with the ability ({res.status[side]:#x})")

# ---------------------------------------------------------------- the accuracy abilities (the routine, one by one)
def live(**kw):
    r.setup_ab(KIND, True, **kw)
    gx.w8("wLinkState", 0)


def acc(turn, b=200, **kw):
    live(**kw)
    gx.w8("hWhoseTurn", turn)
    return gx.call("AbilityAccuracy", regs={"B": b})["B"]


for side in SIDES:
    me = {("p_ab", "e_ab")[side]: "NO_GUARD"}
    foe = {("p_ab", "e_ab")[1 - side]: "NO_GUARD"}
    report(acc(side, **me) == 255, f"NO_GUARD on the {who(side)} side as the user: accuracy 255")
    report(acc(1 - side, **me) == 255, f"NO_GUARD on the {who(side)} side as the target: accuracy 255")
    report(acc(side, **foe) == 255, f"NO_GUARD on the other side: accuracy 255")
    tangled = {("p_ab", "e_ab")[side]: "TANGLED_FEET"}
    live(**tangled)
    gx.w8("hWhoseTurn", 1 - side)
    confused = ("wPlayerBattleStatus1", "wEnemyBattleStatus1")[side]
    gx.w8(confused, 1 << C("CONFUSED"))
    got = gx.call("AbilityAccuracy", regs={"B": 200})["B"]
    report(got == 100, f"TANGLED_FEET on the {who(side)} side, confused: accuracy 200 -> {got}")
    gx.w8(confused, 0)
    got = gx.call("AbilityAccuracy", regs={"B": 200})["B"]
    report(got == 200, f"TANGLED_FEET on the {who(side)} side, not confused: unchanged ({got})")
    wonder = {("p_ab", "e_ab")[side]: "WONDER_SKIN"}
    for power, want in ((0, 127), (40, 200)):
        live(**wonder)
        gx.w8("hWhoseTurn", 1 - side)
        gx.w8(("wPlayerMovePower", "wEnemyMovePower")[1 - side], power)
        got = gx.call("AbilityAccuracy", regs={"B": 200})["B"]
        report(got == want, f"WONDER_SKIN on the {who(side)} side vs a move of power {power}: accuracy 200 -> {got} (want {want})")

# ---------------------------------------------------------------- the trap: MARQUE OMBRE
for side in SIDES:
    live(**{("p_ab", "e_ab")[1 - side]: "SHADOW_TAG"})
    got = gx.call("AbilityTrappedBy", regs={"A": side})["A"]
    report(got == C("ABILITY_SHADOW_TAG"), f"SHADOW_TAG on the {who(1 - side)} side traps the {who(side)} side ({got})")
    live(p_ab="SHADOW_TAG", e_ab="SHADOW_TAG")
    got = gx.call("AbilityTrappedBy", regs={"A": side})["A"]
    report(got == 0, f"SHADOW_TAG against SHADOW_TAG: no trap ({got})")
    live(**{("p_ab", "e_ab")[1 - side]: "SHADOW_TAG"}, **{("p_types", "e_types")[side]: ("GHOST", "GHOST")})
    got = gx.call("AbilityTrappedBy", regs={"A": side})["A"]
    report(got == C("ABILITY_SHADOW_TAG"), f"SHADOW_TAG traps a Ghost too ({got})")

# ---------------------------------------------------------------- the turn order: PIED VELOCE, DELESTAGE
UNB = (C("BIT_BATTLE_UNBURDEN_PLAYER"), C("BIT_BATTLE_UNBURDEN_ENEMY"))


def order(p_speed, e_speed, flags=0, status=(0, 0), **kw):
    live(p_speed=p_speed, e_speed=e_speed, p_status=status[0], e_status=status[1], **kw)
    gx.w8("wBattleGXFlags", flags)
    return gx.call("AbilitySpeedOrder")["A"]


for side in SIDES:
    ab = ("p_ab", "e_ab")[side]
    st = [0, 0]
    st[side] = 1 << C("BRN")
    slow = (100, 140) if side == 0 else (140, 100)
    report(order(*slow, status=tuple(st), **{ab: "QUICK_FEET"}) == 1 + side,
           f"QUICK_FEET, {who(side)} holds it, burned: Speed 100 x1.5 beats 140 ({order(*slow, status=tuple(st), **{ab: 'QUICK_FEET'})})")
    report(order(*slow, **{ab: "QUICK_FEET"}) == 0, "QUICK_FEET without a status: the engine's order (0)")
    report(order(*slow, status=tuple(st)) == 0, "a burned Pokémon without the ability: the engine's order (0)")
    st[side] = 1 << C("PAR")
    paralysed = (50, 120) if side == 0 else (120, 50)
    report(order(*paralysed, status=tuple(st), **{ab: "QUICK_FEET"}) == 1 + side,
           f"QUICK_FEET, {who(side)} holds it, paralysed: the halving of MODERN rules is undone, 50 -> 150 beats 120")
    tight = (50, 160) if side == 0 else (160, 50)
    report(order(*tight, status=tuple(st), **{ab: "QUICK_FEET"}) == 0 or order(*tight, status=tuple(st), **{ab: "QUICK_FEET"}) == 2 - side,
           f"QUICK_FEET, {who(side)} holds it, paralysed: 50 -> 150 does not beat 160 (x3 would)")
    fl = 1 << UNB[side]
    report(order(*slow, flags=fl, **{ab: "UNBURDEN"}) == 1 + side, f"UNBURDEN, {who(side)} holds it, item used: Speed x2 beats 140")
    report(order(*slow, **{ab: "UNBURDEN"}) == 0, "UNBURDEN with its item: the engine's order (0)")
    report(order(*slow, flags=fl) == 0, "an item used up without UNBURDEN: the engine's order (0)")
# end to end: the slower burned holder moves first (both use TACKLE: the first text names the first mover)
FIRST = ("MEWTWO", "RACAILLOU")
for side in SIDES:
    foe = 1 - side
    slow = {("p_speed", "e_speed")[side]: 100, ("p_speed", "e_speed")[foe]: 140}
    kw = dict(move="TACKLE", atk=side, foe_move="TACKLE", **slow, **{("p_status", "e_status")[side]: 1 << C("BRN")})
    base = r.play("wild", side, 0, **kw)  # (a trainer's AI would heal the burn first)
    got = r.play("wild", side, "QUICK_FEET", **kw)
    report(base.texts[0].startswith("MEWTWO") == (foe == 0) and got.texts[0].startswith("MEWTWO") == (side == 0),
           f"QUICK_FEET, {who(side)} holds it (burned, slower): without it {base.texts[0]!r} first, with it {got.texts[0]!r} first")
# UNBURDEN: the flag follows the berry eaten (HeldEatItem), is cleared when the item comes back or the Pokémon leaves
for side in SIDES:
    live(**{("p_ab", "e_ab")[side]: "UNBURDEN", ("p_item", "e_item")[side]: "BERRY", HP[side]: 100})
    gx.w8("wBattleGXFlags", 0)
    gx.w8("hWhoseTurn", side)
    gx.call("HeldEatItem")
    fl = gx.r8("wBattleGXFlags")
    report(fl >> UNB[side] & 1, f"UNBURDEN, {who(side)} eats a berry: the bit is set (${fl:02X})")
    gx.w8("hWhoseTurn", side)
    gx.call("AbilityGiveBack", regs={"A": C("BERRY")})
    fl = gx.r8("wBattleGXFlags")
    report(not fl >> UNB[side] & 1, f"UNBURDEN, {who(side)}: the bit is cleared when the item is given back (${fl:02X})")

# ---------------------------------------------------------------- the Mega abilities, put on the field by AbilityMega
FORM = {n: i + 1 for i, n in enumerate(
    "VENUSAUR CHARIZARD_X CHARIZARD_Y BLASTOISE BEEDRILL PIDGEOT ALAKAZAM SLOWBRO GENGAR KANGASKHAN PINSIR GYARADOS AERODACTYL "
    "MEWTWO_X MEWTWO_Y STEELIX SCIZOR TYRANITAR AGGRON SALAMENCE".split())}


def megaform(side, name):
    def before(g):
        form = C("MEGA_" + name)
        g.w8("wPlayerMegaForm" if side == 0 else "wEnemyMegaForm", form)
        pos = (g.r8("wPlayerMonNumber") if side == 0 else g.r8("wEnemyMonPartyPos")) + 1
        g.w8("wPlayerMegaSlot" if side == 0 else "wEnemyMegaSlot", pos)
        g.w8("hWhoseTurn", side)
        g.call("AbilityMega")
    return before


for side in SIDES:
    foe = 1 - side
    for name, ab, num, den, move, as_user in (("SCIZOR", "TECHNICIAN", 3, 2, "TACKLE", True), ("CHARIZARD_X", "TOUGH_CLAWS", 13, 10, "TACKLE", True),
                                              ("AGGRON", "FILTER", 3, 4, "EMBER", False), ("BLASTOISE", "MEGA_LAUNCHER", 3, 2, "DARK_PULSE", True)):
        atk = side if as_user else foe
        kw = {TYPES[side]: ("GRASS", "GRASS")} if ab == "FILTER" else {}
        base = play(KIND, side, 0, atk=atk, move=move, **kw)
        got = play(KIND, side, "OVERGROW", atk=atk, move=move, before=megaform(side, name), **kw)
        victim = foe if as_user else side
        want = base.dmg(victim) * num // den
        report(base.dmg(victim) > 20 and abs(got.dmg(victim) - want) <= 3,
               f"{KIND}, {who(side)} Mega {name} ({ab}): {base.dmg(victim)} -> {got.dmg(victim)} (want {want})")
    live()
    megaform(side, "GENGAR")(gx)
    got = gx.call("AbilityTrappedBy", regs={"A": foe})["A"]
    report(got == C("ABILITY_SHADOW_TAG"), f"the {who(side)} side's Mega Gengar traps the {who(foe)} side ({got})")
    live()
    megaform(side, "PINSIR")(gx)
    report(gx.r8(("wPlayerAbility", "wEnemyAbility")[side]) == C("ABILITY_AERILATE"), f"the {who(side)} side's Mega Pinsir has AERILATE")

# ---------------------------------------------------------------- the review of B9.10
# I1: the move type survives AbilityEffectiveness (TINTED LENS / FILTER / SOLID ROCK): METAL COAT, DRY SKIN
for side in SIDES:
    foe = 1 - side
    items = ("p_item", "e_item")
    psy = {TYPES[side]: ("PSYCHIC_TYPE", "FAIRY")}
    coat = play("wild", side, 0, atk=foe, move="METAL_CLAW", seed=3, **{items[foe]: "METAL_COAT"}, **psy)
    filt = play("wild", side, "FILTER", atk=foe, move="METAL_CLAW", seed=3, **{items[foe]: "METAL_COAT"}, **psy)
    bare = play("wild", side, 0, atk=foe, move="METAL_CLAW", seed=3, **psy)
    report(coat.dmg(side) > bare.dmg(side) and abs(filt.dmg(side) - coat.dmg(side) * 3 // 4) <= 2,
           f"{who(side)} holds FILTER against METAL COAT + METAL CLAW: {bare.dmg(side)} without the coat, {coat.dmg(side)} with it, "
           f"{filt.dmg(side)} with FILTER (want about {coat.dmg(side) * 3 // 4})")
    grass = {TYPES[side]: ("GRASS", "GRASS")}
    plain = play("wild", side, 0, atk=foe, move="PECK", seed=3, foe_ab="TINTED_LENS", **grass)
    dry = play("wild", side, "DRY_SKIN", atk=foe, move="PECK", seed=3, foe_ab="TINTED_LENS", **grass)
    report(abs(dry.dmg(side) - plain.dmg(side)) <= 1,
           f"{who(side)} holds DRY_SKIN against a TINTED_LENS PECK on Grass: {plain.dmg(side)} -> {dry.dmg(side)} (no Fire factor)")

# I2: a leech-seeded SUINTEMENT holder that moved first knocks the seeder out in its residual: the seeder does not attack
for kind in ("wild", "trainer"):
    for side in SIDES:
        foe = 1 - side
        seeded = ("wPlayerBattleStatus2", "wEnemyBattleStatus2")[side]

        def before(g, seeded=seeded):
            g.w8(seeded, g.r8(seeded) | 1 << C("SEEDED"))
        kw = {HP[foe]: 3, ("p_max", "e_max")[foe]: 300}
        res = play(kind, side, "LIQUID_OOZE", atk=side, move="SPLASH", foe_move="TACKLE", before=before, stop=False, **kw)
        tackled = any("CHARGE" in t for t in res.texts if not t.startswith(("TREMPETTE",)))
        report(res.said("K.O.") and not tackled and res.dmg(side) > 0,
               f"{kind}, {who(side)} holds LIQUID_OOZE, seeded, moves first: the seeder faints in the residual and does not attack "
               f"(attacked {tackled}, texts {res.texts})")

# M1: GARDE MAGIK takes no damage from BOOM FINAL or SUINTEMENT
for side in SIDES:
    foe = 1 - side
    res = play("trainer", side, "AFTERMATH", atk=foe, move="TACKLE", foe_ab="MAGIC_GUARD", stop=False, **{HP[side]: 5})
    report(res.said("K.O.") and res.dmg(foe) == 0 and not res.said("blessé"), f"{who(side)} holds AFTERMATH, the attacker has MAGIC_GUARD: it loses {res.dmg(foe)}")
    res = play("wild", side, "LIQUID_OOZE", atk=foe, move="ABSORB", foe_ab="MAGIC_GUARD", **{HP[foe]: 500})
    report(res.hp[foe] == 500, f"{who(side)} holds LIQUID_OOZE, the drainer has MAGIC_GUARD: it goes 500 -> {res.hp[foe]} (no damage, no healing)")
    seeded = ("wPlayerBattleStatus2", "wEnemyBattleStatus2")[side]

    def before(g, seeded=seeded):
        g.w8(seeded, g.r8(seeded) | 1 << C("SEEDED"))
    res = play("wild", side, "LIQUID_OOZE", before=before, foe_ab="MAGIC_GUARD", **{HP[foe]: 500})
    report(res.hp[foe] == 500 and res.dmg(side) > 0, f"{who(side)} holds LIQUID_OOZE, the seeder has MAGIC_GUARD: it goes 500 -> {res.hp[foe]}, the holder loses {res.dmg(side)}")

# M2: ANNULE GARDE is a sure hit, BRIGHTPOWDER cannot lower it
for side in SIDES:
    foe = 1 - side
    items = ("p_item", "e_item")
    for holder, text in ((side, "the user"), (foe, "the target")):
        live(**{("p_ab", "e_ab")[holder]: "NO_GUARD", items[foe]: "BRIGHTPOWDER"})
        gx.w8("hWhoseTurn", side)
        got = gx.call("HeldAccuracy", regs={"B": 200})["B"]
        report(got == 255, f"NO_GUARD on {text}'s side ({who(holder)}), the target holds BRIGHTPOWDER: accuracy {got} (want 255)")
    live(**{items[foe]: "BRIGHTPOWDER"})
    gx.w8("hWhoseTurn", side)
    got = gx.call("HeldAccuracy", regs={"B": 200})["B"]
    report(got < 200, f"without NO_GUARD BRIGHTPOWDER still lowers the accuracy (200 -> {got})")

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
