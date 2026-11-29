"""B6.4: eggs and the Day Care gentleman. His "only one POKéMON" rule counts the mons that are
not eggs (a party of one mon and eggs is refused before the menu), an egg picked in his menu
is refused with the NOEGG text and the menu stays, and a mon that is not an egg is kept as
usual with the eggs untouched."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("b64_daycare_eggs", video=False, feature="breeding")
gx.boot_debug()
gx.encounters = False
C = gx.const
EGG = C("EGG")
YESNO, MENU = "DisplayTwoOptionMenu", "HandleMenuInput"
gx.watch(YESNO, MENU, "DisplayPartyMenu")
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def talk():
    gx.walk_to(2, 2)                       # the gentleman stands at (2, 3)
    gx.press("down")
    gx.press("a", after=20)


def lines():
    seen = []
    for k in range(400):
        gx.tick()
        for y in (14, 16):
            line = gx.screen_text(1, y, 18).strip()
            if line and line not in seen:
                seen.append(line)
        if k % 40 == 39:
            gx.press("a", after=0)
    return " ".join(seen)


def leave():
    """Out of the conversation (the loop above keeps pressing A: it may have started another)."""
    for _ in range(4):
        gx.press("b", after=30)
    gx.settle()


x, y = gx.warp_door(0, "DAYCARE", 1)
gx.walk_to(x, y)
gx.wait_ready(extra=30)

# one mon that can fight and five eggs: "you only have one POKéMON"
for i in range(1, 6):
    gx.make_egg(i, cycles=20 + i)
talk()
assert gx.until_called(YESNO)
gx.until_called(MENU, None, max_frames=120)
gx.press("a")                              # yes
n = gx.hits["DisplayPartyMenu"]
text = lines()
check("one mon and eggs: refused before the party menu", gx.hits["DisplayPartyMenu"] == n and "qu'un POK" in text, text)
check("nothing left the party", gx.r8("wPartyCount") == 6 and gx.r8("wDayCareInUse") == 0)
leave()

# two mons and four eggs: an egg is refused, a mon is kept
gx.set_mem(gx.addr("wPartySpecies") + 1, gx.mem(gx.addr("wPartyMon1") + 44))   # slot 1: a mon again (its struct's species)
gx.w16("wPartyMon1HP", 100, 44)
for k in range(4):                         # no HM move: the Day Care refuses those
    gx.w8("wPartyMon1Moves", C("TACKLE") if k == 0 else 0, 44 + k)
talk()
assert gx.until_called(YESNO)
gx.until_called(MENU, None, max_frames=120)
gx.press("a")
assert gx.until_called("DisplayPartyMenu")
gx.until_called(MENU, None, max_frames=120)
gx.tick(20)
gx.snap("a_daycare_menu")
gx.menu_select(2)                          # an egg
gx.press("a", after=1)
text = ""
for _ in range(300):
    gx.tick()
    text = " ".join(gx.screen_text(1, y, 18).strip() for y in range(13, 17)).strip()
    if "faire cela" in text:
        break
gx.tick(10)
gx.snap("b_egg_refused")
gx.press("a", after=60)                    # the arrow of the text: the menu comes back
check("an egg in the Day Care menu: refused", "OEUF" in text and gx.r8("wDayCareInUse") == 0 and gx.r8("wPartyCount") == 6, text)
gx.until_called(MENU, None, max_frames=300)
gx.tick(20)
gx.menu_select(1)                          # the Mew
gx.press("a")
gx.settle()
check("a mon is kept, the eggs stay", gx.r8("wDayCareInUse") == 1 and gx.r8("wPartyCount") == 5
      and sum(1 for i in range(5) if gx.mem(gx.addr("wPartySpecies") + i) == EGG) == 4,
      (gx.r8("wDayCareInUse"), gx.r8("wPartyCount")))
gx.close()
print("all OK" if ok else "FAILURES")
raise SystemExit(0 if ok else 1)
