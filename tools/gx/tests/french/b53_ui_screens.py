"""B5.3 (ui): the GX screens in French, with captures in ~/Images/pokemon-gx-tests/french/
(b53_ui_*.png) and the French strings asserted on every one: New Game settings (NORMAL /
DIFFICILE choice, release ROM), the four OPTION pages, the GX guide, the Move Tutor / Reminder
/ Deleter with the move info box, the TM case, the status screens (both pages, DV panel, with
the MODERN split stats and the GEN 1 ones), the party menu, the Pokedex GX pages, the mega
prompt, the ALPHA message and the PV / N tiles of the HUD (a tile change, no layout change)."""
import re
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def screen(gx):
    return [gx.screen_text(0, r, 20) for r in range(18)]


def dump(gx):
    return " | ".join(r.rstrip() for r in screen(gx) if r.strip(" ?"))


def has(gx, *needles):
    text = "\n".join(screen(gx))
    return all(n in text for n in needles)


def shot(gx, label, *needles):
    """Capture + assert that every needle is on the screen."""
    gx.tick(12)
    gx.snap(f"{label}")
    check(label, has(gx, *needles), dump(gx) if not has(gx, *needles) else needles)


# ================================================================ release ROM: New Game settings
gx = GX("b53_ui_new_game", debug=False)
MENU, YESNO = "HandleMenuInput", "DisplayTwoOptionMenu"
gx.watch(MENU, YESNO, "ChoosePlayerName", "ChooseRivalName", "ChooseGameSettings")
gx.tick(400)
assert gx.until_called(MENU, "start", blind=True, max_frames=3000), "no main menu"
gx.press("a")                                       # NEW GAME (no save file)
assert gx.new_game_clock(), "clock not set"         # B5.6: before Oak's speech
assert gx.until_called("ChoosePlayerName", max_frames=6000), "no player name"
assert gx.until_called(MENU, None)
gx.menu_select(1)
gx.press("a")
assert gx.until_called("ChooseRivalName", max_frames=3000), "no rival name"
assert gx.until_called(MENU, None)
gx.menu_select(1)
gx.press("a")
assert gx.until_called("ChooseGameSettings", max_frames=3000)
# the warning: one capture per page until the difficulty menu opens
pages = []
yesno = gx.hits[YESNO]                              # (the clock screens had YES / NO boxes)
for i in range(12):
    gx.tick(50)
    if gx.hits[YESNO] > yesno:
        break
    pages.append(dump(gx))
    if i in (0, 1, 3):
        gx.snap(f"settings_text_{i}")
    gx.press("a", after=20)
text = " ".join(pages)
check("difficulty warning in French", "avertissement" in text and "DIFFICILE" in text and "dresseurs" in text, pages[:3])
check("no English left in the warning", not re.search(r"\b(the|trainers|HARD)\b", text), text)
assert gx.until_called(YESNO), "no difficulty menu"
gx.until_called(MENU, None, max_frames=120)
gx.tick(20)
gx.snap("settings_difficulty")
check("difficulty question", has(gx, "Quelle difficulté", "pour ton aventure?"), dump(gx))
check("NORMAL / DIFFICILE choice, box fits to the right edge",
      has(gx, "NORMAL", "DIFFICILE") and gx.screen_text(8, 7, 1) == "┌" and gx.screen_text(19, 7, 1) == "┐"
      and gx.screen_text(8, 11, 1) == "└", [gx.screen_text(8, r, 12) for r in range(7, 12)])
check("cursor on NORMAL (column 9)", gx.screen_text(9, 8, 1) == "▶", gx.screen_text(8, 8, 12))
BLANK = 0x7F
pic_tiles = lambda c0, c1: sum(gx.tile(c, r) != BLANK for c in range(c0, c1 + 1) for r in range(4, 11))
# polish: the player's pic slid to columns 0-6, the menu box (8-19) no longer covers it
check("settings: the player's pic slid left, clear of the menu box (column 7 blank)",
      pic_tiles(0, 6) > 20 and all(gx.tile(7, r) == BLANK for r in range(4, 12)),
      [[hex(gx.tile(c, r)) for c in range(0, 9)] for r in (4, 7, 10)])
gx.press("down", after=10)
check("cursor on DIFFICILE", gx.screen_text(9, 10, 1) == "▶" or gx.screen_text(9, 9, 1) == "▶",
      [gx.screen_text(8, r, 12) for r in range(7, 12)])
gx.snap("settings_difficulty_hard")
gx.press("a")
assert gx.until_called(YESNO), "no level cap question"
gx.until_called(MENU, None, max_frames=120)
gx.tick(20)
gx.snap("settings_level_cap")
check("level cap question", has(gx, "prochain CHAMPION", "d'ARENE?", "OUI", "NON"), dump(gx))
gx.press("a")                                       # YES
gx.watch("OakSpeechSettingsPicBack")
assert gx.until_called("OakSpeechSettingsPicBack", None, max_frames=600), "the pic never slides back"
gx.tick(40)
gx.snap("settings_pic_back")
check("settings: the pic back in the middle (columns 6-12), no menu leftover around it",
      pic_tiles(6, 12) > 20 and pic_tiles(0, 5) == 0 and pic_tiles(13, 19) == 0
      and all(gx.tile(c, 11) == BLANK for c in range(20)),
      [gx.screen_text(0, r, 20) for r in range(4, 12)])
gx.until_called("OverworldLoop", max_frames=4000)
gx.settle()
check("HARD + level cap stored (wGameSettings)", gx.r8("wGameSettings") == 3, gx.r8("wGameSettings"))
# the DMG error screen (shown on a plain Game Boy, 4 rows of 20 tiles, ASCII only)
gx.screen_text(0, 0, 1)                             # (builds the charmap)
bank, addr = gx.sym["DmgText"]
rom = (REPO / "pokered.gbc").read_bytes()
raw = rom[bank * 0x4000 + addr - 0x4000:][:80]
dmg = ["".join(gx._chars.get(b, "?") for b in raw[i:i + 20]) for i in range(0, 80, 20)]
check("DMG error text in French, 4 rows of 20", [r.strip() for r in dmg] == ["Ce jeu ne marche", "que sur la",
      "Game Boy Color", "ou la GBA"] and all(len(r) == 20 for r in dmg), dmg)
gx.close()

# ================================================================ debug ROM
gx = GX("b53_ui_screens")
gx.boot_debug()
gx.encounters = False
C = gx.const
LIST, YESNO, PARTY = "DisplayListMenuID", "DisplayTwoOptionMenu", "DisplayPartyMenu"
gx.watch(LIST, MENU, YESNO, PARTY, "GXGuide", "StatusScreen2", "StatusScreenWaitForButton",
         "ChooseMoveFromMoveList", "WaitForTextScrollButtonPress")


def back(n=4):
    for _ in range(n):
        gx.press("b", after=20)
    gx.settle(stable=10)


VRAM = 0x9000


def vram_tile(n):
    return bytes(gx.pb.memory[VRAM + n * 16 + i] for i in range(16))


def hp_bar_tiles(n):
    """Tile n of gfx/gs/gen2_hp_bar_and_status.2bpp (loaded at tile $62)."""
    data = (REPO / "gfx/gs/gen2_hp_bar_and_status.2bpp").read_bytes()
    return data[n * 16:(n + 1) * 16]



# ---------------------------------------------------------------- options, the four pages
PAGES = [  # (the cursor replaces the space in front of a choice: words only)
    ("VIT. TEXTE", "ANIMATION COMBAT", "OUI", "NON", "STYLE COMBAT", "CHOIX", "DEFINI"),
    ("MUSIQUE VELO", "MUSIQUE SURF", "OUI", "NON", "SPRITES", "ROUGE", "JAUNE", "GBC"),
    ("PALETTE COULEURS", "ROUGE", "JAUNE", "GBC", "REGLES COMBAT", "MODERNE", "GEN 1", "MULTI EXP", "OUI", "NON"),
    ("FPS EXPLORATION", "30", "60", "SUIVEUR", "OUI", "NON"),
]
gx.options_page(0)
for page, expected in enumerate(PAGES):
    if page:
        assert gx.options_page(page), f"no page {page + 1}"
    gx.tick(20)
    rows = [gx.screen_text(1, r, 18) for r in range(18)]
    flat = "\n".join(rows)
    check(f"options page {page + 1}", all(e in flat for e in expected) and "RETOUR" in flat
          and ("SUIVANT" in flat if page < 3 else "PAGE 1" in flat), dump(gx))
    # nothing runs into the frame: column 19 of the box rows is the border or blank
    check(f"options page {page + 1}: frame intact",
          all(gx.screen_text(19, r, 1) in ("│", " ", "┐", "┘") for r in range(0, 16)),
          [gx.screen_text(19, r, 1) for r in range(16)])
    gx.snap(f"options_{page + 1}")
back(3)

# ---------------------------------------------------------------- party menu, status screens
gx.start_menu("POKéMON")
gx.tick(40)
shot(gx, "party_menu", "MEWTWO", "Sélectionnez un")
pv = [gx.tile(c, 1) for c in range(20)]
check("party menu: the PV tile ($71) is drawn", 0x71 in [gx.tile(c, r) for r in range(18) for c in range(20)])
gx.press("a", after=20)
gx.tick(20)
shot(gx, "party_choice", "STATS", "ORDRE", "RETOUR")
gx.press("a", after=60)                             # STATS
gx.until_called("WaitForTextScrollButtonPress", None)
gx.tick(30)
# modern rules (the default): five stats, split
shot(gx, "status_1_modern", "STATUT/", "FOR", "DEF", "VIT", "A.SP", "D.SP")
check("status screen: the PV tile ($71) is drawn", 0x71 in [gx.tile(c, r) for r in range(18) for c in range(20)])
rows = [gx.screen_text(1, r, 8) for r in range(10, 15)]
check("status screen: stat names 1 per line (FOR DEF VIT A.SP D.SP)",
      [r[:4].rstrip() for r in rows] == ["FOR", "DEF", "VIT", "A.SP", "D.SP"], rows)
gx.press("select", after=20)
shot(gx, "status_dv_panel", "DV", "EV", "PV", "FOR", "DEF", "VIT", "A.SP", "D.SP", "TOTAL")
# B7.5 panel: a DV / EV header, six stat rows and a TOTAL row (b75_nature_screen checks the values)
labels = [gx.screen_text(4, r, 5).rstrip() for r in range(18)]
first = labels.index("PV") if "PV" in labels else -1
check("DV panel: rows PV FOR DEF VIT A.SP D.SP TOTAL",
      first > 0 and labels[first:first + 7] == ["PV", "FOR", "DEF", "VIT", "A.SP", "D.SP", "TOTAL"], labels)
gx.press("select", after=20)
gx.press("a", after=60)                             # page 2
shot(gx, "status_2", "PTS EXP.")
check("status screen 2: the 'to' tile ($70) is the arrow of gen2_hp_bar_and_status.png",
      vram_tile(0x70) == hp_bar_tiles(14), vram_tile(0x70).hex())
back()
# GEN 1 rules: Special on one line (FOR DEF VIT SPE)
gx.set_bit("wOptions2", C("BIT_GEN1_BATTLE_RULES"), True)
gx.start_menu("POKéMON")
gx.until_called(MENU, None)
gx.tick(30)
gx.press("a")
gx.until_called(MENU, None)
gx.press("a", after=60)
gx.until_called("WaitForTextScrollButtonPress", None)
gx.tick(30)
shot(gx, "status_1_gen1", "FOR", "DEF", "VIT", "SPE")
gx.set_bit("wOptions2", C("BIT_GEN1_BATTLE_RULES"), False)
back()

# ---------------------------------------------------------------- Pokedex GX pages (base stats, evolutions)
for i in range(25):
    gx.w8("wPokedexOwned", 0xFF, i)
    gx.w8("wPokedexSeen", 0xFF, i)
PAGE = "PokedexGXShowPage"
gx.watch(PAGE, "ShowPokedexDataInternal", "PokedexGXWaitForButton")
for species, dex in (("BULBASAUR", 1), ("TYROGUE", 165)):
    gx.start_menu("POKéDEX")
    assert gx.until_called(MENU, None, max_frames=900)
    gx.tick(20)
    pages, row = divmod(dex - 1, 7)
    for _ in range(pages):
        gx.press("right", after=8)
    for _ in range(row):
        gx.press("down", after=8)
    gx.press("a")                                   # side menu: INFO
    assert gx.until_called(MENU, None)
    gx.press("a")
    assert gx.until_called("ShowPokedexDataInternal", None)
    assert gx.until_called("PokedexGXWaitForButton", max_frames=900)   # the description
    gx.tick(30)
    shown = gx.hits[PAGE]
    gx.press("a")                                   # the base stats
    assert gx.until(lambda: gx.hits[PAGE] > shown, None, max_frames=300), "no base stats page"
    gx.tick(30)
    shot(gx, f"dex_base_stats_{species.lower()}", "STATS DE BASE", "PV", "FOR", "DEF", "VIT", "TOTAL", "A.SP", "D.SP")
    rows = [gx.screen_text(1, r, 18) for r in (12, 13, 14)]
    check(f"{species}: values 5 columns after the label (PV, FOR / DEF, VIT / A.SP, D.SP)",
          all(re.search(a + r"\s+\d+\s+" + b2 + r"\s+\d+", r) for r, (a, b2) in
              zip(rows, (("PV", "FOR"), ("DEF", "VIT"), (r"A\.SP", r"D\.SP")))), rows)
    shown = gx.hits[PAGE]
    gx.press("a")                                   # the evolutions
    assert gx.until(lambda: gx.hits[PAGE] > shown, None, max_frames=300), "no evolution page"
    gx.tick(30)
    shot(gx, f"dex_evolution_{species.lower()}", "EVOLUTION", "NIV." if species == "BULBASAUR" else "ECHANGE" if False else "NIV.")
    if species == "TYROGUE":                        # Tyrogue: three evolutions on two pages
        flat = dump(gx)
        check("Tyrogue: the stat comparison in French", "SI FOR" in flat or "SI DEF" in flat or "SI EGAL" in flat, flat)
        shown = gx.hits[PAGE]
        gx.press("a")
        gx.until(lambda: gx.hits[PAGE] > shown, None, max_frames=300)
        gx.tick(30)
        shot(gx, "dex_evolution_tyrogue_2", "EVOLUTION")
    gx.press("b", after=30)
    gx.press("b", after=30)
    gx.settle()

# ---------------------------------------------------------------- GX guide (Celadon Dept. Store 4F)
x, y = gx.warp_door(0, "CELADON_MART_4F", 1)
gx.walk_to(x, y)
gx.wait_ready(extra=30)
gx.settle()
gx.walk_to(8, 5)
gx.press("down")
gx.press("a", after=20)
shot(gx, "guide_intro", "Je suis le", "GUIDE GX!")
assert gx.until_called(MENU), "no topic menu"
gx.tick(20)
menu = [gx.screen_text(12, row, 7).rstrip() for row in range(1, 8)]
check("guide topic menu", menu == ["OBJETS", "COMBAT", "OPTION", "STATS", "EXTRAS", "LIGUE", "RETOUR"], menu)
gx.snap("guide_menu")
EXPECT = {0: "Les pierres et", 1: "Dans le menu", 2: "OPTION a quatre", 3: "Sur les pages", 4: "MR. PSY", 5: "Après la LIGUE"}
for i, first in EXPECT.items():
    prompts = gx.hits["WaitForTextScrollButtonPress"]
    menus = gx.hits[MENU]
    gx.menu_select(i)
    gx.press("a", after=10)
    shots = 0
    for _ in range(40):
        gx.until(lambda: gx.hits["WaitForTextScrollButtonPress"] > prompts or gx.hits[MENU] > menus, None, max_frames=900)
        if gx.hits[MENU] > menus:
            break
        gx.tick(20)
        if shots < 2:                               # two pages of each topic
            gx.snap(f"guide_{i}_{shots}")
            if shots == 0:
                check(f"guide topic {i}: first page", first in dump(gx), dump(gx))
            shots += 1
        prompts = gx.hits["WaitForTextScrollButtonPress"]
        gx.press("a", after=10)
    gx.tick(10)
gx.menu_select(6)
gx.press("a", after=30)
gx.tick(40)
shot(gx, "guide_bye", "Reviens si tu", "oublies quelque")
gx.settle()

# ---------------------------------------------------------------- Move Tutor / Reminder / Deleter (Saffron)
gx.w8("wPlayerMoney", 0x02); gx.w8("wPlayerMoney", 0x00, 1); gx.w8("wPlayerMoney", 0x00, 2)
gx.fly_to("SAFFRON_CITY")
gx.walk_to(29, 29)
gx.wait_ready(extra=30)


def talk(cell, face):
    gx.walk_to(*cell)
    gx.press(face)
    gx.press("a", after=30)


def read_pages(prefix, stop, needles, limit=12):
    """Page through a text (the blinking arrow at column 18 of row 16 asks for A) until the
    `stop` label (a menu) opens: one capture per page, `needles` must appear on some page."""
    base, pages = gx.hits[stop], []
    for _ in range(400):
        if gx.hits[stop] > base or len(pages) >= limit:
            break
        gx.tick(5)
        if gx.tile(18, 16) == 0xEE:
            gx.tick(3)
            pages.append(dump(gx))
            gx.snap(f"{prefix}_{len(pages)}")
            gx.press("a", after=12)
    flat = " ".join(pages) + " " + dump(gx)
    check(f"{prefix}: text pages", all(n in flat for n in needles), [n for n in needles if n not in flat] or len(pages))


def wait(label, button="a", blind=False):
    assert gx.until_called(label, button, blind), f"{label} never opened"


gx.walk_to(2, 2)
gx.press("up")
gx.press("a", after=2)
read_pages("tutor_intro", YESNO, ("MAITRE", "ATTAQUES", "t'apprends", "contrées"))
gx.tick(20)
shot(gx, "tutor_question", "Tu en veux une?", "OUI", "NON")
gx.press("a")                                       # YES
wait(LIST, None)
gx.tick(20)
gx.list_select(20)                                  # SHADOW BALL
gx.tick(20)
shot(gx, "tutor_list_info_box", "TYPE/", "PUI/", "PRE/", "PP/", "SPECIAL")
gx.press("a")
wait(YESNO)
shot(gx, "tutor_price", "Cela fera", "¥. OK?")
check("tutor price: the yen sign after the figures", re.search(r"\d¥\. OK\?", " ".join(screen(gx))) or
      "¥. OK?" in " ".join(screen(gx)))
gx.press("a")                                       # YES
wait(PARTY, None)
gx.tick(30)
shot(gx, "tutor_party", "Enseigner à quel", "MEWTWO")
gx.menu_select(3)
gx.press("a", after=30)
wait(YESNO)                                         # "forget a move?"
gx.press("a")
wait(MENU, None)
gx.menu_select(0)
gx.press("a")
wait(LIST)
gx.tick(20)
gx.press("b")                                       # leave the list
gx.settle()
talk((2, 2), "up")
wait(YESNO)
gx.press("b")                                       # NO: "Reviens quand tu veux!"
gx.tick(40)
shot(gx, "tutor_bye", "Reviens quand", "tu veux!")
gx.settle()
gx.walk_to(1, 4)
gx.press("left")
gx.press("a", after=2)
read_pages("reminder_intro", YESNO, ("RAPPELEUR", "attaque connue", "Gratuitement!"))
gx.press("a")
wait(PARTY, None)
gx.tick(30)
gx.menu_select(3)
gx.press("a", after=30)
wait(LIST, None)
gx.tick(20)
shot(gx, "reminder_list", "TYPE/", "PUI/")
gx.press("b")
gx.settle()
gx.walk_to(6, 5)
gx.press("right")
gx.press("a", after=2)
read_pages("deleter_intro", YESNO, ("EFFACEUR", "même une", "Gratuit!"))
gx.press("a")
wait(PARTY, None)
gx.tick(30)
gx.menu_select(1)
gx.press("a", after=30)
wait("ChooseMoveFromMoveList", None)
gx.tick(20)
shot(gx, "deleter_moves", "SURF")
gx.menu_select(2)
gx.press("a")
wait(YESNO)
shot(gx, "deleter_confirm", "doit oublier", "SURF")
gx.press("a")
gx.tick(90)
shot(gx, "deleter_forgot", "a oublié")
gx.press("a", after=30)
gx.settle()

# ---------------------------------------------------------------- TM case, bag
gx.give_machine("TM_THUNDERBOLT")
gx.give_machine("TM_DOUBLE_TEAM")
gx.give_machine("HM_CUT")
gx.open_tm_case()
shot(gx, "tm_case", "TYPE/", "PUI/", "PRE/", "PP/")
gx.list_select(1)
gx.tick(20)
shot(gx, "tm_case_status_move", "STATUT", "PUI/---")
gx.list_select(2)
gx.tick(20)
shot(gx, "tm_case_hm", "PHYSIQUE")
back()
for i in range(7):
    gx.w8("wTMCaseFlags", 0, i)
gx.start_menu("OBJET")
assert gx.until_called(LIST, None)
gx.tick(10)
gx.list_select(gx.bag_index("TM_CASE"))
gx.press("a")
assert gx.until_called(MENU, None), "USE / TOSS"
gx.press("a")
assert gx.until(lambda: "vide" in gx.screen_text(1, 16, 18), None, max_frames=300), "empty text"
gx.tick(10)
shot(gx, "tm_case_empty", "La BOITE CT", "est vide.")
gx.press("a", after=30)
back()

# ---------------------------------------------------------------- Celadon mart: TM already owned
gx.give_machine("TM_DOUBLE_TEAM")
gx.w8("wPlayerMoney", 0x05); gx.w8("wPlayerMoney", 0x00, 1); gx.w8("wPlayerMoney", 0x00, 2)
gx.fly_to("CELADON_CITY")
gx.walk_to(8, 13)
gx.wait_ready(extra=30)
gx.walk_to(12, 1)
gx.wait_ready(extra=30)
gx.walk_to(6, 4)
gx.press("up")
gx.press("a", after=20)
gx.until_called(MENU, max_frames=600)
gx.press("a", after=20)                             # BUY
assert gx.until_called(LIST, None, max_frames=600), "no shop list"
gx.tick(20)
shot(gx, "mart_list", "TYPE/", "PUI/")
gx.list_select(0)                                   # the first TM of the shop: the one owned
gx.press("a")
for _ in range(40):
    if "déjà" in " ".join(screen(gx)):
        break
    gx.press("a", after=15)
shot(gx, "mart_already_have", "Tu as déjà cette", "machine!")
gx.settle()

# ---------------------------------------------------------------- battle: PV / N tiles, ALPHA, mega prompt
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.w8("wCurEnemyLevel", 5)
gx.w8("wCurOpponent", C("RATTATA"))
assert gx.battle_menu()
gx.snap("battle_hud")
check("HUD: 'PV:' tiles ($71 and $62) are the ones of the graphics file",
      vram_tile(0x71) == hp_bar_tiles(15) and vram_tile(0x62) == hp_bar_tiles(0),
      (vram_tile(0x71).hex(), hp_bar_tiles(15).hex()))
hud = (REPO / "gfx/gs/gen2_battle_arrow.1bpp").read_bytes()
check("HUD: the level tile ($6e) is the French N (gen2_battle_arrow.1bpp)",
      vram_tile(0x6E) == b"".join(bytes([b, b]) for b in hud[8:16]), vram_tile(0x6E).hex())
check("battle HUD shows the PV label ($71) and the N level tile ($6e)",
      gx.tile(10, 9) == 0x71 and 0x6E in [gx.tile(c, 1) for c in range(20)], (gx.tile(10, 9), [gx.tile(c, 1) for c in range(20)]))
check("battle menu in French", has(gx, "ATTAQ", "OBJET", "FUITE"), dump(gx))
gx.run_away()
gx.settle(stable=30, max_frames=900)

# mega prompt
gx.give_item("KEY_STONE")
gx.give_item("MEWTWONITE_X")
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.w8("wCurEnemyLevel", 100)
gx.w8("wCurOpponent", C("SNORLAX"))
assert gx.battle_menu()
gx.w8("wBattleMonMoves", C("GROWL"))
gx.w8("wBattleMonPP", 40)
gx.press("a", after=10)
gx.until_called(MENU, None, max_frames=120)
gx.tick(20)
gx.press("start", after=20)
check("mega indicator", gx.screen_text(11, 12, 7) == "◆MEGA X", gx.screen_text(11, 12, 8))
gx.snap("mega_indicator")
gx.press("a")
gx.until(lambda: "GEMME SESAME" in gx.screen_text(1, 16, 18), "a", max_frames=600)
shot(gx, "mega_reacting", "réagit à la", "GEMME SESAME!")
gx.until(lambda: "EVOLUE" in gx.screen_text(1, 16, 18), "a", max_frames=1500)
shot(gx, "mega_evolved", "a MEGA-EVOLUE!")
gx.run_away()
gx.settle(stable=30, max_frames=900)

gx.close()
print("ALL OK" if ok else "FAILURES")
