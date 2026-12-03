"""B9.10: the stage II abilities do nothing under the GEN 1 rules, nor in a link battle, on either side (docs/abilities.md
"Stage II"). GEN 1: the same turn is played with and without the ability (same seed, same draws): HP, status, stages and texts
must be identical, in a trainer battle, for the holder as the user and as the target. Link battle (wLinkState =
LINK_STATE_BATTLING, MODERN rules, abilities in the caches): the new hooks are called one by one, since a whole turn waits for
the cable: no stage, HP, order or damage changes."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from ability_battle import AbilityRun, SIDES, BIG

ok = True


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


r = AbilityRun("b910_off")
gx = r.gx
C = r.C
CARRY = 0x10
HP = ("p_hp", "e_hp")

# (ability, move, extra settings as a function of (holder side, as user))
PAIRS = (("TECHNICIAN", "TACKLE"), ("HUSTLE", "TACKLE"), ("IRON_FIST", "MEGA_PUNCH"), ("MEGA_LAUNCHER", "DARK_PULSE"),
         ("TOUGH_CLAWS", "TACKLE"), ("RECKLESS", "TAKE_DOWN"), ("TINTED_LENS", "TACKLE"), ("AERILATE", "TACKLE"),
         ("SHEER_FORCE", "EMBER"), ("SERENE_GRACE", "EMBER"), ("SKILL_LINK", "FURY_ATTACK"), ("ANALYTIC", "TACKLE"),
         ("RIVALRY", "TACKLE"), ("SCRAPPY", "TACKLE"), ("DRY_SKIN", "EMBER"), ("FILTER", "EMBER"), ("SOLID_ROCK", "EMBER"),
         ("MULTISCALE", "TACKLE"), ("MARVEL_SCALE", "TACKLE"), ("WEAK_ARMOR", "TACKLE"), ("JUSTIFIED", "BITE"),
         ("ANGER_POINT", "SLASH"), ("STEADFAST", "BITE"), ("MOXIE", "TACKLE"), ("AFTERMATH", "TACKLE"),
         ("POISON_TOUCH", "TACKLE"), ("LIQUID_OOZE", "ABSORB"), ("DEFIANT", "GROWL"), ("BIG_PECKS", "LEER"),
         ("OVERCOAT", "SLEEP_POWDER"), ("QUICK_FEET", "TACKLE"), ("UNBURDEN", "TACKLE"), ("WONDER_SKIN", "GROWL"),
         ("NO_GUARD", "TACKLE"), ("TANGLED_FEET", "TACKLE"), ("SHADOW_TAG", "TACKLE"))


def key(res):
    return (res.hp, res.status, res.mods[0], res.mods[1], tuple(res.texts))


BASE = {}
for side in SIDES:
    for ab, mv in PAIRS:
        for atk in (1 - side, side):
            extra = {}
            if ab in ("MOXIE", "AFTERMATH"):   # a KO on the turn
                extra[HP[1 - side if ab == "MOXIE" and atk == side else side]] = 5
            if ab == "LIQUID_OOZE":
                extra[HP[1 - side]] = 500
            kw = dict(move=mv, atk=atk, modern=False, seed=3, held_rnd=(0,), **extra)
            bkey = (side, mv, atk, tuple(sorted(extra.items())))
            if bkey not in BASE:
                BASE[bkey] = r.play("trainer", side, 0, **kw)
            got = r.play("trainer", side, ab, **kw)
            same = key(BASE[bkey]) == key(got)
            report(same, f"GEN 1, {'player' if side == 0 else 'enemy'} holds {ab} ({'user' if atk == side else 'target'}) vs {mv}: "
                         f"{'same turn as without it' if same else (BASE[bkey].hp, got.hp, BASE[bkey].texts[:3], got.texts[:3])}")


# ---------------------------------------------------------------- GEN 1: the routines one by one
def live(modern, link=False, **kw):
    r.setup_ab("trainer", modern, **kw)
    gx.w8("wLinkState", C("LINK_STATE_BATTLING") if link else 0)
    gx.w8("hWhoseTurn", 0)


def call(label, **regs):
    r.held_rnd = []
    return gx.call(label, regs=regs or None)


for label, modern, link in (("GEN 1", False, False), ("link", True, True)):
    # IMPASSIBLE
    live(modern, link, p_ab="STEADFAST", e_ab="STEADFAST")
    for side in SIDES:
        gx.w8("hWhoseTurn", side)
        call("AbilityFlinch")
    report(gx.r8("wPlayerMonSpeedMod") == 7 and gx.r8("wEnemyMonSpeedMod") == 7, f"{label}: STEADFAST gives no Speed after a flinch")
    # QUERELLEUR: the defender's types are not hidden
    live(modern, link, p_ab="SCRAPPY")
    gx.w8("wMoveType", C("NORMAL"))
    got = call("AbilityTypeChart", D=C("GHOST"), E=C("GHOST"))
    report((got["D"], got["E"]) == (C("GHOST"), C("GHOST")), f"{label}: SCRAPPY leaves the Ghost types ({got['D']:#x}, {got['E']:#x})")
    # SUINTEMENT, leech seed
    live(modern, link, p_ab="LIQUID_OOZE", e_hp=500)
    hp = gx.r16("wEnemyMonHP")
    got = call("AbilityLeechSeed", B=0, C=20)
    report(not got["F"] & CARRY and gx.r16("wEnemyMonHP") == hp, f"{label}: LIQUID OOZE does not hurt the seeder (carry {bool(got['F'] & CARRY)})")
    # SERENITE: the draw is the engine's
    draws = []
    for ab in (0, "SERENE_GRACE"):
        live(modern, link, p_ab=ab)
        r.seed = 5
        draws.append(call("AbilitySideRandom")["A"])
    report(draws[0] == draws[1], f"{label}: SERENE GRACE leaves the draw ({draws})")
    # the speed order
    live(modern, link, p_ab="QUICK_FEET", p_speed=100, e_speed=140, p_status=1 << C("BRN"))
    report(call("AbilitySpeedOrder")["A"] == 0, f"{label}: QUICK FEET does not change the order")
    # damage factors
    for ab, mv, power in (("TECHNICIAN", "TACKLE", 40), ("TOUGH_CLAWS", "TACKLE", 40), ("HUSTLE", "TACKLE", 40)):
        live(modern, link, p_ab=ab)
        gx.w8("hWhoseTurn", 0)
        gx.w8("wPlayerMoveNum", C(mv))
        gx.w8("wPlayerMovePower", power)
        gx.w8("wPlayerMoveType", C("NORMAL"))
        gx.w8("wMoveType", C("NORMAL"))
        gx.w16("wDamage", 100)
        call("AbilityDamage")
        got = gx.r8("wDamage") * 256 + gx.r8("wDamage", 1)
        report(got == 100, f"{label}: {ab} leaves the damage ({got})")
    # the trap, the accuracy
    live(modern, link, p_ab="SHADOW_TAG", e_ab="NO_GUARD")
    got = call("AbilityTrappedBy", A=1)["A"]
    report(got == 0, f"{label}: SHADOW TAG does not trap ({got})")
    gx.w8("hWhoseTurn", 0)
    got = call("AbilityAccuracy", B=100)["B"]
    report(got == 100, f"{label}: NO GUARD leaves the accuracy ({got})")

# the control: MODERN, no link, the same calls do change things
live(True, False, p_ab="TECHNICIAN")
gx.w8("hWhoseTurn", 0)
gx.w8("wPlayerMoveNum", C("TACKLE"))
gx.w8("wPlayerMovePower", 40)
gx.w8("wPlayerMoveType", C("NORMAL"))
gx.w8("wMoveType", C("NORMAL"))
gx.w16("wDamage", 100)
call("AbilityDamage")
report(gx.r8("wDamage") * 256 + gx.r8("wDamage", 1) == 150, "control: MODERN, TECHNICIAN x1.5 on the same call")
live(True, False, p_ab="SCRAPPY")
gx.w8("wMoveType", C("NORMAL"))
got = call("AbilityTypeChart", D=C("GHOST"), E=C("GHOST"))
report(got["D"] != C("GHOST") and got["E"] != C("GHOST"), "control: MODERN, SCRAPPY hides the Ghost types on the same call")

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
