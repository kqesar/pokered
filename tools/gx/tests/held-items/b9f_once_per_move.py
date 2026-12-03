"""Batch 9 final review: ORBE VIE and GRELOT COQUE act once per move (docs/held-items.md), SANS LIMITE cancels the recoil.

  - ORBE VIE: one recoil (1/10 of the max HP, 30 of 300) for a single-hit move, DOUBLE KICK, a 2-5 hit move, an AMOUR
    FILIAL hit (TACKLE, SLAM), and when the target faints on the first hit or on the last one; both sides, wild and trainer
  - GRELOT COQUE: one heal of (the damage of all the hits) / 8, one text; AMOUR FILIAL's second hit is a quarter of the first
  - SANS LIMITE: a move whose secondary effect is removed (EMBER) costs no recoil; TACKLE does; GEN 1 rules (no ability) do"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from ability_battle import AbilityRun

ok = True


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


r = AbilityRun("b9f_once_per_move")
BOND = "PARENTAL_BOND"
RECOIL = 30  # 1/10 of 300


def play(kind, side, ab, move, item, hp=200, foe_hp=None, modern=True, **kw):
    pre, other = ("p_", "e_") if side == 0 else ("e_", "p_")
    args = {pre + "item": item, pre + "hp": hp}
    if foe_hp is not None:
        args[other + "hp"] = foe_hp
        args[other + "max"] = max(foe_hp, 2)
        kw.setdefault("stop", False)  # the recoil comes before the faint, but the turn must be let to end
    args.update(kw)
    return r.play(kind, side, ab, atk=side, move=move, held_rnd=[255] * 8, modern=modern, **args)


def texts(res, needle):
    """The boxes that end with `needle` ("<holder> / perd un peu", "<holder> / rend des PV!"): one per use of the item."""
    return sum(1 for t in res.texts if t.endswith(needle))


def lost(res, side):
    return 200 - res.hp[side]


# ---------------------------------------------------------------- ORBE VIE
for side in (0, 1):
    for kind in ("wild", "trainer"):
        for ab, move in ((0, "TACKLE"), (0, "DOUBLE_KICK"), (0, "FURY_ATTACK"), (0, "TWINEEDLE"),
                         (BOND, "TACKLE"), (BOND, "SLAM")):
            res = play(kind, side, ab, move, "LIFE_ORB")
            tag = f"{kind}, side {side}, {ab or '-'}, {move}"
            report(lost(res, side) == RECOIL and texts(res, "perd un peu") == 1,
                   f"ORBE VIE {tag}: one recoil (lost {lost(res, side)}, {texts(res, 'perd un peu')} text)")
        # the target faints on the first hit: one recoil
        for ab, move in ((0, "DOUBLE_KICK"), (0, "FURY_ATTACK"), (BOND, "TACKLE")):
            res = play(kind, side, ab, move, "LIFE_ORB", foe_hp=1)
            report(lost(res, side) == RECOIL and texts(res, "perd un peu") == 1,
                   f"ORBE VIE {kind}, side {side}, {ab or '-'}, {move}, KO on hit 1: one recoil (lost {lost(res, side)})")
        # the target faints on the last hit: the HP is the damage of one hit (a second one is needed) plus one
        for ab, move in ((0, "DOUBLE_KICK"), (BOND, "TACKLE")):
            total = play(kind, side, ab, move, "LIFE_ORB", foe_hp=900).dmg(1 - side)
            if ab == BOND:  # first + (first >> 2) = total
                first = next(f for f in range(total) if f + (f >> 2) == total)
            else:
                first = total // 2
            res = play(kind, side, ab, move, "LIFE_ORB", foe_hp=first + 1)
            report(any("K.O." in t for t in res.texts) and lost(res, side) == RECOIL and texts(res, "perd un peu") == 1,
                   f"ORBE VIE {kind}, side {side}, {ab or '-'}, {move}, KO on hit 2 (hit {first}, total {total}): "
                   f"one recoil (lost {lost(res, side)})")

# ---------------------------------------------------------------- GRELOT COQUE
for side in (0, 1):
    for kind in ("wild", "trainer"):
        for ab, move in ((0, "TACKLE"), (0, "DOUBLE_KICK"), (0, "FURY_ATTACK"), (0, "TWINEEDLE"), (BOND, "TACKLE")):
            res = play(kind, side, ab, move, "SHELL_BELL", hp=100)
            dealt = res.dmg(1 - side)
            healed = res.hp[side] - 100
            want = max(1, dealt // 8)
            tag = f"{kind}, side {side}, {ab or '-'}, {move}"
            report(abs(healed - want) <= (1 if ab == BOND else 0) and texts(res, "rend des PV!") == 1,
                   f"GRELOT COQUE {tag}: dealt {dealt}, healed {healed} (want {want}), {texts(res, 'rend des PV!')} text")

# ---------------------------------------------------------------- SANS LIMITE
for side in (0, 1):
    for kind in ("wild", "trainer"):
        res = play(kind, side, "SHEER_FORCE", "EMBER", "LIFE_ORB")
        report(lost(res, side) == 0 and texts(res, "perd un peu") == 0,
               f"SANS LIMITE {kind}, side {side}, EMBER: no recoil (lost {lost(res, side)})")
        res = play(kind, side, "SHEER_FORCE", "TACKLE", "LIFE_ORB")
        report(lost(res, side) == RECOIL, f"SANS LIMITE {kind}, side {side}, TACKLE: recoil (lost {lost(res, side)})")
        res = play(kind, side, 0, "EMBER", "LIFE_ORB")
        report(lost(res, side) == RECOIL, f"no ability {kind}, side {side}, EMBER: recoil (lost {lost(res, side)})")
        res = play(kind, side, "SHEER_FORCE", "EMBER", "LIFE_ORB", modern=False)
        report(lost(res, side) == RECOIL, f"GEN 1 rules {kind}, side {side}, EMBER: recoil (lost {lost(res, side)})")

print("PASS" if ok else "FAIL: see above")
sys.exit(0 if ok else 1)
