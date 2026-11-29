"""B6.7: the egg cycle. 256 steps per cycle, counted by wHappinessStepCount ($80 is the boundary), only the eggs of the party.

  - EggStep (unit): 1 off every party egg, carry when one reaches 0 (or is at 0 already), none for a mon that is not an
    egg (even one whose happiness byte is 1), an empty party, six eggs;
  - HappinessStep: the boundary is the step that makes the counter $80, the carry comes from it alone, the wrap of the
    counter (+1 happiness every 512 steps) still works and never touches an egg;
  - real steps (Pallet Town, 30 fps): an egg of 2 cycles with the counter 112 from the boundary: the counter of the egg is
    checked after every step of the 272 that lead to the hatch (2 at first, 1 after step 16, the scene at step 272 exactly);
  - several eggs at once: three eggs (4, 1, 1 cycles) and two mons: the two eggs at 1 hatch in the same scene sequence,
    the third has 3 cycles left; an egg in a box and the Day Care are never counted;
  - a wild battle and the START menu in the middle of the countdown change nothing: the counter, the phase and the egg are
    the same after them, and the first step after counts as one."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import breeding_tools as B
import hatch_tools as H

gx = GX("b67_hatch_steps", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
hatch = H.Hatch(gx)
EGG = C("EGG")
HAP = C("MON_HAPPINESS")
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def hap(i):
    return gx.mem(gx.addr("wPartyMon1") + i * 44 + HAP)


def set_hap(i, v):
    gx.set_mem(gx.addr("wPartyMon1") + i * 44 + HAP, v)


def healthy(i, species="MEWTWO"):
    """Party slot i is a real mon that can fight (the tests turn slots into eggs; a party without a mon that can
    fight would black out at the first step)."""
    base = gx.addr("wPartyMon1") + i * 44
    gx.w8("wPartySpecies", C(species), i)
    gx.set_mem(base, C(species))
    for k, v in ((1, 0), (2, 100), (C("MON_STATUS"), 0), (C("MON_HAPPINESS"), 70)):
        gx.set_mem(base + k, v)


def reset_party(n=2):
    B.set_party_size(gx, n)
    for i in range(n):
        healthy(i)


# ---------------------------------------------------------------- EggStep, unit
def egg_step(cycles, plain=()):
    """Party of mons and eggs: cycles[i] = the counter of an egg, None = a mon (its happiness byte is plain[i] or 70).
    Returns (carry, the bytes of the happiness)."""
    B.set_party_size(gx, len(cycles))
    for i, c in enumerate(cycles):
        if c is None:
            gx.set_mem(gx.addr("wPartySpecies") + i, C("PIKACHU"))
            set_hap(i, plain[i] if i < len(plain) else 70)
        else:
            gx.make_egg(i, cycles=c, species="PIDGEY")
    regs = gx.call("EggStep")
    return bool(regs["F"] & 0x10), [hap(i) for i in range(len(cycles))]


carry, h = egg_step([3, 1])
check("EggStep: eggs 3 and 1 -> 2 and 0, carry (one hatches)", carry and h == [2, 0], (carry, h))
carry, h = egg_step([3, 2])
check("EggStep: eggs 3 and 2 -> 2 and 1, no carry", not carry and h == [2, 1], (carry, h))
carry, h = egg_step([None, 5, None, 1], plain=[1, 0, 1, 0])
check("EggStep: a mon whose happiness byte is 1 is not counted down; the egg at 1 hatches", carry and h == [1, 4, 1, 0], (carry, h))
carry, h = egg_step([None, None], plain=[1, 255])
check("EggStep: no egg, no carry, nothing changes", not carry and h == [1, 255], (carry, h))
carry, h = egg_step([0, 9])
check("EggStep: an egg already at 0 (a damaged save) hatches too and stays at 0", carry and h == [0, 8], (carry, h))
carry, h = egg_step([5] * 6)
check("EggStep: six eggs", not carry and h == [4] * 6, (carry, h))
carry, h = egg_step([1] * 6)
check("EggStep: six eggs at 1 -> six at 0, carry", carry and h == [0] * 6, (carry, h))
gx.w8("wPartyCount", 0)
regs = gx.call("EggStep")
check("EggStep: an empty party, no carry", not regs["F"] & 0x10, regs["F"])
reset_party(4)

# ---------------------------------------------------------------- HappinessStep: the boundary
reset_party(4)
gx.make_egg(1, cycles=7, species="PIDGEY")
set_hap(0, 70)
set_hap(2, 70)
res = []
for before in (0x7E, 0x7F, 0x80, 0xFE, 0xFF, 0x00):
    gx.w8("wHappinessStepCount", before)
    regs = gx.call("HappinessStep")
    res.append((before, gx.r8("wHappinessStepCount"), bool(regs["F"] & 0x10), hap(1)))
exp = [(0x7E, 0x7F, False, 7), (0x7F, 0x80, False, 7), (0x80, 0x81, False, 7), (0xFE, 0xFF, False, 7), (0xFF, 0x00, False, 7), (0x00, 0x01, False, 7)]
# HappinessStep itself only reports the carry: the counters go down in EggStep, called at the boundary
check("HappinessStep: the counter goes up by one; the boundary is the step that makes it $80", [r[:2] for r in res] == [e[:2] for e in exp], res)
boundary = [r for r in res if r[0] == 0x7F][0]
check("the boundary step takes 1 off the egg (7 -> 6) and answers carry only when one is at 0", boundary[3] == 6 and not boundary[2]
      and all(r[3] in (6, 7) for r in res) and [r[3] for r in res if r[0] != 0x7F][-1] == 6, res)
# the egg at 1 hatches at the boundary
gx.w8("wHappinessStepCount", 0x7F)
set_hap(1, 1)
regs = gx.call("HappinessStep")
check("HappinessStep at the boundary with an egg at 1: carry", regs["F"] & 0x10 and hap(1) == 0, (hex(regs["F"]), hap(1)))
set_hap(1, 7)
gx.w8("wHappinessStepCount", 0xFF)
set_hap(0, 70)
n = gx.r8("wGXSaveVersion")
gx.w8("wGXSaveVersion", n & 0x7F)
gx.call("HappinessStep")
check("the wrap of the counter still flips the 512-step phase and never touches an egg", hap(1) == 7, hap(1))

# ---------------------------------------------------------------- real steps: one cycle exactly
W = H.Walker(gx)


def egg_after(cycles, p0, tiles):
    """The counter of an egg and the step counter after `tiles` steps from the counter p0 (cycles >= 1)."""
    return cycles - (p0 + tiles - 0x80) // 256 - 1 if p0 + tiles >= 0x80 else cycles


reset_party(2)
gx.make_egg(1, cycles=2, species="PIDGEY")
p0 = 0x70
gx.w8("wHappinessStepCount", p0)
hatch.scenes = gx.hits["HatchOne"]
W.tiles = 0
trace = []
while not hatch.started() and W.tiles < 400:
    W.hop()
    trace.append((W.tiles, hap(1), gx.r8("wHappinessStepCount")))
check("30 fps: the scene starts at the step 272 = 16 + 256", W.tiles == 272, W.tiles)
check("the counter counts every step: $70 + tiles, after every one of them", all(p == (p0 + t) & 255 for t, _, p in trace), [x for x in trace if x[2] != (p0 + x[0]) & 255][:3])
check("the egg: 2 until step 15, 1 from step 16 to 271 (after every step), at the step 272 it is at 0 and already a mon (happiness 120)", all(h == egg_after(2, p0, t) for t, h, _ in trace[:-1])
      and trace[-1][1] in (0, 120), [x for x in trace if x[1] != egg_after(2, p0, x[0])][:3])
hatch.run()
check("the egg hatched (the list holds PIDGEY), the party has 2 mons", gx.r8("wPartySpecies", 1) == C("PIDGEY") and gx.r8("wPartyCount") == 2, gx.r8("wPartySpecies", 1))

# ---------------------------------------------------------------- several eggs, a box, the Day Care
reset_party(2)
B.set_party_size(gx, 5)
gx.make_egg(2, cycles=4, species="PIDGEY")
gx.make_egg(3, cycles=1, species="RATTATA")
gx.make_egg(4, cycles=1, species="EEVEE")
set_hap(0, 70)
set_hap(1, 70)
gx.w8("wBoxCount", 1)
gx.w8("wBoxSpecies", 1)
gx.w8("wBoxSpecies", 0xFF, 1)
gx.make_egg(0, cycles=9, species="PIDGEY", where="box")
box0 = bytes(gx.mem(gx.addr("wBoxMon1") + i) for i in range(33))
B.put_slot(gx, 1, "PIDGEY")
slot1 = bytes(gx.mem(gx.addr("wDayCareInUse") + i) for i in range(56))
before = [H.struct(gx, i) for i in range(5)]
gx.w8("wHappinessStepCount", 0x7F)
hatch.scenes = gx.hits["HatchOne"]
n0 = gx.hits["HatchOne"]
W.hop()
hatch.run(["no", "no"])
check("both eggs at 1 hatched (RATTATA, EEVEE) in one go: two scenes", gx.hits["HatchOne"] - n0 == 2 and gx.r8("wPartySpecies", 3) == C("RATTATA")
      and gx.r8("wPartySpecies", 4) == C("EEVEE"), (gx.hits["HatchOne"] - n0, [gx.r8("wPartySpecies", i) for i in range(5)]))
check("the egg at 4 cycles has 3 left", gx.r8("wPartySpecies", 2) == EGG and hap(2) == 3, hap(2))
check("the mons that are not eggs are unchanged", [H.struct(gx, i) for i in range(2)] == before[:2], "")
check("the egg in the box and the Day Care slot are untouched", bytes(gx.mem(gx.addr("wBoxMon1") + i) for i in range(33)) == box0
      and gx.r8("wBoxSpecies") == EGG, "")
now = bytes(gx.mem(gx.addr("wDayCareInUse") + i) for i in range(56))
exp = C("MON_EXP")
check("the Day Care mon is the same (only its experience grew, as it does at every step)", now[:23 + exp] == slot1[:23 + exp] and now[23 + exp + 3:] == slot1[23 + exp + 3:], (now.hex(), slot1.hex()))
check("the box egg still has 9 cycles", gx.mem(gx.addr("wBoxMon1") + HAP) == 9, gx.mem(gx.addr("wBoxMon1") + HAP))

# ---------------------------------------------------------------- a battle and the START menu in the middle
reset_party(2)
gx.make_egg(1, cycles=3, species="PIDGEY")
gx.w8("wHappinessStepCount", 0x40)
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.w8("wCurEnemyLevel", 5)
gx.w8("wCurOpponent", C("RATTATA"))
check("battle starts", gx.battle_menu())
gx.tick(120)
check("in the battle: the counter and the egg do not move", gx.r8("wHappinessStepCount") == 0x40 and hap(1) == 3, (gx.r8("wHappinessStepCount"), hap(1)))
check("the battle is run away from", gx.run_away())
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"))
gx.settle(stable=30)
check("after the battle: same counter, same egg", gx.r8("wHappinessStepCount") == 0x40 and hap(1) == 3, (gx.r8("wHappinessStepCount"), hap(1)))
gx.start_menu("POKéMON")
gx.tick(60)
gx.press("b", after=20)
gx.press("b", after=20)
gx.settle(stable=30)
check("after the START menu and the party screen: same counter, same egg", gx.r8("wHappinessStepCount") == 0x40 and hap(1) == 3, (gx.r8("wHappinessStepCount"), hap(1)))
gx.encounters = False
W.last = gx.pos()
W.hop()
check("the first step after them counts as one", gx.r8("wHappinessStepCount") == 0x41 and hap(1) == 3, (gx.r8("wHappinessStepCount"), hap(1)))
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
