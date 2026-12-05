"""B5.5 happiness hooks outside of battle: a poisoned mon fainting while walking, the
step counter (+1 every 512 steps, the phase bit, persistence over maps, walked for
real), and the paid Move Tutor. Poison faint and tutor at 50 / 150 / 220."""
import re
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import happiness_tools as H

gx = GX("h4_field_hooks")
gx.boot_debug()
gx.encounters = False
C = gx.const
check, verdict = H.checker()
YESNO, LIST, PARTY, MENU = "DisplayTwoOptionMenu", "DisplayListMenuID", "DisplayPartyMenu", "HandleMenuInput"
gx.watch(YESNO, LIST, PARTY, MENU)
PSN = 1 << 3
PHASE = 1 << C("BIT_HAPPINESS_STEP_PHASE")


def need(cond, what):
    if not cond:
        gx.snap("fail")
        gx.close()
        raise SystemExit(f"FAIL {what} (caption {gx.caption!r})")


def walk_steps(n):
    """n real steps back and forth; returns how many moved."""
    moved = 0
    free = None
    for i in range(n):
        for d in (free, "left", "right", "up", "down"):
            if d is None:
                continue
            start = gx.pos()
            # step() gives up after 40 frames and reports False; a walk that started later than that still moved the
            # player (and counted a step): the position, not the return value, tells (found in the 11.0 RC: one step
            # of 1023 was counted twice, the 1023-step check failed)
            if gx.step(d) or gx.pos() != start:
                moved += 1
                free = {"left": "right", "right": "left", "up": "down", "down": "up"}[d]
                break
        else:
            raise SystemExit("stuck")
    return moved


# ---------------------------------------------------------------- poison faint
gx.caption = "poison faint"
for value in H.BANDS:
    H.set_all_happy(gx, 33)
    H.set_happy(gx, 2, value)
    H.set_happy(gx, 4, value)
    for slot in (2, 4):
        gx.w16("wPartyMon1HP", 1, slot * H.PARTY_STRUCT)
        gx.w8("wPartyMon1Status", PSN, slot * H.PARTY_STRUCT)
    for _ in range(12):
        if gx.r16("wPartyMon1HP", 2 * H.PARTY_STRUCT) == 0 and gx.r16("wPartyMon1HP", 4 * H.PARTY_STRUCT) == 0:
            break
        gx.step("left" if gx.r8("wXCoord") % 2 == 0 else "right")
        gx.until(gx.ready, "a", max_frames=600)
    gx.settle()
    gone = gx.r16("wPartyMon1HP", 2 * H.PARTY_STRUCT) == 0 and gx.r16("wPartyMon1HP", 4 * H.PARTY_STRUCT) == 0
    check(f"poison faint at {value}: both mons fainted", gone)
    want = H.expected("HAPPINESS_POISONFAINT", value)
    check(f"poison faint at {value}: POISONFAINT for each", H.happy(gx, 2) == want and H.happy(gx, 4) == want,
          f"{value} -> {H.happy(gx, 2)}, {H.happy(gx, 4)}")
    check(f"poison faint at {value}: the others untouched",
          all(H.happy(gx, i) == 33 for i in (0, 1, 3, 5)), H.all_happy(gx))
    for slot in (2, 4):                      # healed for the next round
        gx.w16("wPartyMon1HP", 100, slot * H.PARTY_STRUCT)
        gx.w8("wPartyMon1Status", 0, slot * H.PARTY_STRUCT)

# a poisoned mon that does not faint keeps its happiness
H.set_all_happy(gx, 150)
gx.w16("wPartyMon1HP", 50, 3 * H.PARTY_STRUCT)
gx.w8("wPartyMon1Status", PSN, 3 * H.PARTY_STRUCT)
walk_steps(8)
gx.settle()
check("poison without a faint: no change", H.all_happy(gx) == [150] * 6 and gx.r16("wPartyMon1HP", 3 * H.PARTY_STRUCT) < 50,
      (H.all_happy(gx), gx.r16("wPartyMon1HP", 3 * H.PARTY_STRUCT)))
gx.w8("wPartyMon1Status", 0, 3 * H.PARTY_STRUCT)

# ---------------------------------------------------------------- the step counter
gx.caption = "steps: the counter"
H.set_all_happy(gx, 100)
gx.w8("wHappinessStepCount", 0)
gx.w8("wGXSaveVersion", 1)
moved = walk_steps(10)
check("10 steps: the counter follows the steps", gx.r8("wHappinessStepCount") == moved == 10, gx.r8("wHappinessStepCount"))
check("10 steps: nothing yet", H.all_happy(gx) == [100] * 6)

gx.caption = "steps: 256 flips the phase, 512 gives +1"
gx.w8("wHappinessStepCount", 252)
walk_steps(4)
check("256th step: the counter wraps, the phase flips, no gain",
      gx.r8("wHappinessStepCount") == 0 and gx.r8("wGXSaveVersion") == 1 | PHASE and H.all_happy(gx) == [100] * 6,
      (gx.r8("wHappinessStepCount"), hex(gx.r8("wGXSaveVersion")), H.all_happy(gx)))
check("the version bits are untouched by the phase", gx.r8("wGXSaveVersion") & C("GX_SAVE_VERSION_MASK") == 1)
gx.w8("wHappinessStepCount", 253)
walk_steps(3)
check("512th step: the phase falls back, +1 for every party mon",
      gx.r8("wHappinessStepCount") == 0 and gx.r8("wGXSaveVersion") == 1 and H.all_happy(gx) == [101] * 6,
      (gx.r8("wHappinessStepCount"), hex(gx.r8("wGXSaveVersion")), H.all_happy(gx)))

gx.caption = "steps: saturation at 255"
H.set_all_happy(gx, 254)
H.set_happy(gx, 3, 255)
gx.w8("wHappinessStepCount", 254)
gx.w8("wGXSaveVersion", 1 | PHASE)
walk_steps(2)
check("+1 at 254 gives 255, at 255 stays 255", H.all_happy(gx) == [255] * 6, H.all_happy(gx))

gx.caption = "steps: a smaller party"
for i in range(6):
    H.set_happy(gx, i, 60)
gx.w8("wPartyCount", 2)
gx.w8("wHappinessStepCount", 254)
gx.w8("wGXSaveVersion", 1 | PHASE)
walk_steps(2)
raw = [H.happy(gx, i) for i in range(6)]
check("only the party mons gain (the 4 beyond the party count are not touched)", raw == [61, 61, 60, 60, 60, 60], raw)
gx.w8("wPartyCount", 6)

gx.caption = "steps: the counter survives a map change"
H.set_all_happy(gx, 100)
gx.w8("wHappinessStepCount", 100)
x, y = gx.warp_door(0, "REDS_HOUSE_1F", 1)
gx.walk_to(x, y)
gx.wait_ready(extra=30)
c1 = gx.r8("wHappinessStepCount")
check("into a house: the counter kept counting (not reset by the map)", c1 > 100 and gx.cur_map() == C("REDS_HOUSE_1F"), c1)
gx.step("up")
check("and one more step inside", gx.r8("wHappinessStepCount") == c1 + 1, gx.r8("wHappinessStepCount"))
gx.fly_to("PALLET_TOWN")
gx.wait_ready(extra=90)  # the arrival's last step may still be counted: the counter is written below only once it is done

gx.caption = "steps: 512 real steps"
H.set_all_happy(gx, 40)
gx.w8("wHappinessStepCount", 0)
gx.w8("wGXSaveVersion", 1)
walk_steps(256)
check("after 256 steps: phase set, no gain", gx.r8("wGXSaveVersion") == 1 | PHASE and H.all_happy(gx) == [40] * 6,
      (hex(gx.r8("wGXSaveVersion")), H.all_happy(gx)))
walk_steps(256)
check("after 512 steps: +1", H.all_happy(gx) == [41] * 6 and gx.r8("wGXSaveVersion") == 1, (hex(gx.r8("wGXSaveVersion")), H.all_happy(gx)))
walk_steps(511)
check("after 1023 steps: still +1", H.all_happy(gx) == [41] * 6, H.all_happy(gx))
walk_steps(1)
check("after 1024 steps: +2", H.all_happy(gx) == [42] * 6, H.all_happy(gx))

# ---------------------------------------------------------------- Move Tutor
MOVE = {}
for line in open(pathlib.Path(__file__).resolve().parents[4] / "constants/move_constants.asm"):
    m = re.match(r"\s*const (\w+)\s*; ([0-9a-f]{2})$", line)
    if m:
        MOVE[int(m.group(2), 16)] = m.group(1)
KADABRA, PIDGEY = 3, 5


def moves(n):
    return [MOVE.get(gx.r8("wPartyMon1Moves", n * H.PARTY_STRUCT + i), "-") for i in range(4)]


def wait(label, button="a", blind=False):
    need(gx.until_called(label, button, blind), f"{label} never opened")


def talk(cell, face):
    gx.walk_to(*cell)
    gx.press(face)
    gx.press("a", after=30)


gx.caption = "Move Tutor"
gx.w8("wPlayerMoney", 0x02); gx.w8("wPlayerMoney", 0x00, 1); gx.w8("wPlayerMoney", 0x00, 2)
gx.fly_to("SAFFRON_CITY")
gx.walk_to(29, 29)
gx.wait_ready(extra=30)
kadabra0 = [gx.r8("wPartyMon1Moves", KADABRA * H.PARTY_STRUCT + i) for i in range(4)]
for value in H.BANDS:
    gx.caption = f"Move Tutor at {value}"
    H.set_all_happy(gx, 33)
    H.set_happy(gx, KADABRA, value)
    for i in range(4):
        gx.w8("wPartyMon1Moves", kadabra0[i], KADABRA * H.PARTY_STRUCT + i)
    talk((2, 2), "up")
    wait(YESNO)
    gx.press("a")                                  # YES
    wait(LIST, None)
    gx.list_select(20)                             # SHADOW BALL
    gx.tick(20)
    gx.press("a")
    wait(YESNO)                                    # the price
    gx.press("a")
    wait(PARTY, None)
    gx.tick(30)
    gx.menu_select(KADABRA)
    gx.tick(10)
    gx.press("a", after=30)
    wait(YESNO)                                    # forget a move?
    gx.press("a")
    wait(MENU, None)
    gx.menu_select(0)
    gx.press("a")
    wait(LIST)                                     # the list again: it was taught
    check(f"tutor at {value}: SHADOW BALL learned", "SHADOW_BALL" in moves(KADABRA), moves(KADABRA))
    check(f"tutor at {value}: LEARNMOVE", H.happy(gx, KADABRA) == H.expected("HAPPINESS_LEARNMOVE", value),
          f"{value} -> {H.happy(gx, KADABRA)}")
    check(f"tutor at {value}: the others untouched", all(H.happy(gx, i) == 33 for i in range(6) if i != KADABRA), H.all_happy(gx))
    gx.press("b")                                  # leave
    gx.settle()

gx.caption = "Move Tutor: NOT ABLE"
H.set_all_happy(gx, 150)
talk((2, 2), "up")
wait(YESNO)
gx.press("a")
wait(LIST, None)
gx.list_select(9)                                  # MOONBLAST
gx.press("a")
wait(YESNO)
gx.press("a")
wait(PARTY, None)
gx.tick(30)
gx.menu_select(PIDGEY)
gx.tick(10)
gx.press("a", after=30)
gx.tick(90)
check("tutor: a mon that cannot learn it gets nothing", H.all_happy(gx) == [150] * 6, H.all_happy(gx))
wait(PARTY)
wait(LIST, "b", blind=True)
gx.press("b")
gx.settle()
gx.close()
verdict()
