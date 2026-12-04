"""B5.7 with the 60 fps overworld option on (docs/overworld-60fps.md): the tint costs
nothing per frame, only work when something changes. At night, standing for 3 seconds and
walking 24 steps (60 fps scrolling) never runs the tint (TintColor: the per-colour filter
inside the palette refresh), never rebuilds the tables (ApplyTintParams) and never asks for
a palette refresh; the buffers stay the night's. The fade at the evening boundary still
shows the 7 steps and the night at 60 fps, once, while the player stands; a walking player
at 60 fps is never held in mid-step by it; the day does not tint at all."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
from tint import *

gx = GX("b57_fps60")
gx.boot_debug()
gx.encounters = False
P = Pal(gx)
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


gx.set_bit("wOptions3", gx.const("BIT_OVERWORLD_60FPS"))
gx.watch("TintColor", "ApplyTintParams", "UpdateTimeAndPals", "BuildTintTables")
H = gx.hits
check("60 fps option on", gx.r8("wOptions3") & 1 == 1)

# ---- day: no tint at all
go_time(gx, 12)
before = dict(H)
gx.tick(120)
for _ in range(8):
    gx.step("left" if _ % 2 == 0 else "right")
check("day, 60 fps: no tint (W2_TintOn = 0), TintColor never runs while standing and walking",
      P.tint_on() == 0 and H["TintColor"] == before["TintColor"], (P.tint_on(), H["TintColor"] - before["TintColor"]))
check("UpdateTimeAndPals runs every loop iteration (the clock check is alive)",
      H["UpdateTimeAndPals"] - before["UpdateTimeAndPals"] > 100, H["UpdateTimeAndPals"] - before["UpdateTimeAndPals"])

# ---- night: only work on a change
go_time(gx, 22)
check("night, 60 fps: tint on, buffers = the formula", P.tint_on() == 1 and P.bg() == P.expect_bg(FILTERS[NITE]))
snapshot = (P.bg(), P.spr())
before = dict(H)
forced = 0
for _ in range(180):                      # 3 s standing
    gx.tick()
    forced += P.pending()
walked_frames = 0
for n in range(24):                       # 24 steps at 60 fps
    gx.pb.button_press("left" if (n // 4) % 2 == 0 else "right")
    for _ in range(16):
        gx.tick()
        forced += P.pending()
        walked_frames += gx.r8("wWalkCounter") != 0
    gx.pb.button_release("left" if (n // 4) % 2 == 0 else "right")
gx.tick(20)
check("night, 60 fps: the player walked", walked_frames > 100, walked_frames)
check("night, 60 fps: TintColor never ran (no colour was refiltered)", H["TintColor"] == before["TintColor"],
      H["TintColor"] - before["TintColor"])
check("night, 60 fps: the tables were never rebuilt", H["ApplyTintParams"] == before["ApplyTintParams"] and
      H["BuildTintTables"] == before["BuildTintTables"])
check("night, 60 fps: no palette refresh was ever requested", forced == 0, forced)
check("night, 60 fps: the buffers did not change", (P.bg(), P.spr()) == snapshot)

# ---- the evening fade at 60 fps
go_time(gx, 17)
check("17:30 at 60 fps: day", gx.r8("wTimeOfDay") == DAY and P.tint_on() == 0)
gx.set_rtc(0, 17, 59, 57)
gx.tick(4)
before = dict(H)
trace = [(gx.tick(), sample(gx, P))[1] for _ in range(gx.rtc_frames(6) + 80)]
for name, cond, detail in fade_checks(P, trace, DAY, NITE, "17:59 -> 18:00 at 60 fps"):
    check(name, cond, detail)
check("the fade rebuilt the tables 9 times (the new period's state, 7 steps, the final state), once", H["ApplyTintParams"] - before["ApplyTintParams"] == 9,
      H["ApplyTintParams"] - before["ApplyTintParams"])
check("the filter ran only for the 8 refreshes", 0 < H["TintColor"] - before["TintColor"] <= 8 * 64 + 64,
      H["TintColor"] - before["TintColor"])

# ---- walking at 60 fps when the morning comes: steps start only between two steps
go_time(gx, 3)
gx.set_rtc(0, 3, 59, 58)
gx.tick(4)
changes, walked = [], 0
prev = None
for n in range(gx.rtc_frames(8) + 120):
    d = "left" if (n // 20) % 2 == 0 else "right"
    gx.pb.button_press(d)
    gx.tick()
    gx.pb.button_release(d)
    s = sample(gx, P)
    walked += s["walk"] != 0
    key = (s["on"], s["tables"])
    if prev is not None and key != prev:
        changes.append(s["walk"])
    prev = key
check("night -> morning while walking at 60 fps: the player walked", walked > 20, walked)
check("night -> morning while walking at 60 fps: every step of the fade started with the player standing",
      changes and all(w == 0 for w in changes), changes[:10])
check("night -> morning while walking at 60 fps: the morning's tables in the end",
      s["tables"] == tuple(tables(FILTERS[MORN])) and s["cur"] == MORN)
gx.snap("walking_morning")

gx.close()
print("ALL OK" if ok else "FAILURES")
