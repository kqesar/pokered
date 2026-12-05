"""After the League, the game invites the player to go and see Yellow (docs/yellow.md): nothing else brings him back to the
Viridian Forest. Three places say so until she has told her secret (EVENT_YELLOW_REVEALED, which the first talk with her sets):
  mother   Red's house: after her healing, once the League is beaten, a second text about "un garçon au chapeau de paille"
  city     the girl of Viridian City (after the Pokédex): the rumour replaces her usual line
  gate     the girl of the Viridian Forest south gate: the same, in her words
Before the League, and once the secret is told, each says what it said before (the usual text)."""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import yellow_tools as Y

gx = GX("byel_invite", video=False, feature="yellow")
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
    "mother": dict(map="REDS_HOUSE_1F", warp=0, talk=(5, 5), face="up", usual="Tu devrais faire une sieste", rumour="garçon au chapeau de paille"),
    "city": dict(map="VIRIDIAN_CITY", warp=0, talk=(17, 10), face="up", usual=None, rumour="garçon au chapeau de paille"),
    "gate": dict(map="VIRIDIAN_FOREST_SOUTH_GATE", warp=0, talk=(7, 4), face="right", usual="labyrinthe", rumour="garçon au chapeau de paille"),
}


def hear(name, league, revealed):
    p = PLACES[name]
    gx.set_event("EVENT_BEAT_ELITE_FOUR", league)
    gx.set_event("EVENT_YELLOW_REVEALED", revealed)
    gx.set_event("EVENT_GOT_POKEDEX", True)
    gx.set_event("EVENT_GIOVANNI_LEFT_GYM", True)  # (Lot 16: until he has left, Viridian's girl speaks of the reopened gym first: johto/b16c_chen)
    Y.goto(gx, p["map"], p["warp"])
    if name == "mother":
        gx.set_bit("wStatusFlags4", C("BIT_GOT_STARTER"))
    pg = Y.talk(gx, p["talk"], p["face"])
    return Y.story(pg)


for name, p in PLACES.items():
    before = hear(name, league=False, revealed=False)
    check(f"{name}: before the League, no rumour", p["rumour"] not in before and len(before) > 10, before[:100])
    after = hear(name, league=True, revealed=False)
    check(f"{name}: after the League, the rumour of the boy in the forest", p["rumour"] in after, after[:160])
    if name == "city":
        check("city: it is the girl's own text that the rumour replaces", "FORET" in after and after != before)
    elif name == "mother":
        check("mother: her usual lines come first", p["usual"] in after, after[:80])
        check("mother: the invitation ends with 'lui rendre visite'", "lui rendre visite" in after, after[-80:])
    else:
        check("gate: 'va le voir' (and the usual warning is replaced)", "Va le voir" in after, after[-60:])
    done = hear(name, league=True, revealed=True)
    check(f"{name}: once she has told her secret, the rumour is over", p["rumour"] not in done and len(done) > 10, done[:100])
    check(f"{name}: and it is the text of before the League again", done == before or p["usual"] is None and done != after, (done[:60], before[:60]))
    if name == "mother":
        gx.snap("mother_invite")

gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
