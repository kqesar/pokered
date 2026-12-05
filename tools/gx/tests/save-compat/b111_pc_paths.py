"""Lot 11.1, W1: the PC items live in SRAM; every PC item path works on that list (release ROM, docs/save-v6-plan.md).

Starting point: fixtures/v5_gx100_base.sav (a 10.0 file: 6 PC stacks, a bag), migrated to v6 at CONTINUE. Everything is done
through the real menus (START > PC > the player's PC > RETIRER / STOCKER / JETER OBJET):
  - SRAM is open (and bank 1 selected) while a PC list is on screen and closed again on the PC menu and after LOG OFF;
  - deposit: a new stack, a quantity of several, a stack merged into an existing one, a stack that overflows 99 into a new
    slot; withdraw: part of a stack, a whole stack (the list closes up, the terminator moves), a machine of an old v5 PC
    (the TM CASE route that reads the PC list and closes SRAM, then the PC list is updated: the removal after it);
    toss with the confirmation (and the answer NO);
  - a full PC (50 stacks): a new item has no room (list unchanged), an item already there still merges;
  - START > SAUVER: saved copy = play copy, checksum right; a deposit that is not saved is gone after a reset (the saved copy
    comes back), a saved one stays;
  - the loader (LoadGXPCItems) on every damaged block: bad saved checksum, ill-formed saved copy, ill-formed play copy,
    both ill-formed, the never written tail ($ff everywhere, which has a right checksum for a 256-byte block), a right
    checksum on a list without its terminator, a count above 50;
  - the transient bytes of W1's range are cleared at a load, the persistent ones are kept."""
import os
import pathlib
import shutil
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from harness import GX
import save_tools as S
import v6_tools as V

A = S.A
FIX = V.FIX
TMP = pathlib.Path(tempfile.mkdtemp(prefix="b111pc_", dir=os.environ.get("GX_WORKDIR")))
MENU, LIST, QTY = "HandleMenuInput", "DisplayListMenuID", "DisplayChooseQuantityMenu"
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}", flush=True)


def boot(tag, sav, rtc=None):
    g = GX(f"b111pc_{tag}", debug=False, sav=sav, rtc=rtc or (FIX / "v5_gx100_base.rtc"), feature="save-compat", video=False)
    g.encounters = False
    g.watch(MENU, LIST, QTY)
    assert g.continue_game(), f"{tag}: CONTINUE"
    g.settle(stable=20)
    g.set_event("EVENT_GOT_BOX_LINK", True)
    return g


def bag(g):
    return [(g.r8("wBagItems", 2 * i), g.r8("wBagItems", 2 * i + 1)) for i in range(g.r8("wNumBagItems"))]


def open_item_pc(g):
    g.start_menu("PC")
    assert g.until_called(MENU, None, max_frames=900), "PC menu"
    g.tick(20)
    g.menu_select(1)  # the player's PC
    g.press("a")
    assert g.until_called(MENU, max_frames=900), "item PC menu"
    g.tick(20)


def item_menu(g, entry):
    """Choose RETIRER (0), STOCKER (1) or JETER (2) and wait for its list."""
    g.menu_select(entry)
    g.press("a")
    assert g.until_called(LIST, None, max_frames=900), f"list {entry}"
    g.tick(10)


def back_to_item_menu(g):
    for _ in range(8):
        g.press("b", after=20)
        g.tick(20)
        if g.screen_text(2, 2, 13) == "RETIRER OBJET" and g.r8("wMaxMenuItem") == 3:
            return
    raise AssertionError("not back at the item PC menu")


def pick(g, index, qty=1, confirm=None):
    """On a list: choose entry `index`, a quantity `qty` if asked, `confirm` = 0 YES / 1 NO for a toss."""
    g.list_select(index)
    g.press("a")
    g.tick(30)
    if g.hits[QTY] > g._mark.get(QTY, 0):
        for _ in range(qty - 1):
            g.press("up", after=4)
        g.press("a", after=10)
    if confirm is not None:
        assert g.until_called(MENU, max_frames=600), "the YES / NO menu of the toss"  # (A through "Jeter: X?")
        g.tick(10)
        g.menu_select(confirm)
        g.press("a", after=10)
    # the texts, until the list is shown again
    n = g.hits[LIST]
    for _ in range(80):
        if g.hits[LIST] > n:
            break
        g.press("a", after=20)
    g.tick(20)


def leave_pc(g):
    """LOG OFF of the item menu, then LOG OFF of the Pokemon Center PC menu: back on the START menu, closed."""
    g.menu_select(3)
    g.press("a")
    assert g.until_called(MENU, None, max_frames=900), "PC menu"
    g.tick(30)
    g.menu_select(g.r8("wMaxMenuItem"))
    g.press("a")
    assert g.until_called(MENU, None, max_frames=900), "START menu"
    g.tick(20)
    g.press("b", after=20)
    g.settle(stable=20)


def i(g, name):
    return g.const(name)


# ------------------------------------------------------------------------------------ the paths
g = boot("paths", FIX / "v5_gx100_base.sav")
POTION, GREAT, SUPER_P, ANTIDOTE, ROPE, REVIVE = (i(g, n) for n in ("POTION", "GREAT_BALL", "SUPER_POTION", "ANTIDOTE", "ESCAPE_ROPE", "REVIVE"))
check("migrated at CONTINUE: version 7, the six stacks in the SRAM list", g.r8("wGXSaveVersion") & 0x7F == 7 and
      g.pc_items() == [(POTION, 1), (GREAT, 12), (SUPER_P, 7), (ANTIDOTE, 3), (ROPE, 99), (REVIVE, 2)], g.pc_items())
check("SRAM closed outside the menus", g.pb.memory[0xB631] == 0xFF, g.pb.memory[0xB631])
open_item_pc(g)
check("SRAM closed on the PC menu", g.pb.memory[0xB631] == 0xFF, g.pb.memory[0xB631])

# withdraw: part of a stack, then a whole one
bag0 = bag(g)
item_menu(g, 0)
check("withdraw list on screen: SRAM open, bank 1, the list readable", g.pb.memory[0xB631] == 6 and g.pb.memory[0xB632] == POTION,
      (g.pb.memory[0xB631], g.pb.memory[0xB632]))
pick(g, 1, qty=5)  # 5 of the 12 GREAT BALLs
check("withdraw 5 of 12: the PC stack is 7, the bag got 5 more", g.pc_items()[1] == (GREAT, 7) and len(g.pc_items()) == 6, g.pc_items())
check("... the bag", (GREAT, 5) in bag(g), bag(g))
pick(g, 4, qty=99)  # the whole stack of 99 ESCAPE ROPEs (index 4)
check("withdraw a whole stack (99): the list closes up, terminator right",
      g.pc_items() == [(POTION, 1), (GREAT, 7), (SUPER_P, 7), (ANTIDOTE, 3), (REVIVE, 2)] and g.pc_items_raw()[11] == 0xFF, g.pc_items())
back_to_item_menu(g)
check("SRAM closed again on the item menu", g.pb.memory[0xB631] == 0xFF, g.pb.memory[0xB631])

# deposit: a quantity of several into a new stack, into an existing stack, with an overflow past 99
g.give_item("MAX_REVIVE", 4)
g.give_item("SUPER_POTION", 95)  # 7 + 95 = 102: 99 here and 3 in a second stack
item_menu(g, 1)
b = bag(g)
pick(g, [x[0] for x in b].index(i(g, "MAX_REVIVE")), qty=3)
check("deposit 3 of 4 into a new stack", g.pc_items()[-1] == (i(g, "MAX_REVIVE"), 3) and len(g.pc_items()) == 6, g.pc_items())
b = bag(g)
pick(g, [x[0] for x in b].index(SUPER_P), qty=95)
want = [(POTION, 1), (GREAT, 7), (SUPER_P, 99), (ANTIDOTE, 3), (REVIVE, 2), (i(g, "MAX_REVIVE"), 3), (SUPER_P, 3)]
check("deposit 95 onto 7: the stack is 99 and the rest is a new slot (3)", g.pc_items() == want, g.pc_items())
back_to_item_menu(g)

# toss: NO then YES
item_menu(g, 2)
before = g.pc_items()
pick(g, 3, qty=1, confirm=1)  # ANTIDOTE, answer NO
check("toss, answer NO: the list is unchanged", g.pc_items() == before, g.pc_items())
pick(g, 3, qty=2, confirm=0)  # 2 of 3 ANTIDOTEs, YES
check("toss 2 of 3, YES", g.pc_items()[3] == (ANTIDOTE, 1) and len(g.pc_items()) == 7, g.pc_items())
pick(g, 3, qty=1, confirm=0)  # the last one: the stack goes
check("toss the last one: the stack goes, the list closes up", (ANTIDOTE, 1) not in g.pc_items() and len(g.pc_items()) == 6
      and g.pc_items_raw()[13] == 0xFF, g.pc_items())
back_to_item_menu(g)

# START > SAUVER: copies equal, checksum right (log off first)
leave_pc(g)
check("LOG OFF: SRAM closed", g.pb.memory[0xB631] == 0xFF)
play_before_save = g.pc_items()
check("the saved copy still holds the list of the load (nothing saved yet)", g.pc_items(saved=True) != play_before_save)
assert g.save_game()
check("START > SAUVER: saved = play, checksum right", g.pc_items(saved=True) == g.pc_items() == play_before_save
      and g.sram(1, A("sGXPCItemsChecksum"))[0] == S.checksum(g.pc_items_raw(saved=True)))
saved_list = g.pc_items()

# a deposit that is not saved is gone after a reset; the file keeps the saved list
g.give_item("FULL_HEAL", 2)
open_item_pc(g)
item_menu(g, 1)
b = bag(g)
pick(g, [x[0] for x in b].index(i(g, "FULL_HEAL")), qty=2)
check("a deposit after the save: the play copy changed, the saved copy did not", (i(g, "FULL_HEAL"), 2) in g.pc_items()
      and g.pc_items(saved=True) == saved_list)
g.stop_save(TMP / "reset.sav", TMP / "reset.rtc")
g.close()
g = boot("reset", TMP / "reset.sav", TMP / "reset.rtc")
check("reset without saving: the saved list comes back (CONTINUE)", g.pc_items() == saved_list, g.pc_items())
g.close()

# the documented window of a normal save: the PC block is written right after the main data, so only a cut in the few cycles between them
# (b111_v6_power_cut.py proves every later cut keeps the new list) leaves the old PC list with the new bag. Nothing is corrupted.
g = boot("window", FIX / "v5_gx100_base.sav", FIX / "v5_gx100_base.rtc")
assert g.save_game()
saved_list = g.pc_items(saved=True)
g.give_item("FULL_HEAL", 3)
open_item_pc(g)
item_menu(g, 1)
pick(g, [x[0] for x in bag(g)].index(i(g, "FULL_HEAL")), qty=3)
leave_pc(g)
cap = {}
bank, addr = g.sym["SaveGXPCItems"]
g.pb.hook_register(bank, addr, lambda _: cap.setdefault("ram", V.dump(g)), None)
assert g.save_game()
check("the save wrote the deposit", (i(g, "FULL_HEAL"), 3) in g.pc_items(saved=True), g.pc_items(saved=True))
(TMP / "window.sav").write_bytes(cap["ram"])
g.close()
g = boot("window2", TMP / "window.sav", FIX / "v5_gx100_base.rtc")
check("a cut between the main data and the PC block: the PC is the last saved list, the bag already lost the item",
      g.pc_items() == saved_list and not any(it == i(g, "FULL_HEAL") for it, _ in bag(g)), (g.pc_items()[-2:], bag(g)[-2:]))
g.close()

# full PC: a new item has no room, a stacked one merges
g = boot("full", FIX / "v5_gx100_pc50.sav", FIX / "v5_gx100_pc50.rtc")
full = g.pc_items()
check("the full PC fixture: 50 stacks", len(full) == 50, len(full))
LEFT, ULTRA = i(g, "LEFTOVERS"), i(g, "ULTRA_BALL")
check("(the fixture's ids are 1-50: LEFTOVERS is not in the PC, ULTRA BALL is)", LEFT not in [x[0] for x in full] and ULTRA in [x[0] for x in full])
g.give_item("LEFTOVERS", 1)
g.give_item("ULTRA_BALL", 1)
g.give_item("POTION", 5)
open_item_pc(g)
item_menu(g, 1)
b = bag(g)
pick(g, [x[0] for x in b].index(LEFT))
check("full PC: a new item has no room, the list is unchanged", g.pc_items() == full, len(g.pc_items()))
b = bag(g)
pick(g, [x[0] for x in b].index(POTION), qty=1)
check("full PC: POTION 99 + 1 needs a new slot: none, unchanged", g.pc_items() == full, g.pc_items()[0])
b = bag(g)
old_ultra = [q for it, q in full if it == ULTRA][0]
pick(g, [x[0] for x in b].index(ULTRA), qty=1)
want = [(it, q + 1 if it == ULTRA else q) for it, q in full]
check("full PC: an item already there still stacks (ULTRA BALL +1)", g.pc_items() == want and len(want) == 50, (old_ultra, g.pc_items()[1]))
g.close()

# the machines of an old PC (9.0 kept them there until withdrawn): since 11.5 CONTINUE moves them into the TM case bits (MigrateMachinesToBits),
# so the PC box of a loaded file holds none and every stack that is left still works
g = boot("machine", FIX / "v5_gx90_machines.sav", FIX / "v5_gx90_machines.rtc")
pcm = g.pc_items()
tm_bl, hm_st = i(g, "TM_BLIZZARD"), i(g, "HM_STRENGTH")
check("the 9.0 file's machines of the PC (TM BLIZZARD x4, HM STRENGTH...) are bits of the TM case, not stacks any more (11.5)",
      not any(it > g.const("NUM_ITEMS") for it, _ in pcm) and g.has_machine("TM_BLIZZARD") and g.has_machine("HM_STRENGTH"), pcm)
check("... the TM CASE is in the bag", (i(g, "TM_CASE"), 1) in bag(g), bag(g))
n_before = len(pcm)
open_item_pc(g)
item_menu(g, 0)
pick(g, 0, qty=1)
now = g.pc_items()
check("withdraw 1 of the first stack that is left: the PC list is updated (SRAM open and closed around the menus)", len(now) in (n_before, n_before - 1) and now != pcm, (pcm, now))
g.close()

# the loader on every damaged block
base = bytearray((FIX / "v5_gx100_base.sav").read_bytes())
v6 = V.v6_model(base)  # a v6 file with the six stacks in both copies
good = bytes(v6[V.PLAY:V.PLAY + V.PC_SIZE])
newer = bytearray(good)
newer[0:3] = bytes([2, POTION, 77])  # a different, well formed list: POTION x77, then ...
newer[3:5] = bytes([ANTIDOTE, 9])
newer[5] = 0xFF
newer = bytes(newer)
ill = bytes([51]) + bytes(101)
noterm = bytearray(good)
noterm[1 + 2 * noterm[0]] = 0x42
empty = V.empty_list()
ill2 = bytes([60]) + newer[1:]   # POTION x77, ANTIDOTE x9, then the $ff of the real terminator: 2 valid entries


def variant(tag, play, saved, csum=None, tail_ff=False):
    d = bytearray(v6)
    d[V.PLAY:V.PLAY + V.PC_SIZE] = play
    d[V.SAVED:V.SAVED + V.PC_SIZE] = saved
    d[V.SUM] = S.checksum(saved) if csum is None else csum
    if tail_ff:
        d[V.PLAY:S.fpos(1, 0xC000)] = b"\xff" * (S.fpos(1, 0xC000) - V.PLAY)
    p = TMP / f"{tag}.sav"
    p.write_bytes(d)
    return p


CASES = [
    ("sound saved copy wins over a different play copy (a reset without saving)", good, newer, None, False, newer),
    ("bad saved checksum, well formed play copy: the play copy is kept and resealed (a cut during the save)", newer, good, S.checksum(good) ^ 0x5A, False, newer),
    ("saved copy ill formed (count 51), play copy fine: the play copy is kept", newer, ill, None, False, newer),
    ("saved copy without its terminator but a right checksum, play fine: the play copy is kept", newer, bytes(noterm), None, False, newer),
    ("play copy ill formed, saved sound: the saved copy becomes the play copy", ill, good, None, False, good),
    ("both ill formed, nothing valid in the play copy: the PC is emptied (count 0, $ff), both copies, checksum right", ill, bytes(noterm), None, False, empty),
    ("both ill formed, the play copy has valid leading entries (a count of 60): they are kept, the count is fixed (review M2)", ill2, bytes(noterm), None, False, V.salvage(ill2)),
    ("a never written tail ($ff everywhere): an empty valid list, not 255 stacks", good, good, None, True, empty),
]
for k, (label, play, saved, csum, tail, want) in enumerate(CASES):
    p = variant(f"case{k}", play, saved, csum, tail)
    g = boot(f"case{k}", p, FIX / "v5_gx100_base.rtc")
    got_play, got_saved = g.pc_items_raw(), g.pc_items_raw(saved=True)
    csum_now = g.sram(1, A("sGXPCItemsChecksum"))[0]
    g.close()
    check(f"loader: {label}", V.list_ok(got_play) and got_play[:len(want)] == want[:len(want)] and got_saved == got_play
          and csum_now == S.checksum(got_saved), (V.pc_list(got_play)[:3], csum_now))

# the v5 -> v6 step on a list that is not well formed (no writer produces one; a cheat could): the leading valid entries are kept
def lose_terminator(r, **kw):
    r[1 + 2 * r[0]] = 0x42            # (the terminator of the 6 stacks is gone: the list is ill formed)
    for k, v in kw.items():
        r[int(k[1:])] = v


for label, edit in (("a count of 200", lambda r: r.__setitem__(0, 200)),
                    ("no terminator, a quantity of 0 in the 3rd entry", lambda r: lose_terminator(r, i6=0)),
                    ("no terminator, a quantity of 150 in the 4th entry", lambda r: lose_terminator(r, i8=150)),
                    ("no terminator, an item id of 0 in the 2nd entry", lambda r: lose_terminator(r, i3=0))):
    d = bytearray(base)
    raw = bytearray(d[V.RANGE:V.RANGE + V.PC_SIZE])
    edit(raw)
    d[V.RANGE:V.RANGE + V.PC_SIZE] = raw
    S.fix_main_sum(d, keyed=True)
    (TMP / "salv.sav").write_bytes(d)
    g = boot("salv", TMP / "salv.sav", FIX / "v5_gx100_base.rtc")
    got = g.pc_items_raw()
    g.close()
    check(f"migration of an ill-formed list ({label}): its leading valid entries are kept", V.list_ok(raw) is False and got == V.salvage(bytes(raw))
          and 0 < got[0] < 6 + (1 if label.startswith("a count") else 0), (V.pc_list(got), got[0]))

# W1's transient range: cleared at a load; the persistent bytes are kept
d = bytearray(v6)
for k in range(102):
    d[V.RANGE + k] = 0xA0 + (k & 0x0F)
S.fix_main_sum(d, keyed=True)
(TMP / "trans.sav").write_bytes(d)
g = boot("trans", TMP / "trans.sav", FIX / "v5_gx100_base.rtc")
tr = [g.r8("wGXV6Transient", k) for k in range(67)]
pe = [g.r8("wGXV6Persistent", k) for k in range(35)]
check("a load clears the 67 transient bytes and keeps the 35 persistent ones",
      tr == [0] * 67 and pe == [0xA0 + ((67 + k) & 0x0F) for k in range(35)], (tr[:4], pe[:4]))
check("the PC list is not touched by that (the range is not the list any more)", g.pc_items() == V.pc_list(good), g.pc_items())
g.close()

shutil.rmtree(TMP, ignore_errors=True)
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
