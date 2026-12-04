"""P1 review C1: the Old Man tutorial's bag screen prints its list (release and debug ROMs).

  screen    DisplayListMenuID with the Old Man's list (wBattleType 1, wListPointer = OldManItemList, as
            BagWasSelected sets them) shows "POKé BALL", "×50" and "RETOUR" in the list box. The list is read by
            _PrintListMenuEntries, which runs in the "Moved from Home" bank: a list in the Battle Core's bank used to
            print other bank data (CT03, 4EME SS, glitch ids)
  rom0      OldManItemList is in ROM0 (readable from any bank), in both builds
  audit     tools/gx/list_pointer_audit.py finds no other list a ROMX bank could hide (also part of `make check`)"""
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


for debug in (False, True):
    rom = "debug" if debug else "release"
    gx = GX(f"p1b_old_man_list_{rom}", debug=debug, video=False, feature="tooling")
    if debug:
        gx.boot_debug()
    else:
        gx.tick(600)
    check(f"rom0 ({rom}): OldManItemList is in bank 0", gx.sym["OldManItemList"][0] == 0, gx.sym["OldManItemList"])
    gx.w8("wBattleType", 1)
    ptr = gx.sym["OldManItemList"][1]
    gx.w8("wListPointer", ptr & 0xFF)  # little-endian (w16 is big-endian)
    gx.w8("wListPointer", ptr >> 8, off=1)
    gx.w8("wListMenuID", gx.const("ITEMLISTMENU"))
    gx.w8("wPrintItemPrices", 0)
    done = gx.call_async("DisplayListMenuID")
    gx.tick(60)
    rows = [gx.screen_text(0, r) for r in range(2, 12)]
    print("\n".join("  |" + r + "|" for r in rows))
    box = "\n".join(rows)
    check(f"screen ({rom}): POKé BALL is listed", "POKé BALL" in box, rows[2])
    check(f"screen ({rom}): its quantity ×50 is listed", "×50" in box, rows[3])
    check(f"screen ({rom}): RETOUR is listed", "RETOUR" in box, rows[4])
    check(f"screen ({rom}): nothing else is listed (one entry and RETOUR)",
          rows[5].strip(" │?") == "" and rows[6].strip(" │?") == "", rows[5:7])
    gx.press("b", after=30)  # leave the menu: the routine returns
    check(f"screen ({rom}): B closes the list", done() or gx.wait_until(done, 120), "")
    gx.w8("wBattleType", 0)
    gx.close()

r = subprocess.run([sys.executable, str(REPO / "tools/gx/list_pointer_audit.py")], capture_output=True, text=True)
check("audit: every wListPointer setter points at WRAM or ROM0", r.returncode == 0, r.stdout.strip())
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
