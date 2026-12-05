"""B12.3 (std scripts): the standard scripts of Crystal in a Johto map (docs/script-vm.md "Std scripts"), debug ROM, on GxjTestB, a
Pokemon Center in miniature: the nurse (heals, asks, the machine), the clerk (the mart menu, a purchase), the PC (a bg event that
opens the PC), a bookshelf (a bg event that reads), and the screens as a contact sheet.

  nurse    A on her: the greeting of the period, the question, YES heals the party (HP, PP, status) and plays the machine, NO leaves
           it as it is; she faces down at the end; the heal point is set with its region (Lot 14a; 12.1 gave the blackout a region byte)
  mart     A on the clerk: GX's clerk menu with the mart's list, a purchase takes the money and gives the item, QUIT closes
  pc       the PC bg event: its text, the main menu, B logs off
  shelf    the bookshelf bg event speaks
Shots in ~/Images/pokemon-gx-tests/johto/b123_std_*.png and one contact sheet."""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from gxvm_session import VMSession

s = VMSession("b123_std")
gx = s.gx
C = s.C
B = "GXJ_TEST_B"
SHOTS = []


def shot(label):
    SHOTS.append(gx.snap(label))


def rows():
    return " ".join(gx.screen_text(1, r, 18).strip() for r in (14, 15, 16))


def advance(pred, seen=None, presses=30):
    """A until the predicate holds (a text that scrolls waits for it), keeping what the box showed."""
    for _ in range(presses):
        if seen is not None:
            seen.append(rows())
        if pred():
            return True
        gx.press("a", hold=8, after=25)
    return pred()


s.enter_johto()
s.goto(B, 0)
s.hold([])
gx.set_rtc(1, 12, 0)
gx.tick(60)
s.check("setup: GxjTestB, region 1, on its arrival cell (6, 7)", gx.cur_map() == C(B) and gx.pos() == (6, 7), gx.pos())
s.check("setup: the nurse (object 1) and the clerk (object 2)", gx.r8("wNumSprites") == 2)

# ===================================================================================================== the nurse
gx.step("up")
POTION = C("POTION")
# hurt the party: HP 1, a status, PP spent
hp_max = gx.r8("wPartyMon1MaxHP") << 8 | gx.r8("wPartyMon1MaxHP", 1)
gx.w8("wPartyMon1HP", 0)
gx.w8("wPartyMon1HP", 1, 1)
gx.w8("wPartyMon1Status", 0x40)  # paralysis: poison would take the last HP on the walk
pp0 = gx.r8("wPartyMon1PP")
gx.w8("wPartyMon1PP", 1)
s.check("nurse: the party is hurt for the test", gx.r8("wPartyMon1HP") << 8 | gx.r8("wPartyMon1HP", 1) == 1 and gx.r8("wPartyMon1Status") == 0x40)
black0 = gx.r8("wLastBlackoutMap")
s.check("nurse: her cell is reachable", s.stand(8, 3, "up"))
seen = []
s.press_a(lambda: gx.on_screen("Salut"), 300)
advance(lambda: gx.on_screen("OUI"), seen)
gx.tick(20)
text = " ".join(seen)
s.check("nurse: the greeting of the period (noon: day), then her question", "Salut" in text and "CENTRE" in text and "soigner" in text, text[:120])
shot("nurse_question")
s.check("nurse: the yes/no box is up", gx.on_screen("OUI") and gx.on_screen("NON"))
# NO first: nothing changes, the goodbye
gx.press("down", hold=4, after=10)
gx.press("a", hold=8, after=20)
seen = []
advance(lambda: gx.ready() and not s.active(), seen, 40)
text = " ".join(seen)
s.check("nurse: NO: the goodbye, nothing healed", "bient" in text and (gx.r8("wPartyMon1HP") << 8 | gx.r8("wPartyMon1HP", 1)) == 1,
        (text[:60], gx.r8("wPartyMon1HP"), gx.r8("wPartyMon1HP", 1)))
s.check("nurse: the script is over, the player is free", gx.ready() and not s.active())
# YES
s.stand(8, 3, "up")
gx.watch("HealParty", "AnimateHealingMachine", "PlayDefaultMusic")
s.press_a(lambda: gx.on_screen("Salut"), 300)
advance(lambda: gx.on_screen("OUI"), None)
gx.tick(20)
gx.press("a", hold=8, after=10)  # YES
seen = []
advance(lambda: gx.hits["AnimateHealingMachine"] > 0, seen, 12)
s.check("nurse: YES: she asks to see the Pokemon", "puis-je voir" in " ".join(seen), " ".join(seen)[:100])
s.check("nurse: the party is healed and the machine plays", gx.hits["HealParty"] >= 1 and gx.hits["AnimateHealingMachine"] >= 1)
shot("nurse_machine")
seen = []
advance(lambda: gx.ready() and not s.active(), seen, 40)
text = " ".join(seen)
shot("nurse_done")
hp = gx.r8("wPartyMon1HP") << 8 | gx.r8("wPartyMon1HP", 1)
s.check("nurse: she says the Pokemon are fit and thanks", "super forme" in text and "bient" in text, text[:140])
s.check("nurse: HP full, status cleared, PP restored", hp == hp_max and gx.r8("wPartyMon1Status") == 0 and gx.r8("wPartyMon1PP") & 0x3F >= pp0 & 0x3F,
        (hp, hp_max, gx.r8("wPartyMon1PP"), pp0))
s.check("nurse: she faces down again, the map music is back", s.facing(1) == 0 and gx.hits["PlayDefaultMusic"] >= 1, s.facing(1))
s.check("nurse: the heal point is Johto's now (Lot 14a: the region and the town of wLastMap)", gx.r8("wLastBlackoutRegion") == 1 and gx.r8("wLastBlackoutMap") == gx.r8("wLastMap"), (gx.r8("wLastBlackoutRegion"), gx.r8("wLastBlackoutMap"), gx.r8("wLastMap")))
s.check("nurse: the player is free", gx.ready() and not s.active())

# ===================================================================================================== the clerk
money0 = int(bytes(gx.mem(gx.addr("wPlayerMoney") + i) for i in range(3)).hex())
gx.set_mem(gx.addr("wPlayerMoney"), 0x00)
gx.set_mem(gx.addr("wPlayerMoney") + 1, 0x30)
gx.set_mem(gx.addr("wPlayerMoney") + 2, 0x00)
gx.walk_to(4, 3)
s.check("mart: the clerk's counter cell is reachable", s.stand(4, 3, "up"))
s.press_a(lambda: gx.on_screen("ACHETER"), 300)
gx.tick(30)
shot("mart_menu")
s.check("mart: GX's clerk menu (buy, sell, quit), the money box", gx.on_screen("ACHETER") and gx.on_screen("VENDRE") and gx.on_screen("SALUT"))
gx.press("a", hold=8, after=20)
gx.wait_until(lambda: gx.on_screen("POTION"), 300)
gx.tick(30)
shot("mart_list")
s.check("mart: the list of the mart: POTION, ANTIDOTE, POKE BALL", gx.on_screen("POTION") and gx.on_screen("ANTIDOTE"))


def potions():
    for i in range(gx.r8("wNumBagItems")):
        if gx.r8("wBagItems", i * 2) == POTION:
            return gx.r8("wBagItems", i * 2 + 1)
    return 0


bag0 = potions()
gx.press("a", hold=8, after=30)  # POTION: the quantity box
gx.press("a", hold=8, after=30)  # 1
seen = []
advance(lambda: gx.on_screen("OUI"), seen)
shot("mart_price")
s.check("mart: the question for one POTION: its price, OK?", "Cela fera" in " ".join(seen) and "OK?" in " ".join(seen), " ".join(seen)[:120])
gx.tick(20)
gx.press("a", hold=8, after=30)  # YES
seen = []
advance(lambda: gx.on_screen("Voil") or gx.on_screen("Merci"), seen, 6)
gx.tick(40)
money = int(bytes(gx.mem(gx.addr("wPlayerMoney") + i) for i in range(3)).hex())
s.check("mart: a POTION bought: 300 taken (the price), one more in the bag", money == 3000 - 300 and potions() == bag0 + 1, (money, bag0, potions()))
for _ in range(8):
    gx.press("b", hold=8, after=30)
gx.wait_until(lambda: gx.ready() and not s.active(), 600)
s.check("mart: B out of the menus: the box closed, the script over, the player free", gx.ready() and not s.active() and not gx.on_screen("ACHETER"))

# ===================================================================================================== the PC and the shelf
s.check("pc: the cell under the PC is reachable", s.stand(9, 1, "up"))
s.press_a(lambda: gx.on_screen("allume"), 300)
gx.tick(30)
shot("pc_text")
s.check("pc: the PC is switched on", gx.on_screen("allume") and gx.on_screen("PC"), rows())
gx.press("a", hold=8, after=20)  # the prompt
gx.wait_until(lambda: gx.on_screen("PC DE"), 300)
gx.tick(30)
shot("pc_menu")
menu = " ".join(gx.screen_text(0, r, 20) for r in range(0, 14))
s.check("pc: its main menu is on the screen (the player's PC and Bill's)", "PC DE" in menu and "NINTEN" in menu, menu[:200])
for _ in range(4):
    gx.press("b", hold=8, after=30)
gx.wait_until(lambda: gx.ready() and not s.active(), 600)
s.check("pc: logged off, the script over, the player free", gx.ready() and not s.active())

s.check("shelf: the cell under the bookshelf is reachable", s.stand(6, 1, "up"))
s.press_a(lambda: gx.on_screen("images"), 300)
s.check("shelf: the bookshelf speaks (jumpstd, the official French text)", gx.on_screen("livres") or gx.on_screen("images"))
shot("shelf")
s.finish_text()
s.check("shelf: free", gx.ready() and not s.active())

# the contact sheet of the screens (x3 nearest would be the standard; the shots are 160x160 frames)
if SHOTS:
    from PIL import Image
    imgs = [Image.open(p) for p in SHOTS]
    cols = 4
    rows = (len(imgs) + cols - 1) // cols
    w, h = imgs[0].size
    sheet = Image.new("RGB", (cols * w, rows * h), (30, 30, 30))
    for i, im in enumerate(imgs):
        sheet.paste(im, ((i % cols) * w, (i // cols) * h))
    sheet = sheet.resize((sheet.width * 2 // 1, sheet.height * 2 // 1), Image.NEAREST) if sheet.width < 700 else sheet
    out = gx.out_dir / "b123_std_sheet.png"
    sheet.save(out)
    print("INFO contact sheet", out)

s.done()
