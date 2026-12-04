"""A step always ends on the next tile, even when the speed changes in the middle of it (docs/overworld-60fps.md).

DoBikeSpeedup adds 1 or 3 advancements per iteration (bike, B held); a step only divides evenly if the speed stays the
same from its first iteration to its last. Real play never changes it mid-step (the bike, the options and the buttons
are read while standing), but a walk counter that skips 0 wraps to 255: the player walks through walls, off the map
into map $FF, and the game crashes some 1300 frames later. ExtraWalkAdvancement stops the extra advancements at 1.

Here the bike flag is poked at an odd walk counter, at 30 and at 60 fps: the step must end on the next tile, the
counter never above 16, the map unchanged."""
import sys
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


gx = GX("b44c_speed_change_mid_step", video=False)
gx.boot_debug()
gx.set_bit("wStatusFlags4", gx.const("BIT_NO_BATTLES"))
# The Pallet Town girl wanders at random (Random is frame-timed, so where she is depends on how the boot was timed, and
# 12.2 shifted her onto the row the test walks along). Every NPC is told to stay (movement byte $FF); once her step is
# done, the girl is moved one row down if she stands on the player's row (map and screen coordinates together).
GIRL = 2
data1, data2 = gx.addr("wSpriteStateData1"), gx.addr("wSpriteStateData2")
for sprite in range(2, 16):
    gx.set_mem(data2 + sprite * 16 + 6, 0xFF)
gx.tick(40)
if gx.r8("wSpriteStateData2", GIRL * 16 + 4) - 4 == gx.pos()[1]:
    gx.set_mem(data2 + GIRL * 16 + 4, gx.r8("wSpriteStateData2", GIRL * 16 + 4) + 1)
    gx.set_mem(data1 + GIRL * 16 + 4, gx.r8("wSpriteStateData1", GIRL * 16 + 4) + 16)
# row y 6 in front of the house: x 4-6 is free
for fps, at, direction in ((30, 7, "left"), (60, 15, "right"), (60, 9, "left")):
    gx.w8("wOptions3", 1 if fps == 60 else 0)
    gx.w8("wWalkBikeSurfState", 0)
    gx.tick(10)
    (x0, y0), map0 = gx.pos(), gx.cur_map()
    gx.pb.button_press(direction)
    started = gx.wait_until(lambda: gx.r8("wWalkCounter") == at, 40)
    gx.pb.button_release(direction)
    gx.w8("wWalkBikeSurfState", 1)  # on the bike in the middle of a walking step
    counters = []
    for _ in range(60):
        gx.tick()
        counters.append(gx.r8("wWalkCounter"))
        if counters[-1] == 0 or counters[-1] > 16:
            break
    dx = 1 if direction == "right" else -1
    label = f"{fps} fps, bike from walk counter {at}"
    check(f"{label}: the step ends", started and counters[-1] == 0, counters)
    check(f"{label}: the counter never above 16", max(counters) <= 16, max(counters))
    check(f"{label}: one tile", gx.pos() == (x0 + dx, y0) and gx.cur_map() == map0, (gx.pos(), gx.cur_map()))
    gx.tick(4)
gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
