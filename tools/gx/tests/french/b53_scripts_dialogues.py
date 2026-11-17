"""B5.3 (map scripts and small data files): the French dialogues GX added, played through
the real maps (captures in ~/Images/pokemon-gx-tests/french/b53_scripts_*.png). Key French
phrases are asserted: Bill's PC link, the Game Designer's Shiny Charm, the Cinnabar fossil,
the Indigo Plateau lobby (Oak's Key Stone and rematch, the Battle Maniac), the SURF / CUT
prompts, the follower's word, and the NORMAL / DIFFICILE menu string."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO

gx = GX("b53_scripts_dialogues")
gx.boot_debug()
gx.encounters = False
C = gx.const
YESNO = "DisplayTwoOptionMenu"
gx.watch(YESNO, "HandleMenuInput", "WaitForTextScrollButtonPress")
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def bag_qty(item):
    n = gx.r8("wNumBagItems")
    return sum(gx.r8("wBagItems", 2 * i + 1) for i in range(n) if gx.r8("wBagItems", 2 * i) == C(item))


def talk(cell, face):
    gx.walk_to(*cell)
    gx.press(face)
    gx.press("a", after=20)


def rows():
    return [gx.screen_text(1, r, 18).rstrip() for r in (14, 16)]


def read(label, answer=None, max_presses=40):
    """Play the open dialogue: sample the two text rows every few frames (the box prints
    letter by letter), press A at each wait. A two-option menu is answered with `answer`
    ("a" = YES, "b" = NO). Returns the transcript: the distinct lines seen, one per row."""
    seen, shot = [], 0
    for _ in range(max_presses):
        for _ in range(8):
            gx.tick(6)
            for r in rows():
                if r and (not seen or seen[-1] != r):
                    seen.append(r)
        if answer and gx.r8("wTextBoxID") == C("TWO_OPTION_MENU"):
            gx.snap(f"{label}_{shot}")
            gx.press(answer, after=30)
            answer = None
            continue
        if gx.ready():
            break
        if shot < 8:
            gx.snap(f"{label}_{shot}")
            shot += 1
        gx.press("a", after=4)
    gx.settle(stable=20)
    return "\n".join(seen)


def phrases(name, text, *needles):
    missing = [n for n in needles if n not in text]
    check(name, not missing, f"missing {missing}\n{text}" if missing else f"{len(needles)} phrases")


# ---------------------------------------------------------------- Bill's PC link
gx.caption = "Bill: PC added to the START menu"
gx.set_event("EVENT_GOT_SS_TICKET", True)
gx.set_event("EVENT_GOT_BOX_LINK", False)
for toggle, show in (("TOGGLE_BILL_POKEMON", False), ("TOGGLE_BILL_1", True)):
    gx.w8("wToggleableObjectIndex", C(toggle))
    gx.call("ShowObject" if show else "HideObject")
x, y = gx.warp_door(0, "BILLS_HOUSE", 1)
gx.walk_to(x, y)
gx.wait_ready(extra=30)
talk((4, 5), "up")
t = read("bill")
phrases("Bill links his PC", t, "Ah, et j'ai relié", "mon PC à ton", "menu START!", "Choisis PC pour",
        "PC a été ajouté", "au menu!")

# ---------------------------------------------------------------- Game Designer: Shiny Charm
gx.caption = "Game Designer: CHARMECHROMA"
for i in range(25):
    gx.w8("wPokedexOwned", 0xFF, i)
gx.fly_to("CELADON_CITY")
x, y = gx.warp_door(0, "CELADON_MANSION_3F", 1)
gx.walk_to(x, y)
gx.wait_ready(extra=30)
gx.walk_to(2, 4)
gx.press("up")
gx.press("a", after=10)
t = read("designer", max_presses=60)
phrases("Shiny Charm in French", t, "Tiens, prends", "CHARMECHROMA!", "reçoit", "un CHARMECHROMA!",
        "chromatiques", "souvent pour toi!")
check("charm given once", bag_qty("SHINY_CHARM") == 1 and gx.event("EVENT_GOT_SHINY_CHARM"), bag_qty("SHINY_CHARM"))

# ---------------------------------------------------------------- Cinnabar lab: the other fossil
gx.caption = "Cinnabar lab: the other fossil"
gx.set_event("EVENT_BEAT_ELITE_FOUR", True)
gx.set_event("EVENT_GOT_DOME_FOSSIL", True)
gx.set_event("EVENT_GOT_HELIX_FOSSIL", False)
gx.set_event("EVENT_GOT_OTHER_FOSSIL", False)
gx.fly_to("CINNABAR_ISLAND")
gx.walk_to(6, 9)
gx.wait_ready(extra=30)
gx.walk_to(16, 4)
gx.wait_ready(extra=30)


def talk_scientist():
    for _ in range(10):
        x = gx.r8("wSpriteStateData2", 1 * 16 + 5) - 4
        gx.walk_to(x, 3)
        gx.press("up")
        gx.press("a", after=30)
        if gx.r8("wFontLoaded") & 1:
            return True
    return False


assert talk_scientist()
t = read("fossil")
phrases("fossil dialogue", t, "Ah, au fait!", "Notre équipe a", "fossile au MONT", "SELENITE.", "C'est à toi de le",
        "ressusciter.", "Tiens, prends-le!", "reçoit")
check("fossil given", bag_qty("HELIX_FOSSIL") == 1, bag_qty("HELIX_FOSSIL"))

# ---------------------------------------------------------------- Indigo Plateau lobby
gx.caption = "Indigo Plateau lobby: Oak and the Battle Maniac"
gx.set_event("EVENT_BEAT_ELITE_FOUR", False)
gx.set_event("EVENT_GOT_KEY_STONE", False)
gx.fly_to("INDIGO_PLATEAU")
gx.walk_to(9, 5)
gx.wait_ready(extra=30)
talk((3, 10), "left")                                  # OAK at (2, 10)
t = read("lobby_oak_early")
phrases("Oak before the League", t, "CHEN: La LIGUE", "t'attend,")
talk((13, 9), "right")                                 # the Battle Maniac at (14, 9)
t = read("lobby_maniac_early")
phrases("Battle Maniac before the League", t, "Je ne combats que", "les plus forts.", "Reviens quand tu",
        "seras CHAMPION!")

gx.set_event("EVENT_BEAT_ELITE_FOUR", True)
talk((3, 10), "left")
t = read("lobby_oak_key_stone")
phrases("Oak gives the Key Stone", t, "CHEN: ", "Toi et tes", "POKéMON ne faites", "qu'un.", "prouve. Tiens!",
        "reçoit", "une GEMME SESAME!", "MEGA-GEMME d'un", "MEGA-EVOLUER en", "Appuie sur START",
        "dans le menu des", "attaques, une", "fois par combat!", "CELADOPOLE vend", "les MEGA-GEMMES.")
check("Oak names CELADOPOLE (the French city name)", not any("CELADON" in line for line in t), t)
check("key stone given", gx.event("EVENT_GOT_KEY_STONE") and bag_qty("KEY_STONE") == 1, bag_qty("KEY_STONE"))
talk((3, 10), "left")
t = read("lobby_oak_rematch", answer="b")
phrases("Oak rematch offer, answered NO", t, "Laisse-moi tester", "l'équipe qui a", "battu la LIGUE...",
        "avec les mêmes", "Prêt?", "CHEN: Quand tu", "veux!")
talk((13, 9), "right")
t = read("lobby_maniac_rematch", answer="b")
phrases("Battle Maniac rematch offer, answered NO", t, "CHAMPION! Je", "connais des", "dresseurs de tout", "KANTO.",
        "Veux-tu en", "affronter un?", "Reviens quand", "tu veux!")

# ---------------------------------------------------------------- field move prompts
gx.caption = "SURF prompt"
gx.fly_to("PALLET_TOWN")
x, y, face = gx.find_water_spot()
gx.walk_to(x, y)
gx.press(face)
gx.settle(stable=20)
gx.press("a", after=20)
assert gx.until_called(YESNO, max_frames=900), "no SURF prompt"
gx.tick(40)
line = " / ".join(rows())
check("SURF prompt", "Utiliser SURF" in line and "avec " in line and line.endswith("?"), line)
gx.snap("surf_prompt")
gx.press("b", after=30)                                # NO
gx.settle()

gx.caption = "CUT prompt and the follower's word"
gx.w8("wPartyMon1Moves", C("CUT"), 1)             # the first party mon knows CUT
gx.fly_to("VERMILION_CITY")
tiles, grid = gx.map_tiles(), gx._walk_grid()
reach, queue = {gx.pos()}, [gx.pos()]
for c in queue:                                        # cells reachable on foot
    for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        n = (c[0] + dx, c[1] + dy)
        if n not in reach and grid.get(n):
            reach.add(n)
            queue.append(n)
spot = next(((c[0] + dx, c[1] + dy, face) for c, t in tiles.items() if t == 0x3D
             for dx, dy, face in ((0, 1, "up"), (0, -1, "down"), (1, 0, "left"), (-1, 0, "right"))
             if (c[0] + dx, c[1] + dy) in reach), None)
check("cut tree found in Vermilion", spot is not None, spot)
gx.walk_to(spot[0], spot[1])
gx.press(spot[2])
gx.settle(stable=20)
gx.press("a", after=20)
assert gx.until_called(YESNO, max_frames=900), "no CUT prompt"
gx.tick(40)
line = " / ".join(rows())
check("CUT prompt", "Utiliser COUPE" in line and "avec " in line and line.endswith("?"), line)
gx.snap("cut_prompt")
gx.press("b", after=30)
gx.settle()

# ---------------------------------------------------------------- the DIFFICILE menu string
src = (REPO / "data/yes_no_menu_strings.asm").read_text()
check("difficulty menu string", 'db   "NORMAL"\n\tnext "DIFFICILE@"' in src)

gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
