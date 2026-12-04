"""B4.0: shiny showcase (video with sound). One battle, both sides shiny: a wild
shiny Gyarados (red, sparkle after its cry), the player's shiny Mewtwo (sparkle on
send-out), one turn, then Mewtwo's status screen with the shiny colors and the ★.
The wild mon's DVs are set right after they are rolled (LoadEnemyMonData.gotDVs),
so the whole battle sees a real shiny."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("s2_shiny_showcase", video=True)
gx.boot_debug()
gx.encounters = False
C = gx.const
MENU = "HandleMenuInput"
gx.watch(MENU, "ShinySparkle", "LoadShinyColors", "StatusScreen")
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def force_shiny(_):
    gx.w8("wEnemyMonDVs", 0xAA)
    gx.w8("wEnemyMonDVs", 0xAA, 1)


gx.w8("wPartyMon1DVs", 0xAA)                       # Mewtwo, the lead: shiny too
gx.w8("wPartyMon1DVs", 0xAA, 1)
bank, addr = gx.sym["LoadEnemyMonData.gotDVs"]
gx.pb.hook_register(bank, addr, force_shiny, None)

gx.caption = "Overworld"
gx.hold_still(1)
gx.caption = "A wild shiny GYARADOS!"
sparkles, colors = gx.hits["ShinySparkle"], gx.hits["LoadShinyColors"]
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.w8("wCurEnemyLevel", 100)                    # survives a turn against Mewtwo
gx.w8("wCurOpponent", C("GYARADOS"))
gx.until(lambda: gx.in_battle(), None, max_frames=600)
gx.until(lambda: ("appeared" in gx.screen_text(1, 16, 18) or "apparaît" in gx.screen_text(1, 16, 18)), None, max_frames=1500)
gx.hold_still(2)
gx.snap("1_wild_shiny")
gx.caption = "Go! my shiny MEWTWO!"
assert gx.battle_menu(), "no battle menu"
gx.hold_still(2)
gx.snap("2_both_shiny")
check("two sparkles (wild and player's mon)", gx.hits["ShinySparkle"] - sparkles >= 2,
      gx.hits["ShinySparkle"] - sparkles)
check("shiny colors loaded", gx.hits["LoadShinyColors"] > colors)
gx.pb.hook_deregister(bank, addr)

gx.caption = "One turn"
# Pinned: a critical hit of Mewtwo can faint the level 100 Gyarados in this turn (and then there is no party menu to show):
# which turn it is depends on the frames the boot took. The enemy's bar only shows the share of its HP, so more HP changes nothing on screen.
gx.w16("wEnemyMonMaxHP", 900)
gx.w16("wEnemyMonHP", 900)
gx.battle_turn()
gx.hold_still(1)

gx.caption = "MEWTWO's status: shiny colors and the star"
gx.press("right", after=10)                        # PKMN
gx.press("a")
assert gx.until(lambda: "Sélectionnez" in gx.screen_text(0, 14) + gx.screen_text(0, 16), None, max_frames=900), "no party menu"
gx.tick(30)
gx.press("a")                                      # Mewtwo
gx.until_called(MENU, None, max_frames=300)
gx.tick(20)
gx.menu_select(1)                                  # SWITCH / STATS / CANCEL
gx.press("a")
assert gx.until(lambda: gx.tile(19, 0) == 0xDF or "TYPE" in gx.screen_text(10, 9, 8), None, max_frames=900), "no status screen"
gx.tick(60)
check("★ on the status screen", gx.tile(19, 0) == 0xDF, hex(gx.tile(19, 0)))
gx.hold_still(3)
gx.snap("3_status_star")
gx.press("b", after=60)                            # page 2
gx.press("b", after=60)
gx.press("b", after=30)
gx.press("b", after=30)
assert gx.battle_menu()
gx.caption = "Run away"
gx.run_away()
gx.settle()
gx.hold_still(1)
gx.close()
print("video:", gx.video_path)
print("ALL OK" if ok else "FAILURES")
