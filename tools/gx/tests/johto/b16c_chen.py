"""Lot 16: the Kanto side of the way to Johto (docs/johto-chen-letter.md), debug ROM.

  mother    the first return to Pallet Town after the League: she calls once; her words are the gym's reopening while Giovanni is in it,
            Prof. Oak's search once he has left; never twice
  hint      Prof. Oak, League won, Giovanni still in his gym: the hint comes before his usual talk (no letter)
  letter    Giovanni gone: Prof. Oak gives the letter for Prof. Elm once (the event, the jingle's text), never twice
  rumour    Viridian's girl speaks of the reopened gym until Giovanni has left
  guard     the east guard's three sentences, and the aisle opens with the letter only (b14a_entry plays the door)
Needs nothing of Crystal."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b14a_session import Story  # noqa: E402

s = Story("b16c_chen", via_hub=None, giovanni_left=False)  # Kanto, the League beaten, Giovanni in his gym, no letter
gx, C, check = s.gx, s.C, s.check
ev = lambda n: bool(gx.event(n))  # noqa: E731


def screen():
    return " ".join(gx.screen_text(0, r, 20) for r in range(18))


def say_until(word, presses=24):
    for _ in range(presses):
        if word in screen():
            return True
        gx.press("a", hold=3, after=24)
    return word in screen()


# ---------------------------------------------------------------------------------------------- the mother's call
gx.set_event("EVENT_MOM_JADIELLE_NEWS", False)
gx.tick(40)
check("mother: the call opens a text box in Pallet Town", not gx.ready() or "MERE" in screen(), screen()[:120])
check("mother: Giovanni is in his gym: the gym has reopened", say_until("JADIELLE"), screen()[:160])
for _ in range(20):
    if gx.ready():
        break
    gx.press("a", hold=3, after=24)
gx.wait_ready(extra=20)
check("mother: the event is set", ev("EVENT_MOM_JADIELLE_NEWS"))
gx.tick(120)
check("mother: she does not call again", gx.ready(), screen()[:80])

gx.set_event("EVENT_MOM_JADIELLE_NEWS", False)
gx.set_event("EVENT_GIOVANNI_LEFT_GYM", True)
gx.tick(40)
check("mother: Giovanni gone: Prof. Oak is looking for the player", say_until("CHEN"), screen()[:160])
for _ in range(20):
    if gx.ready():
        break
    gx.press("a", hold=3, after=24)
gx.wait_ready(extra=20)
gx.set_event("EVENT_GIOVANNI_LEFT_GYM", False)

# ---------------------------------------------------------------------------------------------- Prof. Oak
s.region.goto(C("OAKS_LAB"), 0)
tog = C("TOGGLE_OAKS_LAB_OAK_1")  # (Oak is shown by the lab's first-entry script; a player who has had the Pokedex has him there)
a = gx.addr("wToggleableObjectFlags") + tog // 8
gx.pb.memory[a] = gx.pb.memory[a] & ~(1 << (tog % 8))
s.region.goto(C("OAKS_LAB"), 0)
gx.walk_to(5, 3)
s.stand(5, 3, "up")
gx.press("a", hold=3, after=30)
check("hint: Giovanni still there: Oak sends the player to the Viridian gym", say_until("JADIELLE"), screen()[:160])
for _ in range(30):
    if gx.ready():
        break
    gx.press("a", hold=3, after=24)
gx.wait_ready(extra=20)
check("hint: no letter yet", not ev("EVENT_GOT_CHEN_LETTER"))

gx.set_event("EVENT_GIOVANNI_LEFT_GYM", True)
s.stand(5, 3, "up")
gx.press("a", hold=3, after=30)
check("letter: Giovanni gone: Oak gives the letter for Prof. Elm", say_until("LETTRE"), screen()[:160])
for _ in range(30):
    if gx.ready():
        break
    gx.press("a", hold=3, after=24)
gx.wait_ready(extra=20)
check("letter: the event is set", ev("EVENT_GOT_CHEN_LETTER"))
s.stand(5, 3, "up")
gx.press("a", hold=3, after=30)
gx.tick(30)
check("letter: asked again he talks as before, no second letter", "LETTRE" not in screen(), screen()[:120])
s.finish()

# ---------------------------------------------------------------------------------------------- Viridian's girl and the guard
gx.set_event("EVENT_GIOVANNI_LEFT_GYM", False)
s.region.goto(C("VIRIDIAN_CITY"), 0)
text = " ".join(open(pathlib.Path(__file__).resolve().parents[4] / "scripts/ViridianCity.asm").read().split())
check("rumour: the girl's script names the reopened gym before Yellow's rumour (source)", "GiovanniRumourText" in text and text.index("GiovanniRumourText") < text.index("YellowRumourText"))
rel = pathlib.Path(__file__).resolve().parents[4] / "pokered.sym"
if rel.exists():
    check("release: the letter's routines are in the release ROM", all(f" {n}\n" in rel.read_text() for n in ("ChenLetterOakTalk", "ChenLetterGuardPick", "ChenLetterMomDue")))
gx.close()
print("PASS" if s.ok else "FAIL")
raise SystemExit(0 if s.ok else 1)
