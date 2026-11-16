"""G2: New Game on the release ROM (video): Oak asks for the difficulty and the
level cap after the rival's name; choose HARD and the level cap. The options
(pages 2-4, set from the main menu before the game) survive the New Game."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("g2_new_game", debug=False, video=True)
MENU, YESNO = "HandleMenuInput", "DisplayTwoOptionMenu"
gx.watch(MENU, YESNO, "ChoosePlayerName", "ChooseRivalName", "ChooseGameSettings")
gx.caption = "New Game"
gx.tick(400)
assert gx.until_called(MENU, "start", blind=True, max_frames=3000), "no main menu"
gx.w8("wOptions3", 1)                       # 60 fps and EXP. SHARE, as if set in OPTION
gx.set_bit("wOptions2", gx.const("BIT_EXP_SHARE"))  # before NEW GAME (the menu sets
gx.w8("wOptionsInitialized", 1)             # wOptionsInitialized)
options2 = gx.r8("wOptions2")
gx.press("a")                               # NEW GAME (no save file)
gx.watch("InitClock")
assert gx.until_called("InitClock", max_frames=3000), "no clock screen"
assert gx.clock_ui(10, 0, 1), "clock not set"  # B5.6: the clock is set before Oak's speech
assert gx.until_called("ChoosePlayerName", max_frames=6000), "no player name"
assert gx.until_called(MENU, None)
gx.menu_select(1)                           # a preset name
gx.press("a")
assert gx.until_called("ChooseRivalName", max_frames=3000), "no rival name"
assert gx.until_called(MENU, None)
gx.menu_select(1)
gx.press("a")
gx.caption = "Difficulty and level cap"
assert gx.until_called("ChooseGameSettings", max_frames=3000)
assert gx.until_called(YESNO), "no difficulty menu"
gx.until_called(MENU, None, max_frames=120)
gx.snap("01_difficulty")
gx.menu_select(1)                           # HARD
gx.press("a")
assert gx.until_called(YESNO), "no level cap question"
gx.until_called(MENU, None, max_frames=120)
gx.snap("02_level_cap")
gx.press("a")                               # YES
gx.until_called("OverworldLoop", max_frames=4000)   # the speech is over
gx.settle()
settings = gx.r8("wGameSettings")
print(f"wGameSettings = {settings:#04x} (HARD = bit 0, level cap = bit 1)")
print("OK  " if settings == 3 else "FAIL", "HARD + level cap stored")
print("OK  " if gx.r8("wOptions3") == 1 and gx.r8("wOptions2") == options2 else "FAIL",
      "options kept by the New Game", hex(gx.r8("wOptions2")), gx.r8("wOptions3"))
gx.snap("03_in_game")
gx.hold_still(1)
gx.close()
print("video:", gx.video_path)
