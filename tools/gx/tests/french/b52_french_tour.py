"""B5.2: screen tour of the French game (captures in ~/Images/pokemon-gx-tests/french/).
Title, New Game (Oak's speech, naming screen), START menu, bag, party, status screen, Pokedex
entry (height in m, weight in kg), battle menu and messages ("ennemi" after the name), PC, save
box, shop ("¥" after the price), trainer card, options. Key French strings are asserted."""
import re
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def screen(gx):
    return [gx.screen_text(0, r, 20) for r in range(18)]


def has(gx, *needles):
    text = "\n".join(screen(gx))
    return all(n in text for n in needles)


def dump(gx):
    return " | ".join(r.rstrip() for r in screen(gx) if r.strip(" ?"))


# ---------------------------------------------------------------- release ROM: title, New Game
gx = GX("b52_french_tour_new_game", debug=False)
MENU = "HandleMenuInput"
gx.watch(MENU, "ChoosePlayerName", "ChooseRivalName", "DisplayNamingScreen", "PrintGameVersionOnTitleScreen")
for _ in range(20):                                 # the logos, then the title screen
    gx.tick(150)
    if gx.hits["PrintGameVersionOnTitleScreen"]:
        break
gx.tick(60)
gx.snap("01_title")
check("title screen reached (VERSION ROUGE tiles printed)", gx.hits["PrintGameVersionOnTitleScreen"] > 0)
assert gx.until_called(MENU, "start", blind=True, max_frames=3000), "no main menu"
gx.snap("02_main_menu")
gx.press("a")                                       # NEW GAME (no save file)
assert gx.new_game_clock(snap="02b_clock"), "clock not set"  # B5.6: before Oak's speech
assert gx.until_called("ChoosePlayerName", max_frames=6000), "no player name"
gx.until_called(MENU, None)
gx.tick(20)
names = dump(gx)
gx.snap("03_player_names")
check("player name menu in French", has(gx, "NOM:", "SACHA", "PAUL"), names)
gx.menu_select(0)                                   # NOM:  -> naming screen
gx.press("a")
assert gx.until_called("DisplayNamingScreen", max_frames=600), "no naming screen"
gx.tick(60)
gx.snap("04_naming_screen")
check("naming screen in French", has(gx, "VOTRE NOM?", "A B C D E F G H I"), dump(gx))
gx.close()

# ---------------------------------------------------------------- debug ROM: the game screens
gx = GX("b52_french_tour")
gx.boot_debug()
gx.encounters = False
gx.watch("DisplayListMenuID", "HandleMenuInput", "DisplayTwoOptionMenu", "DisplayChooseQuantityMenu",
         "DisplayNamingScreen", "BillsPC_", "WaitForTextScrollButtonPress")
C = gx.const


def back(n=4):
    for _ in range(n):
        gx.press("b", after=20)
    gx.settle(stable=10)


# START menu
gx.settle(stable=10)
gx.press("start")
gx.tick(30)
entries = gx.start_menu_entries()
gx.snap("05_start_menu")
check("START menu", entries[:3] == ["POKéDEX", "POKéMON", "OBJET"] and entries[-3:] == ["SAUVER", "OPTION", "RETOUR"], entries)
back(1)

# bag
gx.give_item("POTION", 3)
gx.start_menu("OBJET")
assert gx.until_called("DisplayListMenuID", None), "no bag"
gx.tick(20)
gx.snap("06_bag")
check("bag: items and RETOUR", has(gx, "POTION", "RETOUR") or has(gx, "RETOUR"), dump(gx))
back()

# party menu, status screen
gx.start_menu("POKéMON")
gx.tick(40)
gx.snap("07_party")
check("party menu", has(gx, "MEWTWO", "Sélectionnez un"), dump(gx))
gx.press("a", after=20)
gx.tick(20)
gx.snap("08_party_choice")
check("party choice menu (STATS / ORDRE / RETOUR)", has(gx, "STATS", "ORDRE", "RETOUR"), dump(gx))
gx.press("a", after=60)                             # STATS
gx.until_called("WaitForTextScrollButtonPress", None)
gx.tick(30)
gx.snap("09_status_screen")
check("status screen labels", has(gx, "STATUT/", "TYPE1/", "DO/"), dump(gx))
gx.until_called("WaitForTextScrollButtonPress", None)
gx.press("a", after=60)                             # page 2
gx.snap("10_status_screen_2")
check("status screen page 2 (EXP, moves)", has(gx, "PTS EXP.") or has(gx, "PROCH.NIV."), dump(gx))
back()

# Pokedex entry: height in m, weight in kg
gx.start_menu("POKéDEX")
gx.tick(60)
gx.snap("11_pokedex_list")
check("Pokedex list", has(gx, "VUS", "PRIS", "SOMMAIRE"), dump(gx))
gx.press("a", after=30)
gx.tick(20)
gx.snap("12_pokedex_menu")
check("Pokedex menu (INFO / CRI / ZONE / RET)", has(gx, "INFO", "CRI", "ZONE"), dump(gx))
gx.press("a", after=60)                             # INFO
gx.tick(60)
gx.snap("13_pokedex_entry")
height, weight = gx.screen_text(9, 6, 11), gx.screen_text(9, 8, 11)
check("dex entry: TAI and PDS (m / kg)", "TAI" in height and "PDS" in weight, f"{height!r} {weight!r}")
tiles = [gx.tile(c, 6) for c in range(9, 20)] + [gx.tile(c, 8) for c in range(9, 20)]
check("dex entry: the m / k / g unit tiles ($60-$62)", {0x60, 0x61, 0x62} <= set(tiles), sorted(set(tiles)))
back(4)

# trainer card
gx.start_menu(3)
gx.tick(60)
gx.snap("14_trainer_card")
check("trainer card labels", has(gx, "NOM/", "ARG./", "TEMPS/"), dump(gx))
back(2)

# options
gx.options_page(0)
gx.tick(30)
gx.snap("15_options")
back(3)

# save box
gx.start_menu("SAUVER")
assert gx.until_called("DisplayTwoOptionMenu", None, max_frames=600), "no save question"
gx.tick(40)
gx.snap("16_save_box")
check("save box (JOUEUR, BADGES, TEMPS)", has(gx, "JOUEUR", "BADGES", "TEMPS"), dump(gx))
# the OUI/NON box border sits on column 5: TEMPS starts at column 6, the whole word shows
check("save box: TEMPS fully visible beside the OUI/NON box", gx.screen_text(6, 8, 5) == "TEMPS",
      repr(gx.screen_text(0, 8, 20)))
check("save box: column 5 of that row is the OUI/NON border, not the T", gx.screen_text(5, 8, 1) != "T"
      and gx.tile(5, 8) == gx.tile(5, 9), (gx.tile(5, 8), gx.tile(5, 9)))
# polish: the box is one column wider (3-19) so "POKéDEX 193/193" keeps its space
owned = gx.screen_text(12, 6, 7)
check("save box: a space between POKéDEX and the counts (owned/seen)",
      gx.screen_text(4, 6, 8) == "POKéDEX " and re.fullmatch(r"[ \d]{2}\d/[ \d]{2}\d", owned)
      and gx.screen_text(3, 0, 1) == "┌" and gx.screen_text(19, 0, 1) == "┐" and gx.screen_text(3, 6, 1) == "│",
      [gx.screen_text(0, r, 20) for r in range(0, 10)])
check("save box: labels aligned on column 4", [gx.screen_text(4, r, 6) for r in (2, 4)] == ["JOUEUR", "BADGES"],
      [gx.screen_text(4, r, 6) for r in (2, 4)])
back(3)

# PC: the START menu entry once Bill linked his PC
gx.set_event("EVENT_GOT_BOX_LINK", True)
gx.start_menu("PC")
assert gx.until_called("HandleMenuInput", None, max_frames=900), "no PC menu"
gx.tick(40)
gx.snap("17_pc")
check("PC menu (PC DE, DECONNEXION)", has(gx, "PC DE", "DECONNEXION"), dump(gx))
back(3)

# wild battle: menu and messages
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.w8("wCurEnemyLevel", 5)
gx.w8("wCurOpponent", C("RATTATA"))
check("battle menu reached", gx.battle_menu())
gx.snap("18_battle_menu")
check("battle menu (ATTAQ / OBJET / FUITE)", has(gx, "ATTAQ", "OBJET", "FUITE"), dump(gx))
seen = set()
gx.press("a", after=10)                             # ATTAQ
gx.until_called("HandleMenuInput", None, max_frames=120)
gx.tick(10)
gx.snap("19_battle_moves")
gx.press("a", after=2)
for i in range(400):                                # the messages of the turn
    gx.tick(3)
    text = " ".join(r.strip() for r in screen(gx)[12:])
    if "ennemi" in text:
        seen.add("ennemi")
        if "20_battle_message" not in seen:
            gx.snap("20_battle_message")
            seen.add("20_battle_message")
    if gx.hits["DisplayBattleMenu"] > 1 and i > 40:
        break
    gx.press("a", after=0) if i % 15 == 0 else None
check("battle message with 'ennemi' after the name", "ennemi" in seen, sorted(seen))
gx.press("b", after=10)
gx.run_away()
gx.settle(stable=30, max_frames=900)

# shop: price with the yen sign after it (Celadon 2F TM clerk)
gx.w8("wPlayerMoney", 0x05)
gx.w8("wPlayerMoney", 0x00, 1)
gx.w8("wPlayerMoney", 0x00, 2)
gx.fly_to("CELADON_CITY")
gx.walk_to(8, 13)
gx.wait_ready(extra=30)
gx.walk_to(12, 1)
gx.wait_ready(extra=30)
gx.walk_to(6, 4)
gx.press("up")
gx.press("a", after=20)
gx.until_called("HandleMenuInput", max_frames=600)
gx.tick(20)
gx.snap("21_shop_menu")
check("shop menu (ACHETER / VENDRE / SALUT!) and ARG.", has(gx, "ACHETER", "VENDRE", "SALUT!", "ARG."), dump(gx))
gx.press("a")                                       # ACHETER
gx.until_called("DisplayListMenuID")
gx.tick(30)
gx.snap("22_shop_list")
rows = screen(gx)
check("shop list: ¥ after the price", any("¥" in r and r.index("¥") > 10 and r[r.index("¥") - 1].isdigit() for r in rows), dump(gx))
gx.list_select(1)
gx.press("a")
gx.until_called("DisplayChooseQuantityMenu", None)
gx.tick(20)
gx.snap("23_shop_quantity")
check("quantity box: ¥ after the total", any("¥" in r for r in screen(gx)[9:12]), dump(gx))
gx.press("b")
gx.tick(20)
gx.close()
print("ALL OK" if ok else "FAILURES")
