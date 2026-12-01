"""B5.7: the fade when the time of day changes while the player stands on an outdoor map
(Pallet Town, debug ROM, GBC palette style). Every frame is sampled. The clock runs over
each boundary of the day by itself (3:59 -> 4:00, 9:59 -> 10:00, 17:59 -> 18:00; 23:59 ->
0:00 stays night: no fade), and all 6 ordered pairs of periods are crossed by setting the
clock. Each fade shows exactly the 7 intermediate filters of the formula and then the new
one, one every 4 frames, each one in the palette buffers; the screen gets steadily
darker or lighter, the new period is noted (wCurTimeOfDay), nothing is left pending."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
from tint import *

gx = GX("b57_fade")
gx.boot_debug()
gx.encounters = False
# The luma of the whole screen is measured while the map's NPCs (Pallet Town's two walkers) and the follower move:
# which way they walk, and the colours of the follower (the lead's DVs, drawn by the debug party), depend on the RNG,
# and a sprite that moves between two samples changes the mean by more than the test's 0.01. A Pokémon more or less
# drawn at boot (any change in the number of `Random` calls) made "day -> morning" fail by 0.07. So the walkers stand
# still (movement byte 1 = $ff) and the follower is off: the fade is the only thing that changes the screen.
gx.set_bit("wOptions3", gx.const("BIT_FOLLOWER_OFF"), True)
for n in range(1, 16):
    gx.w8("wSpriteStateData2", 0xFF, n * 16 + 6)
P = Pal(gx)
M = gx.pb.memory
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def run(h, m, s, frames):
    gx.set_rtc(0, h, m, s)
    return [(gx.tick(), sample(gx, P))[1] for _ in range(frames)]


def analyse(trace, src, dst, label):
    for name, cond, detail in fade_checks(P, trace, src, dst, label):
        check(name, cond, detail)


def settle_at(hour):
    go_time(gx, hour)
    return gx.r8("wTimeOfDay")


# the clock itself crosses the boundary (a clock second is 30 frames at double speed)
for h0, src, dst in ((17, DAY, NITE), (3, NITE, MORN), (9, MORN, DAY)):
    settle_at(h0)
    label = f"{h0}:59 -> {(h0 + 1) % 24}:00"
    gx.set_rtc(0, h0, 59, 55)
    gx.tick(4)
    trace = [(gx.tick(), sample(gx, P))[1] for _ in range(gx.rtc_frames(7) + 60)]
    analyse(trace, src, dst, label)
    gx.snap(f"after_{h0}")

# midnight: night -> night, nothing happens
settle_at(23)
before = sample(gx, P)
gx.set_rtc(0, 23, 59, 56)
gx.tick(4)
trace = [(gx.tick(), sample(gx, P))[1] for _ in range(gx.rtc_frames(6))]
check("23:59 -> 0:00: the clock crossed midnight", trace[-1]["tod"] == NITE and gx.clock()[1] == 0, gx.clock())
check("23:59 -> 0:00: no fade, the night's tables never change",
      all(s["on"] == 1 and s["tables"] == tuple(tables(FILTERS[NITE])) for s in trace))
check("23:59 -> 0:00: the buffers never change", len({(s["bg"], s["spr"]) for s in trace}) == 1)

# every ordered pair of periods, by jumping the clock
hours = {MORN: 7, DAY: 12, NITE: 22}
for src in (MORN, DAY, NITE):
    for dst in (MORN, DAY, NITE):
        if src == dst:
            continue
        settle_at(hours[src])
        trace = run(hours[dst], 30, 0, 90)
        analyse(trace, src, dst, f"jump {NAMES[src]} -> {NAMES[dst]}")

# a change of hour inside a period: nothing
settle_at(12)
trace = run(15, 0, 0, 60)
check("12:30 -> 15:00 (day to day): no tint, no fade", all(s["on"] == 0 for s in trace) and
      len({(s["bg"], s["spr"]) for s in trace}) == 1)
settle_at(20)
trace = run(1, 0, 0, 60)
check("20:30 -> 1:00 (night to night): tables unchanged", all(s["tables"] == tuple(tables(FILTERS[NITE])) for s in trace))

# walking: the fade waits for the step to end (wWalkCounter 0) and the player is not blocked
settle_at(12)
gx.set_rtc(0, 17, 59, 58)
gx.tick(4)
changes, walked, trace = [], 0, []
prev = None
for n in range(gx.rtc_frames(8) + 120):
    d = "left" if (n // 24) % 2 == 0 else "right"
    gx.pb.button_press(d)
    gx.tick()
    gx.pb.button_release(d)
    s = sample(gx, P)
    trace.append(s)
    walked += s["walk"] != 0
    key = (s["on"], s["tables"])
    if prev is not None and key != prev and s["on"]:
        changes.append(s["walk"])
    prev = key
check("walking when the evening comes: the player walked", walked > 20, walked)
check("walking: every step of the fade started with the player standing", changes and all(w == 0 for w in changes),
      changes[:12])
check("walking: it fades all the same, to the night's tables", trace[-1]["tables"] == tuple(tables(FILTERS[NITE])) and
      trace[-1]["cur"] == NITE)
gx.tick(40)

gx.close()
print("ALL OK" if ok else "FAILURES")
