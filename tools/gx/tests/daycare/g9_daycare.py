"""G9: Day Care upgrades (video): exp per step with badges, a level-5 Pidgey
withdrawn at level 20 learns its missed moves with a choice, then evolves."""
import re
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

ROOT = pathlib.Path(__file__).resolve().parents[4]
MOVE = {}
for line in open(ROOT / "constants/move_constants.asm"):
    m = re.match(r"\s*const (\w+)\s*; ([0-9a-f]{2})$", line)
    if m:
        MOVE[int(m.group(2), 16)] = m.group(1)

gx = GX("g9_daycare", video=True)
gx.boot_debug()
gx.encounters = False
YESNO, MENU, LEARN = "DisplayTwoOptionMenu", "HandleMenuInput", "LearnMove"
gx.watch(YESNO, MENU, "DisplayPartyMenu", "DisplayListMenuID", LEARN, "EvolveMon" if "EvolveMon" in gx.sym else LEARN)
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def exp():
    return gx.r8("wDayCareMonExp") << 16 | gx.r8("wDayCareMonExp", 1) << 8 | gx.r8("wDayCareMonExp", 2)


def talk():
    gx.walk_to(2, 2)                       # the gentleman stands at (2, 3)
    gx.press("down")
    gx.press("a", after=20)


# Pidgey (slot 6) knows SURF in the debug party: the Day Care refuses HM moves.
# GUST, SAND-ATTACK, TACKLE: QUICK ATTACK fills slot 4, WHIRLWIND asks to forget.
gx.w8("wPartyMon1Moves", C("TACKLE"), 5 * 44 + 2)
gx.w8("wPartyMon1PP", 35, 5 * 44 + 2)
def deposit(level):
    talk()
    assert gx.until_called(YESNO)
    gx.until_called(MENU, None, max_frames=120)
    gx.press("a")                          # yes
    assert gx.until_called("DisplayPartyMenu")
    gx.until_called(MENU, None, max_frames=120)
    gx.menu_select(5)                      # the last party slot
    gx.press("a")
    gx.settle()
    check("deposited", gx.r8("wDayCareInUse") == 1 and gx.r8("wDayCareMonBoxLevel") == level,
          f"box level {gx.r8('wDayCareMonBoxLevel')}")


def set_exp(value):
    for i in range(3):
        gx.w8("wDayCareMonExp", value >> (16 - 8 * i) & 0xFF, i)


def withdraw():
    """Pays, answers YES to every forget prompt and forgets the 3rd move.
    Returns (species, level, moves, exp) of the mon back in the party."""
    talk()
    learned = gx.hits[LEARN]
    for i in range(24):                    # texts, YES/NO for the price and the forget prompts
        if not gx.until_called(YESNO, max_frames=900):
            break
        gx.until_called(MENU, None, max_frames=120)
        gx.snap(f"yesno_{i}")
        gx.press("a")                      # yes (pay / forget a move)
        if gx.until_called(MENU, None, max_frames=300) and gx.hits[LEARN] > learned:
            gx.menu_select(2)              # "which move should be forgotten?": the 3rd
            gx.press("a")
    gx.until(lambda: gx.ready() and gx.r8("wDayCareInUse") == 0, max_frames=3000)
    gx.settle()
    slot = gx.r8("wPartyCount") - 1
    mon = slot * 44
    return (gx.species.get(gx.r8("wPartySpecies", slot)), gx.r8("wPartyMon1Level", mon),
            [MOVE.get(gx.r8("wPartyMon1Moves", mon + i)) for i in range(4)],
            gx.r8("wPartyMon1Exp", mon) << 16 | gx.r8("wPartyMon1Exp", mon + 1) << 8 | gx.r8("wPartyMon1Exp", mon + 2))


x, y = gx.warp_door(0, "DAYCARE", 1)
gx.walk_to(x, y)
gx.wait_ready(extra=30)
gx.caption = "Day Care: deposit Pidgey"
deposit(5)

badges = bin(gx.r8("wObtainedBadges")).count("1")   # debug ROM: all but the Earth Badge
gx.caption = f"{1 + badges} exp per step ({badges} badges)"
e0 = exp()
gx.walk_to(3, 2)
gx.walk_to(4, 2)
check("exp per step = 1 + badges", exp() - e0 == 2 * (1 + badges), f"+{exp() - e0} in 2 steps, {badges} badges")

gx.caption = "Withdraw at level 20"
set_exp(5460)                              # level 20 (medium slow)
species, level, moves, _ = withdraw()
print("back:", species, level, moves)
check("evolved into Pidgeotto at level 20", species == "PIDGEOTTO" and level == 20, f"{species} {level}")
check("missed moves learned, TACKLE forgotten", moves == ["GUST", "SAND_ATTACK", "WHIRLWIND", "QUICK_ATTACK"], moves)
gx.snap("back")

gx.caption = "HARD + level cap: withdrawal capped"
gx.w8("wGameSettings", 0b11)               # HARD, level cap
gx.set_event("EVENT_BEAT_ELITE_FOUR", False)  # no cap after the Hall of Fame
for i, b in enumerate((0x09, 0x99, 0x99)):
    gx.w8("wPlayerMoney", b, i)
cap = gx.call("GetLevelCapFar", {"E": 20})["D"]
deposit(20)
set_exp(211060)                            # level 60
species, level, moves, exp_ = withdraw()
print("back:", species, level, moves, exp_)
check(f"level capped at {cap} (7 badges, HARD)", level == cap == 55 and exp_ == 159635, f"{species} {level} exp {exp_}")
check("evolved on the way (Pidgeot at 36)", species == "PIDGEOT", species)
gx.snap("back_capped")
gx.close()
print("video:", gx.video_path)
print("ALL OK" if ok else "FAILURES")
