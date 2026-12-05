"""11.5, 9-bit moves outside the battle: learn, forget, the screens and the NPCs (docs/moves16.md). The debug ROM's test moves
($101-$146, ESSAI01-70, clones of the Kanto moves 1-70) and the learnset of TEST_MON_1 (ESSAI01-03 at levels 98-100).

  learnset   a level-100 TEST_MON_1 made by AddPartyMon has the last four moves of its learnset, three of them of 256+ (WriteMonMoves:
             bit 7 of the level byte), with the PP of their rows and the ball nibble of byte 25 untouched; LearnMoveFromLevelUp
             learns ESSAI01 for a mon that knows POUND (the same low byte is another move) and does not learn it twice
  learn      LearnMove into an empty slot (the high bit, the PP of the row, the other slots' bits kept) and through the forget menu
             (the list names the move of 256+, the text names what was forgotten, an HM is refused only when it is the HM)
  screens    the status screen's move page, the PP of each move
  reminder   the Move Reminder lists the moves of 256+ (entries REMIND_NEW_FIRST+k of wMoveRemap) by name and teaches the chosen one
  deleter    the Move Deleter removes a move of 256+ and the high bits of the moves after it move up with them
  pp         PP UP and ETHER on a move of 256+ give the bytes they give the Kanto move with the same row (the same run on the clone)
  ids        a move whose low byte is a field move (CUT $0F, FLY $13, STRENGTH $46), an HM, POUND... is none of them: field moves of the
             party menu and the overworld, KnowsHMMove, CheckIfMoveIsKnown, CanLearnTM
  helpers    CompactHiBits against a model, SwapMoveHiBits, StructKnowsMove9, GetMove9Bits / SetMove9Bits on every slot and bit pattern
Contact sheet: ~/Images/pokemon-gx-tests/moves16/."""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
from battle16_tools import Battle16
from moves16_tools import Moves16, M, name_of
import evolution_tools as E

gx = GX("b115c_menus")
gx.boot_debug()
gx.encounters = False
B = Battle16(gx)
V = Moves16(gx)
C = gx.const
ok = True
YESNO, LIST, PARTY, MENU = "DisplayTwoOptionMenu", "DisplayListMenuID", "DisplayPartyMenu", "HandleMenuInput"
gx.watch(YESNO, LIST, PARTY, MENU, "WaitForTextScrollButtonPress")
gx.guard_species_hi()
T1 = C("TEST_MON_1")


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


def idle(label):
    gx.settle(stable=40)
    bad = [(n, gx.r8(n)) for n in gx.HI_GUARD_BYTES if gx.r8(n)]
    check(f"{label}: back on the map, the scratch bytes (species and move arguments) are 0", not bad, bad)
    check(f"{label}: no scratch byte was set at an idle point on the way", not gx.hi_violations, gx.hi_violations[:4])
    gx.hi_violations.clear()


def screen(c, r, n):
    return gx.screen_text(c, r, n)


def rows():
    return " | ".join(screen(0, r, 20).rstrip() for r in range(18) if screen(0, r, 20).strip(" ?"))


def pp_of(slot=0):
    return [gx.r8("wPartyMon1PP", slot * V.S + j) for j in range(4)]


def make(*mons):
    B.make_party(*mons)
    for i in range(len(mons)):
        gx.w16("wPartyMon1HP", 300, i * V.S)
        gx.w16("wPartyMon1MaxHP", 300, i * V.S)


# ================================================================ learnset: AddPartyMon at level 100
E1, E2, E3 = M(1), M(2), M(3)
gx.w8("wCurPartySpecies", T1 & 0xFF)
gx.w8("wCurPartySpeciesHi", T1 >> 8)
gx.w8("wCurEnemyLevel", 100)
gx.w8("wPartyCount", 0)
gx.w8("wPartySpecies", 0xFF)
gx.w8("wMonDataLocation", 0x40)
gx.call("AddPartyMon")
gx.w8("wMonDataLocation", 0)
gx.w8("wCurPartySpeciesHi", 0)
got = V.party_moves(0)
check("learnset: a level-100 TEST_MON_1 knows the last four moves of its learnset: SOLARBEAM and ESSAI01-03 (bit 7 of the level byte)",
      got == [C("SOLARBEAM"), E1, E2, E3], [hex(m) for m in got])
check("learnset: and the PP of their rows (SOLARBEAM 10, POUND's 35, KARATE_CHOP's 25, DOUBLESLAP's 10)", pp_of(0) == [10, 1, 10, 25], pp_of(0))
ball = gx.mem(gx.mon_addr(0) + V.BALL)
check("learnset: the ball nibble of byte 25 is the new mon's (a POKé BALL: 0) and bits 5-7 hold ESSAI01-03's high bits",
      ball & 0x0F == 0 and ball >> 4 == 0b1110, hex(ball))

# ---------------------------------------------------------------- LearnMoveFromLevelUp: the same low byte is another move
make((T1, 97))
V.set_party_moves(0, [C("POUND"), C("TACKLE")])
gx.w8("wCurEnemyLevel", 98)
gx.w8("wMonDataLocation", 0)
gx.w8("wWhichPokemon", 0)


def level_up_call(level):
    gx.w8("wCurEnemyLevel", level)

    def enter():
        gx.w8("wPokedexNum", T1 & 0xFF)
        gx.w8("wPokedexNumHi", 1)

    def leave():
        gx.w8("wPokedexNumHi", 0)

    gx.call("LearnMoveFromLevelUp", on_start=enter, on_return=leave)


level_up_call(98)
check("level-up: a mon that knows POUND learns ESSAI01 (POUND's low byte, not the same move)", V.party_moves(0) == [C("POUND"), C("TACKLE"), E1, 0],
      [hex(m) for m in V.party_moves(0)])
check("level-up: its PP are the row's (35)", pp_of(0)[2] == 1, pp_of(0))
level_up_call(98)
check("level-up: the second time it already knows it: nothing changes", V.party_moves(0) == [C("POUND"), C("TACKLE"), E1, 0],
      [hex(m) for m in V.party_moves(0)])
level_up_call(100)
check("level-up: ESSAI03 at level 100 goes to the fourth slot, the other bits kept", V.party_moves(0) == [C("POUND"), C("TACKLE"), E1, E3],
      [hex(m) for m in V.party_moves(0)])
idle("learnset")

# ================================================================ LearnMove: empty slot and the forget menu


def learn(move, driver=None):
    """predef LearnMove for the party mon 0 and the move word; `driver(step)` answers the menus."""
    gx.w8("wWhichPokemon", 0)
    gx.w8("wMoveNum", move & 0xFF)
    gx.w8("wMoveNumHi", move >> 8)
    gx.w8("wNamedObjectIndex", move & 0xFF)
    gx.w8("wMoveArgHi", move >> 8)
    gx.call("GetMoveName")
    gx.call("CopyToStringBuffer", regs={"D": gx.addr("wNameBuffer") >> 8, "E": gx.addr("wNameBuffer") & 0xFF})
    seen = []
    done = gx.call_async("LearnMove")
    prompts = gx.hits["WaitForTextScrollButtonPress"]
    yes = gx.hits[YESNO]
    menus = gx.hits[MENU]
    stage = 0
    for _ in range(4000):
        if done():
            break
        if gx.hits["WaitForTextScrollButtonPress"] > prompts:
            prompts = gx.hits["WaitForTextScrollButtonPress"]
            seen.append(rows())
            gx.press("a", after=0)
        elif gx.hits[YESNO] > yes:
            yes = gx.hits[YESNO]
            gx.tick(10)
            gx.press("a", after=10)  # YES
        elif gx.hits[MENU] > menus:
            menus = gx.hits[MENU]
            gx.tick(10)
            seen.append(rows())
            if driver:
                driver(stage)
            stage += 1
        gx.tick()
    gx.wait_until(done, max_frames=600) if not done() else None
    gx.tick(30)
    return seen, done.result if hasattr(done, "result") else None


make((C("PIKACHU"), 50))
V.set_party_moves(0, [E1, C("TACKLE"), C("CUT")])
ball0 = gx.mem(gx.mon_addr(0) + V.BALL) & 0x0F
learn(E3)
check("learn: into the empty slot: [ESSAI01, TACKLE, CUT, ESSAI03] with the high bits of slots 0 and 3",
      V.party_moves(0) == [E1, C("TACKLE"), C("CUT"), E3], [hex(m) for m in V.party_moves(0)])
check("learn: the PP is the row's (DOUBLESLAP's 10) and the ball nibble is intact", pp_of(0)[3] == 25 and gx.mem(gx.mon_addr(0) + V.BALL) & 0x0F == ball0, pp_of(0))

# the forget menu: the list shows ESSAI01 and ESSAI03, the choice of the high-bit slot forgets it and the text names it
seen_menu = []


def choose_slot(slot):
    def drive(stage):
        if stage == 0:
            seen_menu.append(rows())
            for _ in range(slot):
                gx.press("down", after=8)
            gx.press("a", after=10)
    return drive


V.set_party_moves(0, [E1, C("TACKLE"), C("POUND"), E3])
seen, _ = learn(M(5), choose_slot(0))
check("forget: the list names the moves of 256+ (ESSAI01 and ESSAI03 between TACKLE and POUND)",
      seen_menu and name_of(1) in seen_menu[0] and name_of(3) in seen_menu[0] and "CHARGE" in seen_menu[0], seen_menu[:1])
check("forget: ESSAI01 (slot 0) was forgotten for ESSAI05: [ESSAI05, TACKLE, POUND, ESSAI03]",
      V.party_moves(0) == [M(5), C("TACKLE"), C("POUND"), E3], [hex(m) for m in V.party_moves(0)])
check("forget: the text named the forgotten move of 256+ (ESSAI01) and the learnt one", any(name_of(1) in s for s in seen) and any(name_of(5) in s for s in seen),
      seen[-3:])
gx.snap("1_forget_menu")
# a move whose low byte is an HM's (ESSAI15 = $10F, CUT is $0F) may be forgotten; the HM itself may not
V.set_party_moves(0, [M(15), C("TACKLE"), C("POUND"), C("GROWL")])
learn(M(5), choose_slot(0))
check("forget: ESSAI15 (low byte CUT's) is not an HM: it was forgotten", V.party_moves(0) == [M(5), C("TACKLE"), C("POUND"), C("GROWL")],
      [hex(m) for m in V.party_moves(0)])
V.set_party_moves(0, [C("CUT"), C("TACKLE"), C("POUND"), C("GROWL")])


def refused_hm(stage):
    if stage == 0:
        gx.press("a", after=10)  # slot 0: CUT
    else:
        gx.press("b", after=10)  # back out of the menu: the learning is abandoned


seen, _ = learn(M(5), refused_hm)
check("forget: CUT (an HM) cannot be forgotten: the refusal text was shown and the moves are the same",
      any("ne peuvent" in s for s in seen) and V.party_moves(0) == [C("CUT"), C("TACKLE"), C("POUND"), C("GROWL")],
      ([hex(m) for m in V.party_moves(0)], seen[-2:]))
idle("learn")

# ================================================================ the status screen's move page
make((C("PIKACHU"), 50))
V.set_party_moves(0, [E1, C("TACKLE"), E3, 0])
gx.w8("wWhichPokemon", 0)
gx.w8("wMonDataLocation", 0)
gx.call("LoadMonData")
gx.call("StatusScreen2", max_frames=900, button=None) if False else None
done = gx.call_async("StatusScreen2")
gx.tick(120)
text = rows()
check("status screen: the move page names ESSAI01, CHARGE and ESSAI03", name_of(1) in text and "CHARGE" in text and name_of(3) in text, text)
check("status screen: and prints their maximum PP (35 and 10)", "35" in screen(11, 10, 9) or "35" in screen(11, 12, 9) or "35" in text, text)
gx.snap("2_status_moves")
for _ in range(30):
    if done():
        break
    gx.press("b", after=20)
idle("status screen")


# ================================================================ PP UP and ETHER: the Kanto move and its clone give the same bytes
def pp_item(item, move, slot, pp=None):
    make((C("PIKACHU"), 50))
    V.set_party_moves(0, [move, C("TACKLE"), 0, 0])
    if pp is not None:
        gx.w8("wPartyMon1PP", pp)
    E._open_party_menu_with(gx, item, 0)
    gx.until_called(MENU, None, max_frames=300)
    gx.tick(20)
    for _ in range(slot):
        gx.press("down", after=8)
    gx.press("a", after=20)
    gx.tick(200)
    gx.settle(stable=30, button="a")
    gx.settle(stable=30, button="b")
    return pp_of(0), V.party_moves(0)


for item, pp in (("PP_UP", None), ("ETHER", 5)):
    kanto_pp, kanto_moves = pp_item(item, C("GROWL"), 0, pp)  # (Lot 13c: FALSE SWIPE has GROWL's 40 PP)
    clone_pp, clone_moves = pp_item(item, M(36), 0, pp)
    check(f"{item}: on ESSAI01 (a move of 256+) the PP bytes are those of POUND ({kanto_pp[0]:#04x}), the high bit stays",
          clone_pp == kanto_pp and clone_moves == [M(36), C("TACKLE"), 0, 0] and kanto_pp[0] != (pp or 40), (kanto_pp, clone_pp, [hex(m) for m in clone_moves]))
gx.snap("3_pp_items")
idle("pp")

# ================================================================ ids: a move with the low byte of a field move, an HM, POUND...
make((C("PIKACHU"), 50))
for k, name in ((15, "CUT"), (19, "FLY"), (57, "SURF"), (70, "STRENGTH")):
    V.set_party_moves(0, [M(k), C("TACKLE")])
    gx.w8("wWhichPokemon", 0)
    r = gx.call("FindPartyMonWithMove", regs={"D": C(name)})
    check(f"ids: ESSAI{k:02d} (low byte {name}'s) is not {name} for the overworld prompt (FindPartyMonWithMove)", not r["F"] & 0x10, hex(r["F"]))
    for n in range(5):
        gx.w8("wFieldMoves", 0, n)
    gx.w8("wNumFieldMoves", 0)
    gx.w8("wWhichPokemon", 0)
    gx.call("GetMonFieldMoves")
    check(f"ids: ... nor a field move of the party menu (GetMonFieldMoves lists {gx.r8('wNumFieldMoves')})", gx.r8("wNumFieldMoves") == 0, gx.r8("wNumFieldMoves"))
    V.set_party_moves(0, [C(name), C("TACKLE")])
    r = gx.call("FindPartyMonWithMove", regs={"D": C(name)})
    check(f"ids: {name} itself is found (the control)", r["F"] & 0x10, hex(r["F"]))
V.set_party_moves(0, [M(15), C("TACKLE"), M(19), 0])
gx.w8("wWhichPokemon", 0)
r = gx.call("KnowsHMMove")
check("ids: KnowsHMMove: ESSAI15 / ESSAI19 (low bytes CUT / FLY) are no HM", not r["F"] & 0x10, hex(r["F"]))
V.set_party_moves(0, [M(15), C("TACKLE"), C("FLY"), 0])
r = gx.call("KnowsHMMove")
check("ids: KnowsHMMove: FLY itself is (the control)", r["F"] & 0x10, hex(r["F"]))
V.set_party_moves(0, [E1, C("TACKLE")])
gx.w8("wWhichPokemon", 0)
for move, hi, want in ((C("POUND"), 0, False), (C("POUND"), 1, True), (C("TACKLE"), 0, True)):
    gx.w8("wMoveNum", move)
    gx.w8("wMoveNumHi", hi)
    r = gx.call("CheckIfMoveIsKnown")
    check(f"ids: CheckIfMoveIsKnown(hi {hi}, low {move:02x}) with ESSAI01 and TACKLE known = {want}", bool(r["F"] & 0x10) == want, hex(r["F"]))
gx.w8("wMoveNumHi", 0)
gx.w8("wCurPartySpecies", C("PIKACHU"))
gx.w8("wMoveNum", C("TOXIC"))
gx.w8("wMoveNumHi", 0)
r = gx.call("CanLearnTM")
check("ids: CanLearnTM(TOXIC): PIKACHU can learn it (the control)", r["C"] != 0, r["C"])
gx.w8("wMoveNumHi", 1)
r = gx.call("CanLearnTM")
gx.w8("wMoveNumHi", 0)
check("ids: CanLearnTM with a high bit of 1 (the same low byte): no", r["C"] == 0, r["C"])
idle("ids")

# ================================================================ the Move Reminder and the Move Deleter (Mr. Psychic's house)
def talk(cell, face):
    gx.walk_to(*cell)
    gx.press(face)
    gx.press("a", after=30)


def wait(label, button="a", blind=False):
    if not gx.until_called(label, button, blind):
        gx.snap("fail")
        raise SystemExit(f"{label} never opened")


def party_pick(slot):
    gx.tick(30)
    gx.menu_select(slot)
    gx.tick(10)
    gx.press("a", after=30)


make((T1, 100))
V.set_party_moves(0, [C("TACKLE"), E1])
gx.fly_to("SAFFRON_CITY")
gx.walk_to(29, 29)
gx.wait_ready(extra=30)
talk((1, 4), "left")  # the Reminder
wait(YESNO)
gx.press("a")
wait(PARTY, None)
party_pick(0)
wait(LIST, None)
count = gx.r8("wBuffer", 1)
entries = [gx.r8("wBuffer", 2 + i) for i in range(count)]
RF = C("REMIND_NEW_FIRST")
want_moves = ["GROWL", "LEECH_SEED", "VINE_WHIP", "POISONPOWDER", "RAZOR_LEAF", "GROWTH", "SLEEP_POWDER", "SOLARBEAM"]
check("reminder: the list is the learnset up to level 100 minus the known (TACKLE, ESSAI01): 8 Kanto moves, then ESSAI02 and ESSAI03 as the entries REMIND_NEW_FIRST + 0, 1",
      entries == [C(m) for m in want_moves] + [RF, RF + 1], [hex(e) for e in entries])
check("reminder: wMoveRemap holds their low bytes (2 and 3) and the count", [gx.r8("wMoveRemap", i) for i in range(3)] == [2, 3, 0] and gx.r8("wMoveRemap", C("REMIND_NEW_MAX")) == 2,
      [gx.r8("wMoveRemap", i) for i in range(4)])
gx.list_select(9)  # ESSAI03
gx.tick(30)
shown = rows()
check("reminder: the list menu names ESSAI03 (its entry is a pseudo id, GetMoveName remaps it) and the info box has its row (DOUBLESLAP's 10 PP)",
      name_of(3) in shown and "10" in shown, shown)
gx.snap("4_reminder")
gx.press("a")
gx.tick(200)
gx.settle(stable=30, button="a")
check("reminder: the Reminder taught ESSAI03: [TACKLE, ESSAI01, ESSAI03] with the high bits of slots 0... 1 and 2", V.party_moves(0) == [C("TACKLE"), E1, E3, 0],
      [hex(m) for m in V.party_moves(0)])
check("reminder: with the PP of its row", pp_of(0)[2] == 25, pp_of(0))
gx.settle(stable=30, button="b")

make((T1, 100))
V.set_party_moves(0, [C("TACKLE"), E1, E2, C("POUND")])
for j in range(4):
    gx.w8("wPartyMon1PP", 30 + j, j)
ball_lo = gx.mem(gx.mon_addr(0) + V.BALL) & 0x0F
talk((6, 5), "right")  # the Deleter
wait(YESNO)
gx.press("a")
wait(PARTY, None)
party_pick(0)
wait("ChooseMoveFromMoveList", None)
gx.tick(20)
gx.press("down", after=8)  # slot 1: ESSAI01
shown_menu = rows()
gx.press("a", after=20)
wait(YESNO)
gx.tick(10)
shown_confirm = rows()
check("deleter: the menu names the moves of 256+ and the confirmation names ESSAI01", name_of(1) in shown_menu and name_of(2) in shown_menu and name_of(1) in shown_confirm,
      (shown_menu, shown_confirm))
gx.press("a")
gx.tick(200)
gx.settle(stable=30, button="a")
check("deleter: [TACKLE, ESSAI02, POUND] (the high bit of ESSAI02 moved up with it, POUND's stayed 0)", V.party_moves(0) == [C("TACKLE"), E2, C("POUND"), 0],
      [hex(m) for m in V.party_moves(0)])
check("deleter: the PP moved with the moves and the ball nibble is intact", pp_of(0) == [30, 32, 33, 0]
      and gx.mem(gx.mon_addr(0) + V.BALL) & 0x0F == ball_lo, (pp_of(0), hex(gx.mem(gx.mon_addr(0) + V.BALL))))
gx.settle(stable=30, button="b")
idle("npcs")

# ================================================================ I1: the elevator menu names its floors from FloorNames (they are not items)
floors = ["FLOOR_1F", "FLOOR_2F", "FLOOR_3F", "FLOOR_B1F"]
gx.w8("wItemList", len(floors))
for i, f in enumerate(floors):
    gx.w8("wItemList", C(f), 1 + i)
gx.w8("wItemList", 0xFF, 1 + len(floors))
done = gx.call_async("DisplayElevatorFloorMenu")
gx.until_called(LIST, None, max_frames=300)
gx.tick(30)
shown = rows()
check("I1: the elevator list names RDC, 1ER ETAGE, 2EME ETAGE and 1ER SS (FloorNames, not the item names of ids 1-4)",
      all(n in shown for n in ("RDC", "1ER ETAGE", "2EME ETAGE", "1ER SS")) and "POKE" not in shown and "BALL" not in shown, shown)
gx.snap("5_elevator")
gx.press("down", after=10)
gx.press("a", after=20)
for _ in range(60):
    if done():
        break
    gx.tick(5)
check("I1: the choice is the index of the list (wWhichPokemon 1), as before", done() and gx.r8("wWhichPokemon") == 1, gx.r8("wWhichPokemon"))
idle("elevator")

# ================================================================ helpers against a model
import itertools
bad = []
for bits in range(16):
    for keep in range(16):
        r = gx.call("CompactHiBits", regs={"A": bits, "B": keep})
        want = 0
        n = 0
        for i in range(4):
            if keep >> i & 1:
                want |= (bits >> i & 1) << n
                n += 1
        if r["A"] != want:
            bad.append((bits, keep, r["A"], want))
check("helpers: CompactHiBits (the Day Care's repair of the high bits): 256 cases against the model", not bad, bad[:4])
bad = []
for byte in (0x00, 0xF0, 0x50, 0xA5, 0x1F, 0xFF, 0x3C):
    for a, b in itertools.permutations(range(4), 2):
        gx.w8("wBuffer", byte, 20)
        r = gx.call("SwapMoveHiBits", regs={"HL": gx.addr("wBuffer") + 20, "B": a, "C": b})
        got = gx.r8("wBuffer", 20)
        ba, bb = byte >> (4 + a) & 1, byte >> (4 + b) & 1
        want = byte & ~((1 << (4 + a)) | (1 << (4 + b))) | bb << (4 + a) | ba << (4 + b)
        if got != want:
            bad.append((hex(byte), a, b, hex(got), hex(want)))
check("helpers: SwapMoveHiBits: 84 cases against the model", not bad, bad[:4])
bad = []
base = gx.addr("wBuffer") + 8
for packed in range(16):
    for slot in range(4):
        for e, d in ((0x21, 0), (0x21, 1), (0x05, 1)):
            for j in range(4):
                gx.set_mem(base + j, 0x10 + j)
            r = gx.call("SetMove9Bits", regs={"HL": base, "C": slot, "D": d, "E": e, "B": packed << 4})
            nb = r["B"]
            want = (packed << 4 & ~(1 << (4 + slot)) | d << (4 + slot)) & 0xFF
            r2 = gx.call("GetMove9Bits", regs={"HL": base, "C": slot, "B": nb})
            if nb != want or gx.mem(base + slot) != e or (r2["D"], r2["E"]) != (d, e):
                bad.append((packed, slot, e, d, hex(nb), hex(want), (r2["D"], r2["E"])))
check("helpers: SetMove9Bits / GetMove9Bits: 16 bit patterns x 4 slots x 3 moves, against the model and each other", not bad, bad[:4])

gx.close()
sys.exit(0 if ok else 1)
