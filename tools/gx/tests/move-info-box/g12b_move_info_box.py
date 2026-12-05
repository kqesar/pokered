"""G12b: move info box under item and move lists (video). Every box is compared
character by character with the move data (data/moves/moves.asm): name, TYPE,
PUI / PRE (rounded percent), PP and category (MODERN and GEN 1 rules), and the box
frame. The tiles under the list must come back exactly when the cursor leaves a
machine, on CANCEL and when the list closes: TM case, bag (overworld and battle),
Celadon TM shop, Move Tutor."""
import re
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO

# ---------------------------------------------------------------- expected boxes
MOVES = {m[0]: dict(effect=m[1], power=int(m[2]), type=m[3], acc=int(m[4]), pp=int(m[5]))
         for m in re.findall(r"move (\w+),\s*(\w+),\s*(\d+),\s*(\w+),\s*(\d+),\s*(\d+)",
                             (REPO / "data/moves/moves.asm").read_text())}
consts = re.findall(r"^\s*const (\w+)", (REPO / "constants/move_constants.asm").read_text(), re.M)
names = re.findall(r'^\s*li "([^"]*)"', (REPO / "data/moves/names.asm").read_text(), re.M)
NAME = dict(zip(consts[1:], names))                       # const_def starts with NO_MOVE
SPECIAL_MOVES = set(re.search(r"; special: (.*)", (REPO / "data/moves/special_moves.asm").read_text())
                    .group(1).replace(" ", "").split(","))
labels = dict(re.findall(r'^\.(\w+):\s*db "([^"@]*)@?"', (REPO / "data/types/names.asm").read_text(), re.M))
type_src = (REPO / "constants/type_constants.asm").read_text()
SPECIAL_TYPES = set(re.findall(r"const (\w+)", type_src.split("DEF SPECIAL")[1]))


def type_name(t):
    return labels[t.replace("_TYPE", "").capitalize()]


def expected(move, modern=True):
    d = MOVES[move]
    pwr = "---" if d["power"] < 2 else f"{d['power']:>3}"
    acc = (d["acc"] * 255 // 100 * 100 + 127) // 255
    if d["power"] == 0 and d["effect"] not in ("SPECIAL_DAMAGE_EFFECT", "BIDE_EFFECT"):
        cat = "STATUT"
    elif modern:
        cat = "SPECIAL" if move in SPECIAL_MOVES else "PHYSIQUE"
    else:
        cat = "SPECIAL" if d["type"] in SPECIAL_TYPES else "PHYSIQUE"
    type_text = type_name(d["type"])
    if move == "HIDDEN_POWER":              # B8.3: the user's DVs decide the type (and the GEN 1 category)
        type_text = "VARIABLE"
        cat = "SPECIAL" if modern else "VARIABLE"
    return [NAME[move], "TYPE/" + type_text, f"PUI/{pwr}  PRE/{acc:>3}%",
            f"PP/  {d['pp']:>2}  {cat}"]


# ---------------------------------------------------------------- run
gx = GX("g12b_move_info_box", video=True)
gx.boot_debug()
gx.encounters = False
C = gx.const
LIST, MENU = "DisplayListMenuID", "HandleMenuInput"
gx.watch(LIST, MENU, "DisplayTwoOptionMenu")
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def bottom():
    return [gx.screen_text(0, r) for r in range(12, 18)]


def box_rows():
    return [gx.screen_text(1, r, 18).rstrip() for r in range(13, 17)]


FRAME = ["┌───└" + "─" * 14 + "┘", "└" + "─" * 18 + "┘"]


def check_box(where, move, modern=True):
    gx.tick(12)
    rows, exp = box_rows(), expected(move, modern)
    frame = [gx.screen_text(0, 12), gx.screen_text(0, 17)]
    sides = all(gx.screen_text(0, r, 1) == "│" and gx.screen_text(19, r, 1) == "│" for r in range(13, 17))
    check(f"{where}: {move}", rows == exp and frame == FRAME and sides,
          rows if rows != exp else " / ".join(rows))


CASE_TMS = [("TM_THUNDERBOLT", "THUNDERBOLT"), ("TM_THUNDER", "THUNDER"), ("TM_DOUBLE_TEAM", "DOUBLE_TEAM"),
            ("TM_RAZOR_WIND", "RAZOR_WIND"), ("HM_CUT", "CUT")]
for item, _ in CASE_TMS:
    gx.give_machine(item)
CASE_TMS.sort(key=lambda t: (t[0].startswith("HM"), C(t[0])))   # the case order: TMs, then HMs
case_index = {item: i for i, (item, _) in enumerate(CASE_TMS)}

# ---------------------------------------------------------------- bag, overworld
gx.caption = "Bag: plain items"
gx.start_menu("OBJET")
assert gx.until_called(LIST, None)
gx.list_select(0)                                  # BICYCLE: no box
gx.tick(12)
base = bottom()
check("no box on a plain item", "TYPE/" not in "".join(base), base[1])
gx.list_select(gx.bag_index("TM_CASE"))
gx.tick(12)
check("no box on the TM CASE", bottom() == base)
gx.press("b", after=30)
gx.settle()

gx.caption = "TM case: TMs and HMs"
gx.open_tm_case()
gx.list_select(len(CASE_TMS))                      # CANCEL: the tiles saved under the list
gx.tick(12)
base = bottom()
check("CANCEL: no box", "TYPE/" not in "".join(base), base[1])
for item, move in CASE_TMS:
    gx.list_select(case_index[item])
    check_box("TM case", move)
    row = 4 + 2 * gx.r8("wCurrentMenuItem")
    check(f"{item}: nothing under the name", gx.screen_text(6, row + 1, 13).strip() == "",
          repr(gx.screen_text(6, row + 1, 13)))
    gx.snap(f"case_{move.lower()}")
gx.list_select(len(CASE_TMS))
gx.tick(12)
check("CANCEL again: tiles restored", bottom() == base)
gx.list_select(case_index["TM_THUNDER"])
gx.tick(12)
gx.press("b", after=30)                            # case -> bag
gx.press("b", after=30)                            # bag -> START menu
gx.settle()

gx.caption = "TM case: GEN 1 battle rules"
gx.set_bit("wOptions2", C("BIT_GEN1_BATTLE_RULES"), True)
gx.open_tm_case()
gx.list_select(case_index["TM_RAZOR_WIND"])
check_box("TM case, GEN 1 rules", "RAZOR_WIND", modern=False)
gx.snap("case_gen1_razor_wind")
gx.press("b", after=30)
gx.press("b", after=30)
gx.settle()
gx.set_bit("wOptions2", C("BIT_GEN1_BATTLE_RULES"), False)

# ---------------------------------------------------------------- bag, battle
gx.caption = "Bag in battle"
old_tm = gx.give_item("POTION")                    # (Lot 15d: no machine can be in a bag: the battle bag lists items only, with no move box)
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.w8("wCurEnemyLevel", 5)
gx.w8("wCurOpponent", C("RATTATA"))
assert gx.battle_menu()
gx.caption = "FIGHT menu: rounded accuracy"
FIGHT = [("THUNDER", "S110  70%"),                 # 70 % (stored 178: 69.8 %)
         ("GROWL", "-    100%"),                   # status: no power after the "-"
         ("SEISMIC_TOSS", "P--- 100%"),            # fixed damage
         ("NIGHT_SHADE", "S--- 100%")]             # no power in the data, but damage
for i, (move, _) in enumerate(FIGHT):
    gx.w8("wBattleMonMoves", C(move), i)
    gx.w8("wBattleMonPP", 10, i)
gx.press("a")                                      # FIGHT
gx.until_called(MENU, None, max_frames=600)
gx.tick(20)
for i, (move, row) in enumerate(FIGHT):
    if i:
        gx.press("down", after=20)
    check(f"battle move box: {move}", gx.screen_text(1, 10, 9) == row, repr(gx.screen_text(1, 10, 9)))
    gx.snap(f"fight_{move.lower()}")
gx.press("b")
assert gx.battle_menu()
gx.caption = "Bag in battle"
base = [r.replace("▶", " ") for r in bottom()]
gx.press("down", after=10)                         # ITEM
lists = gx.hits[LIST]
gx.press("a")
gx.until(lambda: gx.hits[LIST] > lists, None, max_frames=600)
gx.tick(20)
gx.list_select(old_tm)
gx.tick(10)
check("battle bag: an item has no move box (machines are in the case, not the bag)", "TYPE/" not in "".join(bottom()), bottom())
gx.snap("battle_bag")
gx.press("b")
gx.until_called(MENU, None, max_frames=600)
gx.tick(20)
after = [r.replace("▶", " ") for r in bottom()]
check("battle menu back intact (cursor aside)", after == base, after)
gx.run_away()
gx.settle()

# ---------------------------------------------------------------- TM shop
gx.caption = "Celadon 2F TM shop"
for i, b in enumerate((0x05, 0x00, 0x00)):
    gx.w8("wPlayerMoney", b, i)                    # ¥50000
gx.fly_to("CELADON_CITY")
gx.walk_to(8, 13)
gx.wait_ready(extra=30)
gx.walk_to(12, 1)
gx.wait_ready(extra=30)
gx.walk_to(6, 4)
gx.press("up")
gx.press("a", after=20)
gx.until_called(MENU, max_frames=600)              # BUY / SELL / QUIT
gx.press("a")
gx.until_called(LIST)
gx.tick(20)
mart = (gx.r8("wListPointer") | gx.r8("wListPointer", 1) << 8)
shop = [gx.mem(mart + 1 + i) for i in range(gx.mem(mart))]
for i in range(3):
    gx.list_select(i)
    gx.tick(12)
    name = gx.screen_text(1, 13, 18).rstrip()
    move = next(m for m, n in NAME.items() if n == name)
    check_box("shop", move)
    gx.snap(f"shop_{i}")
gx.list_select(len(shop))                          # CANCEL
gx.tick(12)
check("shop CANCEL: 'Prends ton temps.' back", gx.screen_text(1, 14, 17) == "Prends ton temps.", bottom()[2])
gx.snap("shop_cancel")
gx.press("b")
gx.until_called(MENU, None, max_frames=600)
gx.tick(30)
check("shop menu after the list", "TYPE/" not in "".join(bottom()), bottom()[2])
gx.press("b", after=30)
gx.settle(button="b")

# ---------------------------------------------------------------- Move Tutor
gx.caption = "Move Tutor list"
gx.fly_to("SAFFRON_CITY")
gx.walk_to(29, 29)
gx.wait_ready(extra=30)
gx.walk_to(2, 2)
gx.press("up")
gx.press("a", after=30)
assert gx.until_called("DisplayTwoOptionMenu")
gx.press("a")                                      # YES
assert gx.until_called(LIST, None)
gx.tick(20)
tutor = (gx.r8("wListPointer") | gx.r8("wListPointer", 1) << 8)
count = gx.mem(tutor)
for i in (0, 1, count - 1):
    gx.list_select(i)
    gx.tick(12)
    move = consts[gx.mem(tutor + 1 + i)]
    check_box("tutor", move)
    gx.snap(f"tutor_{move.lower()}")
gx.list_select(count)                              # CANCEL
gx.tick(12)
check("tutor CANCEL: question back", gx.screen_text(1, 14, 15) == "Quelle attaque?", bottom()[2])
gx.press("b", after=30)
gx.settle(button="b")

gx.close()
print("video:", gx.video_path)
print("ALL OK" if ok else "FAILURES")
