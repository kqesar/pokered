"""B9.10: the stack depth of the deepest stage II paths (the stack is $df00-$dfff, 256 bytes shared with the whole game):
the hit reactions (WEAK ARMOR: two stat changes; the KO reactions; POISON TOUCH: an infliction inside a hit reaction; a
critical hit and COLERIQUE), LIQUID OOZE (drain and leech seed), the nested draw of SERENITE, RIVALRY (two callfar), the
speed order. Each scenario paints the stack, plays the turn and reads the lowest address written (gx.stack_low); the deepest
must leave at least 32 bytes free (b98_stack.py has the stage I paths and the AI withdrawal)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from ability_battle import AbilityRun, BIG

r = AbilityRun("b910_stack")
gx = r.gx
C = r.C
ok = True
FREE_MIN = 32
worst = 0xE000
HP = ("p_hp", "e_hp")


def seeded(side):
    name = ("wPlayerBattleStatus2", "wEnemyBattleStatus2")[side]

    def before(g):
        g.w8(name, g.r8(name) | 1 << C("SEEDED"))
    return before


def scen(side):
    foe = 1 - side
    return (
        ("WEAK_ARMOR hit", dict(ab="WEAK_ARMOR", move="TACKLE")),
        ("JUSTIFIED hit", dict(ab="JUSTIFIED", move="BITE")),
        ("DEFIANT growl", dict(ab="DEFIANT", move="GROWL")),
        ("STEADFAST flinch", dict(ab="STEADFAST", move="BITE", foe_move="TACKLE", seed=8, speeds=True)),
        ("ANGER_POINT critical", dict(ab="ANGER_POINT", move="SLASH", seed=1)),
        ("MOXIE KO", dict(ab="MOXIE", move="TACKLE", atk=side, stop=False, **{HP[foe]: 5})),
        ("AFTERMATH KO", dict(ab="AFTERMATH", move="TACKLE", stop=False, **{HP[side]: 5})),
        ("POISON_TOUCH", dict(ab="POISON_TOUCH", move="TACKLE", atk=side, held_rnd=(0,))),
        ("LIQUID_OOZE drain", dict(ab="LIQUID_OOZE", move="ABSORB", **{HP[foe]: 500})),
        ("LIQUID_OOZE seeded", dict(ab="LIQUID_OOZE", move="SPLASH", before=seeded(side), **{HP[foe]: 500})),
        ("SERENE_GRACE burn", dict(ab="SERENE_GRACE", move="EMBER", atk=side)),
        ("SHEER_FORCE", dict(ab="SHEER_FORCE", move="EMBER", atk=side)),
        ("SKILL_LINK", dict(ab="SKILL_LINK", move="FURY_ATTACK", atk=side)),
        ("RIVALRY", dict(ab="RIVALRY", move="TACKLE", atk=side)),
        ("TECHNICIAN", dict(ab="TECHNICIAN", move="TACKLE", atk=side)),
        ("MARVEL_SCALE", dict(ab="MARVEL_SCALE", move="TACKLE")),
        ("QUICK_FEET order", dict(ab="QUICK_FEET", move="TACKLE", foe_move="TACKLE", speeds=True)),
    )


for kind in ("wild", "trainer"):
    for side in (0, 1):
        for name, sc in scen(side):
            kw = dict(sc)
            ab = kw.pop("ab")
            move = kw.pop("move")
            held = kw.pop("held_rnd", ())
            seed = kw.pop("seed", 0)
            atk = kw.pop("atk", 1 - side)
            stop = kw.pop("stop", True)
            if kw.pop("speeds", False):
                kw[("p_speed", "e_speed")[side]] = 100
                kw[("p_speed", "e_speed")[1 - side]] = 140
                if ab == "QUICK_FEET":
                    kw[("p_status", "e_status")[side]] = 1 << C("BRN")
            res = r.play(kind, side, ab, move=move, atk=atk, held_rnd=held, seed=seed, paint=True, stop=stop, **kw)
            used = 0xE000 - res.stack_low
            worst = min(worst, res.stack_low)
            good = used <= 256 - FREE_MIN
            ok &= good
            print(("OK   " if good else "FAIL ") + f"{kind}, {'player' if side == 0 else 'enemy'} holds {name}: {used} bytes of stack (low ${res.stack_low:04X})")

print(f"deepest: {0xE000 - worst} bytes used, {worst - 0xDF00} free (minimum {FREE_MIN})")
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
