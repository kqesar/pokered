"""Batch 9 final review, M1: MIROIR MAGIK shows "<user> lance <move>" before the bounce announce, for every bounced move.

The 13 moves of ResidualEffects1 (WHIRLWIND, ROAR, ...) reach the ability hook before any animation, so at the fastest
text speed the used-move line never came to the screen; MagicBounce now waits 30 frames first. Both sides, trainer
battles, text speed 0 (the worst case), MODERN rules. A control move that has an animation first (SCREECH) checks that
the order is the same."""
import re
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from ability_battle import AbilityRun

ok = True


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


FLAGS = pathlib.Path(__file__).resolve().parents[4] / "data/moves/flags.asm"
RESIDUAL1 = ("WHIRLWIND", "ROAR", "SUPERSONIC", "LEECH_SEED", "POISONPOWDER", "STUN_SPORE", "THUNDER_WAVE", "TOXIC",
             "CONFUSE_RAY", "GLARE", "POISON_GAS", "SWEET_KISS", "ATTRACT")
reflectable = {m.group(1) for m in re.finditer(r"MOVEFLAG_REFLECTABLE ; (\w+)", FLAGS.read_text())}
report(set(RESIDUAL1) <= reflectable and len(reflectable) == 29, "29 reflectable moves, the 13 of ResidualEffects1 among them")

r = AbilityRun("b9f_bounce_text")


def fastest(g):
    g.w8("wOptions", g.r8("wOptions") & 0xF0)


for move in RESIDUAL1 + ("SCREECH", "HYPNOSIS"):
    for side in (0, 1):
        res = r.play("trainer", side, "MAGIC_BOUNCE", move=move, seed=3, before=fastest)
        used = next((i for i, t in enumerate(res.texts) if " lance " in t), None)
        announce = next((i for i, t in enumerate(res.texts) if t.startswith("MIROIR MAGIK de")), None)
        bounced = any("renvoie" in t for t in res.texts)
        report(bounced and used is not None and announce is not None and used < announce,
               f"{move}, holder {'player' if side == 0 else 'enemy'}: used-move line {used} before the announce {announce}"
               f" (bounced {bounced}): {' # '.join(res.texts[:3])}")

print("PASS" if ok else "FAIL: see above")
sys.exit(0 if ok else 1)
