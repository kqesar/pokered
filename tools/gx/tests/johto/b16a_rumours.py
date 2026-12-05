"""Lot 16a: Kanto after the Johto League: the invitation to see Yellow and the news (docs/johto-league.md, docs/yellow.md). Debug ROM.

Three people of Kanto, like 11.0's invitation after the Kanto League (byel_invite.py), until Lot 16b's last fight with Yellow sets
EVENT_L16A_YELLOW_FINAL_DONE: the mother (after her healing), the girl of Viridian City, the girl of the forest's south gate.
  before    the Kanto League alone: the lines of 11.0, unchanged (byel_invite.py covers them; here the parity of what each says)
  after     the Johto League won: the new lines (Johto, ACAJOU, FREDO; the leaders' rematch and the noisy gym for the mother and the city girl)
  over      the last fight with Yellow done: the lines of 11.0 again
No name and no gender: the player may never have met her in the forest."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX  # noqa: E402
import yellow_tools as Y  # noqa: E402

gx = GX("b16a_rumours", video=False, feature="johto-league")
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


Y.fast_text(gx)
PLACES = {
    "mother": dict(map="REDS_HOUSE_1F", warp=0, talk=(5, 5), face="up"),
    "city": dict(map="VIRIDIAN_CITY", warp=0, talk=(17, 10), face="up"),
    "gate": dict(map="VIRIDIAN_FOREST_SOUTH_GATE", warp=0, talk=(7, 4), face="right"),
}


def hear(name, kanto, johto, final, revealed=False):
    p = PLACES[name]
    gx.set_event("EVENT_BEAT_ELITE_FOUR", kanto)
    gx.set_event("EVENT_JOHTO_BEAT_ELITE_FOUR", johto)
    gx.set_event("EVENT_L16A_YELLOW_FINAL_DONE", final)
    gx.set_event("EVENT_YELLOW_REVEALED", revealed)
    gx.set_event("EVENT_GOT_POKEDEX", True)
    gx.set_event("EVENT_GIOVANNI_LEFT_GYM", True)  # (Lot 16: until he has left, the girl of Viridian speaks of the reopened gym first: b16c_chen)
    Y.goto(gx, p["map"], p["warp"])
    if name == "mother":
        gx.set_bit("wStatusFlags4", C("BIT_GOT_STARTER"))
    pg = Y.talk(gx, p["talk"], p["face"])
    return Y.story(pg)


JOHTO = {"mother": ("ACAJOU", "revanche", "FREDO", "Va le voir"), "city": ("ACAJOU", "JADIELLE", "ENFANT"), "gate": ("ACAJOU", "FREDO", "ENFANT", "Va le retrouver")}
for name in PLACES:
    kanto_only = hear(name, kanto=True, johto=False, final=False)
    check(f"{name}: the Kanto League alone: the text of 11.0 (the boy of the forest), nothing of Johto", "garçon au chapeau de paille" in kanto_only and "ACAJOU" not in kanto_only, kanto_only[:120])
    nothing = hear(name, kanto=False, johto=False, final=False)
    check(f"{name}: no League at all: no rumour", "ACAJOU" not in nothing and "garçon au chapeau de paille" not in nothing, nothing[:80])
    after = hear(name, kanto=True, johto=True, final=False)
    check(f"{name}: the Johto League won: the new lines ({', '.join(JOHTO[name])})", all(w in after for w in JOHTO[name]), after[:200])
    check(f"{name}: ... neutral about Yellow (no name, no feminine agreement)", "JAUNE" not in after and "petite" not in after and "elle " not in after.lower().replace("l'elle", ""), after[:200])
    revealed = hear(name, kanto=True, johto=True, final=False, revealed=True)
    check(f"{name}: even once she has told her secret, the invitation stands until the last fight", "ACAJOU" in revealed, revealed[:100])
    over = hear(name, kanto=True, johto=True, final=True, revealed=True)
    check(f"{name}: the last fight done: the lines of before again", "ACAJOU" not in over and len(over) > 10, over[:100])
    if name == "mother":
        check("mother: she also says the leaders of Kanto want their rematch", "revanche" in after and "KANTO" in after, after[:200])
        hear(name, kanto=True, johto=True, final=False)
        gx.snap("mother_johto_invite")
    if name == "city":
        check("city: she hears the noise from the Viridian gym", "JADIELLE" in after and "chat" in after, after[:200])

gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
