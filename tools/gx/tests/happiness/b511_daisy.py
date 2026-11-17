"""B5.11: Daisy's grooming in Blue's house (Pallet Town), through the real dialogue. As
Crystal: from 15:00 to 15:59, once a day, Daisy grooms the Pokémon of the player's
choice (+3 / +3 / +1 at < 100 / < 200 / >= 200, never rolled: Crystal's table with one
row has a 1 / 256 bug). Her old scripts stay: the rival text without the Pokédex, the
TOWN MAP gift, the map reminder; grooming only once she has given the map. Hours 0-23
(only 15 offers it, 14:59 and 16:00 do not, 15:00 and 15:59 do), the gain per band, 255
saturated, once per day (second visit at 15:30 refused), the next day allowed, NO and B
change nothing, the other daily bits not in the way, the 139 -> 0 wrap. Captures in
~/Images/pokemon-gx-tests/happiness/."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import happiness_tools as H

gx = GX("b511_daisy")
gx.boot_debug()
gx.encounters = False
check, verdict = H.checker()
gx.watch("PlayCry")
GROOM_BIT = 1 << gx.const("BIT_DAILY_GROOMING")
OFFER, ALREADY, MAP_TEXT = "j'allais", "toujours à cette", "Utilise la CARTE"


def at(day, hour, minute=0):
    gx.set_rtc(day, hour, minute)
    gx.tick(12)


def talk(answers, snap=None):
    """Face Daisy (above the player at (2, 4)) and talk."""
    gx.press("up", after=8)
    gx.press("a", after=30)
    return H.Dialog(gx, answers).run(snap_prefix=snap)


check("Blue's house is one door from Pallet Town", H.enter(gx, "BLUES_HOUSE", 1, town="PALLET_TOWN", warp_index=1),
      gx.cur_map())
gx.walk_to(2, 4)
gx.press("up", after=8)
check("the player is under Daisy's table seat", gx.pos() == (2, 4), gx.pos())

# ---------------------------------------------------------------- her old scripts
gx.set_event("EVENT_GOT_POKEDEX", False)
gx.set_event("EVENT_GOT_TOWN_MAP", False)
at(3, 15)
d = talk([])
check("15:00 without the Pokédex: the rival-at-the-lab text, no grooming", not d.menus and OFFER not in d.text
      and "labo" in d.text, d.pages)
gx.settle(stable=10)
gx.set_event("EVENT_GOT_POKEDEX")
d = talk([])
check("15:00 with the Pokédex, no map yet: she gives the TOWN MAP first (grooming only after)",
      gx.event("EVENT_GOT_TOWN_MAP") and gx.bag_index("TOWN_MAP") is not None and "obtient" in d.text
      and OFFER not in d.text and not d.menus, (gx.event("EVENT_GOT_TOWN_MAP"), d.pages[-3:]))
gx.settle(stable=10)
check("the daily flags were not touched by the map gift", H.daily(gx)[0] == 0, H.daily(gx))

# ---------------------------------------------------------------- the hours
print("--- every hour, 14:59, 15:00, 15:59, 16:00")
H.set_all_happy(gx, 70)
for hour, minute in [(h, 0) for h in range(24)] + [(14, 59), (15, 59)]:
    day = 4
    gx.w8("wDailyFlags", 0)
    gx.w8("wDailyFlagsDay", day)
    at(day, hour, minute)
    d = talk(["n"])
    offered = OFFER in d.text
    check(f"{hour:02d}:{minute:02d}: {'grooming offered' if hour == 15 else 'only the map reminder'}",
          offered == (hour == 15) and (MAP_TEXT in d.text) == (hour != 15) and
          d.menus == ([("yesno", "n")] if hour == 15 else []), d.pages[:2])
    check(f"  {hour:02d}:{minute:02d}: nothing changed (NO / no offer)", H.all_happy(gx)[0] == 70 and H.daily(gx)[0] == 0)
    gx.settle(stable=10)

# ---------------------------------------------------------------- the grooming itself
print("--- grooming per band")
day = 10
for slot, value, snap in ((0, 60, "groom_60"), (1, 150, None), (2, 220, "groom_220"), (3, 99, None),
                          (4, 199, None), (5, 255, None)):
    gx.w8("wDailyFlags", 0)
    at(day, 15, 20)
    H.set_all_happy(gx, 33)
    H.set_happy(gx, slot, value)
    m0, plays = H.money(gx), gx.hits["PlayCry"]
    d = talk(["y", slot], snap=snap)
    want = H.expected("HAPPINESS_GROOMING", value)
    check(f"slot {slot} at {value}: {value} -> {want} (+{want - value})", H.happy(gx, slot) == want, H.happy(gx, slot))
    check(f"  the other mons untouched, money untouched ({m0})",
          all(H.happy(gx, i) == 33 for i in range(gx.r8("wPartyCount")) if i != slot) and H.money(gx) == m0,
          H.all_happy(gx))
    check("  texts: offer, 'faire beau', 'a l'air content', 'Voilààà! C'est fini!'",
          OFFER in d.text and "faire beau" in d.text and "a l'air" in d.text and "content" in d.text
          and "Voilààà!" in d.text and "C'est fini!" in d.text, d.pages)
    check("  the cry played once, the daily flag and day saved",
          gx.hits["PlayCry"] == plays + 1 and H.daily(gx) == (GROOM_BIT, day), (gx.hits["PlayCry"] - plays, H.daily(gx)))
    check("  menus yes then the party mon", d.menus == [("yesno", "y"), ("party", slot)], d.menus)
    gx.settle(stable=10)
    day += 1

# ---------------------------------------------------------------- once a day
print("--- once a day")
day = 20
gx.w8("wDailyFlags", 0)
at(day, 15, 5)
H.set_all_happy(gx, 50)
talk(["y", 0])
check("first grooming of day 20: 50 -> 53", H.happy(gx, 0) == 53 and H.daily(gx) == (GROOM_BIT, day), H.happy(gx, 0))
gx.settle(stable=10)
for minute in (6, 30, 59):
    at(day, 15, minute)
    d = talk([], snap="already" if minute == 30 else None)
    check(f"day 20 at 15:{minute:02d}: 'Je me fais du thé toujours', no offer, nothing changed",
          ALREADY in d.text and OFFER not in d.text and not d.menus and H.happy(gx, 0) == 53, d.pages)
    gx.settle(stable=10)
at(day + 1, 15, 0)
d = talk(["y", 1])
check("day 21 at 15:00: offered again and done (50 -> 53 on slot 1)", H.happy(gx, 1) == 53 and
      H.daily(gx) == (GROOM_BIT, day + 1), (H.happy(gx, 1), H.daily(gx)))
gx.settle(stable=10)

# ---------------------------------------------------------------- refusals
print("--- NO, B, the other bits")
day = 30
gx.w8("wDailyFlags", 0)
at(day, 15, 0)
H.set_all_happy(gx, 80)
d = talk(["n"])
check("NO: 'Un peu de thé, alors...', nothing changed, flag clear", "Un peu de thé" in d.text and H.all_happy(gx)[0] == 80
      and H.daily(gx) == (0, day), (d.pages[-2:], H.daily(gx)))
gx.settle(stable=10)
d = talk(["y", None])
check("B in the party menu: same refusal text, nothing changed, flag clear",
      "Un peu de thé" in d.text and H.all_happy(gx)[0] == 80 and H.daily(gx)[0] == 0, (d.pages[-2:], H.daily(gx)))
gx.settle(stable=10)
d = talk(["y", 0])
check("then YES still works the same day (80 -> 83)", H.happy(gx, 0) == 83 and H.daily(gx)[0] == GROOM_BIT)
gx.settle(stable=10)
# the haircut bits do not block Daisy and she does not set theirs
day = 31
gx.w8("wDailyFlags", 0b011)
gx.w8("wDailyFlagsDay", day)
at(day, 15, 0)
talk(["y", 0])
check("both haircut bits set: Daisy still grooms (83 -> 86) and the flags become 0b111",
      H.happy(gx, 0) == 86 and H.daily(gx) == (0b111, day), (H.happy(gx, 0), H.daily(gx)))
gx.settle(stable=10)

# ---------------------------------------------------------------- the day-counter wrap
print("--- wrap")
at(139, 15, 0)
gx.w8("wDailyFlags", 0)
H.set_happy(gx, 0, 100)
talk(["y", 0])
check("day 139 at 15:00: grooming done, day 139 saved", H.happy(gx, 0) == 103 and H.daily(gx) == (GROOM_BIT, 139),
      (H.happy(gx, 0), H.daily(gx)))
gx.settle(stable=10)
at(140, 15, 0)
check("RTC day 140 became 0 (20 whole weeks)", gx.get_rtc()[0] == 0, gx.get_rtc())
talk(["y", 0])
check("day 0 (after the wrap): the flag of day 139 does not block, grooming again (103 -> 106)",
      H.happy(gx, 0) == 106 and H.daily(gx) == (GROOM_BIT, 0), (H.happy(gx, 0), H.daily(gx)))
gx.settle(stable=10)

# ---------------------------------------------------------------- a happy ending
check("the reserved byte is untouched", gx.r8("wDailyFlagsDay", 1) == 0)
gx.close()
ok = verdict()
sys.exit(0 if ok else 1)
