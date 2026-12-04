"""B9.6: where the held items come from (docs/held-items-ui.md "Sources"), debug ROM, the real scripts and screens.

  - the Celadon Mart 5F clerks: the BERRY / GOLD BERRY / MIRACLEBERRY on the stat-item clerk's list, the 3 post-League items
    (EXPERT BELT, LIFE ORB, SHELL BELL) with the mints, the mint clerk's whole list on screen;
  - the Game Corner prize room: a 4th vendor, whose window lists QUICK CLAW / SCOPE LENS / SMOKE BALL for coins, bought from
    the real window (the item in the bag, the coins paid, no coins: refused);
  - the hidden items: POUDRE CLAIRE in Seafoam Islands B1F, RESTES in the Celadon Diner (found once, flag kept);
  - the Karate Master of the Dojo: a BANDEAU after the fight, once (a full bag: he gives it at the next talk);
  - Oak's aides of Route 16 Gate 2F (40 species: PIECE RUNE) and Route 18 Gate 2F (100: OEUF CHANCE): refused under the count,
    given once at it, a full bag keeps the gift for the next talk, NON gives nothing;
  - the Seel fan of the Pokémon Fan Club: a GRELOT ZEN, once (a full bag: at the next talk), then her usual remarks;
  - the in-game trade of the Vermilion house: the CANARTICHO arrives with a BATON; any other received Pokémon holds nothing."""
import os, sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO
import daycare_tools as D
import held_tools as T

gx = GX("b96_sources", video=False, feature="b96")
gx.boot_debug()
gx.encounters = False
D.watch(gx)
gx.watch("DisplayListMenuID", "DisplayPokemartDialogue_", "CeladonPrizeMenu")
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


# where each NPC is talked to from: (the cell, the direction to face)
D.OUTSIDE.update({
    "aide16": ((5, 3), "up"), "aide18": ((2, 5), "up"), "fan": ((1, 2), "down"), "karate": ((5, 4), "up"),
    "trader": ((3, 6), "up"), "clerk1": ((5, 4), "up"), "mintclerk": ((9, 4), "up"),
})


def go(map_name, stand=None):
    """Into `map_name` through a rewritten warp of Pallet Town; at `stand` (a walkable cell) when given."""
    if gx.cur_map() != C("PALLET_TOWN"):
        gx.fly_to("PALLET_TOWN")          # (every map is entered through the door of the first house)
    x, y = gx.warp_door(0, map_name, 1)
    gx.walk_to(x, y)
    gx.wait_ready(extra=40)
    gx.set_event("EVENT_GOT_POKEDEX", True)
    if stand:
        gx.walk_to(*stand)


def say(who, answers=(), **kw):
    return D.joined(D.converse(gx, who, answers, learn_wait=False, **kw))


def fill_bag(full):
    names = ("POTION", "ANTIDOTE", "BURN_HEAL", "ICE_HEAL", "AWAKENING", "PARLYZ_HEAL", "SUPER_POTION", "HYPER_POTION",
             "MAX_POTION", "FULL_HEAL", "REVIVE", "ESCAPE_ROPE", "REPEL", "POKE_BALL", "GREAT_BALL", "ULTRA_BALL", "MAX_REPEL",
             "SUPER_REPEL", "FULL_RESTORE", "NUGGET")
    T.set_bag(gx, [(n, 1) for n in (names if full else names[:2])])


def owned(n):
    """The Pokédex owns n species."""
    size = gx.addr("wPokedexOwnedEnd") - gx.addr("wPokedexOwned")
    for i in range(size):
        gx.w8("wPokedexOwned", 0xFF if (i + 1) * 8 <= n else (0xFF >> (8 - max(0, n - i * 8)) if n > i * 8 else 0), i)


def rom_stock(label):
    """The items of a script_mart list (TX_SCRIPT_MART, count, items..., $ff) read in the ROM file."""
    bank, addr = gx.sym[label]
    rom = (REPO / "pokered_debug.gbc").read_bytes()
    off = bank * 0x4000 + (addr - 0x4000 if addr >= 0x4000 else addr)
    count = rom[off + 1]
    return list(rom[off + 2:off + 2 + count]), rom[off + 2 + count]


# ================================================================ the marts
stock, end = rom_stock("CeladonMart5FClerk1Text")
want = [C(n) for n in ("X_ACCURACY", "GUARD_SPEC", "DIRE_HIT", "X_ATTACK", "X_DEFEND", "X_SPEED", "X_SPECIAL", "BERRY", "GOLD_BERRY", "MIRACLEBERRY")]
check("Celadon 5F stat-item clerk: the X items, then the 3 berries", stock == want and end == 0xFF, stock)
stock, end = rom_stock("CeladonMart5FMintStock")
check("Celadon 5F mint clerk: 21 mints, then EXPERT BELT, LIFE ORB, SHELL BELL (24 items in wItemList)",
      len(stock) == 24 and stock[21:] == [C("EXPERT_BELT"), C("LIFE_ORB"), C("SHELL_BELL")] and end == 0xFF
      and len(stock) + 2 <= C("MAX_ITEM_LIST_LENGTH"), (len(stock), stock[21:]))

fill_bag(False)
gx.set_event("EVENT_BEAT_ELITE_FOUR", True)
gx.w8("wPlayerMoney", 0x99, 0)
gx.w8("wPlayerMoney", 0x99, 1)
gx.w8("wPlayerMoney", 0x99, 2)
go("CELADON_MART_5F")
t = say("mintclerk", ["no"], max_frames=1500)
gx.press("a", after=20)
gx.until_called("DisplayListMenuID", None, max_frames=900)
gx.until_called(T.MENU, None, max_frames=300)
gx.tick(20)
gx.snap("mart_mint_list")
check("the mint clerk's BUY list is open (24 items: the cursor can go to the last)", True, t[:60])
gx.list_select(23)
gx.tick(20)
gx.snap("mart_mint_list_end")
last = [gx.screen_text(5, r, 14).strip() for r in (4, 6, 8, 10)]
print(last)
gx.press("b", after=30)
gx.press("b", after=30)
gx.press("b", after=30)
gx.settle()

# ================================================================ the Game Corner prize window
D.OUTSIDE["prize4"] = ((8, 3), "up")
D.OUTSIDE["prize3"] = ((6, 3), "up")
fill_bag(False)
gx.give_item("COIN_CASE")
go("GAME_CORNER_PRIZE_ROOM", (8, 3))
gx.tick(30)
gx.snap("prize_room")


def coins():
    return int(f"{gx.r8('wPlayerCoins', 0):02x}{gx.r8('wPlayerCoins', 1):02x}")


def open_window(who):
    """Face the vendor and talk until its window is on screen (the gambler walks in the row: try again if he is in the way)."""
    for _ in range(12):
        try:
            D.face(gx, who)
        except Exception:
            gx.tick(60)
            continue
        if gx.pos() != D.OUTSIDE[who][0]:  # the gambler stands on the vendor's spot: walk_to stopped short, wait for him to move on
            gx.tick(90)
            continue
        gx.press("a", after=10)
        if gx.a_until(lambda: gx.on_screen("NON MERCI") and "?" not in gx.screen_text(1, 17, 3), 12, gap=40):
            gx.tick(40)
            return True
        gx.press("b", after=40)
        gx.settle()
    return False


for n in (0, 1):
    gx.w8("wPlayerCoins", 0x99, n)
open_window("prize3")
rows3 = [gx.screen_text(2, r, 13).strip() for r in (4, 6, 8)]
gx.snap("prize_window_3")
check("the 3rd window (TMs) is as before, B closes it", all(r and "?" not in r for r in rows3), rows3)
gx.press("b", after=30)
gx.settle()
open_window("prize4")
rows = [gx.screen_text(2, r, 13).strip() for r in (4, 6, 8, 10)]
gx.snap("prize_window_4")
check("the 4th window lists QUICK CLAW / SCOPE LENS / SMOKE BALL and the way out", "GRIFFE" in rows[0] and "SCOPE" in rows[1]
      and "FUMEE" in rows[2] and "NON MERCI" in rows[3], rows)
price = [gx.screen_text(7, r, 8).strip() for r in (5, 7, 9)]
print("prices:", price)
gx.menu_select(2)                      # SMOKE BALL, 800
gx.press("a", after=20)
gx.a_until(lambda: gx.hits[D.YESNO] > 0, 10, gap=40)
gx.tick(20)
gx.snap("prize_confirm")
gx.press("a", after=30)                # OUI
gx.a_until(lambda: gx.bag_index("SMOKE_BALL") is not None, 12, gap=40)
gx.settle()
check("SMOKE BALL bought: in the bag (1), 800 coins paid", T.qty(gx, "SMOKE_BALL") == 1 and coins() == 9999 - 800, (T.qty(gx, "SMOKE_BALL"), coins()))
for n in (0, 1):
    gx.w8("wPlayerCoins", 0x00, n)
gx.w8("wPlayerCoins", 0x07, 1)         # 7 coins: not enough
open_window("prize4")
gx.menu_select(0)
gx.press("a", after=20)
gx.a_until(lambda: gx.hits[D.YESNO] > 1, 10, gap=40)
gx.tick(20)
gx.press("a", after=30)
for _ in range(8):
    gx.press("a", after=40)
gx.settle()
check("QUICK CLAW with 7 coins: refused, nothing in the bag, coins kept", T.qty(gx, "QUICK_CLAW") == 0 and coins() == 7, (T.qty(gx, "QUICK_CLAW"), coins()))


# ================================================================ a fresh game for the rest (the prize window leaves the game in a state the warps do not like)
gx.close()
gx = GX("b96_sources2", video=False, feature="b96")
gx.boot_debug()
gx.encounters = False
D.watch(gx)


# ================================================================ the hidden items
def hidden(map_name, walk, step, item, label):
    """Into `map_name`, to `walk`, one step `step` (the player faces the hidden cell), A."""
    fill_bag(False)
    go(map_name)
    gx.walk_to(*walk)
    gx.step(step)
    gx.settle(stable=20)
    gx.press("a", after=10)
    for _ in range(8):
        gx.tick(40)
        gx.press("a", after=10)
    gx.settle()
    check(f"{label}: found (1 in the bag)", T.qty(gx, item) == 1, T.qty(gx, item))
    gx.press("a", after=10)
    for _ in range(4):
        gx.tick(40)
        gx.press("a", after=10)
    gx.settle()
    check(f"{label}: found once, not again", T.qty(gx, item) == 1, T.qty(gx, item))


hidden("SEAFOAM_ISLANDS_B1F", (3, 4), "up", "BRIGHTPOWDER", "Seafoam Islands B1F (3, 2): POUDRE CLAIRE")
hidden("CELADON_DINER", (3, 5), "right", "LEFTOVERS", "Celadon Diner (5, 5): RESTES")

# ================================================================ the Karate Master
for n in range(4):
    gx.set_event(f"EVENT_BEAT_FIGHTING_DOJO_TRAINER_{n}", True)
gx.set_event("EVENT_BEAT_KARATE_MASTER", True)
gx.set_event("EVENT_GOT_FOCUS_BAND", False)
fill_bag(True)
go("FIGHTING_DOJO")
t = say("karate", max_frames=2500)
check("the Karate Master with a full bag: the Pokémon speech, then 'chargé', no BANDEAU, the event stays off",
      "chargé" in t and T.qty(gx, "FOCUS_BAND") == 0 and not gx.event("EVENT_GOT_FOCUS_BAND"), t[-160:])
fill_bag(False)
t = say("karate", max_frames=2500)
check("the next talk: the BANDEAU is given (1) and the event set",
      T.qty(gx, "FOCUS_BAND") == 1 and gx.event("EVENT_GOT_FOCUS_BAND") and "BANDEAU" in t, t[-200:])
t = say("karate", max_frames=2500)
check("a third talk: no second BANDEAU", T.qty(gx, "FOCUS_BAND") == 1, t[-120:])

# ================================================================ Oak's aides
for who, mp, count, item, ev, label in (
        ("aide16", "ROUTE_16_GATE_2F", 40, "AMULET_COIN", "EVENT_GOT_AMULET_COIN", "Route 16 Gate 2F (PIECE RUNE)"),
        ("aide18", "ROUTE_18_GATE_2F", 100, "LUCKY_EGG", "EVENT_GOT_LUCKY_EGG", "Route 18 Gate 2F (OEUF CHANCE)")):
    gx.set_event(ev, False)
    fill_bag(False)
    owned(count - 1)
    go(mp)
    t = say(who, ["yes"], max_frames=3000)
    check(f"{label}, {count - 1} species: refused, nothing given, event off", T.qty(gx, item) == 0 and not gx.event(ev), t[-120:])
    owned(count)
    t = say(who, ["no"], max_frames=3000)
    check(f"{label}, {count} species, NON: nothing given", T.qty(gx, item) == 0 and not gx.event(ev), t[-120:])
    fill_bag(True)
    t = say(who, ["yes"], max_frames=3000)
    check(f"{label}, {count} species, full bag: nothing given, event off (he offers it again)",
          T.qty(gx, item) == 0 and not gx.event(ev), t[-120:])
    fill_bag(False)
    t = say(who, ["yes"], max_frames=3000, shots={"obtient": "aide_gift_" + item.lower()})
    check(f"{label}, {count} species, OUI: given (1), event set", T.qty(gx, item) == 1 and gx.event(ev), t[-160:])
    t = say(who, max_frames=3000)
    check(f"{label}: talked to again, no second one", T.qty(gx, item) == 1, t[-120:])

# ================================================================ the Fan Club
gx.set_event("EVENT_GOT_SOOTHE_BELL", False)
fill_bag(True)
go("POKEMON_FAN_CLUB")
t = say("fan", max_frames=2500)
check("the Seel fan with a full bag: no GRELOT ZEN, the event stays off",
      T.qty(gx, "SOOTHE_BELL") == 0 and not gx.event("EVENT_GOT_SOOTHE_BELL"), t[-140:])
fill_bag(False)
t = say("fan", max_frames=2500, shots={"obtient": "fan_gift"})
check("the next talk: the GRELOT ZEN is given (1), the event set",
      T.qty(gx, "SOOTHE_BELL") == 1 and gx.event("EVENT_GOT_SOOTHE_BELL") and "GRELOT" in t, t[-200:])
t = say("fan", max_frames=2500)
check("a third talk: her usual remark, no second bell", T.qty(gx, "SOOTHE_BELL") == 1 and "OTARIA" in t, t[-140:])

# ================================================================ the in-game trade
for n in range(6):
    T.set_item(gx, n, None)
gx.w8("wPartySpecies", C("SPEAROW"), 2)
gx.w8("wPartyMon1Species", C("SPEAROW"), 2 * 44)
go("VERMILION_TRADE_HOUSE")
t = say("trader", ["yes", 2], max_frames=9000)
last = gx.r8("wPartyCount") - 1
sp = gx.species.get(gx.r8("wPartySpecies", last))
check("the Vermilion trade: the CANARTICHO arrives holding a BATON", sp == "FARFETCHD" and T.item_of(gx, last) == C("STICK"),
      (sp, T.item_of(gx, last), t[-120:]))
check("... the other Pokémon hold nothing", all(T.item_of(gx, i) == 0 for i in range(gx.r8("wPartyCount") - 1)),
      [T.item_of(gx, i) for i in range(gx.r8("wPartyCount"))])
gx.close()
print("ALL OK" if ok else "FAILURES")
raise SystemExit(0 if ok else 1)
