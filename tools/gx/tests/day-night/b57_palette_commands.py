"""B5.7: every palette command (SET_PAL_*) but the overworld one switches the time-of-day tint
off, whatever the screen: _RunPaletteCommand clears W2_TintOn first (checked with a unit
call of RunPaletteCommand at night in Pallet Town, debug ROM, for the 16 commands), and the overworld command puts the
night back in its 3 palette styles. The registers a command may rely on (de, hl, bc after
GetPredefRegisters) are kept by the clear."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
from tint import *

gx = GX("b57_palette_commands")
gx.boot_debug()
gx.encounters = False
P = Pal(gx)
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def command(cmd):
    gx.call("RunPaletteCommand", regs={"B": cmd}, max_frames=900)
    gx.tick(4)


COMMANDS = ["BATTLE_BLACK", "BATTLE", "TOWN_MAP", "STATUS_SCREEN", "POKEDEX", "SLOTS", "TITLE_SCREEN", "NIDORINO_INTRO",
            "GENERIC", "PARTY_MENU", "POKEMON_WHOLE_SCREEN", "GAME_FREAK_INTRO", "TRAINER_CARD", "OAK_INTRO",
            "NAMING_SCREEN", "BATTLE_AFTER_BLACK"]
check("16 commands + the overworld one", C("SET_PAL_OVERWORLD") == 9 and C("SET_PAL_BATTLE_AFTER_BLACK") == 16,
      (C("SET_PAL_OVERWORLD"), C("SET_PAL_BATTLE_AFTER_BLACK")))

go_time(gx, 22)
for style, sname in enumerate(CLASSIC):
    set_palette_style(gx, style)
    check(f"{sname}: night to start with", P.tint_on() == 1 and P.bg() == P.expect_bg(FILTERS[NITE]))
    for name in COMMANDS:
        command(C("SET_PAL_" + name))
        check(f"{sname} SET_PAL_{name}: tint off", P.tint_on() == 0, P.tint_on())
        command(C("SET_PAL_OVERWORLD"))
        check(f"{sname} after SET_PAL_{name}: the overworld command brings the night back",
              P.tint_on() == 1 and P.tint_tables() == tables(FILTERS[NITE]) and P.bg() == P.expect_bg(FILTERS[NITE])
              and P.spr() == P.expect_spr(FILTERS[NITE]), P.tint_on())

# registers: the clear keeps a, bc, de, hl (SetPal functions may use what the caller passed)
set_palette_style(gx, 0)
done = gx.call_async("ClearTimeTint", {"A": 0x5A, "B": 0x12, "C": 0x34, "D": 0x56, "E": 0x78, "HL": 0x9ABC})
for _ in range(200):
    gx.tick()
    if done():
        break
r = done.result
check("ClearTimeTint keeps a, bc, de and hl", (r["A"], r["B"] << 8 | r["C"], r["D"] << 8 | r["E"], r["HL"]) ==
      (0x5A, 0x1234, 0x5678, 0x9ABC), {k: hex(v) for k, v in r.items()})
check("ClearTimeTint cleared the tint", P.tint_on() == 0)
check("and left the wram bank alone (bank 1 mapped, game data readable)", gx.r8("wCurMap") == 0 and gx.pb.memory[0xFF70] & 7 in (0, 1),
      hex(gx.pb.memory[0xFF70]))
command(C("SET_PAL_OVERWORLD"))

# the default command of the game state follows: after a battle the default is the overworld's again
gx.w8("wCurEnemyLevel", 3)
gx.w8("wCurOpponent", C("RATTATA"))
gx.watch("DisplayBattleMenu")
n = gx.hits["DisplayBattleMenu"]
gx.until(lambda: gx.hits["DisplayBattleMenu"] > n, None, 2000)
check("in a battle: the default palette command is the battle's, no tint",
      gx.r8("wDefaultPaletteCommand") == C("SET_PAL_BATTLE") and P.tint_on() == 0, (gx.r8("wDefaultPaletteCommand"), P.tint_on()))
gx.run_away()
check("after the battle: the default command is the overworld's and the night is back",
      gx.r8("wDefaultPaletteCommand") == C("SET_PAL_OVERWORLD") and P.tint_on() == 1 and P.bg() == P.expect_bg(FILTERS[NITE]))

gx.close()
print("ALL OK" if ok else "FAILURES")
