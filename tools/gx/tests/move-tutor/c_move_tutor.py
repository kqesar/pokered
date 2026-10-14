"""C + G4: Move Tutor, Move Reminder, Move Deleter (Saffron, Mr. Psychic's house)."""
import re
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

MOVE = {}
for line in open(pathlib.Path(__file__).resolve().parents[4] / "constants/move_constants.asm"):
    m = re.match(r"\s*const (\w+)\s*; ([0-9a-f]{2})$", line)
    if m:
        MOVE[int(m.group(2), 16)] = m.group(1)

gx = GX("c_move_tutor", video=True)
gx.boot_debug()
gx.w8("wPlayerMoney", 0x02); gx.w8("wPlayerMoney", 0x00, 1); gx.w8("wPlayerMoney", 0x00, 2)  # ¥20000
gx.fly_to("SAFFRON_CITY")
gx.walk_to(29, 29)
gx.wait_ready(extra=30)


def moves(n):
    return [MOVE.get(gx.r8("wPartyMon1Moves", n * 44 + i), "-") for i in range(4)]


def money():
    return "".join(f"{gx.r8('wPlayerMoney', i):02x}" for i in range(3))


def talk(cell, face):
    gx.walk_to(*cell)
    gx.press(face)
    gx.press("a", after=30)


YESNO, LIST, PARTY, MOVES = "DisplayTwoOptionMenu", "DisplayListMenuID", "DisplayPartyMenu", "ChooseMoveFromMoveList"
gx.watch(YESNO, LIST, PARTY, MOVES)


def wait(label, button="a", blind=False):
    if not gx.until_called(label, button, blind):
        gx.snap("fail")
        gx.close()
        raise SystemExit(f"{label} never opened")


def party_pick(slot, label):
    gx.tick(30)
    gx.menu_select(slot)
    gx.tick(10)
    gx.snap(label)
    gx.press("a", after=30)


# ---------------------------------------------------------------- tutor
gx.caption = "MOVE TUTOR"
talk((2, 2), "up")
wait(YESNO); gx.snap("01_tutor_intro")
gx.press("a")                                 # YES
wait(LIST, None); gx.snap("02_tutor_list")
gx.list_select(20)                            # SHADOW BALL
gx.tick(20); gx.snap("03_tutor_shadow_ball")
gx.press("a")
wait(YESNO); gx.snap("04_tutor_price")
gx.press("a")                                 # YES
wait(PARTY, None)
before = money()
print("Kadabra before:", moves(3))
party_pick(3, "05_tutor_party_able")          # Kadabra (4 moves: forget prompt)
gx.caption = "KADABRA learns SHADOW BALL"
wait(YESNO)                                   # "forget a move?"
gx.press("a")
wait("HandleMenuInput", None)                 # "Which move should be forgotten?"
gx.snap("06_tutor_forget")
gx.menu_select(0)
gx.press("a")                                 # forget the first move
wait(LIST)                                    # texts, then the list again
print("Kadabra:", moves(3), "money", before, "->", money())
gx.snap("07_tutor_back_to_list")

gx.caption = "PIDGEY: MOONBLAST?"
gx.list_select(9)                             # MOONBLAST
gx.press("a")
wait(YESNO)
gx.press("a")
wait(PARTY, None)
party_pick(5, "08_tutor_party_moonblast")     # Pidgey: NOT ABLE
gx.tick(60); gx.snap("09_tutor_not_able")
wait(PARTY)                                   # back to the party menu
wait(LIST, "b", blind=True)                   # cancel -> list
gx.press("b")                                 # leave the list
gx.settle()
print("Pidgey:", moves(5), "money", money())

# ---------------------------------------------------------------- reminder
gx.caption = "MOVE REMINDER"
talk((1, 4), "left")
wait(YESNO); gx.snap("10_reminder_intro")
gx.press("a")
wait(PARTY, None)
party_pick(3, "11_reminder_party")            # Kadabra (forgot PSYBEAM above)
wait(LIST, None)
gx.snap("12_reminder_list")
listed = [MOVE.get(gx.r8("wBuffer", 2 + i)) for i in range(gx.r8("wBuffer", 1))]
print("Kadabra can remember:", listed)
gx.press("a")                                 # first move of the list
gx.caption = "KADABRA remembers " + str(listed[0])
wait(YESNO)                                   # 4 moves: forget one?
gx.press("a")
wait("HandleMenuInput", None)
gx.menu_select(1)                             # forget RECOVER
gx.press("a")
gx.tick(120); gx.snap("13_reminder_learned")
gx.settle()
print("Kadabra after reminder:", moves(3))

# ---------------------------------------------------------------- deleter
gx.caption = "MOVE DELETER"
talk((6, 5), "right")
wait(YESNO); gx.snap("14_deleter_intro")
gx.press("a")
wait(PARTY, None)
party_pick(1, "15_deleter_party")             # Exeggutor
wait(MOVES, None); gx.snap("16_deleter_moves")
gx.menu_select(2)                             # SURF (an HM)
gx.press("a")
wait(YESNO); gx.snap("17_deleter_confirm")
gx.press("a")
gx.tick(90); gx.snap("18_deleter_forgot")
gx.press("a", after=30)
gx.settle()
print("Exeggutor after deleter:", moves(1), "PP", [gx.r8("wPartyMon1PP", 44 + i) for i in range(4)])
gx.hold_still(1)
gx.close()
print("video:", gx.video_path)
