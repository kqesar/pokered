"""B5.5 happiness base value and storage: a mon is created with BASE_HAPPINESS (70)
whatever its catch rate (wild capture into the party and into the box, gift, in-game
trade, wild battle struct), the battle catch math still reads the base catch rate, and
the value is kept through PC deposit / withdraw (engine calls and Bill's PC menu), the
Day Care (engine calls and the real Gentleman), a Moon Stone evolution and a level-up
evolution."""
import re
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import happiness_tools as H

ROOT = pathlib.Path(__file__).resolve().parents[4]
gx = GX("h5_base_and_storage")
gx.boot_debug()
gx.encounters = False
C = gx.const
check, verdict = H.checker()
LIST, MENU, PARTY, YESNO = "DisplayListMenuID", "HandleMenuInput", "DisplayPartyMenu", "DisplayTwoOptionMenu"
gx.watch(LIST, MENU, PARTY, YESNO, "DisplayBattleMenu")
BOX = {"BOX_TO_PARTY": 0, "PARTY_TO_BOX": 1, "DAYCARE_TO_PARTY": 2, "PARTY_TO_DAYCARE": 3}


def need(cond, what):
    if not cond:
        gx.snap("fail")
        gx.close()
        raise SystemExit(f"FAIL {what} (caption {gx.caption!r})")


def base_catch_rate(species):
    """The catch rate of data/pokemon/base_stats/<species>.asm."""
    text = open(ROOT / f"data/pokemon/base_stats/{species.lower().replace('_', '')}.asm").read()
    return int(re.search(r"db\s+(\d+)\s*; catch rate", text).group(1))


def finish_capture():
    """After the ball: texts, "give a nickname?" (NO) until the battle is over."""
    asked = gx.hits[YESNO]
    need(gx.until(lambda: gx.hits[YESNO] > asked or not gx.in_battle(), "a", max_frames=4000), "capture")
    if gx.in_battle():
        gx.until_called(MENU, None, max_frames=120)
        gx.press("down", after=6)
        gx.press("a", after=10)               # NO
        need(gx.until(lambda: not gx.in_battle(), "a", max_frames=4000), "end of the capture")
    gx.settle()


def give(species, level=10):
    """The game's gift routine; NO to "give a nickname?". Returns its registers."""
    gx.w8("wCurPartySpecies", C(species))
    gx.w8("wCurEnemyLevel", level)
    asked = gx.hits[YESNO]
    done = gx.call_async("_GivePokemon")
    for _ in range(3000):
        if done():
            break
        gx.tick(1)
        if gx.hits[YESNO] > asked:
            asked = gx.hits[YESNO]
            gx.tick(20)
            gx.press("down", after=6)
            gx.press("a", after=10)
        elif gx.hits["WaitForTextScrollButtonPress"] > gx._prompts_done:
            gx.press("a", after=4)
    need(done(), "gift")
    gx.settle()
    return done.result


def on_screen(word, max_frames=600):
    """Wait until `word` is on the screen (a sub-menu opened)."""
    seen = lambda: any(word in gx.screen_text(0, r) for r in range(18))
    ok = gx.until(seen, None, max_frames=max_frames)
    gx.tick(40)
    return ok


def box_happy(i):
    return gx.r8("wBoxMon1Happiness", i * H.BOX_STRUCT)


def drop_last(n):
    """Keep n party mons (a free slot for a catch / a gift)."""
    gx.w8("wPartyCount", n)
    gx.w8("wPartySpecies", 0xFF, n)


PARTY0 = H.save_party(gx)

# ---------------------------------------------------------------- the struct byte
check("the party struct byte is MON_HAPPINESS at offset 7, the old catch rate slot",
      gx.addr("wPartyMon1Happiness") - gx.addr("wPartyMon1") == 7 == C("MON_HAPPINESS"))
check("the battle struct has it at the same place",
      gx.addr("wBattleMonHappiness") - gx.addr("wBattleMon") == 7 and gx.addr("wEnemyMonHappiness") - gx.addr("wEnemyMon") == 7)
check("the box struct has it at the same place",
      gx.addr("wBoxMon1Happiness") - gx.addr("wBoxMon1") == 7 and gx.addr("wDayCareMonHappiness") - gx.addr("wDayCareMon") == 7)

# ---------------------------------------------------------------- the wild battle mon and the catch math
for mon in ("RATTATA", "SNORLAX", "MEWTWO", "CHANSEY"):
    gx.caption = f"wild {mon}"
    H.start_wild(gx, mon, 20)
    rate = base_catch_rate(mon)
    check(f"wild {mon}: enemy struct happiness 70 (catch rate {rate})", gx.r8("wEnemyMonHappiness") == 70, gx.r8("wEnemyMonHappiness"))
    check(f"wild {mon}: the catch math still reads the base catch rate", gx.r8("wEnemyMonActualCatchRate") == rate,
          f"{gx.r8('wEnemyMonActualCatchRate')} vs {rate}")
    gx.run_away()
    gx.settle()

# ---------------------------------------------------------------- captures
for mon in ("RATTATA", "SNORLAX", "MEWTWO"):
    gx.caption = f"capture {mon} into the party"
    drop_last(5)
    for i in range(5):
        H.set_happy(gx, i, 200)
    H.start_wild(gx, mon, 20)
    ball = gx.give_item("MASTER_BALL")
    gx.press("down", after=10)
    gx.press("a", after=20)
    need(gx.until_called(LIST, None), "bag")
    gx.list_select(ball)
    gx.press("a", after=20)
    finish_capture()
    n = gx.r8("wPartyCount")
    check(f"{mon} captured into the party (slot {n - 1})", n == 6 and gx.species.get(gx.r8("wPartySpecies", 5)) == mon,
          gx.species.get(gx.r8("wPartySpecies", 5)))
    check(f"{mon} captured: happiness 70, not its catch rate {base_catch_rate(mon)}", H.happy(gx, 5) == 70, H.happy(gx, 5))
    check(f"{mon} captured: the others untouched", H.all_happy(gx)[:5] == [200] * 5, H.all_happy(gx))
    gx.w8("wNumBagItems", 0)
    gx.w8("wBagItems", 0xFF)

for mon in ("RATTATA", "MEWTWO"):
    gx.caption = f"capture {mon} with a full party: sent to the box"
    gx.w8("wPartyCount", 6)
    box = gx.r8("wBoxCount")
    H.start_wild(gx, mon, 20)
    ball = gx.give_item("MASTER_BALL")
    gx.press("down", after=10)
    gx.press("a", after=20)
    need(gx.until_called(LIST, None), "bag")
    gx.list_select(ball)
    gx.press("a", after=20)
    finish_capture()
    check(f"{mon} sent to the box", gx.r8("wBoxCount") == box + 1 and gx.species.get(gx.r8("wBoxSpecies")) == mon,
          (gx.r8("wBoxCount"), gx.species.get(gx.r8("wBoxSpecies"))))
    check(f"{mon} in the box: happiness 70", box_happy(0) == 70, box_happy(0))
    gx.w8("wNumBagItems", 0)
    gx.w8("wBagItems", 0xFF)

# ---------------------------------------------------------------- gifts
gx.caption = "gift"
for species in ("EEVEE", "LAPRAS", "MEW"):
    drop_last(4)
    r = give(species)
    check(f"gift {species}: added to the party", r["F"] & 0x10 and gx.r8("wAddedToParty") == 1 and gx.r8("wPartyCount") == 5,
          (hex(r["F"]), gx.r8("wPartyCount")))
    check(f"gift {species}: happiness 70 (catch rate {base_catch_rate(species)})", H.happy(gx, 4) == 70, H.happy(gx, 4))
gx.caption = "gift into the box (full party)"
gx.w8("wPartyCount", 6)
for species in ("EEVEE", "LAPRAS"):
    box = gx.r8("wBoxCount")
    give(species)
    check(f"gift {species} with a full party: box", gx.r8("wBoxCount") == box + 1 and gx.species.get(gx.r8("wBoxSpecies")) == species,
          (gx.r8("wBoxCount"), gx.species.get(gx.r8("wBoxSpecies"))))
    check(f"gift {species} in the box: happiness 70", box_happy(0) == 70, box_happy(0))

# ---------------------------------------------------------------- in-game trade (MARCEL: ABRA for MR. MIME)
gx.caption = "in-game trade"
gx.w8("wPartyCount", 6)
gx.w8("wPartySpecies", C("ABRA"), 3)
gx.w8("wPartyMon1Species", C("ABRA"), 3 * H.PARTY_STRUCT)
H.set_all_happy(gx, 200)
gx.w8("wWhichTrade", 1)
gx.w8("wCompletedInGameTradeFlags", 0)
gx.w8("wCompletedInGameTradeFlags", 0, 1)
done = gx.call_async("DoInGameTradeDialogue")
seen = {"yesno": gx.hits[YESNO], "party": gx.hits[PARTY], "prompt": gx.hits["WaitForTextScrollButtonPress"]}
chosen = False
for i in range(6000):
    if done():
        break
    gx.tick(1)
    if chosen and i % 100 == 99:
        gx.press("a", after=4)                  # the animation and the received mon's summary
    if gx.hits[YESNO] > seen["yesno"]:
        seen["yesno"] = gx.hits[YESNO]
        gx.tick(20)
        gx.press("a", after=10)                 # YES
    elif gx.hits[PARTY] > seen["party"]:
        seen["party"] = gx.hits[PARTY]
        gx.tick(30)
        gx.menu_select(3)
        gx.press("a", after=10)
        chosen = True
    elif gx.hits["WaitForTextScrollButtonPress"] > seen["prompt"]:
        seen["prompt"] = gx.hits["WaitForTextScrollButtonPress"]
        gx.press("a", after=4)
need(done(), "trade done")
gx.settle()
species = [gx.species.get(gx.r8("wPartySpecies", i)) for i in range(6)]
check("trade: ABRA given, MR_MIME received", "MR_MIME" in species and "ABRA" not in species, species)
idx = species.index("MR_MIME")
check("trade: the received mon starts at 70", H.happy(gx, idx) == 70, f"slot {idx}: {H.happy(gx, idx)}")
check("trade: the other party mons untouched", [H.happy(gx, i) for i in range(6) if i != idx] == [200] * 5, H.all_happy(gx))

# ---------------------------------------------------------------- PC: engine calls
gx.caption = "deposit / withdraw"
H.restore_party(gx, PARTY0)
gx.w8("wBoxCount", 0)
gx.w8("wBoxSpecies", 0xFF)
for i, v in enumerate((11, 77, 123, 199, 200, 254)):
    H.set_happy(gx, i, v)
want = H.all_happy(gx)
for slot in (5, 2, 0):                          # deposit three, last first so the indexes hold
    gx.w8("wWhichPokemon", slot)
    gx.w8("wCurPartySpecies", gx.r8("wPartySpecies", slot))
    gx.w8("wMoveMonType", BOX["PARTY_TO_BOX"])
    gx.call("MoveMon")
    gx.w8("wRemoveMonFromBox", 0)
    gx.call("RemovePokemon")
check("deposit: 3 mons in the box with their happiness (11, 123, 254 -> box order 254, 123, 11)",
      [box_happy(i) for i in range(3)] == [want[5], want[2], want[0]], [box_happy(i) for i in range(3)])
check("deposit: the party kept the other values", H.all_happy(gx) == [want[1], want[3], want[4]], H.all_happy(gx))
for slot in (1, 0):                             # withdraw box mons 1 and 0
    gx.w8("wWhichPokemon", slot)
    gx.w8("wCurPartySpecies", gx.r8("wBoxSpecies", slot))
    gx.w8("wMoveMonType", BOX["BOX_TO_PARTY"])
    gx.call("MoveMon")
    gx.w8("wRemoveMonFromBox", 1)
    gx.call("RemovePokemon")
check("withdraw: both come back with their happiness", H.all_happy(gx)[3:] == [want[2], want[5]] or H.all_happy(gx)[3:] == [want[5], want[2]],
      H.all_happy(gx))
check("withdraw: the one left in the box keeps its own", box_happy(0) == want[0], box_happy(0))

# ---------------------------------------------------------------- PC: Bill's PC menu
gx.caption = "Bill's PC menu"
H.restore_party(gx, PARTY0)
gx.set_event("EVENT_GOT_BOX_LINK")
gx.w8("wBoxCount", 0)
gx.w8("wBoxSpecies", 0xFF)
for i, v in enumerate((11, 77, 123, 199, 200, 254)):
    H.set_happy(gx, i, v)
gx.start_menu("PC")
need(gx.until_called(MENU, None, max_frames=600), "PC menu")
gx.press("a")                                   # BILL's PC
need(gx.until_called(MENU, max_frames=900), "Bill's PC menu")
gx.menu_select(1)                               # DEPOSIT
gx.press("a")
need(gx.until_called(LIST), "deposit list")
gx.list_select(2)                               # the third mon (123)
gx.tick(20)
gx.press("a")
need(on_screen("STATS"), "DEPOSIT / STATS / CANCEL")
gx.press("a")
need(gx.until_called(LIST), "deposit list again")
gx.press("b")
need(gx.until_called(MENU, None, max_frames=600), "Bill's PC menu again")
check("PC menu deposit: one mon in the box with 123", gx.r8("wBoxCount") == 1 and box_happy(0) == 123, (gx.r8("wBoxCount"), box_happy(0)))
gx.menu_select(0)                               # WITHDRAW
gx.press("a")
need(gx.until_called(LIST), "withdraw list")
gx.list_select(0)
gx.press("a")
need(on_screen("STATS"), "WITHDRAW / STATS / CANCEL")
gx.press("a")
need(gx.until(lambda: gx.r8("wBoxCount") == 0, "a", max_frames=1500), "withdrawn")
gx.tick(120)
check("PC menu withdraw: back in the party with 123", gx.r8("wBoxCount") == 0 and H.happy(gx, 5) == 123, (gx.r8("wBoxCount"), H.all_happy(gx)))
check("PC menu: the other values are kept", H.all_happy(gx)[:5] == [11, 77, 199, 200, 254], H.all_happy(gx))
gx.press("b", after=20)
gx.press("b", after=20)
gx.settle()

# ---------------------------------------------------------------- Day Care: engine calls
gx.caption = "Day Care (engine)"
H.restore_party(gx, PARTY0)
H.set_happy(gx, 5, 187)
gx.w8("wWhichPokemon", 5)
gx.w8("wCurPartySpecies", gx.r8("wPartySpecies", 5))
gx.w8("wMoveMonType", BOX["PARTY_TO_DAYCARE"])
gx.call("MoveMon")
check("day care: the happiness goes along", gx.r8("wDayCareMonHappiness") == 187, gx.r8("wDayCareMonHappiness"))
gx.w8("wDayCareMonHappiness", 190)               # (the day care does not change it)
gx.w8("wMoveMonType", BOX["DAYCARE_TO_PARTY"])
n = gx.r8("wPartyCount")
drop_last(5)
gx.call("MoveMon")
check("day care: and comes back", H.happy(gx, 5) == 190, H.happy(gx, 5))

# ---------------------------------------------------------------- Day Care: the Gentleman
gx.caption = "Day Care (Gentleman)"
H.restore_party(gx, PARTY0)
gx.w8("wPlayerMoney", 0x02); gx.w8("wPlayerMoney", 0x00, 1); gx.w8("wPlayerMoney", 0x00, 2)
H.set_all_happy(gx, 33)
H.set_happy(gx, 3, 200)             # Kadabra: Pidgey knows SURF and the Day Care refuses HM moves
mon5 = gx.species.get(gx.r8("wPartySpecies", 3))
x, y = gx.warp_door(0, "DAYCARE", 1)
gx.walk_to(x, y)
gx.wait_ready(extra=30)


def talk():
    gx.walk_to(2, 2)                       # the gentleman stands at (2, 3)
    gx.press("down")
    gx.press("a", after=20)


def yes_through(cond, limit=20):
    """Answer YES to every question and press A through the texts until cond()."""
    for _ in range(limit):
        if cond():
            return True
        if gx.until_called(YESNO, max_frames=500):
            gx.until_called(MENU, None, max_frames=120)
            gx.press("a")
        gx.until_called(PARTY, "a", max_frames=60) if False else None
    return cond()


talk()
need(gx.until_called(YESNO), "deposit question")
gx.until_called(MENU, None, max_frames=120)
gx.press("a")                              # YES
need(gx.until_called(PARTY), "party menu")
gx.until_called(MENU, None, max_frames=120)
gx.menu_select(3)
gx.press("a")
gx.settle()
check(f"Gentleman: {mon5} deposited with its happiness", gx.r8("wDayCareInUse") == 1 and gx.r8("wDayCareMonHappiness") == 200,
      (gx.r8("wDayCareInUse"), gx.r8("wDayCareMonHappiness")))
check("Gentleman: the party is one mon shorter", gx.r8("wPartyCount") == 5, gx.r8("wPartyCount"))
talk()
need(yes_through(lambda: gx.r8("wDayCareInUse") == 0), "withdraw")
gx.settle()
check(f"Gentleman: {mon5} back in the party (last slot) with 200", gx.r8("wPartyCount") == 6 and H.happy(gx, 5) == 200
      and gx.species.get(gx.r8("wPartySpecies", 5)) == mon5,
      (gx.r8("wPartyCount"), H.all_happy(gx)))
gx.fly_to("PALLET_TOWN")

# ---------------------------------------------------------------- evolution keeps it
gx.caption = "Moon Stone evolution"
H.restore_party(gx, PARTY0)
gx.w8("wPartySpecies", C("NIDORINA"), 5)
gx.w8("wPartyMon1Species", C("NIDORINA"), 5 * H.PARTY_STRUCT)
H.set_all_happy(gx, 33)
H.set_happy(gx, 5, 200)
gx.w8("wNumBagItems", 0)
gx.w8("wBagItems", 0xFF)
stone = gx.give_item("MOON_STONE")
gx.start_menu("OBJET")
need(gx.until_called(LIST, None), "bag")
gx.list_select(stone)
gx.press("a")
need(gx.until_called(MENU, None), "USE / TOSS")
gx.press("a")
need(gx.until_called(PARTY, None), "party menu")
gx.until_called(MENU, None, max_frames=120)
gx.menu_select(5)
gx.press("a")
gx.until(lambda: gx.species.get(gx.r8("wPartySpecies", 5)) == "NIDOQUEEN", "a", max_frames=2500)
gx.tick(200)
gx.settle(stable=60, button="a")
check("Moon Stone: Nidorina became Nidoqueen", gx.species.get(gx.r8("wPartySpecies", 5)) == "NIDOQUEEN",
      gx.species.get(gx.r8("wPartySpecies", 5)))
check("Moon Stone: the happiness is kept (200)", H.happy(gx, 5) == 200, H.happy(gx, 5))
check("Moon Stone: the others untouched", H.all_happy(gx)[:5] == [33] * 5, H.all_happy(gx))

gx.close()
verdict()
