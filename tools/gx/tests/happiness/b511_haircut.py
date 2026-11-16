"""B5.11: the haircut brothers, through the real dialogue. The older brother (Route 6
underground path entrance) cuts on Tuesday, Thursday and Saturday for 500 yen, the
younger one (Route 5 entrance) on Sunday, Wednesday and Friday for 300 yen: Crystal's
days and prices. Every day of two weeks on both: closed days ("fermés", nothing asked,
nothing taken), open days (money, happiness within Crystal's three gains for the band,
the chosen mon only, the outcome text matching the gain, the cry, daily flag and day
saved), a second visit the same day and at 23:00 ("une coupe par jour"), NO at the
offer, B in the party menu, too little money (one yen short refused, exactly enough
accepted), saturation at 255, the 139 -> 0 wrap of the day counter, the other daily
bits not in the way, the reserved byte untouched. Captures in
~/Images/pokemon-gx-tests/happiness/."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import happiness_tools as H

gx = GX("b511_haircut")
gx.boot_debug()
gx.encounters = False
check, verdict = H.checker()
gx.watch("PlayCry")

BROTHERS = {
    "older": dict(map="UNDERGROUND_PATH_ROUTE_6", days={2, 4, 6}, price=500, bit=0,
                  events=("HAPPINESS_OLDERCUT1", "HAPPINESS_OLDERCUT2", "HAPPINESS_OLDERCUT3"),
                  offer="Je suis l'aîné", poor="Il te faudra plus", once="Je ne fais qu'une",
                  done="Voilà! C'est fini!"),
    "younger": dict(map="UNDERGROUND_PATH_ROUTE_5", days={0, 3, 5}, price=300, bit=1,
                    events=("HAPPINESS_YOUNGCUT1", "HAPPINESS_YOUNGCUT2", "HAPPINESS_YOUNGCUT3"),
                    offer="Je suis le cadet", poor="Tu es un peu", once="Je ne peux faire",
                    done="Et voilà!"),
}
OUTCOME = ("un peu plus", "heureux.", "ravi!")   # row 0, 1, 2: "a little happier", "happy", "delighted"
ALL_BITS = 0b111


def at(day, hour=10):
    gx.set_rtc(day, hour, 0)
    gx.tick(12)                      # the overworld loop refreshes wCurDay


def talk(answers, snap=None):
    """Face the brother (at his right), talk, and drive the dialogue to its end."""
    gx.press("right", after=8)
    gx.press("a", after=30)
    return H.Dialog(gx, answers).run(snap_prefix=snap)


def rows_for(who, value, delta):
    """The rows of Crystal's table (0-2) whose gain at this happiness is `delta`."""
    return [i for i, e in enumerate(BROTHERS[who]["events"]) if H.expected(e, value) - value == delta]


def cut(who, day, slot, value, snap=None):
    """A haircut on `day` (an open day) for the mon in `slot` at `value` happiness."""
    b = BROTHERS[who]
    at(day)
    H.set_all_happy(gx, 33)
    H.set_happy(gx, slot, value)
    m0, plays = H.money(gx), gx.hits["PlayCry"]
    d = talk(["y", slot], snap=snap)
    delta = H.happy(gx, slot) - value
    tag = f"{who} day {day} (weekday {day % 7}) slot {slot} at {value}"
    check(f"{tag}: {b['price']} yen paid", H.money(gx) == m0 - b["price"], (m0, H.money(gx)))
    rows = rows_for(who, value, delta)
    check(f"{tag}: gain {delta:+d} is one of Crystal's rows {rows}", bool(rows), (value, H.happy(gx, slot)))
    check(f"{tag}: the other mons untouched",
          all(H.happy(gx, i) == 33 for i in range(gx.r8("wPartyCount")) if i != slot), H.all_happy(gx))
    check(f"{tag}: offer with the price, 'Voilà', and the outcome text of a matching row",
          b["offer"] in d.text and f"{b['price']}¥" in d.text and b["done"] in d.text
          and "a l'air" in d.pages[-1] + d.pages[-2] and any(OUTCOME[r] in d.text[-70:] for r in rows),
          (rows, d.pages[-2:]))
    check(f"{tag}: the cry played once", gx.hits["PlayCry"] == plays + 1, gx.hits["PlayCry"] - plays)
    check(f"{tag}: daily flag and day saved", H.daily(gx) == (1 << b["bit"], day % 140), H.daily(gx))
    check(f"{tag}: menus yes then the party mon", d.menus == [("yesno", "y"), ("party", slot)], d.menus)
    gx.settle(stable=10)
    return delta


def refused_today(who, hour, snap=None):
    b = BROTHERS[who]
    at(gx.r8("wDailyFlagsDay"), hour)
    m0, h0, f0 = H.money(gx), H.all_happy(gx), H.daily(gx)
    d = talk([], snap=snap)
    check(f"{who} {hour}:00 the same day: 'une coupe par jour', no question",
          b["once"] in d.text and not d.menus, d.pages)
    check("  nothing taken, nothing changed, flag kept", (H.money(gx), H.all_happy(gx), H.daily(gx)) == (m0, h0, f0))
    gx.settle(stable=10)


def run(who):
    b = BROTHERS[who]
    print(f"=== {who} brother")
    check(f"{who}: the house is one door from Vermilion", H.enter(gx, b["map"], 1), gx.cur_map())
    gx.walk_to(4, 3)
    gx.press("right", after=8)
    H.set_money(gx, 5000)
    gx.w8("wDailyFlags", 0)
    gx.w8("wDailyFlagsDay", 0)
    pictures = [gx.r8("wSprite%02dStateData1PictureID" % i) for i in range(1, gx.r8("wNumSprites") + 1)]
    check(f"{who}: a Super Nerd stands in the house", gx.const("SPRITE_SUPER_NERD") in pictures, pictures)

    # ---- every day of two weeks
    cuts = 0
    for day in range(14):
        wd = day % 7
        if wd in b["days"]:
            value = (60, 150, 220, 254, 5, 100)[cuts]
            cut(who, day, cuts % 3, value, snap=f"{who}_cut_day{day}" if cuts < 2 else None)
            cuts += 1
            refused_today(who, 10, snap=f"{who}_once" if cuts == 1 else None)
            refused_today(who, 23)
        else:
            at(day)
            m0, h0 = H.money(gx), H.all_happy(gx)
            d = talk([], snap=f"{who}_closed" if day in (1, 2) else None)
            check(f"{who} closed on weekday {wd}: 'fermés', no question, no offer",
                  "fermés" in d.text and not d.menus and b["offer"] not in d.text, d.pages)
            check("  nothing taken, nothing changed, flag clear, day noted",
                  (H.money(gx), H.all_happy(gx), H.daily(gx)) == (m0, h0, (0, day % 140)), H.daily(gx))
            gx.settle(stable=10)
    check(f"{who}: 6 cuts in two weeks (3 open days a week)", cuts == 6, cuts)

    # ---- NO at the offer, B in the party menu: nothing happens, the cut is still possible
    day = 21 + min(b["days"])
    at(day)
    H.set_all_happy(gx, 90)
    m0 = H.money(gx)
    d = talk(["n"])
    check(f"{who}: NO at the offer: nothing taken, no flag", H.money(gx) == m0 and H.daily(gx)[0] == 0
          and H.happy(gx, 0) == 90 and d.menus == [("yesno", "n")], (H.daily(gx), d.pages))
    gx.settle(stable=10)
    d = talk(["y", None])
    check(f"{who}: B in the party menu: nothing taken, no flag", H.money(gx) == m0 and H.daily(gx)[0] == 0
          and H.happy(gx, 0) == 90, (H.money(gx), H.daily(gx), d.pages[-2:]))
    gx.settle(stable=10)

    # ---- money: one yen short, then exactly enough
    H.set_money(gx, b["price"] - 1)
    d = talk(["y"])
    check(f"{who}: {b['price'] - 1} yen: refused ('{b['poor']}'), no party menu, no flag",
          b["poor"] in d.text and d.menus == [("yesno", "y")] and H.money(gx) == b["price"] - 1
          and H.daily(gx)[0] == 0, (d.pages[-2:], d.menus))
    gx.settle(stable=10)
    H.set_money(gx, b["price"])
    talk(["y", 0])
    check(f"{who}: exactly {b['price']} yen: cut done, money 0, happier",
          H.money(gx) == 0 and H.happy(gx, 0) > 90 and H.daily(gx)[0] == 1 << b["bit"],
          (H.money(gx), H.happy(gx, 0)))
    gx.settle(stable=10)

    # ---- the other daily bits (the other brother, Daisy) are not in the way
    day = 28 + min(b["days"])
    at(day)
    H.set_money(gx, 5000)
    gx.w8("wDailyFlags", ALL_BITS & ~(1 << b["bit"]))
    gx.w8("wDailyFlagsDay", day)
    H.set_happy(gx, 0, 70)
    talk(["y", 0])
    check(f"{who}: with the other two daily bits already set, today's cut still happens",
          H.happy(gx, 0) > 70 and H.daily(gx) == (ALL_BITS, day), (H.happy(gx, 0), H.daily(gx)))
    gx.settle(stable=10)

    # ---- saturation at 255 and the wrap of the day counter (139 -> 0, 140 days = 20 weeks)
    wrap_day = 139 if 6 in b["days"] else 138       # the last open weekday before the wrap
    at(wrap_day)
    H.set_money(gx, 5000)
    H.set_happy(gx, 1, 255)
    talk(["y", 1])
    check(f"{who}: day {wrap_day} (weekday {wrap_day % 7}): a cut at 255 stays 255, flag with day {wrap_day}",
          H.happy(gx, 1) == 255 and H.daily(gx) == (1 << b["bit"], wrap_day), (H.happy(gx, 1), H.daily(gx)))
    gx.settle(stable=10)
    new_day = min(b["days"])                       # the first open weekday of the next cycle
    at(140 + new_day)
    check(f"{who}: the RTC counter wrapped to {new_day}", gx.get_rtc()[0] == new_day, gx.get_rtc())
    m0 = H.money(gx)
    H.set_happy(gx, 2, 40)
    talk(["y", 2])
    check(f"{who}: after the wrap (day {new_day}, weekday {new_day % 7}) the old day's flag no longer blocks",
          H.money(gx) == m0 - b["price"] and H.happy(gx, 2) - 40 in {H.expected(e, 40) - 40 for e in b["events"]}
          and H.daily(gx) == (1 << b["bit"], new_day), (H.money(gx), H.happy(gx, 2), H.daily(gx)))
    gx.settle(stable=10)
    check(f"{who}: the reserved byte after the daily flags is still 0",
          gx.r8("wDailyFlagsDay", 1) == 0, gx.r8("wDailyFlagsDay", 1))


run("older")
run("younger")

gx.close()
ok = verdict()
sys.exit(0 if ok else 1)
