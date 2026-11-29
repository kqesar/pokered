"""B6.6 review fix: a save made before the breeding bytes existed (a B6.5 build, or a block that lost
its flags) has both Day Care slots in use and the breeding state at 0. Talking to the old man starts
the draw (BreedingUpdate, idempotent) before he reads the cache: the right remark, not "no interest",
and the draw runs (steps 150-255, the compatibility cached)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import breeding_tools as B
import daycare_tools as D

gx = GX("b66_old_man_legacy", video=False, feature="breeding")
gx.boot_debug()
gx.encounters = False
D.watch(gx)
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


D.enter(gx)
D.go_outside(gx)
for label, kw, key, compat in (("the same species, two trainers", dict(s2="PIDGEY"), "semblent très", 254),
                               ("two species, two trainers", dict(s2="PIDGEOTTO"), "amicaux", 128),
                               ("two mons that cannot breed", dict(s2="RATTATA"), "ne s'intéressent", 0)):
    B.clear_slots(gx)
    B.put_slot(gx, 1, "PIDGEY", dvs=(0xFF, 0xFF), otid=0x1111)
    B.put_slot(gx, 2, kw["s2"], dvs=(0, 0), otid=0x2222)
    B.set_flags(gx)   # the legacy state: both slots in use, nothing else
    t = D.joined(D.converse(gx, "oldman", (), learn_wait=False))
    egg, comp, steps, c = B.flags(gx)
    run = compat not in (0, 255)
    check(f"{label}: remark \"{key}\"", key in t, t[:100])
    check(f"{label}: compatibility {compat} cached, draw {'running' if run else 'not started'}", c == compat and comp == run
          and (150 <= steps <= 255 if run else True) and not egg, (egg, comp, steps, c))
print("ALL OK" if ok else "FAILED")
sys.exit(0 if ok else 1)
