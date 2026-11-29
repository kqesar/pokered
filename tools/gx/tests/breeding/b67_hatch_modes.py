"""B6.7: the egg cycle counts the same at 60 fps and on the bike. Each mode in a fresh boot, the option or the bike flag
poked while the player stands (see hatch_tools.Walker.stand: poked in the middle of a step, the bike flag at an odd walk
counter makes the counter skip 0 and the player walk off the map; a test artefact, the game reads both while standing).

An egg of 2 cycles, the step counter at $7B (5 steps from the boundary): after every step, counted from the position, the
counter is $7B + tiles and the egg has 2 cycles left before the 5th tile and 1 from it."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import breeding_tools as B
import hatch_tools as H

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def egg_after(cycles, p0, tiles):
    return cycles - (p0 + tiles - 0x80) // 256 - 1 if p0 + tiles >= 0x80 else cycles


for label, var, val in (("60 fps", "wOptions3", 1), ("the bike", "wWalkBikeSurfState", 1)):
    gx = GX("b67_hatch_modes", video=False, feature="breeding")
    gx.boot_debug()
    gx.encounters = False
    W = H.Walker(gx)
    HAP = gx.const("MON_HAPPINESS")
    B.set_party_size(gx, 2)
    gx.make_egg(1, cycles=2, species="PIDGEY")
    W.stand()
    gx.w8(var, val)
    p0 = 0x7B
    gx.w8("wHappinessStepCount", p0)
    seen = []
    while W.tiles < 12:
        W.hop()
        seen.append((W.tiles, gx.mem(gx.addr("wPartyMon1") + 44 + HAP), gx.r8("wHappinessStepCount")))
    check(f"{label}: after every step (counted from the position) the counter is $7B + tiles, the egg 2 before the 5th tile and 1 from it",
          all(p == (p0 + t) & 255 and h == egg_after(2, p0, t) for t, h, p in seen), seen)
    check(f"{label}: still an egg (a cycle left)", gx.r8("wPartySpecies", 1) == gx.const("EGG"), "")
    gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
