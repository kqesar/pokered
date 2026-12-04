"""PETER and Yellow at the Indigo Plateau entrance (docs/yellow.md).

  first run   beating Lance in the League for the first time (EVENT_BEAT_ELITE_FOUR not set) does not call her
  rematch     beating Lance again once the League is in the Hall of Fame sets EVENT_YELLOW_PETER_WAITING (played through
              the real room: the rematch party, the battle, his after-battle text)
  waiting     she stands at the entrance of the Plateau (SPRITE_YELLOW at the cell of the table) and nowhere before
  story       she talks once: the secret first if the player has not heard it, then the battle against PETER; the event
              EVENT_YELLOW_PETER_TOLD is set and she is gone, for good (a later rematch does not bring her back)
Contact sheet in ~/Images/pokemon-gx-tests/yellow/."""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import yellow_tools as Y

gx = GX("byel_plateau", video=False, feature="yellow")
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


Y.fast_text(gx)
P = Y.PLATEAU
T = C("TOGGLE_INDIGO_PLATEAU_YELLOW")


def toggle_hidden():
    return bool(gx.r8("wToggleableObjectFlags", T // 8) >> (T % 8) & 1)


def cells():
    return [(gx.r8("wSpriteStateData2", n * 16 + 5) - 4, gx.r8("wSpriteStateData2", n * 16 + 4) - 4)
            for n in range(1, 16) if gx.r8("wSpriteStateData1", n * 16) == C("SPRITE_YELLOW")]


def beat_lance(league):
    """Lance's room with Lance already beaten, in a game of its own (a second warp into the room starts the player on
    the trigger cell): the player steps next to him (the room script's trigger cell (6, 2)) and he says his after-battle
    text, which sets EVENT_BEAT_LANCE; `league`: the League is in the Hall of Fame. Returns what the events are then."""
    g = GX(f"byel_plateau_lance_{int(league)}", video=False, feature="yellow")
    g.boot_debug()
    g.encounters = False
    Y.fast_text(g)
    Y.goto(g, "REDS_HOUSE_1F", 0)
    g.set_event("EVENT_BEAT_ELITE_FOUR", league)
    g.set_event("EVENT_BEAT_LANCES_ROOM_TRAINER_0", True)
    for e in ("EVENT_BEAT_LANCE", "EVENT_LANCES_ROOM_LOCK_DOOR", "EVENT_YELLOW_PETER_WAITING", "EVENT_YELLOW_PETER_TOLD"):
        g.set_event(e, False)
    Y.goto(g, "LANCES_ROOM", 0)
    g.walk_to(6, 2)
    g.a_until(lambda: g.event("EVENT_BEAT_LANCE"), 80, gap=20)
    g.tick(20)
    out = (g.event("EVENT_BEAT_LANCE"), g.event("EVENT_YELLOW_PETER_WAITING"))
    g.close()
    return out


def lance(league):
    got = beat_lance(league)
    gx.set_event("EVENT_BEAT_LANCE", got[0])
    gx.set_event("EVENT_YELLOW_PETER_WAITING", got[1])
    return got


# nothing before: she is not at the entrance
gx.set_event("EVENT_YELLOW_PETER_WAITING", False)
gx.set_event("EVENT_YELLOW_PETER_TOLD", False)
Y.goto(gx, P["map"], P["warp"])
check("before: she is not at the Plateau (toggle hidden, no cell)", toggle_hidden() or cells() == [], (toggle_hidden(), cells()))

# the League for the first time
check("first run: EVENT_BEAT_LANCE set, she is not called", lance(False) == (True, False))

# the rematch
check("rematch: EVENT_BEAT_LANCE and EVENT_YELLOW_PETER_WAITING set", lance(True) == (True, True))

# at the entrance
gx.set_event("EVENT_YELLOW_REVEALED", False)
gx.set_event("EVENT_YELLOW_TOGGLES_INIT", True)
Y.goto(gx, P["map"], P["warp"])
check("waiting: she is at the entrance, at the cell of the table", not toggle_hidden() and cells() == [P["yellow"]], (toggle_hidden(), cells()))
gx.snap("plateau_waiting")
pg = Y.talk(gx, P["talk"], P["face"])
S = Y.story(pg)
check("story: the secret first (the player has not heard it)", "une fille!" in S and "JAUNE" in S, S[:90])
check("story: then the battle against PETER and the evolutions of her team",
      Y.text_has(pg, "affronté PETER", "légendaire", "CHENIPOU", "RATTINOU", "DODOUNET"), S[-200:])
check("story: EVENT_YELLOW_PETER_TOLD, EVENT_YELLOW_REVEALED set", gx.event("EVENT_YELLOW_PETER_TOLD") and gx.event("EVENT_YELLOW_REVEALED"))
gx.tick(60)
check("story: and she has left the entrance", toggle_hidden())
Y.goto(gx, "REDS_HOUSE_1F", 0)
Y.goto(gx, P["map"], P["warp"])
check("once: on the next visit she is not there", toggle_hidden())

# a later rematch does not bring her back
gx.set_event("EVENT_YELLOW_PETER_TOLD", True)
check("a later rematch", lance(True) == (True, True))
Y.goto(gx, "REDS_HOUSE_1F", 0)
Y.goto(gx, P["map"], P["warp"])
check("a later rematch: she is told, she does not come back", gx.event("EVENT_YELLOW_PETER_WAITING") and toggle_hidden())

# the player who has heard the secret: the story only
gx.set_event("EVENT_YELLOW_PETER_TOLD", False)
gx.set_event("EVENT_YELLOW_REVEALED", True)
Y.goto(gx, "REDS_HOUSE_1F", 0)
Y.goto(gx, P["map"], P["warp"])
pg = Y.talk(gx, P["talk"], P["face"])
check("revealed already: only the story", "une fille!" not in Y.story(pg) and Y.text_has(pg, "affronté PETER"), Y.story(pg)[:80])
gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
