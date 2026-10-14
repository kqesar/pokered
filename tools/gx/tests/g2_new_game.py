"""G2: New Game on the release ROM (video): Oak asks for the difficulty and the
level cap after the rival's name; choose HARD and the level cap."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from harness import GX

gx = GX("g2_new_game", debug=False, video=True)
MENU, YESNO = "HandleMenuInput", "DisplayTwoOptionMenu"
gx.watch(MENU, YESNO, "ChoosePlayerName", "ChooseRivalName", "ChooseGameSettings")
gx.caption = "New Game"
gx.tick(400)
assert gx.until_called(MENU, "start", blind=True, max_frames=3000), "no main menu"
gx.press("a")                               # NEW GAME (no save file)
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
gx.snap("03_in_game")
gx.hold_still(1)
gx.close()
print("video:", gx.video_path)
