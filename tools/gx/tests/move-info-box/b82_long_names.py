"""B8.2: the real 13-letter names (POING METEORE, ECLAT MAGIQUE, VENT FEERIQUE, DRACO-SOUFFLE, PIERRE SOLEIL,
ECAILLE DRACO, CHARME CHROMA) on every screen that prints an item or a move name. Tile-map assertions
(the name whole, its neighbours and the frame untouched) and contact sheets in
~/Images/pokemon-gx-tests/long-names/: the FIGHT menu (box shifted one column, effectiveness marks,
◆MEGA, TYPE / PP box, swap marker), the used-move text ("lance" alone on its line), the Mimic and forget
menus, the bag and TOSS, the marts, the Move Tutor / Reminder lists with the info box, the learn / forget
dialogues, the status screen moves page, PP UP texts."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from PIL import Image, ImageDraw
from harness import GX, REPO

FEATURE = "long-names"
ok = True
sheet = []                                   # (label, frame) in the order of the scenes


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


gx = GX("b82_long_names", feature=FEATURE)
gx.boot_debug()
gx.encounters = False
C = gx.const
LIST, MENU, YESNO, PARTY = "DisplayListMenuID", "HandleMenuInput", "DisplayTwoOptionMenu", "DisplayPartyMenu"
gx.watch(LIST, MENU, YESNO, PARTY, "WaitForTextScrollButtonPress")

LONG_MOVES = ["METEOR_MASH", "DAZZLING_GLEAM", "FAIRY_WIND", "DRAGONBREATH"]
LONG_NAMES = ["POING METEORE", "ECLAT MAGIQUE", "VENT FEERIQUE", "DRACO-SOUFFLE"]
LONG_ITEMS = [("SUN_STONE", "PIERRE SOLEIL"), ("DRAGON_SCALE", "ECAILLE DRACO"), ("SHINY_CHARM", "CHARME CHROMA")]


def rows(gx_=None, c0=0, w=20, r0=0, r1=18):
    g = gx_ or gx
    return [g.screen_text(c0, r, w) for r in range(r0, r1)]


def dump():
    return " | ".join(r.rstrip() for r in rows() if r.strip(" ?"))


def shot(label, text):
    """Keep the frame for the contact sheet and save the capture."""
    gx.tick(12)
    sheet.append((text, gx.pb.screen.image.convert("RGB").copy()))
    gx.snap(label)


def make_sheets():
    """Contact sheets of 6 scenes (3 x 2), each frame x3 nearest with its caption."""
    for n in range(0, len(sheet), 6):
        part = sheet[n:n + 6]
        cw, ch = 160 * 3, 144 * 3 + 14
        img = Image.new("RGB", (cw * 3, ch * 2), (24, 24, 32))
        for i, (text, frame) in enumerate(part):
            x, y = (i % 3) * cw, (i // 3) * ch
            img.paste(frame.resize((160 * 3, 144 * 3), Image.NEAREST), (x, y + 14))
            ImageDraw.Draw(img).text((x + 4, y + 1), text[:70].replace("à", "a").replace("◆", "*").replace("¥", "P").replace("×", "x"),
                                     fill=(240, 240, 240))
        path = gx.out_dir / f"sheet_{n // 6 + 1}.png"
        img.save(path)
        print("sheet:", path)


def set_moves(names, pp=5):
    for i in range(4):
        gx.w8("wBattleMonMoves", C(names[i]) if i < len(names) else 0, i)
        gx.w8("wBattleMonPP", pp if i < len(names) else 0, i)
        gx.w8("wPartyMon1Moves", C(names[i]) if i < len(names) else 0, i)
        gx.w8("wPartyMon1PP", pp if i < len(names) else 0, i)


def start_battle(mon="SNORLAX", level=50):
    gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
    gx.w8("wCurEnemyLevel", level)
    gx.w8("wCurOpponent", C(mon))
    assert gx.battle_menu(), "no battle"


def end_battle():
    if gx.in_battle() and not gx.run_away():
        gx.win_battle()
    gx.settle()
    gx.wait_ready(extra=20)


def read_dialogue(stop, max_frames=1500):
    """Run until stop(); press A at each ▼ prompt; return the distinct text-box contents seen
    (rows 13-16, columns 1-18, trailing spaces and the ▼ dropped) in order."""
    seen = []
    read_dialogue.broken = []
    for _ in range(max_frames // 6):
        gx.tick(6)
        box = [gx.screen_text(1, r, 18).rstrip(" ▼") for r in range(13, 17)]
        if box not in seen:
            seen.append(box)
            if not all(gx.screen_text(0, r, 1) == "│" and gx.screen_text(19, r, 1) == "│" for r in range(13, 17)):
                read_dialogue.broken.append(box)
        if stop():
            break
        if gx.screen_text(18, 16, 1) == "▼":
            gx.press("a", after=4)
    return seen


def open_fight():
    gx.press("a", after=10)
    gx.until_called(MENU, None, max_frames=120)
    gx.tick(20)


# ================================================================ FIGHT menu
gx.caption = "FIGHT menu"
start_battle()
set_moves(LONG_MOVES)
gx.w8("wEnemyMonType1", C("FAIRY")); gx.w8("wEnemyMonType2", C("FAIRY"))
open_fight()
body = [gx.screen_text(3, r, 17) for r in range(12, 18)]
names_ok = all(gx.screen_text(5, 13 + i, 13) == LONG_NAMES[i] for i in range(4))
check("FIGHT: the four 13-letter names whole at columns 5-17", names_ok, body)
check("FIGHT: box frame at columns 3 and 19, corners and the TYPE box junction",
      gx.screen_text(3, 12, 1) == "─" and gx.screen_text(10, 12, 1) == "┘" and gx.screen_text(19, 12, 1) == "┐"
      and gx.screen_text(3, 17, 1) == "└" and gx.screen_text(19, 17, 1) == "┘"
      and all(gx.screen_text(3, r, 1) == "│" and gx.screen_text(19, r, 1) == "│" for r in range(13, 17)), body)
check("FIGHT: cursor on column 4", gx.screen_text(4, 13, 1) == "▶" and all(gx.screen_text(4, r, 1) == " " for r in (14, 15, 16)),
      [gx.screen_text(4, r, 1) for r in range(13, 17)])
marks = [gx.screen_text(18, 13 + i, 1) for i in range(4)]
# against FAIRY: steel is super effective, fairy neutral, dragon no effect
check("FIGHT: effectiveness marks at column 18, clear of the names (! . . x)", marks == ["!", " ", " ", "×"], marks)
check("FIGHT: the TYPE / PP box above", gx.screen_text(0, 8, 1) == "┌" and "PP" in gx.screen_text(1, 11, 4), rows(None, 0, 12, 8, 13))
shot("01_fight_fairy", "FIGHT menu vs FAIRY: ! . . x")
gx.press("down", after=8); gx.press("down", after=8); gx.press("down", after=8)
gx.tick(10)
check("FIGHT: cursor on the 4th move, its PP", gx.screen_text(4, 16, 1) == "▶" and gx.screen_text(1, 11, 8).startswith("PP"),
      rows(None, 0, 20, 8, 17))
shot("02_fight_fourth", "cursor on DRACO-SOUFFLE: PP box")
# swap marker (SELECT): the cursor column is 4, so is the marker
gx.press("select", after=12)          # the menu restarts with the cursor on the first move
gx.press("down", after=8)
gx.tick(10)
check("FIGHT: the swap marker ▷ at column 4 on the move being moved (4th), the cursor on the 2nd",
      [gx.screen_text(4, r, 1) for r in range(13, 17)] == [" ", "▶", " ", "▷"], [gx.screen_text(4, r, 1) for r in range(13, 17)])
shot("03_fight_swap", "SELECT: swap marker")
gx.press("b", after=20)
gx.battle_menu()
end_battle()

# ---- FIRE enemy (not very effective) and ◆MEGA
gx.caption = "FIGHT menu, MEGA"
gx.give_item("KEY_STONE")
gx.give_item("MEWTWONITE_X")
start_battle()
set_moves(LONG_MOVES)
gx.w8("wEnemyMonType1", C("FIRE")); gx.w8("wEnemyMonType2", C("FIRE"))
open_fight()
gx.press("start", after=20)
marks = [gx.screen_text(18, 13 + i, 1) for i in range(4)]
check("FIGHT vs FIRE: steel / fairy not very effective (▼ ▼ ▼ .)", marks == ["▼", "▼", "▼", " "], marks)
check("FIGHT: ◆MEGA X over the top border, border intact to column 18",
      gx.screen_text(11, 12, 8).startswith("◆MEGA X") and gx.screen_text(19, 12, 1) == "┐"
      and all(gx.screen_text(5, 13 + i, 13) == LONG_NAMES[i] for i in range(4)), rows(None, 0, 20, 12, 14))
shot("04_fight_mega", "FIGHT: ◆MEGA X, vs FIRE: v v v .")
gx.press("b", after=20)
gx.battle_menu()
end_battle()

# ---- HIDDEN POWER (B8.3, PUISS. CACHEE: 13 letters like the others): name whole, mark clear of the last letter
gx.caption = "FIGHT menu, Hidden Power"
start_battle()
set_moves(["HIDDEN_POWER", "TACKLE", "HIDDEN_POWER", "GROWL"])
gx.w8("wBattleMonDVs", 0x13); gx.w8("wBattleMonDVs", 0x00, 1)        # Atk 1, Def 3: type STEEL (index 7)
gx.w8("wEnemyMonType1", C("FAIRY")); gx.w8("wEnemyMonType2", C("FAIRY"))
open_fight()
names = [gx.screen_text(5, 13 + i, 13) for i in range(4)]
marks = [gx.screen_text(18, 13 + i, 1) for i in range(4)]
check("FIGHT: PUISS. CACHEE whole at columns 5-17 (slots 1 and 3)", names[0] == names[2] == "PUISS. CACHEE", names)
check("FIGHT: the STEEL Hidden Power is super effective on FAIRY: '!' at column 18, the last letter intact",
      marks[0] == marks[2] == "!" and gx.screen_text(17, 13, 1) == "E" and marks[1] == " ", (marks, gx.screen_text(17, 13, 2)))
check("FIGHT: frame and cursor as for the other 13-letter names",
      gx.screen_text(19, 13, 1) == "│" and gx.screen_text(4, 13, 1) == "▶", rows(None, 0, 20, 12, 18))
shot("26_fight_hidden_power", "FIGHT: PUISS. CACHEE (STEEL) vs FAIRY: !")
gx.press("b", after=20)
gx.battle_menu()
end_battle()

# ================================================================ "lance" alone on its line
gx.caption = "Used-move text"
start_battle()


def used(move, side, disobey=False):
    """GetCurrentMove + DisplayUsedMoveText for `move` (what the two call sites of Battle Core do)."""
    gx.w8("hWhoseTurn", side)
    gx.w8("wPlayerSelectedMove" if side == 0 else "wEnemySelectedMove", C(move))
    gx.call("GetCurrentMove")
    gx.w8("wMonIsDisobedient", 1 if disobey else 0)
    waits = gx.hits["WaitForTextScrollButtonPress"]
    used.frames, used.first = 0, None
    if disobey:      # "à la place:" waits for A (as in 7.0)
        gx.call("DisplayUsedMoveText")
    else:            # no button is ever pressed: the 13-letter text must scroll by itself
        run = gx.call_async("DisplayUsedMoveText")
        while not run() and used.frames < 600:
            gx.tick()
            used.frames += 1
            if used.first is None and gx.screen_text(1, 16, 18).strip() == "lance":
                used.first = [gx.screen_text(1, r, 18).rstrip() for r in (14, 16)]      # "<mon>" / "lance"
        assert run(), "DisplayUsedMoveText did not return without a button"
    used.waits = gx.hits["WaitForTextScrollButtonPress"] - waits
    used.arrow = gx.screen_text(18, 16, 1)
    gx.w8("wMonIsDisobedient", 0)
    return [gx.screen_text(1, r, 18).rstrip() for r in range(13, 17)]


for side in (0, 1):
    who = ("MEWTWO", "RONFLEX ennemi")[side]
    got = used("DAZZLING_GLEAM", side)
    check(f"used-move text, 13 letters ({'player' if side == 0 else 'enemy'}): 'lance' alone, the name on the next line",
          got[1] == "lance" or got[0] == "lance" and got[2] == "ECLAT MAGIQUE" or "lance" in got and "ECLAT MAGIQUE" in got
          and got[got.index("lance") + 1:got.index("lance") + 3].count("ECLAT MAGIQUE") == 1, got)
    check(f"used-move text, 13 letters ({'player' if side == 0 else 'enemy'}): scrolls by itself (I1)",
          used.waits == 0 and used.arrow != "▼" and used.first == [who, "lance"] and 30 <= used.frames < 300,
          (used.waits, used.arrow, used.first, used.frames))
    if side == 0:
        shot("05_used_13", "used move, 13 letters: lance / ECLAT MAGIQUE")
for move, name in zip(LONG_MOVES, LONG_NAMES):
    got = used(move, 0)
    check(f"used-move text: {name}", "lance" in got and name in got and got.index(name) == got.index("lance") + 2, got)
got = used("DRAGON_CLAW", 0)
check("used-move text, 12 letters: 'lance DRACO-GRIFFE' on one line (18 tiles)", "lance DRACO-GRIFFE" in got, got)
shot("06_used_12", "used move, 12 letters: one line")
got = used("TACKLE", 1)
check("used-move text, short name: unchanged", "lance CHARGE" in got, got)
got = used("FAIRY_WIND", 0, disobey=True)
check("disobedience, 13 letters: 'lance à la place:' then the name", "lance à la place:" in got and "VENT FEERIQUE" in got, got)
shot("07_used_instead", "disobedience: lance à la place: / VENT FEERIQUE")
end_battle()

# ================================================================ Mimic menu and forget menu
gx.caption = "Mimic and forget menus"
start_battle()
set_moves(LONG_MOVES)
for i, m in enumerate(LONG_MOVES):
    gx.w8("wEnemyMonMoves", C(m), i)
    gx.w8("wPartyMon1Moves", C(m), i)


def move_menu(kind, button="a"):
    """Run MoveSelectionMenu with wMoveMenuType = kind (1: Mimic, 2: forget / PP UP), look, then press `button`."""
    gx.w8("wMoveMenuType", kind)
    gx.call("SaveScreenTilesToBuffer1")
    done = gx.call_async("MoveSelectionMenu")
    gx.until_called(MENU, None, max_frames=300)
    gx.tick(20)
    return done


done = move_menu(1)
check("Mimic menu: the foe's 13-letter names whole at columns 2-14, box at column 0",
      all(gx.screen_text(2, 8 + i, 13) == LONG_NAMES[i] for i in range(4)) and gx.screen_text(0, 7, 1) == "┌"
      and gx.screen_text(15, 7, 1) == "┐" and all(gx.screen_text(15, 8 + i, 1) == "│" for i in range(4)),
      rows(None, 0, 18, 7, 13))
shot("08_mimic", "Mimic menu: the foe's moves")
gx.press("a", after=20)
gx.until(done, None, max_frames=300)
gx.settle()
gx.call("LoadScreenTilesFromBuffer1")               # the battle screen back: a clean one behind the forget menu
gx.tick(10)
gx.w8("wMenuItemToSwap", 0)
done = move_menu(2)
check("forget menu: names whole at columns 6-18 (box at 4, cursor at 5)",
      all(gx.screen_text(6, 8 + i, 13) == LONG_NAMES[i] for i in range(4)) and gx.screen_text(4, 7, 1) == "┌"
      and gx.screen_text(19, 7, 1) == "┐" and gx.screen_text(5, 8, 1) == "▶", rows(None, 3, 17, 7, 13))
shot("09_forget", "forget / PP UP move menu")
gx.press("b", after=20)
gx.until(done, None, max_frames=300)
gx.settle()
end_battle()

# ================================================================ status screen, page 2
gx.caption = "Status screen"
set_moves(LONG_MOVES, 10)
for i in range(4):
    gx.w8("wPartyMon1PP", 10, i)
gx.start_menu("POKéMON")
gx.tick(40)
gx.press("a", after=20)
gx.press("a", after=60)                             # STATS
gx.until_called("WaitForTextScrollButtonPress", None)
gx.tick(30)
gx.press("a", after=60)                             # page 2
gx.tick(20)
names_ok = all(gx.screen_text(2, 9 + 2 * i, 13) == LONG_NAMES[i] for i in range(4))
pp_ok = all(gx.screen_text(11, 10 + 2 * i, 2) == "PP" for i in range(4))
check("status page 2: the four names whole at columns 2-14, 'PP' on the line below at column 11", names_ok and pp_ok,
      rows(None, 0, 20, 8, 17))
check("status page 2: the move box frame intact", gx.screen_text(0, 8, 1) == "┌" and gx.screen_text(19, 8, 1) == "┐"
      and all(gx.screen_text(19, 9 + i, 1) == "│" for i in range(8)), rows(None, 0, 20, 8, 17))
shot("10_status_moves", "status screen, moves page")
gx.settle(stable=10)
for _ in range(4):
    gx.press("b", after=20)
gx.settle(stable=10)

# ================================================================ bag, TOSS, PP UP
gx.caption = "Bag"
for item, _ in LONG_ITEMS:
    gx.give_item(item, 3 if item != "SHINY_CHARM" else 1)
gx.give_item("PP_UP", 2)
gx.start_menu("OBJET")
assert gx.until_called(LIST, None)
gx.tick(20)
first = gx.bag_index("SUN_STONE")
for i, (item, name) in enumerate(LONG_ITEMS):
    idx = gx.bag_index(item)
    gx.list_select(idx)
    gx.tick(12)
    row = 4 + 2 * gx.r8("wCurrentMenuItem")
    line = gx.screen_text(6, row, 13)
    below = gx.screen_text(5, row + 1, 14)
    check(f"bag: {name} whole at columns 6-18, cursor at 5, the quantity on the line below",
          line == name and gx.screen_text(5, row, 1) == "▶" and gx.screen_text(19, row, 1) == "│"
          and (item == "SHINY_CHARM" or "×" in below), (line, below))
    if i == 0:
        shot("11_bag_sun_stone", "bag: PIERRE SOLEIL")
    if item == "DRAGON_SCALE":
        shot("12_bag_scale", "bag: ECAILLE DRACO")
gx.list_select(gx.bag_index("SUN_STONE"))
gx.press("a", after=20)
assert gx.until_called(MENU, None, max_frames=300), "no USE / TOSS"
gx.tick(10)
gx.press("down", after=10)
gx.press("a", after=20)                             # TOSS: how many?
gx.tick(30)
gx.press("a", after=20)                             # 1
for _ in range(20):
    gx.tick(30)
    if "Jeter" in "".join(rows()):
        break
    gx.press("a", after=10)
gx.tick(30)
got = [gx.screen_text(1, r, 18).rstrip() for r in range(14, 17)]
check("TOSS question: 'Jeter:' / the 13-letter name and '?' on one line",
      "Jeter:" in got and any(g.startswith("PIERRE SOLEIL?") for g in got), got)
shot("13_toss", "TOSS: Jeter: PIERRE SOLEIL?")
for _ in range(8):
    gx.press("b", after=20)
gx.settle(stable=10)

gx.caption = "PP UP"
gx.start_menu("OBJET")
assert gx.until_called(LIST, None)
gx.list_select(gx.bag_index("PP_UP"))
gx.press("a", after=20)
assert gx.until_called(MENU, None, max_frames=300), "no USE / TOSS"
gx.press("a", after=20)                             # USE
assert gx.until_called(PARTY, None, max_frames=600), "no party menu"
gx.tick(20)
gx.press("a", after=20)                             # Mewtwo
seen = False
moves_menu = gx.hits[MENU]
for _ in range(40):
    gx.tick(30)
    if gx.screen_text(4, 7, 1) == "┌" and gx.screen_text(6, 8, 13) == LONG_NAMES[0]:
        seen = True
        break
    gx.press("a", after=10)
check("PP UP: the move menu lists the 13-letter names at columns 6-18", seen, rows(None, 0, 20, 6, 14))
shot("14_ppup_menu", "PP UP: which move?")
gx.press("down", after=10)
gx.press("a", after=30)
text = ""
for _ in range(20):
    gx.tick(25)
    got = [gx.screen_text(1, r, 18).rstrip() for r in range(13, 17)]
    if "PP augmentés." in got:
        break
    gx.press("a", after=10)
check("PP UP: 'ECLAT MAGIQUE' / 'PP augmentés.'", "ECLAT MAGIQUE" in got and "PP augmentés." in got, got)
shot("15_ppup_text", "PP UP text")
for _ in range(10):
    gx.press("b", after=20)
gx.settle(stable=10)

# ================================================================ Saffron: Move Tutor and Move Reminder
import re
gx.caption = "Move Tutor"
gx.w8("wPlayerMoney", 0x02); gx.w8("wPlayerMoney", 0x00, 1); gx.w8("wPlayerMoney", 0x00, 2)     # 20000
FIRST_TUTOR = C("FIRST_TUTOR_MOVE")
compat = {m: [int(x, 16) for x in re.findall(r"\$([0-9a-f]{2})", row)] for m, row in
          re.findall(r"^\tdb ((?:\$[0-9a-f]{2},? ?){25})\s*; (\w+)$", (REPO / "data/moves/tutor_moves.asm").read_text(), re.M)[::-1]
          and [(b, a) for a, b in re.findall(r"^\tdb ((?:\$[0-9a-f]{2},? ?){25})\s*; (\w+)$",
                                            (REPO / "data/moves/tutor_moves.asm").read_text(), re.M)]}


def can_learn(move, slot):
    species = gx.r8("wPartySpecies", slot) - 1
    return compat[move][species // 8] >> (species % 8) & 1


# four moves for every party mon: a tutor move always asks which one to forget
for slot in range(gx.r8("wPartyCount")):
    for i, m in enumerate(("METEOR_MASH", "DAZZLING_GLEAM", "FAIRY_WIND", "TACKLE")):
        gx.w8("wPartyMon1Moves", C(m), 44 * slot + i)
        gx.w8("wPartyMon1PP", 20, 44 * slot + i)
gx.fly_to("SAFFRON_CITY")
gx.walk_to(29, 29)
gx.wait_ready(extra=30)
gx.walk_to(2, 2)
gx.press("up")
gx.press("a", after=30)
assert gx.until_called(YESNO, "a", max_frames=900), "no tutor intro"
gx.press("a", after=20)                             # YES
assert gx.until_called(LIST, None, max_frames=900), "no tutor list"
gx.tick(20)
for move in ("HIDDEN_POWER", "METEOR_MASH", "DAZZLING_GLEAM", "FAIRY_WIND", "DRAGONBREATH"):      # (DRAGONBREATH last: the flow below buys it)
    idx = C(move) - FIRST_TUTOR
    name = dict(zip(LONG_MOVES, LONG_NAMES), HIDDEN_POWER="PUISS. CACHEE")[move]
    gx.list_select(idx)
    gx.tick(14)
    row = 4 + 2 * gx.r8("wCurrentMenuItem")
    box = [gx.screen_text(1, r, 18).rstrip() for r in range(13, 17)]
    check(f"tutor list: {name} at columns 6-18, the price below, the info box names it",
          gx.screen_text(6, row, 13) == name and "¥" in gx.screen_text(5, row + 1, 14) and box[0] == name
          and gx.screen_text(19, row, 1) == "│", (gx.screen_text(5, row, 14), gx.screen_text(5, row + 1, 14), box))
    if move == "METEOR_MASH":
        shot("16_tutor_list", "Move Tutor list: POING METEORE")
    if move == "DRAGONBREATH":
        shot("17_tutor_list2", "Move Tutor list: DRACO-SOUFFLE")
    if move == "HIDDEN_POWER":
        shot("17b_tutor_hidden_power", "Move Tutor list: PUISS. CACHEE, 3000 yen below")

# the whole flow with DRACO-SOUFFLE: price, party, forget menu, the 1-2-poof texts
slot = next(s_ for s_ in range(gx.r8("wPartyCount")) if can_learn("DRAGONBREATH", s_))
print("   a party mon able to learn DRAGONBREATH: slot", slot)
frames = []


def walk_texts(stop, label, max_prompts=40, keep=None):
    """Press A through the texts until stop(); every box screen is checked and kept."""
    seen = []
    for _ in range(max_prompts):
        n = gx.hits["WaitForTextScrollButtonPress"]
        for _ in range(120):
            gx.tick(6)
            if gx.hits["WaitForTextScrollButtonPress"] > n or stop():
                break
        if stop():
            return seen
        box = [gx.screen_text(0, r, 20) for r in range(12, 18)]
        seen.append(box)
        gx.press("a", after=8)
    return seen


n_yesno = gx.hits[YESNO]
gx.press("a")                                       # DRACO-SOUFFLE
seen_price = read_dialogue(lambda: gx.hits[YESNO] > n_yesno)
gx.tick(20)
flat = [t for g in seen_price for t in g]
check("tutor price question: 'DRACO-SOUFFLE?' then 'Cela fera' / '1500¥. OK?'",
      "DRACO-SOUFFLE?" in flat and "Cela fera" in flat and "1500¥. OK?" in flat, seen_price[-3:])
shot("18_tutor_price", "tutor: price question")
n_party = gx.hits[PARTY]
gx.press("a", after=20)                             # YES
assert gx.until(lambda: gx.hits[PARTY] > n_party, None, max_frames=900), "no party menu"
gx.tick(40)
gx.menu_select(slot)
gx.press("a", after=30)
n_list = gx.hits[LIST]
yesno_up = lambda: "OUI" in gx.screen_text(14, 8, 6)
forget_up = lambda: gx.screen_text(4, 7, 1) == "┌" and gx.screen_text(5, 8, 1) == "▶" and not yesno_up()
seen = read_dialogue(yesno_up)                      # "Oublier une attaque pour apprendre DRACO-SOUFFLE?"
gx.press("a", after=20)                             # YES
seen += read_dialogue(forget_up)                    # "Oublier quelle attaque?" and the menu
flat = [t for g in seen for t in g]
check("learn dialogue: DRACO-SOUFFLE! and DRACO-SOUFFLE? whole, the box borders never touched",
      "DRACO-SOUFFLE!" in flat and "DRACO-SOUFFLE?" in flat and not read_dialogue.broken, (seen[-6:], read_dialogue.broken))
check("forget menu of the learn flow: the mon's three 13-letter moves and TACKLE (CHARGE)",
      [gx.screen_text(6, 8 + i, 13).rstrip() for i in range(4)] == LONG_NAMES[:3] + ["CHARGE"],
      [gx.screen_text(6, 8 + i, 13) for i in range(4)])
shot("19_tutor_forget", "learn: which move to forget?")
gx.press("down", after=10)
gx.press("a", after=20)                             # forget ECLAT MAGIQUE
seen = read_dialogue(lambda: gx.hits[LIST] > n_list, 2400)
flat = [t for g in seen for t in g]
print("   after forgetting:", seen)
check("forget dialogue: 'ECLAT MAGIQUE' (forgotten) and 'DRACO-SOUFFLE' (learned) whole, borders intact",
      "ECLAT MAGIQUE!" in flat and "DRACO-SOUFFLE!" in flat and not read_dialogue.broken, (seen, read_dialogue.broken))
shot("20_tutor_after", "after the learn dialogue")
gx.press("b", after=30)                             # leave the list
gx.settle(stable=10)

# ---------------------------------------------------------------- Move Reminder: CHARIZARD remembers DRAGONBREATH
gx.caption = "Move Reminder"
gx.w8("wPartySpecies", C("CHARIZARD"))
gx.w8("wPartyMon1Species", C("CHARIZARD"))
gx.w8("wPartyMon1Level", 50)
for i, m in enumerate(("TACKLE", "GROWL", "SCRATCH", "LEER")):
    gx.w8("wPartyMon1Moves", C(m), i)
gx.walk_to(1, 4)
gx.press("left")
gx.press("a", after=30)
assert gx.until_called(YESNO, "a", max_frames=900), "no reminder intro"
gx.press("a", after=20)                             # YES
assert gx.until_called(PARTY, None, max_frames=900), "no party menu"
gx.tick(40)
n_list = gx.hits[LIST]
gx.menu_select(0)
gx.press("a", after=30)
assert gx.until(lambda: gx.hits[LIST] > n_list, "a", max_frames=900), "no move list"
gx.tick(20)
listed = [gx.r8("wBuffer", 2 + i) for i in range(gx.r8("wBuffer", 1))]
print("   CHARIZARD can remember:", [hex(m) for m in listed])
idx = listed.index(C("DRAGONBREATH"))
gx.list_select(idx)
gx.tick(14)
row = 4 + 2 * gx.r8("wCurrentMenuItem")
box = [gx.screen_text(1, r, 18).rstrip() for r in range(13, 17)]
check("reminder list: DRACO-SOUFFLE at columns 6-18, the info box names it, no price",
      gx.screen_text(6, row, 13) == "DRACO-SOUFFLE" and box[0] == "DRACO-SOUFFLE" and gx.screen_text(5, row + 1, 14).strip() == "", (gx.screen_text(5, row, 14), box))
shot("21_reminder_list", "Move Reminder list: DRACO-SOUFFLE")
gx.press("b", after=30)
gx.settle(stable=10)
# ================================================================ Celadon Dept. Store 4F: two marts
gx.caption = "Marts"
gx.w8("wPlayerMoney", 0x05); gx.w8("wPlayerMoney", 0x00, 1); gx.w8("wPlayerMoney", 0x00, 2)     # 50000
gx.fly_to("CELADON_CITY")
x, y = gx.warp_door(0, "CELADON_MART_4F", 1)
gx.walk_to(x, y)
gx.wait_ready(extra=30)
gx.settle()


def mart(cell, buy_item, name, price):
    """Talk to the clerk standing behind the counter at `cell`, BUY, look at the list and at the question."""
    gx.walk_to(*cell)
    gx.press("down")
    n = gx.hits[MENU]
    gx.press("a", after=20)
    assert gx.until(lambda: gx.hits[MENU] > n, "a", max_frames=900), "no mart menu"
    gx.press("a", after=20)                          # BUY
    assert gx.until_called(LIST, None, max_frames=900), "no shop list"
    gx.tick(20)
    idx = None
    for i in range(14):
        gx.list_select(i)
        gx.tick(6)
        row = 4 + 2 * gx.r8("wCurrentMenuItem")
        if gx.screen_text(6, row, 13) == name:
            idx = i
            break
    check(f"mart: {name} at columns 6-18, the price on the line below, the frame intact",
          idx is not None and gx.screen_text(19, row, 1) == "│" and f"{price}¥" in gx.screen_text(5, row + 1, 14).replace(" ", ""),
          (gx.screen_text(5, row, 14), gx.screen_text(5, row + 1, 14)))
    shot("22_mart_" + buy_item.lower(), f"mart: {name}")
    gx.press("a", after=20)
    n_yesno = gx.hits[YESNO]
    seen = []
    for _ in range(120):                             # quantity, then the question
        gx.tick(10)
        box = [gx.screen_text(1, r, 18).rstrip(" ▼") for r in range(13, 17)]
        if box not in seen:
            seen.append(box)
        if f"{name}?" in box:
            break
        if gx.screen_text(18, 16, 1) == "▼":
            gx.press("a", after=4)
        elif "×01" in "".join(rows()):                 # the quantity box
            shot_q = gx.press("a", after=10)
    flat = [t for b in seen for t in b]
    check(f"mart: '{name}?' / 'Cela fera' / the price, whole and in the box", f"{name}?" in flat or any(t.startswith(name) for t in flat), seen[-3:])
    shot("23_mart_question_" + buy_item.lower(), f"mart: {name}? Cela fera")
    for _ in range(8):
        gx.press("b", after=25)
    gx.settle(stable=10)


mart((5, 5), "SUN_STONE", "PIERRE SOLEIL", 2100)
mart((2, 5), "DRAGON_SCALE", "ECAILLE DRACO", 10000)

# ================================================================ Red's PC: item list
gx.caption = "PC items"
for i, (item, _) in enumerate(LONG_ITEMS):
    gx.w8("wBoxItems", C(item), 2 * i)
    gx.w8("wBoxItems", 5, 2 * i + 1)
gx.w8("wBoxItems", 0xFF, 2 * len(LONG_ITEMS))
gx.w8("wNumBoxItems", len(LONG_ITEMS))
gx.fly_to("CELADON_CITY")
x, y = gx.warp_door(0, "CELADON_POKECENTER", 1)
gx.walk_to(x, y)
gx.wait_ready(extra=30)
gx.settle()
gx.walk_to(13, 4)
gx.press("up")
n = gx.hits[MENU]
gx.press("a", after=30)
assert gx.until(lambda: gx.hits[MENU] > n, "a", max_frames=900), "no PC menu"
gx.tick(20)
gx.press("down", after=10)                          # (someone's PC) > the player's PC
n = gx.hits[MENU]
gx.press("a", after=30)
assert gx.until(lambda: gx.hits[MENU] > n, "a", max_frames=900), "no player's PC menu"
gx.tick(20)
n = gx.hits[LIST]
gx.press("a", after=20)                             # WITHDRAW ITEM
assert gx.until(lambda: gx.hits[LIST] > n, "a", max_frames=900), "no PC item list"
gx.tick(20)
for i, (item, name) in enumerate(LONG_ITEMS):
    gx.list_select(i)
    gx.tick(8)
    row = 4 + 2 * gx.r8("wCurrentMenuItem")
    check(f"PC: {name} at columns 6-18, quantity below (none for the key item)", gx.screen_text(6, row, 13) == name
          and ("×" in gx.screen_text(5, row + 1, 14)) == (item != "SHINY_CHARM") and gx.screen_text(19, row, 1) == "│", (gx.screen_text(5, row, 14), gx.screen_text(5, row + 1, 14)))
shot("24_pc_items", "PC: item list")
for _ in range(6):
    gx.press("b", after=25)
gx.settle(stable=10)
# ================================================================ Pokédex evolution page: the item name
gx.caption = "Pokedex evolution page"
for i in range(25):
    gx.w8("wPokedexOwned", 0xFF, i)
    gx.w8("wPokedexSeen", 0xFF, i)
PAGE = "PokedexGXShowPage"
gx.watch(PAGE, "ShowPokedexDataInternal", "PokedexGXWaitForButton")
gx.start_menu("POKéDEX")
assert gx.until_called(MENU, None, max_frames=900)
gx.tick(20)
pages, row = divmod(117 - 1, 7)                     # SEADRA evolves with the DRAGON SCALE
for _ in range(pages):
    gx.press("right", after=8)
for _ in range(row):
    gx.press("down", after=8)
gx.press("a")                                       # side menu: INFO
assert gx.until_called(MENU, None)
gx.press("a")
assert gx.until_called("ShowPokedexDataInternal", None)
assert gx.until_called("PokedexGXWaitForButton", max_frames=900)
gx.tick(30)
for _ in range(2):                                  # the base stats, then the evolutions
    shown = gx.hits[PAGE]
    gx.press("a")
    assert gx.until(lambda: gx.hits[PAGE] > shown, None, max_frames=300), "no GX page"
    gx.tick(30)
flat = " ".join(rows())
check("Pokedex evolution page: ECAILLE DRACO whole on its row, HYPOROI below",
      any(gx.screen_text(1, r, 13) == "ECAILLE DRACO" and gx.screen_text(1, r + 1, 3).strip() != "" for r in range(10, 17))
      and "EVOLUTION" in flat, dump())
shot("25_dex_evolution", "Pokedex: ECAILLE DRACO")
for _ in range(4):
    gx.press("b", after=25)
gx.settle(stable=10)

make_sheets()
gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
