"""Yellow against REAL saves of the 10.0 release ROM (the build of the tag gx-10.0, SHA1 pinned), loaded by this build
(CONTINUE, v5 file migrated to v6). Each save is written through the menu (SAUVER) of the 10.0 ROM, standing in and around the
places that changed, before and after the League:
  forest-before   in the Viridian Forest next to her cell, League not beaten: the file is loaded, the player is where he was,
                  every 10.0 toggle bit and every 10.0 event bit read what the save said; she is on the map (an object that
                  10.0 did not know) and her whole talk works: greeting, SOIGNER heals the 10.0 party
  forest-after    the same with EVENT_BEAT_ELITE_FOUR: the secret, the menu with COMBAT, the fight
  quay-morning    on the quay of Vermilion City at 07:00: she and her uncle appear (the four new toggles are initialised once,
                  EVENT_YELLOW_TOGGLES_INIT), the old-rod house is empty; at noon the quay is empty again
  house           in the old-rod house by day: the uncle is there (his new toggle is ON), the rod text and, after the League, the gift
  plateau         at the entrance of the Indigo Plateau: nobody is there (her toggle is hidden by the init), and she comes
                  after a rematch (EVENT_YELLOW_PETER_WAITING)
Nothing of 10.0 is altered: the toggle bits $00-$EF and the event bits of the save are read back unchanged (the new ones aside)."""
import os
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO
import link_tools as L
import yellow_tools as Y

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


OLD = L.ref100_dir()
if OLD is None:
    print("SKIP: the gx-10.0 tag cannot be built here")
    sys.exit(0)
FIX = REPO / "tools/gx/tests/save-compat/fixtures"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="byel_old_", dir=os.environ.get("GX_WORKDIR")))


def snapshot(g):
    ev = bytes(g.r8("wEventFlags", i) for i in range(320))  # NUM_EVENTS / 8
    tg = bytes(g.r8("wToggleableObjectFlags", i) for i in range(32))
    return ev, tg


def make_100(name, where, setup):
    """A save of the 10.0 release ROM made on `where` = (map, warp, cell), after `setup(g)`."""
    g = GX(f"byel_100_{name}", debug=False, sav=FIX / "v4_gx80.sav", rtc=FIX / "v4_gx80.rtc", rom_dir=OLD,
           workdir=TMP / f"a_{name}", feature="yellow")
    g.encounters = False
    assert g.continue_game(), "10.0 CONTINUE"
    g.settle(stable=20)
    setup(g)
    Y.goto(g, where[0], where[1])
    g.set_bit("wStatusFlags4", g.const("BIT_NO_BATTLES"))
    if where[2]:
        assert g.walk_to(*where[2]), f"10.0: cannot walk to {where[2]}"
        # (no turn towards her cell: in 10.0 nothing is there to stop him)
    # hurt the first two Pokémon, so the heal is visible
    for i in range(2):
        g.w8("wPartyMon1HP", 0, i * 44)
        g.w8("wPartyMon1HP", 1, i * 44 + 1)
    assert g.save_game(), "10.0 save"
    state, pos, m = snapshot(g), g.pos(), g.cur_map()
    hp = [g.r8("wPartyMon1MaxHP", i * 44) << 8 | g.r8("wPartyMon1MaxHP", i * 44 + 1) for i in range(g.r8("wPartyCount"))]
    sav, rtc = TMP / f"{name}.sav", TMP / f"{name}.rtc"
    g.stop_save(sav, rtc)
    g.close()
    return sav, rtc, state, pos, m, hp


def load(name, sav, rtc):
    g = GX(f"byel_new_{name}", debug=False, sav=sav, rtc=rtc, workdir=TMP / f"b_{name}", feature="yellow")
    g.encounters = False
    assert g.continue_game(), "CONTINUE"
    Y.fast_text(g)
    return g


def toggle(g, name):
    t = g.const(name)
    return g.r8("wToggleableObjectFlags", t // 8) >> (t % 8) & 1


def events_same(g, before, ignore):
    """The event bits of the save read back, but the ones that are new (the 7 of Yellow) and the ones the game sets by itself."""
    ev, _ = snapshot(g)
    diff = [i for i in range(len(before)) for b in range(8) if (ev[i] ^ before[i]) >> b & 1 and i * 8 + b not in ignore]
    return diff


def league(on):
    return lambda g: g.set_event("EVENT_BEAT_ELITE_FOUR", on)


NEW_EVENTS = None


def run(name, where, setup, after):
    global NEW_EVENTS
    sav, rtc, state, pos, m, hp = make_100(name, where, setup)
    g = load(name, sav, rtc)
    NEW_EVENTS = {g.const(e) for e in ("EVENT_YELLOW_TOGGLES_INIT", "EVENT_YELLOW_MET", "EVENT_YELLOW_REVEALED", "EVENT_YELLOW_BATTLED",
                                      "EVENT_YELLOW_GOT_DODUO", "EVENT_YELLOW_PETER_WAITING", "EVENT_YELLOW_PETER_TOLD")}
    check(f"{name}: CONTINUE puts the player where the 10.0 save left him", g.cur_map() == m and g.pos() == pos, (g.cur_map(), g.pos(), m, pos))
    ev, tg = snapshot(g)
    check(f"{name}: the 10.0 toggle bits ($00-$EF) read what the save said",
          tg[:0xF0 // 8] == state[1][:0xF0 // 8], [i for i in range(0xF0 // 8) if tg[i] != state[1][i]])
    check(f"{name}: the 10.0 event bits read what the save said (the new events aside)", not events_same(g, state[0], NEW_EVENTS),
          events_same(g, state[0], NEW_EVENTS)[:6])
    t = [toggle(g, n) for n in ("TOGGLE_VERMILION_CITY_YELLOW", "TOGGLE_VERMILION_CITY_FISHING_GURU",
                                "TOGGLE_VERMILION_OLD_ROD_HOUSE_FISHING_GURU", "TOGGLE_INDIGO_PLATEAU_YELLOW")]
    check(f"{name}: EVENT_YELLOW_TOGGLES_INIT is set by the first map load", g.event("EVENT_YELLOW_TOGGLES_INIT"))
    if g.cur_map() == g.const("VIRIDIAN_FOREST"):  # (on the maps that own a toggle, the map script already moved it with the clock)
        check(f"{name}: the 4 new toggles are as initialised: quay ones and Plateau's hidden, the house uncle's shown", t == [1, 1, 0, 1], t)
    after(g, hp)
    g.close()
    return sav


def yellow_cells(g):
    return [(g.r8("wSpriteStateData2", n * 16 + 5) - 4, g.r8("wSpriteStateData2", n * 16 + 4) - 4)
            for n in range(1, 16) if g.r8("wSpriteStateData1", n * 16) == g.const("SPRITE_YELLOW")]


# ------------------------------------------------------------------------------------------------ the forest
def after_forest_before(g, hp):
    check("forest-before: she is on the map, at her cell, though 10.0's object list had no such object", yellow_cells(g) == [Y.FOREST["yellow"]], yellow_cells(g))
    g.press("right", after=10)
    g.press("a", after=10)
    pg = Y.pages(g, until=Y.menu_open)
    check("forest-before: her greeting and her menu", Y.text_has(pg, "Je suis ici pour") and Y.menu_items(g) == ["SOIGNER", "PENSEES", "RETOUR"], (Y.story(pg)[:60], Y.menu_items(g), g.pos(), g.cur_map(), yellow_cells(g)))
    Y.choose(g, "SOIGNER")
    Y.pages(g, until=Y.menu_open)
    now = [g.r8("wPartyMon1HP", i * 44) << 8 | g.r8("wPartyMon1HP", i * 44 + 1) for i in range(len(hp))]
    eggs = [g.r8("wPartySpecies", i) == g.const("EGG") for i in range(len(hp))]
    check("forest-before: SOIGNER heals the party of the 10.0 save (its eggs have no HP to heal)",
          all(n == h for n, h, e in zip(now, hp, eggs) if not e), (now, hp, eggs))


run("forest_before", ("VIRIDIAN_FOREST", 2, Y.FOREST["talk"], "right"), league(False), after_forest_before)


def after_forest_after(g, hp):
    g.press("right", after=10)
    g.press("a", after=10)
    pg = Y.pages(g, until=Y.menu_open)
    check("forest-after: the secret, then the menu with COMBAT", Y.text_has(pg, "une fille!") and Y.menu_items(g) == ["SOIGNER", "PENSEES", "COMBAT", "RETOUR"], Y.story(pg)[:50])
    Y.choose(g, "COMBAT")
    Y.pages(g, until=Y.yesno_open)
    g.press("a", after=12)
    check("forest-after: the fight starts against the class YELLOW", g.a_until(g.in_battle, 60, gap=20) and g.r8("wTrainerClass") == g.const("YELLOW"))


run("forest_after", ("VIRIDIAN_FOREST", 2, Y.FOREST["talk"], "right"), league(True), after_forest_after)


# ------------------------------------------------------------------------------------------------ the quay
def morning(g):
    Y.set_clock(g, Y.MORNING)


def after_quay(g, hp):
    Y.set_clock(g, Y.MORNING)
    g.tick(60)
    check("quay: at 07:00 she and her uncle appear", toggle(g, "TOGGLE_VERMILION_CITY_YELLOW") == 0 and toggle(g, "TOGGLE_VERMILION_CITY_FISHING_GURU") == 0
          and yellow_cells(g) == [Y.QUAY["yellow"]], (toggle(g, "TOGGLE_VERMILION_CITY_YELLOW"), yellow_cells(g)))
    g.press("down", after=10)
    g.press("a", after=10)
    pg = Y.pages(g)
    check("quay: she talks (she tells the secret first after the League, her uncle's words before)", len(Y.story(pg)) > 20, Y.story(pg)[:60])
    Y.set_clock(g, Y.DAY)
    check("quay: at noon they have left", toggle(g, "TOGGLE_VERMILION_CITY_YELLOW") == 1 and toggle(g, "TOGGLE_VERMILION_CITY_FISHING_GURU") == 1)


run("quay_morning", ("VERMILION_CITY", 8, Y.QUAY["talk_yellow"], "down"), lambda g: (league(True)(g), morning(g)), after_quay)


# ------------------------------------------------------------------------------------------------ the house
def after_house(g, hp):
    Y.set_clock(g, Y.DAY)
    g.tick(60)
    check("house: by day the uncle is there (his toggle was never set: shown)", toggle(g, "TOGGLE_VERMILION_OLD_ROD_HOUSE_FISHING_GURU") == 0)
    g.set_bit("wStatusFlags1", g.const("BIT_GOT_OLD_ROD"), True)
    g.w8("wBoxCount", 0)  # (the fixture's box is full: the "no room" answer is tested with the debug ROM)
    g.press("up", after=10)
    g.press("a", after=10)
    pg = Y.decline_nickname(g, Y.pages(g, until=Y.yesno_open))
    check("house: after the League he gives the DODUO to the fixture's party or box", Y.text_has(pg, "CHAMPION", "DODUO") and g.event("EVENT_YELLOW_GOT_DODUO"),
          (Y.story(pg)[-90:], g.r8("wPartyCount"), g.r8("wBoxCount")))


run("house", ("VERMILION_OLD_ROD_HOUSE", 0, Y.HOUSE["talk"], "up"), league(True), after_house)


# ------------------------------------------------------------------------------------------------ the plateau
def after_plateau(g, hp):
    check("plateau: nobody at the entrance (her toggle is hidden by the init)", toggle(g, "TOGGLE_INDIGO_PLATEAU_YELLOW") == 1)
    g.set_event("EVENT_YELLOW_PETER_WAITING", True)
    Y.goto(g, "REDS_HOUSE_1F", 0)
    Y.goto(g, "INDIGO_PLATEAU", 0)
    check("plateau: after a rematch she is at the entrance", toggle(g, "TOGGLE_INDIGO_PLATEAU_YELLOW") == 0 and yellow_cells(g) == [Y.PLATEAU["yellow"]], yellow_cells(g))


run("plateau", ("INDIGO_PLATEAU", 0, None, None), league(True), after_plateau)
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
