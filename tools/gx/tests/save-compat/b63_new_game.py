"""B6.3: a New Game does not inherit the extension block of the previous game (release ROM).

A version 4 save (keyed checksum; the v2 fixture with its version set to 4: a version 3 file would be migrated and written
at once by the load, which this test is not about) with a block in both copies. NEW GAME is
chosen on the main menu and Oak's speech is played to the end:
  - the PLAY copy is zero (InitPlayerData clears it), the SAVED copy is still the old block
    with its checksum, nothing else of the old file's SRAM moved;
  - the game is reset before saving: CONTINUE loads the old save and its block is the play
    copy again (the old game was never overwritten);
  - a new game saved over the old one: the saved copy is zero with the checksum $ff, version 4,
    main checksum right."""
import json
import os
import sys
import pathlib
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import save_tools as S

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"
V2 = (FIX / "v2_205ed4d4.sav").read_bytes()
RTC = FIX / "v2_205ed4d4.rtc"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="b63n_", dir=os.environ.get("GX_WORKDIR")))
BLK = S.block(31)
EXPECTED_NAME = json.loads((FIX / "v2_205ed4d4.json").read_text())["regions"][0]["bytes"]
MENU, YESNO = "HandleMenuInput", "DisplayTwoOptionMenu"
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def new_game(tag):
    gx = GX(tag, debug=False, sav=TMP / "base.sav", rtc=RTC)
    gx.encounters = False
    gx.watch(MENU, YESNO, "ChoosePlayerName", "ChooseRivalName", "ChooseGameSettings")
    gx.tick(400)
    assert gx.until_called(MENU, "start", blind=True, max_frames=3000), "no main menu"
    gx.tick(30)
    assert gx.screen_text(2, 2, 9) == "CONTINUER", gx.screen_text(2, 2, 9)
    gx.menu_select(1)  # NEW GAME (second entry)
    gx.press("a")
    assert gx.new_game_clock(), "clock not set"
    assert gx.until_called("ChoosePlayerName", max_frames=6000), "no player name"
    assert gx.until_called(MENU, None)
    gx.menu_select(1)
    gx.press("a")
    assert gx.until_called("ChooseRivalName", max_frames=3000), "no rival name"
    assert gx.until_called(MENU, None)
    gx.menu_select(1)
    gx.press("a")
    assert gx.until_called("ChooseGameSettings", max_frames=3000)
    assert gx.until_called(YESNO), "no difficulty menu"
    gx.until_called(MENU, None, max_frames=120)
    gx.press("a")  # NORMAL
    assert gx.until_called(YESNO), "no level cap question"
    gx.until_called(MENU, None, max_frames=120)
    gx.menu_select(1)
    gx.press("a")  # NO level cap
    assert gx.until_called("OverworldLoop", max_frames=4000), "the speech does not end"
    gx.settle()
    return gx


base = bytearray(V2)
S.set_version(base, 5)  # the current version (4 until B9.3): no migration at the load
S.fix_main_sum(base, keyed=True)
S.set_ext(base, play=BLK, saved=BLK)
(TMP / "base.sav").write_bytes(bytes(base))
BANK1_REST = (S.fpos(1, S.A("sGXExtChecksum")) + 1, S.fpos(1, 0xC000))

gx = new_game("b63_new_game_1")
gx.snap("1_new_game")
check("new game: wGXSaveVersion = 5", gx.r8("wGXSaveVersion") & 0x7F == gx.const("GX_SAVE_VERSION") == 5, gx.r8("wGXSaveVersion"))
check("new game: the play copy is zero", not any(gx.sram(1, S.A("sGXExtPlay"), S.GX_EXT_SIZE)))
check("new game: the saved copy and its checksum are still the old block",
      gx.sram(1, S.A("sGXExtSaved"), S.GX_EXT_SIZE) == BLK and gx.sram(1, S.A("sGXExtChecksum"))[0] == S.checksum(BLK))
gx.stop_save(TMP / "reset.sav", TMP / "reset.rtc")  # the game is reset before the first save
gx.close()
reset = (TMP / "reset.sav").read_bytes()
check("reset before saving: the file still has the old save (main checksum, saved block)",
      S.main_sum_ok(reset) and S.ext_sum_ok(reset) and S.ext_saved(reset) == BLK and not any(S.ext_play(reset)))

gx = GX("b63_new_game_2", debug=False, sav=TMP / "reset.sav", rtc=TMP / "reset.rtc")
gx.encounters = False
check("CONTINUE loads the old save", gx.continue_game() and gx.r8("wSaveFileStatus") == 2)
gx.settle(stable=20)
check("the old block is the play copy again", gx.sram(1, S.A("sGXExtPlay"), S.GX_EXT_SIZE) == BLK)
names = bytes(gx.r8("wPlayerName", i) for i in range(11))
check("the old game is the old one (the fixture's player name)", names == bytes(EXPECTED_NAME), names.hex())
gx.close()

gx = new_game("b63_new_game_3")
check("new game saved over the old one: START > SAVE", gx.save_game())
gx.stop_save(TMP / "new.sav", TMP / "new.rtc")
gx.close()
new = (TMP / "new.sav").read_bytes()
check("the new save: main checksum right", S.main_sum_ok(new))
check("the new save: version 5, the keyed checksum", S.version(new) == 5 and S.main_sum_kind(new) == "keyed")
check("the new save: both copies zero, checksum $ff",
      not any(S.ext_play(new)) and not any(S.ext_saved(new)) and S.ext_sum(new) == 0xFF)
check("the new save: bank 1 after the block is the old one", new[BANK1_REST[0]:BANK1_REST[1]] == base[BANK1_REST[0]:BANK1_REST[1]])
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
