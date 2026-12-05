"""Phase 3 (quality of life), video: reusable TMs (taught from the TM case, prices),
Repel prompt, catch experience, PC from the START menu (deposit several, change box without the
question), low HP alarm limited to 3 beeps, running on Surf."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("q3_quality_of_life", video=True)
gx.boot_debug()
gx.encounters = False
gx.watch("DisplayListMenuID", "DisplayPartyMenu", "HandleMenuInput", "DisplayTwoOptionMenu",
         "DisplayBattleMenu", "GainExperience")
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def need(cond, what):
    if not cond:
        gx.snap("fail")
        gx.close()
        raise SystemExit(f"FAIL {what} (caption {gx.caption!r})")


def bag_qty(item):
    n = gx.r8("wNumBagItems")
    return sum(gx.r8("wBagItems", 2 * i + 1) for i in range(n) if gx.r8("wBagItems", 2 * i) == C(item))


def use_item(index, party_slot=None, confirm=False):
    gx.start_menu("OBJET")
    need(gx.until_called("DisplayListMenuID", None), '"DisplayListMenuID"')
    gx.list_select(index)
    gx.tick(20)
    gx.press("a")
    assert gx.until_called("HandleMenuInput", None)  # USE / TOSS
    gx.press("a")
    if confirm:                             # "Teach X to a POKéMON?"
        need(gx.until_called("DisplayTwoOptionMenu"), '"DisplayTwoOptionMenu"')
        gx.until_called("HandleMenuInput", None, max_frames=120)
        gx.press("a")
    if party_slot is not None:
        need(gx.until_called("DisplayPartyMenu", None), '"DisplayPartyMenu"')
        gx.until_called("HandleMenuInput", None, max_frames=120)
        gx.menu_select(party_slot)
        gx.press("a")


# ---------------------------------------------------------------- TMs
gx.caption = "Reusable TM"
gx.give_machine("TM_DOUBLE_TEAM")
gx.open_tm_case()
gx.snap("01_tm_case")
lists = gx.hits["DisplayListMenuID"]
gx.press("a")                              # TM32, the only machine
need(gx.until_called("DisplayTwoOptionMenu"), '"DisplayTwoOptionMenu"')
gx.until_called("HandleMenuInput", None, max_frames=120)
gx.press("a")                              # "Teach X to a POKéMON?" YES
need(gx.until_called("DisplayPartyMenu", None), '"DisplayPartyMenu"')
gx.until_called("HandleMenuInput", None, max_frames=120)
gx.menu_select(5)                          # Pidgey
gx.press("a")
need(gx.until(lambda: gx.hits["DisplayListMenuID"] > lists, "a", max_frames=1500), "case list back")
gx.press("b", after=30)                    # case -> bag
gx.press("b", after=20)                    # bag -> START menu
gx.settle()
pidgey_moves = [gx.r8("wPartyMon1Moves", 5 * 44 + i) for i in range(4)]
check("TM taught and kept", C("DOUBLE_TEAM") in pidgey_moves and gx.has_machine("TM_DOUBLE_TEAM"),
      f"Pidgey knows Double Team: {C('DOUBLE_TEAM') in pidgey_moves}, still in the case: {gx.has_machine('TM_DOUBLE_TEAM')}")
for item, expect in (("TM_MEGA_PUNCH", "006000"), ("TM_SWORDS_DANCE", "004000"),
                     ("TM_HYPER_BEAM", "010000")):
    gx.w8("wMachineNum", gx.machine_number(item))
    gx.call("GetMachinePrice")
    got = "".join(f"{gx.r8('hItemPrice', i):02x}" for i in range(3))
    check(f"{item} price x2", got == expect[-6:] if len(expect) == 6 else False, got)

# ---------------------------------------------------------------- Repel
gx.caption = "Repel: use another?"
rep = gx.give_item("REPEL", 2)
use_item(rep)
gx.settle()
check("Repel used", gx.r8("wRepelRemainingSteps") == 100 and gx.r8("wLastRepelUsed") == C("REPEL"),
      f"steps {gx.r8('wRepelRemainingSteps')}")
gx.w8("wRepelRemainingSteps", 1)
gx.encounters = True                       # the Repel counts down in the encounter check
gx.step("down")
gx.step("up")
gx.encounters = False
need(gx.until_called("DisplayTwoOptionMenu", max_frames=600), "no Repel prompt")
gx.until_called("HandleMenuInput", None, max_frames=120)
gx.snap("02_repel_prompt")
gx.press("a")
gx.settle()
check("another Repel used", gx.r8("wRepelRemainingSteps") == 100 and bag_qty("REPEL") == 0,
      f"steps {gx.r8('wRepelRemainingSteps')}, repels left {bag_qty('REPEL')}")

# ---------------------------------------------------------------- catch experience
gx.caption = "Catch experience"
ball = gx.give_item("MASTER_BALL", 1)
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.w8("wCurEnemyLevel", 30)
gx.w8("wCurOpponent", C("PIDGEY"))
assert gx.battle_menu()
gx.w8("wPartyGainExpFlags", 0b100000)     # Pidgey "fought"
exp0 = gx.r8("wPartyMon1Exp", 5 * 44 + 2) | gx.r8("wPartyMon1Exp", 5 * 44 + 1) << 8
gains = gx.hits["GainExperience"]
gx.press("down", after=10)                 # ITEM
gx.press("a", after=20)
need(gx.until_called("DisplayListMenuID", None), '"DisplayListMenuID"')
gx.list_select(ball)
gx.press("a", after=20)
gx.until(lambda: not gx.in_battle(), max_frames=4000)
gx.settle()
exp1 = gx.r8("wPartyMon1Exp", 5 * 44 + 2) | gx.r8("wPartyMon1Exp", 5 * 44 + 1) << 8
check("catch gives experience", gx.hits["GainExperience"] > gains and exp1 > exp0,
      f"Pidgey exp {exp0} -> {exp1}")

# ---------------------------------------------------------------- PC (START menu)
gx.caption = "PC: deposit several"
gx.set_event("EVENT_GOT_BOX_LINK")
box0 = gx.r8("wBoxCount")
gx.start_menu("PC")
assert gx.until_called("HandleMenuInput", None, max_frames=600)  # the PC menu
gx.press("a")                                                    # BILL's PC
assert gx.until_called("HandleMenuInput", max_frames=900)       # Bill's PC menu
gx.snap("03_pc_box")
gx.menu_select(1)                          # DEPOSIT
gx.press("a")
for _ in range(2):
    need(gx.until_called("DisplayListMenuID"), "deposit list")  # A for "X was stored"
    gx.list_select(1)
    gx.press("a")
    assert gx.until_called("HandleMenuInput", None)  # DEPOSIT / STATS / CANCEL
    gx.press("a")
need(gx.until_called("DisplayListMenuID"), "deposit list not reopened")
gx.snap("04_deposit_again")
gx.press("b")
gx.until_called("HandleMenuInput", None, max_frames=600)
check("deposited two in a row", gx.r8("wBoxCount") == box0 + 2, f"box {box0} -> {gx.r8('wBoxCount')}")
gx.caption = "PC: change box"
gx.menu_select(3)                          # CHANGE BOX
yesno = gx.hits["DisplayTwoOptionMenu"]
gx.press("a")
need(gx.until_called("HandleMenuInput", None), '"HandleMenuInput"')
gx.tick(20)
gx.snap("05_change_box_list")
check("no save question before the box list", gx.hits["DisplayTwoOptionMenu"] == yesno)
gx.menu_select(1)                          # BOX 2
gx.press("a")
gx.until_called("HandleMenuInput", None, max_frames=900)
check("box changed", gx.r8("wCurrentBoxNum") & 0x7F == 1, f"current box {gx.r8('wCurrentBoxNum') & 0x7f}")
gx.press("b")
gx.settle()

# ---------------------------------------------------------------- low HP alarm
gx.caption = "Low HP alarm: 3 beeps"
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.w8("wCurEnemyLevel", 5)
gx.w8("wCurOpponent", C("RATTATA"))
assert gx.battle_menu()
gx.w16("wBattleMonHP", 20)                 # red bar
gx.w8("wBattleMonMoves", C("GROWL"))
gx.battle_turn()
alarms = []
for _ in range(240):
    gx.tick()
    alarms.append(gx.r8("wLowHealthAlarm"))
on = [a for a in alarms if a & 0x80]
check("alarm stops after 3 beeps", on and on[-1] & 0x60 == 0x60,
      f"last value {alarms[-1]:#04x}")
gx.run_away()
gx.settle()

# ---------------------------------------------------------------- Surf speed
gx.caption = "Surf: B doubles the speed"
gx.w8("wWalkBikeSurfState", 2)


def frames_per_tile(hold_b):
    if hold_b:
        gx.pb.button_press("b")
    x0 = gx.pos()
    gx.pb.button_press("down")
    n = 0
    while gx.pos() == x0 and n < 60:
        gx.tick()
        n += 1
    start = gx.pos()
    n = 0
    while gx.pos() == start and n < 60:
        gx.tick()
        n += 1
    gx.pb.button_release("down")
    gx.pb.button_release("b")
    gx.wait_until(lambda: gx.r8("wWalkCounter") == 0, 40)
    return n


x, y, face = gx.find_water_spot()
gx.walk_to(x, y)
gx.press(face)
gx.press("a")
gx.until_called("DisplayTwoOptionMenu", max_frames=300)
gx.until_called("HandleMenuInput", None, max_frames=120)
gx.press("a")                              # yes, SURF
gx.settle()
slow, fast = frames_per_tile(False), frames_per_tile(True)
check("surfing with B is faster", gx.r8("wWalkBikeSurfState") == 2 and fast < slow,
      f"{slow} frames per tile, {fast} with B")

gx.close()
print("video:", gx.video_path)
print("ALL OK" if ok else "FAILURES")
