"""B9.5: the held items work in battle (docs/held-items.md).

One scripted battle (a turn of FIGHT) per item, for each side as the holder, in a wild and a trainer battle, under
GEN 1 and MODERN rules; BattleRandom is forced where the item rolls (Focus Band, King's Rock, Quick Claw). The damage
items compare the same turn with and without the item (the other draws are the same fixed sequence), so the check is
the exact factor: Life Orb x13/10 and the recoil of 1/10 max HP, Expert Belt x6/5 on a super-effective hit and nothing
otherwise, Metal Coat x6/5 on a Steel move, Light Ball x2 for PIKACHU, Thick Club x2 for CUBONE / MAROWAK physical
hits, Metal Powder /2 for DITTO against a physical hit, Shell Bell +1/8 of the damage dealt. The items that act at
the end of the turn (Leftovers 1/16, the berries at half HP, Miracle Berry) are checked on the holder's HP, status
and item byte (the cache and, for the player, the party struct). The routines that need no battle turn (accuracy,
critical stages, escape, Lucky Egg, prize money, Quick Claw) and the link battle (no item effect on either side) are called
directly in b95_unit_hooks.py."""
import sys, pathlib, os
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from held_battle import BattleRun

ok = True


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


r = BattleRun("b95_battle_items")
C = r.C
KINDS = ("wild", "trainer")
RULES = (False, True)
BIG = 999


def label(kind, modern, side, what):
    return f"{kind}, {'MODERN' if modern else 'GEN 1'}, {'player' if side == 0 else 'enemy'} holds: {what}"


_BASE = {}


def duel(kind, modern, side, item, move="TACKLE", held_rnd=(), holder_hp=None, **kw):
    """The turn without an item is the same each time it is asked for: played once."""
    key = (kind, modern, side, item, move, tuple(held_rnd), holder_hp, tuple(sorted(kw.items())))
    if item == 0 and key in _BASE:
        return _BASE[key]
    out = _duel(kind, modern, side, item, move, held_rnd, holder_hp, **kw)
    if item == 0:
        _BASE[key] = out
    return out


def _duel(kind, modern, side, item, move="TACKLE", held_rnd=(), holder_hp=None, **kw):
    """The holder (`side`) attacks with `move` first, the other side splashes. Returns (damage dealt, the holder's HP
    lost, texts)."""
    mine = "p_" if side == 0 else "e_"
    other = "e_" if side == 0 else "p_"
    args = {mine + "item": item, mine + "moves": (move,), mine + "speed": 200, other + "speed": 50,
            other + "max": BIG, other + "hp": BIG, mine + "max": 300, other + "types": ("NORMAL", "NORMAL"),
            mine + "attack": 400, mine + "special": 400,
            mine + "hp": 300 if holder_hp is None else holder_hp, mine + "level": 50, other + "level": 50}
    args.update(kw)
    r.setup(kind, modern, **args)
    start = r.hp(side)
    texts, _ = r.turn(held_rnd=held_rnd)
    return BIG - r.hp(1 - side), start - r.hp(side), texts


# ---------------------------------------------------------------- damage factors
def near(got, want):
    """The damage roll (217-255 / 255) comes after the item's factor: two roundings, a few points apart."""
    return abs(got - want) <= 3


def factor_case(name, item, num, den, **kw):
    """The item changes the damage of the turn by num / den (floor)."""
    for kind in ("trainer",):
        for modern in RULES:
            for side in (0, 1):
                base, _, _ = duel(kind, modern, side, 0, **kw)
                got, _, _ = duel(kind, modern, side, item, **kw)
                want = max(1, base * num // den)
                report(base > 30 and near(got, want), label(kind, modern, side, f"{name}: {base} -> {got} (want {want})"))


def same_case(name, item, **kw):
    for kind in ("trainer",):
        for modern in RULES:
            for side in (0, 1):
                base, _, _ = duel(kind, modern, side, 0, **kw)
                got, _, _ = duel(kind, modern, side, item, **kw)
                report(base > 30 and got == base, label(kind, modern, side, f"{name}: {base} -> {got} (unchanged)"))


def mirror(side, key, value):
    """kwargs for the holder's side (key like 'species') or the other's."""
    return {("p_" if side == 0 else "e_") + key: value}


# Life Orb: x1.3, and the holder loses 1/10 of its max HP (30 of 300) per damaging move
for kind in KINDS:
    for modern in RULES:
        for side in (0, 1):
            base, _, _ = duel(kind, modern, side, 0)
            got, lost, texts = duel(kind, modern, side, "LIFE_ORB")
            report(near(got, base * 13 // 10) and lost == 30,
                   label(kind, modern, side, f"ORBE VIE {base} -> {got}, recoil {lost}"))
            report(any("perd un peu" in t for t in texts), label(kind, modern, side, "ORBE VIE text"))
# no recoil for a move that does no damage
for kind in KINDS:
    got, lost, _ = duel(kind, True, 0, "LIFE_ORB", move="SPLASH")
    report(lost == 0, f"{kind}: ORBE VIE, SPLASH: no recoil")

# Expert Belt: x1.2 when super effective (an Electric move against a Water foe), nothing against a neutral foe
for side in (0, 1):
    foe = lambda s: {("e_" if s == 0 else "p_") + "types": ("WATER", "WATER")}
    for kind in ("trainer",):
        for modern in RULES:
            base, _, _ = duel(kind, modern, side, 0, move="THUNDERSHOCK", **foe(side))
            got, _, _ = duel(kind, modern, side, "EXPERT_BELT", move="THUNDERSHOCK", **foe(side))
            report(base > 30 and near(got, base * 6 // 5), label(kind, modern, side, f"CEINTURE PRO super effective {base} -> {got}"))
            neutral = {("e_" if side == 0 else "p_") + "types": ("NORMAL", "NORMAL")}
            base, _, _ = duel(kind, modern, side, 0, move="THUNDERSHOCK", **neutral)
            got, _, _ = duel(kind, modern, side, "EXPERT_BELT", move="THUNDERSHOCK", **neutral)
            report(base > 30 and got == base, label(kind, modern, side, f"CEINTURE PRO neutral {base} -> {got}"))

# Metal Coat: Steel moves x1.2
factor_case("PEAU METAL, METAL_CLAW", "METAL_COAT", 6, 5, move="METAL_CLAW")
same_case("PEAU METAL, TACKLE", "METAL_COAT")

# Light Ball: PIKACHU x2 on any move; another species nothing
for side in (0, 1):
    for kind in ("trainer",):
        for modern in RULES:
            for move in ("TACKLE", "THUNDERSHOCK"):
                kw = dict(move=move, **mirror(side, "species", "PIKACHU"))
                base, _, _ = duel(kind, modern, side, 0, **kw)
                got, _, _ = duel(kind, modern, side, "LIGHT_BALL", **kw)
                report(base > 30 and near(got, base * 2), label(kind, modern, side, f"BALLE LUMIERE PIKACHU {move} {base} -> {got}"))
            kw = dict(move="TACKLE", **mirror(side, "species", "RATTATA"))
            base, _, _ = duel(kind, modern, side, 0, **kw)
            got, _, _ = duel(kind, modern, side, "LIGHT_BALL", **kw)
            report(got == base, label(kind, modern, side, f"BALLE LUMIERE on RATTATA {base} -> {got}"))

# Thick Club: CUBONE / MAROWAK physical x2; special and other species nothing
for side in (0, 1):
    for kind in ("trainer",):
        for modern in RULES:
            for sp in ("CUBONE", "MAROWAK"):
                kw = dict(move="TACKLE", **mirror(side, "species", sp))
                base, _, _ = duel(kind, modern, side, 0, **kw)
                got, _, _ = duel(kind, modern, side, "THICK_CLUB", **kw)
                report(base > 30 and near(got, base * 2), label(kind, modern, side, f"MASSE OS {sp} {base} -> {got}"))
            kw = dict(move="THUNDERSHOCK", **mirror(side, "species", "CUBONE"))
            base, _, _ = duel(kind, modern, side, 0, **kw)
            got, _, _ = duel(kind, modern, side, "THICK_CLUB", **kw)
            report(got == base, label(kind, modern, side, f"MASSE OS special move {base} -> {got}"))
            kw = dict(move="TACKLE", **mirror(side, "species", "RATTATA"))
            base, _, _ = duel(kind, modern, side, 0, **kw)
            got, _, _ = duel(kind, modern, side, "THICK_CLUB", **kw)
            report(got == base, label(kind, modern, side, f"MASSE OS on RATTATA {base} -> {got}"))

# Metal Powder: a DITTO holder takes half of a physical hit
for side in (0, 1):
    for kind in ("trainer",):
        for modern in RULES:
            defender = "e_" if side == 0 else "p_"
            kw = {defender + "species": "DITTO"}
            base, _, _ = duel(kind, modern, side, 0, **kw)
            args = dict(kw, **{defender + "item": "METAL_POWDER"})
            got, _, _ = duel(kind, modern, side, 0, **args)
            report(base > 30 and near(got, base // 2), label(kind, modern, 1 - side, f"POUDRE METAL physical {base} -> {got}"))
            base, _, _ = duel(kind, modern, side, 0, move="THUNDERSHOCK", **kw)
            got, _, _ = duel(kind, modern, side, 0, move="THUNDERSHOCK", **args)
            report(got == base, label(kind, modern, 1 - side, f"POUDRE METAL special {base} -> {got}"))
            kw = {defender + "species": "RATTATA", defender + "item": "METAL_POWDER"}
            base, _, _ = duel(kind, modern, side, 0, **{defender + "species": "RATTATA"})
            got, _, _ = duel(kind, modern, side, 0, **kw)
            report(got == base, label(kind, modern, 1 - side, f"POUDRE METAL on RATTATA {base} -> {got}"))

# Shell Bell: the holder (at 100 of 300 HP) heals 1/8 of the damage it deals
for kind in KINDS:
    for modern in RULES:
        for side in (0, 1):
            dealt, lost, texts = duel(kind, modern, side, "SHELL_BELL", holder_hp=100)
            heal = -lost
            report(dealt > 7 and heal == max(1, dealt // 8), label(kind, modern, side, f"GRELOT COQUE dealt {dealt}, healed {heal}"))
            report(any("rend des PV" in t for t in texts), label(kind, modern, side, "GRELOT COQUE text"))

# King's Rock: a draw under 26 flinches the foe (it does not move: the holder takes no hit); 26 or more does not
for kind in KINDS:
    for modern in RULES:
        for side in (0, 1):
            foe_moves = {("e_" if side == 0 else "p_") + "moves": ("TACKLE",), ("e_" if side == 0 else "p_") + "speed": 50}
            _, hurt, _ = duel(kind, modern, side, "KINGS_ROCK", held_rnd=(25,), **foe_moves)
            report(hurt == 0, label(kind, modern, side, f"ROCHE ROYALE draw 25: the foe flinches (holder lost {hurt})"))
            _, hurt, _ = duel(kind, modern, side, "KINGS_ROCK", held_rnd=(26,), **foe_moves)
            report(hurt > 0, label(kind, modern, side, f"ROCHE ROYALE draw 26: the foe moves (holder lost {hurt})"))
            _, hurt, _ = duel(kind, modern, side, 0, **foe_moves)
            report(hurt > 0, label(kind, modern, side, "no item: the foe moves"))

# Focus Band: a hit that would faint the holder leaves 1 HP on a draw under 26
for kind in KINDS:
    for modern in RULES:
        for side in (0, 1):
            hold = ("p_" if side == 0 else "e_")
            foe = ("e_" if side == 0 else "p_")
            args = {hold + "item": "FOCUS_BAND", hold + "hp": 5, hold + "max": 300, hold + "speed": 50,
                    foe + "moves": ("TACKLE",), foe + "speed": 200, foe + "level": 80, foe + "hp": BIG, foe + "max": BIG}
            for rnd, lives in ((25, True), (26, False)):
                r.setup(kind, modern, **args)
                texts, _ = r.turn(held_rnd=(rnd,), stop_on_faint=True)
                hp = r.hp(side)
                report((hp == 1) if lives else (hp == 0), label(kind, modern, side, f"BANDEAU draw {rnd}: HP {hp}"))
                if lives:
                    report(any("protégé par" in t for t in texts), label(kind, modern, side, "BANDEAU text"))
            args[hold + "item"] = 0
            r.setup(kind, modern, **args)
            r.turn(held_rnd=(25,), stop_on_faint=True)
            report(r.hp(side) == 0, label(kind, modern, side, "no item: faints"))


# ---------------------------------------------------------------- end of the turn
for kind in KINDS:
    for modern in RULES:
        for side in (0, 1):
            hold = ("p_" if side == 0 else "e_")
            # RESTES: +1/16 of 300 (18), once per turn; not above the max
            r.setup(kind, modern, **{hold + "item": "LEFTOVERS", hold + "hp": 100})
            texts, _ = r.turn()
            report(r.hp(side) == 118, label(kind, modern, side, f"RESTES {r.hp(side)}"))
            report(any("RESTES!" in t for t in texts), label(kind, modern, side, "RESTES text"))
            r.setup(kind, modern, **{hold + "item": "LEFTOVERS", hold + "hp": 295})
            r.turn()
            report(r.hp(side) == 300, label(kind, modern, side, f"RESTES capped {r.hp(side)}"))
            r.setup(kind, modern, **{hold + "item": "LEFTOVERS"})
            texts, _ = r.turn()
            report(r.hp(side) == 300 and not any("RESTES!" in t for t in texts), label(kind, modern, side, "RESTES at full HP: nothing"))
            # the berries: at half HP or less, once; the item is gone
            for item, heal, name in (("BERRY", 10, "BAIE"), ("GOLD_BERRY", 30, "BAIE DOREE")):
                r.setup(kind, modern, **{hold + "item": item, hold + "hp": 150})
                texts, _ = r.turn()
                gone = r.item(side) == 0 and (side == 1 and kind == "wild" or
                                              r.gx.r8("wPartyMon1Item" if side == 0 else "wEnemyMon1Item") == 0)
                report(r.hp(side) == 150 + heal and gone, label(kind, modern, side, f"{name} at half HP: {r.hp(side)}, item {r.item(side)}"))
                report(any(name.replace("DOREE", "DOREE") in t or "récupère" in t for t in texts), label(kind, modern, side, f"{name} text"))
                r.setup(kind, modern, **{hold + "item": item, hold + "hp": 151})
                r.turn()
                report(r.hp(side) == 151 and r.item(side) == C(item), label(kind, modern, side, f"{name} above half HP: kept"))
            # Miracle Berry: a status and the stat it cut (paralysis: Speed, burn: Attack). The stats are recomputed from the
            # unmodified stats (Crystal's CalcPlayerStats): the player's get the Soul / Boulder badge boosts (+1/8) back
            unmod = "wPlayerMonUnmodified" if side == 0 else "wEnemyMonUnmodified"
            cur = "wBattleMon" if side == 0 else "wEnemyMon"
            badge = (lambda v: v + v // 8) if side == 0 else (lambda v: v)
            r.setup(kind, modern, **{hold + "item": "MIRACLEBERRY", hold + "status": 1 << C("PAR"), hold + "speed": 25})
            r.gx.w16(unmod + "Speed", 100)
            texts, _ = r.turn()
            status = r.gx.r8(cur + "Status")
            speed = r.gx.r16(cur + "Speed")
            report(status == 0 and r.item(side) == 0 and speed == badge(100),
                   label(kind, modern, side, f"BAIE MIRACLE cures PAR: status {status}, speed {speed} (want {badge(100)})"))
            report(any("récupère" in t for t in texts), label(kind, modern, side, "BAIE MIRACLE text (RecoveredUsingText)"))
            r.setup(kind, modern, **{hold + "item": "MIRACLEBERRY", hold + "status": 1 << C("BRN"), hold + "attack": 40})
            r.gx.w16(unmod + "Attack", 80)
            r.turn()
            status = r.gx.r8(cur + "Status")
            attack = r.gx.r16(cur + "Attack")
            report(status == 0 and attack == badge(80), label(kind, modern, side, f"BAIE MIRACLE cures BRN: status {status}, attack {attack} (want {badge(80)})"))
            r.setup(kind, modern, **{hold + "item": "MIRACLEBERRY"})
            r.turn()
            report(r.item(side) == C("MIRACLEBERRY"), label(kind, modern, side, "BAIE MIRACLE with no status: kept"))

# ---------------------------------------------------------------- BAIE MIRACLE after a stat move (review I1, S2)
# A paralysed holder (Speed 25 for an unmodified 100) moves first with AGILITY (Speed x2 from the unmodified stat), or the
# foe moves first with GROWL (which applies the penalty a second time to the holder): the berry recomputes either way
for modern in RULES:
    r.setup("wild", modern, p_item="MIRACLEBERRY", p_status=1 << C("PAR"), p_speed=25, e_speed=10, p_moves=("AGILITY",))
    r.gx.w16("wPlayerMonUnmodifiedSpeed", 100)
    r.turn()
    speed = r.gx.r16("wBattleMonSpeed")
    report(r.gx.r8("wBattleMonStatus") == 0 and speed == 225,
           f"{'MODERN' if modern else 'GEN 1'}: AGILITY first, then BAIE MIRACLE: Speed {speed} (want 225 = 100 x2 x9/8)")
    r.setup("wild", modern, p_item="MIRACLEBERRY", p_status=1 << C("PAR"), p_speed=25, e_speed=200, e_moves=("GROWL",))
    r.gx.w16("wPlayerMonUnmodifiedSpeed", 100)
    r.turn()
    speed = r.gx.r16("wBattleMonSpeed")
    report(r.gx.r8("wBattleMonStatus") == 0 and speed == 112,
           f"{'MODERN' if modern else 'GEN 1'}: the foe's GROWL first, then BAIE MIRACLE: Speed {speed} (want 112 = 100 x9/8)")

# a holder that poison has just fainted keeps its berry (review M3)
for modern in RULES:
    r.setup("wild", modern, p_item="MIRACLEBERRY", p_status=1 << C("PSN"), p_hp=1, p_speed=200, e_speed=10)
    r.turn(stop_on_faint=True)
    report(r.hp(0) == 0 and r.gx.r8("wPartyMon1Item") == C("MIRACLEBERRY"),
           f"{'MODERN' if modern else 'GEN 1'}: a holder that fainted from poison keeps its BAIE MIRACLE")

# BANDEAU against an OHKO move: no "one-hit KO" text when it survives (review M4)
for modern in RULES:
    shown = None
    for seed in range(40):
        r.setup("wild", modern, p_item="FOCUS_BAND", p_hp=50, p_speed=50, e_speed=200, e_moves=("HORN_DRILL",) * 4)
        texts = r.turn(held_rnd=(0,), seed=seed, stop_on_faint=True)[0]
        if any("protégé" in t for t in texts):
            shown = texts
            break
    report(shown is not None and r.hp(0) == 1 and not any("coup" in t.lower() or "patate" in t.lower() for t in shown),
           f"{'MODERN' if modern else 'GEN 1'}: BANDEAU survives an OHKO move without the OHKO text ({shown})")

# ROCHE ROYALE does not flinch through a substitute (review M5); VIVE GRIFFE only for a side that moves (review M2)
for modern in RULES:
    r.setup("wild", modern, p_item="KINGS_ROCK", p_speed=200, e_speed=10, p_moves=("TACKLE",), e_moves=("GROWL",))
    r.gx.w8("wEnemyBattleStatus2", r.gx.r8("wEnemyBattleStatus2") | 1 << C("HAS_SUBSTITUTE_UP"))
    r.gx.w8("wEnemySubstituteHP", 200)
    texts, _ = r.turn(held_rnd=(0,))
    report(any("RUGISSEMENT" in t for t in texts),
           f"{'MODERN' if modern else 'GEN 1'}: ROCHE ROYALE does not flinch a foe behind a substitute: it still moves ({texts[-3:]})")
r.setup("wild", False, p_item="QUICK_CLAW", p_status=3, p_speed=10, e_speed=200)   # asleep, GEN 1
texts, _ = r.turn(held_rnd=(0,))
report(not any("rapide" in t for t in texts) and not r.held_draws, f"VIVE GRIFFE: a sleeping holder (GEN 1) neither rolls nor prints ({texts[:3]})")

# ---------------------------------------------------------------- the sites of the Battle Core reach their hooks
LABELS = ("HeldLoadPlayer", "HeldLoadEnemy", "HeldEndTurn", "HeldSurviveEnemy", "HeldSurvivePlayer", "HeldDamage",
          "HeldAfterDamage", "HeldAccuracy", "HeldCritBonus", "HeldCritGen1", "HeldQuickClaw", "HeldEscape", "HeldLuckyEgg",
          "HeldPrize")
r.gx.watch(*LABELS)
hits = r.gx.hits


def seen(label, fn):
    before = hits[label]
    fn()
    return hits[label] > before


for modern in RULES:
    rules = "MODERN" if modern else "GEN 1"
    for label in ("HeldDamage", "HeldAfterDamage", "HeldAccuracy", "HeldEndTurn", "HeldSurviveEnemy", "HeldSurvivePlayer",
                  "HeldQuickClaw", "HeldCritBonus" if modern else "HeldCritGen1"):
        def play():
            r.setup("trainer", modern, p_moves=("TACKLE",), e_moves=("TACKLE",), p_speed=100, e_speed=100,
                    p_attack=100, e_attack=100)
            r.turn()
        report(seen(label, play), f"{rules}: a damaging turn reaches {label}")
    if modern:   # (HeldCritGen1 calls HeldCritBonus itself: only this direction can be told apart)
        report(not seen("HeldCritGen1", lambda: (r.setup("trainer", modern, p_moves=("TACKLE",)), r.turn())),
               "MODERN: the GEN 1 critical hook (HeldCritGen1) is not reached")

# BOULE FUMEE: the player's Pokémon holding it leaves a wild battle at once, even when it is far too slow
for modern in RULES:
    rules = "MODERN" if modern else "GEN 1"
    r.setup("wild", modern, p_item="SMOKE_BALL", p_speed=1, e_speed=255)
    report(r.gx.run_away(tries=1), f"{rules}: BOULE FUMEE escapes a wild battle at once")
    report(hits["HeldEscape"] > 0, "BOULE FUMEE: the escape hook was reached")
    r.setup("wild", modern, p_item="LEFTOVERS", p_speed=1, e_speed=255)
    report(not r.gx.run_away(tries=1), f"{rules}: no BOULE FUMEE, too slow: the battle goes on")


def bcd(label, n):
    v = 0
    for i in range(n):
        b = r.gx.r8(label, i)
        v = v * 100 + (b >> 4) * 10 + (b & 15)
    return v


# PIECE RUNE: the prize money of a trainer battle doubles when the flag is set (at send-out by the holder)
for modern in RULES:
    prizes = []
    for flag in (0, 1):
        r.setup("trainer", modern, p_moves=("TACKLE",), p_speed=200)
        r.gx.ko_enemy_party()   # the whole enemy party is down: the player's move ends the battle
        r.gx.w8("wBattleGXFlags", flag << C("BIT_BATTLE_AMULET_COIN"))
        money = bcd("wPlayerMoney", 3)
        r.turn()
        prizes.append(bcd("wPlayerMoney", 3) - money)
    report(prizes[0] > 0 and prizes[1] == 2 * prizes[0], f"{'MODERN' if modern else 'GEN 1'}: PIECE RUNE doubles the prize: {prizes}")


# OEUF CHANCE: the experience of a wild battle x1.5 (the holder is the Pokémon that fought)
def exp_gain(modern, item):
    r.setup("wild", modern, p_item=item, p_moves=("TACKLE",), p_speed=200, e_hp=1, e_level=5, p_level=5, p_attack=400)
    r.gx.w8("wPartyMon1Level", 5)
    for i in range(3):
        r.gx.w8("wPartyMon1Exp", 0, i)
    r.turn()
    return r.gx.r8("wPartyMon1Exp") << 16 | r.gx.r8("wPartyMon1Exp", 1) << 8 | r.gx.r8("wPartyMon1Exp", 2)


for modern in RULES:
    base = exp_gain(modern, 0)
    egg = exp_gain(modern, "LUCKY_EGG")
    report(base > 20 and egg == base + base // 2, f"{'MODERN' if modern else 'GEN 1'}: OEUF CHANCE experience {base} -> {egg}")

# ---------------------------------------------------------------- an item byte that is no held item
for junk in (0x01, 0x04, 0x7F, 0xC4, 0xFF):
    for side in (0, 1):
        base, _, _ = duel("trainer", True, side, 0)
        got, lost, texts = duel("trainer", True, side, junk)
        report(got == base and lost == 0, f"unknown item byte ${junk:02X}, side {side}: nothing happens")

print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
