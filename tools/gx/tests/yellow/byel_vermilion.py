"""Yellow and her uncle, the Vermilion old-rod fisherman (docs/yellow.md).

  time      in the morning (04:00-09:59) she and her uncle fish on the quay (SPRITE_YELLOW and SPRITE_FISHING_GURU at their
            cells, facing the water) and his house is empty; by day and by night the quay is empty and he is at home; the
            map script follows the clock while the player stays on the map (the toggles are set every frame)
  rod       the old rod is given by him wherever he stands (quay or house), once (BIT_GOT_OLD_ROD), "no room" and "refused"
            as before
  before    his lines before the League hint that the boy is his "neveu" (a slip); hers are a boy's
  after     the League: she says first that she is a girl (once); he gives the DODUO (level 30) once, to the party or to the
            box, and only when it can be received (a full party and a full box: "no room", the flag is not set); then he
            talks about his niece at the port in the morning
Contact sheet of the quay in ~/Images/pokemon-gx-tests/yellow/."""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import yellow_tools as Y

gx = GX("byel_vermilion", video=False, feature="yellow")
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


Y.fast_text(gx)
Q, H = Y.QUAY, Y.HOUSE
TOGGLES = ("TOGGLE_VERMILION_CITY_YELLOW", "TOGGLE_VERMILION_CITY_FISHING_GURU", "TOGGLE_VERMILION_OLD_ROD_HOUSE_FISHING_GURU")


def hidden(name):
    t = C(name)
    return bool(gx.r8("wToggleableObjectFlags", t // 8) >> (t % 8) & 1)


def drawn(pic, toggle):
    """The cells of the map sprites showing picture `pic` when their toggle says "shown" (a sprite off the screen reads
    image index $FF, so the toggle is what tells; the cell is the object's)."""
    if hidden(toggle):
        return []
    out = []
    for n in range(1, 16):
        if gx.r8("wSpriteStateData1", n * 16) == C(pic):
            out.append((gx.r8("wSpriteStateData2", n * 16 + 5) - 4, gx.r8("wSpriteStateData2", n * 16 + 4) - 4))
    return out


def yellow():
    return drawn("SPRITE_YELLOW", TOGGLES[0])


def uncle_quay():
    return drawn("SPRITE_FISHING_GURU", TOGGLES[1])


def uncle_home():
    return drawn("SPRITE_FISHING_GURU", TOGGLES[2])


def reset(league=False, rod=True, doduo=False, revealed=False, clock=Y.MORNING):
    gx.set_event("EVENT_BEAT_ELITE_FOUR", league)
    gx.set_event("EVENT_YELLOW_GOT_DODUO", doduo)
    gx.set_event("EVENT_YELLOW_REVEALED", revealed)
    gx.set_event("EVENT_YELLOW_MET", revealed)
    gx.set_bit("wStatusFlags1", C("BIT_GOT_OLD_ROD"), rod)
    Y.set_clock(gx, clock)


# ------------------------------------------------------------------------------------------------ time of day
for label, clock, quay in (("morning", Y.MORNING, True), ("04:00", (4, 0), True), ("09:59", (9, 59), True),
                           ("10:00", (10, 0), False), ("day", Y.DAY, False), ("night", Y.NIGHT, False), ("03:59", (3, 59), False)):
    reset(clock=clock)
    Y.goto(gx, Q["map"], Q["warp"])
    y, g = yellow(), uncle_quay()
    check(f"{label}: on the quay she and her uncle are {'there' if quay else 'not there'}",
          (y == [Q["yellow"]] and g == [Q["guru"]]) if quay else (y == [] and g == []), (y, g))
    Y.goto(gx, H["map"], H["warp"])
    g = uncle_home()
    check(f"{label}: in his house he is {'out' if quay else 'at home'}", (g == []) if quay else (g == [H["guru"]]), g)

# the clock moves while the player stays on the quay
reset(clock=Y.MORNING)
Y.goto(gx, Q["map"], Q["warp"])
shown = yellow() == [Q["yellow"]]
Y.set_clock(gx, Y.DAY)
check("the clock: at 12:00 they have left the quay", shown and yellow() == [] and uncle_quay() == [], (yellow(), uncle_quay()))
Y.set_clock(gx, Y.MORNING, day=4)
check("the clock: back to the morning they are there again", yellow() == [Q["yellow"]] and uncle_quay() == [Q["guru"]])
gx.snap("quay_morning")

# ------------------------------------------------------------------------------------------------ the rod, on the quay
reset(rod=False)
Y.goto(gx, Q["map"], Q["warp"])
gx.walk_to(*Q["talk_guru"])
gx.press("down", after=10)
gx.press("a", after=10)


yesno = Y.yesno_open
pg = Y.pages(gx, until=yesno)
check("the rod on the quay: his offer", Y.text_has(pg, "MAITRE PECHEUR"), Y.story(pg))
gx.press("a", after=12)
pg = Y.pages(gx)
check("the rod on the quay: he gives it", gx.r8("wStatusFlags1") & 1 << C("BIT_GOT_OLD_ROD") and Y.text_has(pg, "reçoit", "CANNE"), Y.story(pg))

# refused, then accepted, in the house at night
reset(rod=False, clock=Y.NIGHT)
Y.goto(gx, H["map"], H["warp"])
gx.walk_to(*H["talk"])
gx.press(H["face"], after=10)
gx.press("a", after=10)
pg = Y.pages(gx, until=yesno)
gx.press("down", after=8)
gx.press("a", after=12)  # NON
pg = Y.pages(gx)
check("the rod at home: refused, no rod", not gx.r8("wStatusFlags1") & 1 << C("BIT_GOT_OLD_ROD") and Y.text_has(pg, "dommage"), Y.story(pg))

# ------------------------------------------------------------------------------------------------ before the League
reset(league=False, clock=Y.MORNING)
Y.goto(gx, Q["map"], Q["warp"])
pg = Y.talk(gx, Q["talk_yellow"], Q["face"])
check("before the League, she: the uncle taught her to fish, he gave her the DODUO",
      Y.text_has(pg, "mon oncle", "DODUO") and not Y.text_has(pg, "une fille"), Y.story(pg))
pg = Y.talk(gx, Q["talk_guru"], Q["face"])
check("before the League, he: the slip about his 'neveu'", Y.text_has(pg, "neveu", "Pas un mot"), Y.story(pg))
reset(league=False, clock=Y.NIGHT)
Y.goto(gx, H["map"], H["warp"])
pg = Y.talk(gx, H["talk"], H["face"])
check("before the League, at home: the same slip", Y.text_has(pg, "neveu", "Chut"), Y.story(pg))

# ------------------------------------------------------------------------------------------------ after the League
reset(league=True, revealed=False, clock=Y.MORNING)
Y.goto(gx, Q["map"], Q["warp"])
pg = Y.talk(gx, Q["talk_yellow"], Q["face"])
check("after the League: she tells her secret first", Y.text_has(pg, "une fille!", "JAUNE") and gx.event("EVENT_YELLOW_REVEALED"), Y.story(pg)[:100])
check("after the League: then her own words (the morning with her uncle)", Y.text_has(pg, "avec mon oncle", "DODOUNET"), Y.story(pg)[-120:])
pg = Y.talk(gx, Q["talk_yellow"], Q["face"])
check("after the League: the secret is told once", not Y.text_has(pg, "secret") and Y.text_has(pg, "avec mon oncle"), Y.story(pg))

# the DODUO: a free slot in the party
gx.w8("wPartyCount", 4)
n0, box0 = gx.r8("wPartyCount"), gx.r8("wBoxCount")
pg = Y.decline_nickname(gx, Y.talk(gx, Q["talk_guru"], Q["face"], until=yesno))
check("the gift: his lines, the CHAMPION, his niece", Y.text_has(pg, "CHAMPION", "Ma nièce JAUNE", "ce DODUO", "DODOUNET"), Y.story(pg))
check("the gift: a DODUO joins the party at level 30", gx.r8("wPartyCount") == n0 + 1 and gx.species.get(gx.r8("wPartySpecies", n0)) == "DODUO"
      and gx.r8("wPartyMon1Level", n0 * 44) == 30, (gx.r8("wPartyCount"), gx.species.get(gx.r8("wPartySpecies", n0))))
check("the gift: EVENT_YELLOW_GOT_DODUO", gx.event("EVENT_YELLOW_GOT_DODUO"))
pg = Y.talk(gx, Q["talk_guru"], Q["face"])
check("one DODUO only: afterwards he talks about the port", gx.r8("wPartyCount") == n0 + 1 and Y.text_has(pg, "Ca mord", "Ma nièce"), Y.story(pg))
gx.snap("quay_uncle_after")

# a full party: the DODUO goes to the box; a full party and a full box: no room, no flag
reset(league=True, doduo=False, revealed=True, clock=Y.NIGHT)
Y.goto(gx, H["map"], H["warp"])
gx.w8("wPartyCount", 6)
box0 = gx.r8("wBoxCount")
pg = Y.decline_nickname(gx, Y.talk(gx, H["talk"], H["face"], until=yesno))
check("at home, a full party: the DODUO is sent to the box", gx.r8("wBoxCount") == box0 + 1 and gx.r8("wPartyCount") == 6
      and gx.event("EVENT_YELLOW_GOT_DODUO") and Y.text_has(pg, "DODUO"), (gx.r8("wBoxCount"), box0, gx.r8("wPartyCount"), gx.event("EVENT_YELLOW_GOT_DODUO"), Y.story(pg)))
reset(league=True, doduo=False, revealed=True, clock=Y.NIGHT)
Y.goto(gx, H["map"], H["warp"])
gx.w8("wBoxCount", 20)
pg = Y.talk(gx, H["talk"], H["face"])
check("a full party and a full box: no room, the flag stays unset", Y.text_has(pg, "BOITES", "pleines") and not gx.event("EVENT_YELLOW_GOT_DODUO")
      and gx.r8("wBoxCount") == 20, Y.story(pg))
gx.w8("wBoxCount", 0)
pg = Y.decline_nickname(gx, Y.talk(gx, H["talk"], H["face"], until=yesno))
check("then, with a place: the gift comes", gx.event("EVENT_YELLOW_GOT_DODUO") and gx.r8("wBoxCount") == 1)
pg = Y.talk(gx, H["talk"], H["face"])
check("at home after the gift: his niece at the port, in the morning", Y.text_has(pg, "nièce JAUNE pêche avec moi", "le matin au port"), Y.story(pg))

gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
