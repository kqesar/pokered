"""B6.6 review (smoke test): the real `Random`, not the forced one of b66_egg_roll.py. `BreedEggDraw` called 1500 times at
compatibility 254 (the same species, two trainers): the chance is 80 out of 256 = 31.25 % per draw, so between 25 % and 37 %
of the draws must give an egg (a loose bound: 1500 draws have a standard deviation of 1.2 points), and the steps drawn
for the next try are never below 0 nor wrong (any value 0-255 is valid, `BreedingUpdate` redraws below 150)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import breeding_tools as B

gx = GX("b66_egg_rate_smoke", video=False, feature="breeding")
gx.boot_debug()
gx.encounters = False
ok = True
N = 1500
eggs = 0
steps = set()
for i in range(N):
    B.set_flags(gx, egg=False, compatible=True, steps=0, compat=254)
    gx.call("BreedEggDraw")
    egg, comp, st, c = B.flags(gx)
    eggs += egg
    steps.add(st)
    gx.tick(1 + i % 5)       # the frames between two draws vary: the VBlank handler draws from the same generator
rate = eggs / N
print(f"{eggs} eggs in {N} draws: {100 * rate:.1f} %, {len(steps)} distinct step counts")
ok &= 0.25 <= rate <= 0.37
print(f"{'OK  ' if 0.25 <= rate <= 0.37 else 'FAIL'} the egg rate at compatibility 254 is 31.25 % (25-37 % accepted): {100 * rate:.1f} %")
ok &= len(steps) > 100
print(f"{'OK  ' if len(steps) > 100 else 'FAIL'} the steps to the next draw take many values (the generator is running): {len(steps)}")
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
