"""Phase 4, EXP. SHARE option: Mewtwo (lv 100) fights a wild Rattata, Pidgey
(lv 5) stays in the party. OFF: Pidgey gets nothing; ON: half the full exp."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from harness import GX

gx = GX("p4_exp_share", video=True)
gx.boot_debug()
gx.watch("GainExperience")
C = gx.const
ok = True
PIDGEY = 5


def pidgey_exp():
    b = PIDGEY * 44
    return gx.r8("wPartyMon1Exp", b) << 16 | gx.r8("wPartyMon1Exp", b + 1) << 8 | gx.r8("wPartyMon1Exp", b + 2)


def battle(share, fighters):
    gx.set_bit("wOptions2", C("BIT_EXP_SHARE"), share)
    gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
    gx.w8("wCurEnemyLevel", 20)
    gx.w8("wCurOpponent", C("RATTATA"))
    assert gx.battle_menu()
    gx.w8("wPartyGainExpFlags", fighters)
    before = pidgey_exp()
    gx.win_battle()
    gx.settle()
    return pidgey_exp() - before


full = None
for share, fighters, label in ((False, 0b000001, "OFF, Mewtwo fought"),
                               (True, 0b100000, "ON, Pidgey fought"),
                               (True, 0b000001, "ON, Mewtwo fought")):
    gx.caption = f"EXP. SHARE {label}"
    gained = battle(share, fighters)
    print(f"{label}: Pidgey +{gained} exp")
    if label.startswith("ON, Pidgey"):
        full = gained
    if label.startswith("OFF"):
        ok &= gained == 0
    elif label.startswith("ON, Mewtwo"):
        ok &= full is not None and abs(gained - full // 2) <= 2
gx.options_page(2)
gx.tick(30)
gx.snap("options_page3")
gx.press("b", after=30)
gx.close()
print("OK   Pidgey gets half the full exp without fighting" if ok else "FAIL")
print("video:", gx.video_path)
