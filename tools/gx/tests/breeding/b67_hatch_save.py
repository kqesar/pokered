"""B6.7: the egg cycle and the save (release ROM, the version 2 save of the build before B6.3: Pallet Town, 4 mons).

  - after CONTINUE: no egg, and a run of steps over the boundary ($80) hatches nothing, starts no scene, and leaves every
    party struct as it was (an old save is untouched by the egg code);
  - an egg of 2 cycles (CreateEgg) and the counter at $7D: 3 steps make the boundary (2 -> 1); START > SAVE in the middle of
    the countdown; the file holds the egg (EGG in the list, the counter 1 in its struct) and the step counter ($80);
  - the file loaded: the same list, struct and counter; the egg is not hatched at once; exactly 256 more steps (real steps)
    hatch it: the cycle is not shorter or longer for the save in the middle, and the hatched mon is the egg's species with the
    egg's DVs, happiness 120;
  - a reset without saving after the 3 steps gives the egg back at 2 cycles and the counter as saved (the saved state)."""
import os
import sys
import pathlib
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import breeding_tools as B
import hatch_tools as H
import save_tools as S

FIX = pathlib.Path(__file__).resolve().parents[1] / "save-compat" / "fixtures"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="b67_save_", dir=os.environ.get("GX_WORKDIR")))
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def load(name, sav, rtc):
    gx = GX(name, debug=False, sav=sav, rtc=rtc, feature="breeding")
    gx.encounters = False
    assert gx.continue_game()
    gx.settle(stable=20)
    return gx


gx = load("b67_save", FIX / "v2_205ed4d4.sav", FIX / "v2_205ed4d4.rtc")
C = gx.const
EGG, HAP = C("EGG"), C("MON_HAPPINESS")
hatch = H.Hatch(gx)
W = H.Walker(gx)
check("version 6 (Lot 11.1), Pallet Town, no egg in the party", gx.r8("wGXSaveVersion") & 0x7F == gx.const("GX_SAVE_VERSION") == 6 and gx.cur_map() == 0
      and all(gx.r8("wPartySpecies", i) != EGG for i in range(gx.r8("wPartyCount"))), gx.r8("wGXSaveVersion"))
party0 = [H.struct(gx, i) for i in range(gx.r8("wPartyCount"))]
gx.w8("wHappinessStepCount", 0x70)
for _ in range(20):
    W.hop()
check("an old save: 20 steps over the boundary ($70 -> $84): no scene, every party struct as it was, the counter went on",
      gx.hits["HatchOne"] == 0 and [H.struct(gx, i) for i in range(len(party0))] == party0 and gx.r8("wHappinessStepCount") == 0x84 + (W.tiles - 20),
      (gx.hits["HatchOne"], gx.r8("wHappinessStepCount"), W.tiles))

# ---------------------------------------------------------------- an egg, 3 steps, saved in the middle of the countdown
n = gx.r8("wPartyCount")
assert n <= 5
slot = H.add_egg(gx, "PIDGEY", cycles=2)
egg = H.struct(gx, slot)
gx.w8("wHappinessStepCount", 0x7D)
W.tiles = 0
while W.tiles < 3:
    W.hop()
check("3 steps: the boundary was crossed once (counter $80, the egg 2 -> 1), no scene", gx.r8("wHappinessStepCount") == 0x80 and H.struct(gx, slot)[HAP] == 1
      and gx.hits["HatchOne"] == 0 and gx.r8("wPartySpecies", slot) == EGG, (gx.r8("wHappinessStepCount"), H.struct(gx, slot)[HAP]))
mid = H.struct(gx, slot)
check("START > SAVE in the middle of the countdown", gx.save_game())
sav, rtc = TMP / "a.sav", TMP / "a.rtc"
gx.stop_save(sav, rtc)
gx.close()
f = sav.read_bytes()
main = f[S.fpos(1, S.A("sGameData")):S.fpos(1, S.A("sGameDataEnd"))]
check("the file: main checksum right", S.main_sum_ok(f), "")
gx = load("b67_save_2", sav, rtc)
C = gx.const
hatch = H.Hatch(gx)
W = H.Walker(gx)
check("reloaded: the egg is still an egg (EGG in the list, the same struct, 1 cycle left), the step counter $80, no scene",
      gx.r8("wPartySpecies", slot) == EGG and H.struct(gx, slot) == mid and gx.r8("wHappinessStepCount") == 0x80 and gx.hits["HatchOne"] == 0
      and gx.r8("wPartyCount") == slot + 1, (H.struct(gx, slot).hex(), mid.hex(), gx.r8("wHappinessStepCount")))
W.tiles = 0
hatch.scenes = gx.hits["HatchOne"]
while not hatch.started() and W.tiles < 400:
    W.hop()
    if W.tiles in (1, 100, 255):
        check(f"after {W.tiles} steps: still 1 cycle", gx.r8("wPartySpecies", slot) == EGG and H.struct(gx, slot)[HAP] == 1, H.struct(gx, slot)[HAP])
check("the scene starts at exactly 256 steps after the reload (the save did not change the cycle)", W.tiles == 256, W.tiles)
hatch.run()
got = H.struct(gx, slot)
check("hatched: PIDGEY, the egg's DVs and moves, happiness 120, full HP",
      gx.r8("wPartySpecies", slot) == C("PIDGEY") and got[C("MON_DVS"):C("MON_DVS") + 2] == egg[C("MON_DVS"):C("MON_DVS") + 2] and got[HAP] == 120
      and got[1:3] == got[C("MON_MAXHP"):C("MON_MAXHP") + 2] and got[C("MON_MOVES"):C("MON_MOVES") + 4] == egg[C("MON_MOVES"):C("MON_MOVES") + 4], got.hex())

# ---------------------------------------------------------------- reset without saving: the saved state
gx.reboot()
assert gx.continue_game()
gx.settle(stable=20)
check("a reset without saving: the egg at 1 cycle again (the saved state), not hatched", gx.r8("wPartySpecies", slot) == EGG and H.struct(gx, slot) == mid
      and gx.r8("wHappinessStepCount") == 0x80, (gx.r8("wPartySpecies", slot), gx.r8("wHappinessStepCount")))
gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
