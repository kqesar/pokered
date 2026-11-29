"""B6.6: the draw for an egg (unit, debug ROM), with `Random` replaced by a list of values (tools/gx/
breeding_tools.py ForcedRandom: the code reads rDIV, so a test cannot otherwise know what is drawn).

  - BreedingUpdate (the end of a keeper's script): a new pair that can breed sets "draw running", caches
    its compatibility and draws the steps to the first draw (150-255: values below 150 are drawn again);
    an incompatible or inbred pair draws nothing; an egg that waits, or a draw that runs, is left alone;
    an emptied slot stops everything;
  - DayCareStep (each step): one step less each call and no draw until it reaches 0; then new steps
    (0-255) and the draw: an egg is ready if the roll is BELOW 80 / 40 / 30 / 10 (out of 256) for a
    compatibility of 230+ / 170+ / 110+ / less, exactly, for every roll value 0-255 at every boundary;
    "egg ready" ends the draw (the countdown stops); both slots keep gaining experience."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import breeding_tools as B
import daycare_tools as D

gx = GX("b66_egg_roll", video=False, feature="breeding")
gx.boot_debug()
gx.encounters = False
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


rom = B.Rom(gx)
S = gx.const
male, female = (0xFF, 0xFF), (0x00, 0x00)


def pair(s1="PIDGEY", d1=male, s2="PIDGEY", d2=female, i1=0x1111, i2=0x2222):
    B.clear_slots(gx)
    B.put_slot(gx, 1, s1, dvs=d1, otid=i1)
    B.put_slot(gx, 2, s2, dvs=d2, otid=i2)


# ---------------------------------------------------------------- BreedingUpdate
pair()
r = B.call_forced(gx, "BreedingUpdate", [10, 149, 150, 99])[1]
egg, comp, steps, c = B.flags(gx)
check("a compatible pair: the draw runs, 254 cached, steps = the first value of 150 or more", (egg, comp, steps, c) == (False, True, 150, 254),
      (egg, comp, steps, c))
check("the values below 150 were drawn again (3 values used, none left over)", (r.used, r.overrun) == (3, 0), (r.used, r.overrun))

for steps_wanted in (150, 200, 255):
    pair()
    r = B.call_forced(gx, "BreedingUpdate", [steps_wanted])[1]
    check(f"first draw value {steps_wanted}: steps {steps_wanted}", B.flags(gx)[2] == steps_wanted)

pair(i2=0x1111)
r = B.call_forced(gx, "BreedingUpdate", [180])[1]
check("the same trainer: 177 cached", B.flags(gx) == (False, True, 180, 177), B.flags(gx))

pair("PIDGEY", male, "RATTATA", female)
r = B.call_forced(gx, "BreedingUpdate", [200])[1]
check("an incompatible pair: nothing starts, 0 cached, no value drawn", B.flags(gx) == (False, False, 0, 0) and r.used == 0, (B.flags(gx), r.used))

pair("PIDGEY", female, "PIDGEY", (0xF0, 0xF0))     # same Defense and Special, opposite sexes
r = B.call_forced(gx, "BreedingUpdate", [200])[1]
check("an inbred pair: nothing starts, 255 cached, no value drawn", B.flags(gx) == (False, False, 0, 255) and r.used == 0, (B.flags(gx), r.used))

pair()
B.set_flags(gx, egg=True, compatible=False, steps=77, compat=254)
r = B.call_forced(gx, "BreedingUpdate", [200])[1]
check("an egg that waits is left alone", B.flags(gx) == (True, False, 77, 254) and r.used == 0, B.flags(gx))
B.set_flags(gx, egg=False, compatible=True, steps=77, compat=254)
r = B.call_forced(gx, "BreedingUpdate", [200])[1]
check("a draw that runs is left alone (steps kept)", B.flags(gx) == (False, True, 77, 254) and r.used == 0, B.flags(gx))

for who, label in ((1, "slot 1"), (2, "slot 2")):
    pair()
    B.set_flags(gx, egg=True, compatible=True, steps=77, compat=254)
    if who == 1:
        gx.w8("wDayCareInUse", 0)
    else:
        gx.set_sram(1, gx.addr("sGXDayCare2InUse"), b"\0")
    gx.call("BreedingUpdate")
    check(f"{label} emptied: no egg, no draw", B.flags(gx)[:2] == (False, False), B.flags(gx))

# ---------------------------------------------------------------- DayCareStep
badges = bin(gx.r8("wObtainedBadges")).count("1")
pair()
B.set_flags(gx, compatible=True, steps=5, compat=254)
e1, e2 = D.slot1(gx)["exp"], D.slot2(gx)["exp"]
seen = []
for n in range(4):
    r = B.call_forced(gx, "DayCareStep", [1, 1])[1]
    seen.append((B.flags(gx)[2], r.used))
check("steps 5 -> 4, 3, 2, 1: one less per step, no value drawn before 0", seen == [(4, 0), (3, 0), (2, 0), (1, 0)], seen)
check("both slots gained 1 + badges per step", (D.slot1(gx)["exp"] - e1, D.slot2(gx)["exp"] - e2) == (4 * (1 + badges),) * 2,
      (D.slot1(gx)["exp"] - e1, D.slot2(gx)["exp"] - e2, badges))

r = B.call_forced(gx, "DayCareStep", [200, 79])[1]
check("steps 0: new steps (200), then the roll 79 < 80: an egg is ready and the draw ends", B.flags(gx) == (True, False, 200, 254) and r.used == 2,
      (B.flags(gx), r.used))
steps_before = B.flags(gx)
for _ in range(5):
    r = B.call_forced(gx, "DayCareStep", [1, 1])[1]
check("with the egg ready the countdown no longer runs", B.flags(gx) == steps_before and r.used == 0, B.flags(gx))

B.set_flags(gx, compatible=True, steps=1, compat=254)
r = B.call_forced(gx, "DayCareStep", [33, 80])[1]
check("the roll 80 is not below 80: no egg, the draw goes on with the new steps (33)", B.flags(gx) == (False, True, 33, 254), B.flags(gx))

# ---------------------------------------------------------------- every roll value at every boundary of the odds
wrong = []
for comp in (254, 230, 229, 177, 170, 169, 128, 110, 109, 51, 1):
    want = rom.chance(comp)
    eggs = 0
    for roll in range(256):
        B.set_flags(gx, compatible=True, steps=1, compat=comp)
        r = B.call_forced(gx, "DayCareStep", [77, roll])[1]
        got = B.flags(gx)[0]
        eggs += got
        if got != (roll < want):
            wrong.append((comp, roll, got))
    check(f"compatibility {comp}: {want} rolls out of 256 give an egg, exactly those below {want}", eggs == want and not wrong, (eggs, wrong[:3]))

# ---------------------------------------------------------------- slot 2 empty: the draw is not looked at
pair()
gx.set_sram(1, gx.addr("sGXDayCare2InUse"), b"\0")
B.set_flags(gx, compatible=True, steps=1, compat=254)
r = B.call_forced(gx, "DayCareStep", [5, 0])[1]
check("slot 2 empty: no draw (a flag left by a damaged save does nothing)", B.flags(gx) == (False, True, 1, 254) and r.used == 0, (B.flags(gx), r.used))
gx.close()
print("ALL OK" if ok else "FAILURES")
raise SystemExit(0 if ok else 1)
