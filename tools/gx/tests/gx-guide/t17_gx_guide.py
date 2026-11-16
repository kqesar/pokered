"""17: GX guide in Celadon Dept. Store 4F (video): every topic of the menu, every
page of text (no line may run into the text box border), then RETOUR."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, PROMPT

gx = GX("t17_gx_guide", video=True)
gx.boot_debug()
gx.encounters = False
MENU = "HandleMenuInput"
gx.watch(MENU, "GXGuide")
ok = True
TOPICS = ["OBJETS", "COMBAT", "OPTIONS", "STATS", "EXTRAS", "LIGUE"]


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def text_lines():
    return [gx.screen_text(0, row) for row in (14, 16)]


x, y = gx.warp_door(0, "CELADON_MART_4F", 1)
gx.walk_to(x, y)
gx.wait_ready(extra=30)
gx.settle()
gx.walk_to(8, 5)
gx.press("down")
gx.caption = "GX guide"
gx.press("a", after=20)
assert gx.until_called(MENU), "no topic menu"
gx.tick(20)
menu = [gx.screen_text(12, row, 7).rstrip() for row in range(1, 8)]
check("topic menu", menu == TOPICS + ["RETOUR"], menu)
gx.snap("menu")

for i, topic in enumerate(TOPICS):
    gx.caption = f"GX guide: {topic}"
    gx.menu_select(i)
    pages, bad = 0, []
    menus = gx.hits[MENU]
    for _ in range(40):                    # one press per text wait until the menu is back
        prompts = gx.hits[PROMPT]          # (counted before the press: no wait missed)
        gx.press("a", after=10)
        gx.until(lambda: gx.hits[PROMPT] > prompts or gx.hits[MENU] > menus, None, max_frames=900)
        if gx.hits[MENU] > menus:
            break
        gx.tick(20)                        # the ▼ is drawn
        cursor = [r for r in range(1, 8) if gx.screen_text(11, r, 1) == "▶"]
        if cursor != [i + 1]:
            bad.append(f"cursor on rows {cursor}")
        lines = text_lines()
        print("   ", " / ".join(l[1:19].rstrip() for l in lines))
        # (tiles, not screen_text: an elision like d' is one tile but two characters)
        bad += [l for r, l in zip((14, 16), lines) if gx.tile(18, r) not in (0x7F, 0xEE)]
        if not gx.box_borders_intact():
            bad.append("border overwritten: " + " / ".join(lines))
        gx.snap(f"{i}_{pages}")
        pages += 1
    check(f"{topic}: {pages} pages, nothing under the ▼", 2 <= pages < 40 and not bad, bad)
    gx.tick(10)

gx.caption = "GX guide: RETOUR"
gx.menu_select(len(TOPICS))
gx.press("a", after=30)
gx.settle()
check("back in the overworld", gx.ready())
gx.close()
print("video:", gx.video_path)
print("ALL OK" if ok else "FAILURES")
