"""1: shiny Pokémon (video): the DV rule, a shiny wild Pikachu (sparkle + colors),
a shiny Mewtwo on the player's side and its status screen."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("s1_shiny", video=True)
gx.boot_debug()
C = gx.const
ok = True
gx.watch("ShinySparkle", "LoadShinyColors")


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


# ---------------------------------------------------------------- DV rule
for dvs, expect in (((0xAA, 0xAA), True), ((0x2A, 0xAA), True), ((0xFA, 0xAA), True),
                    ((0x8A, 0xAA), False), ((0xAA, 0xA9), False), ((0x98, 0x88), False)):
    gx.w8("wEnemyMonDVs", dvs[0])
    gx.w8("wEnemyMonDVs", dvs[1], 1)
    r = gx.call("IsShinyDVs", {"HL": gx.addr("wEnemyMonDVs")})
    check(f"DVs {dvs[0]:02X} {dvs[1]:02X}", bool(r["F"] & 0x10) == expect, "shiny" if expect else "normal")


def wild(species, shiny):
    def force(_):
        if shiny:
            gx.w8("wEnemyMonDVs", 0xAA)
            gx.w8("wEnemyMonDVs", 0xAA, 1)
    bank, addr = gx.sym["PrintBeginningBattleText"]
    gx.pb.hook_register(bank, addr, force, None)
    gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
    gx.w8("wCurEnemyLevel", 20)
    gx.w8("wCurOpponent", C(species))
    assert gx.battle_menu()
    gx.pb.hook_deregister(bank, addr)
    gx.call("RunDefaultPaletteCommand")    # the battle palettes again, with the DVs set
    gx.tick(30)


gx.caption = "Normal Pikachu"
sparkles = gx.hits["ShinySparkle"]
wild("PIKACHU", False)
gx.snap("01_normal_pikachu")
gx.run_away()
gx.caption = "Shiny Pikachu"
loads = gx.hits["LoadShinyColors"]
wild("PIKACHU", True)
gx.snap("02_shiny_pikachu")
check("shiny wild mon: colors loaded", gx.hits["LoadShinyColors"] > loads)
gx.run_away()

gx.caption = "Shiny Mewtwo (player)"
gx.w8("wPartyMon1DVs", 0xAA)
gx.w8("wPartyMon1DVs", 0xAA, 1)
loads = gx.hits["LoadShinyColors"]
wild("RATTATA", False)
gx.snap("03_shiny_mewtwo")
check("player's shiny mon: colors loaded", gx.hits["LoadShinyColors"] > loads)
gx.run_away()
gx.settle()
gx.caption = "Status screen"
gx.start_menu("POKéMON")                           # POKéMON
gx.until_called("HandleMenuInput", None)
gx.tick(30)
gx.press("a")                              # Mewtwo
gx.until_called("HandleMenuInput", None)
gx.press("a")                              # STATS
gx.tick(90)
gx.snap("04_status_shiny")
check("status screen: star in the corner", gx.tile(19, 0) == 0xDF, hex(gx.tile(19, 0)))
gx.press("b", after=30)
gx.press("b", after=30)
gx.press("b", after=30)
gx.settle()
gx.caption = "Status screen: plain mon"
gx.w8("wPartyMon1DVs", 0x98)                       # not shiny any more
gx.start_menu("POKéMON")
gx.until_called("HandleMenuInput", None)
gx.tick(30)
gx.press("a")
gx.until_called("HandleMenuInput", None)
gx.press("a")
gx.tick(90)
check("status screen: no star for a plain mon", gx.tile(19, 0) != 0xDF, hex(gx.tile(19, 0)))
gx.snap("05_status_plain")
gx.press("b", after=30)
gx.press("b", after=30)
gx.press("b", after=30)
gx.settle()
gx.close()
print("video:", gx.video_path)
print("ALL OK" if ok else "FAILURES")
