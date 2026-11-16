"""6: field moves without teaching HMs (video). A party mon that can learn an HM the
player owns gets that field move in its party menu (after the field moves it
knows, 4 at most), the A-button prompts pick it (SURF end to end, CUT / STRENGTH /
FLASH by unit calls), and FLY opens the fly map. Without the HM nothing changes."""
import re
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO

FIELD = ["CUT", "FLY", "SURF", "STRENGTH", "FLASH", "DIG", "TELEPORT", "SOFTBOILED"]
HMS = ["CUT", "FLY", "SURF", "STRENGTH", "FLASH"]


def learnset(species):
    src = (REPO / f"data/pokemon/base_stats/{species.lower()}.asm").read_text()
    body = re.search(r"tmhm (.*?)(?<!\\)\n", src, re.S).group(1)
    return set(re.findall(r"\w+", body.replace("\\", " ")))


gx = GX("f6_field_moves_no_hm", video=True)
gx.boot_debug()
gx.encounters = False
C = gx.const
MENU = "HandleMenuInput"
gx.watch(MENU, "DisplayTwoOptionMenu", "ChooseFlyDestination")
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


PARTY = [("LAPRAS", ["WATER_GUN"]), ("PIDGEOT", ["GUST"]), ("MEW", ["DIG", "TELEPORT", "POUND"])]
gx.w8("wPartyCount", len(PARTY))                   # (the debug party has a Pidgey with SURF)
gx.w8("wPartySpecies", 0xFF, len(PARTY))
for i, (sp, moves) in enumerate(PARTY):
    gx.w8("wPartySpecies", C(sp), i)
    gx.w8("wPartyMon1Species", C(sp), i * 44)
    for k in range(4):
        gx.w8("wPartyMon1Moves", C(moves[k]) if k < len(moves) else 0, i * 44 + k)
    for k, ch in enumerate(sp + "@"):
        gx.w8("wPartyMonNicks", 0x50 if ch == "@" else 0x80 + ord(ch) - ord("A"), i * 11 + k)


# the submenu prints the French names (data/moves/field_move_names.asm)
FRENCH = {"COUPE": "CUT", "VOL": "FLY", "FORCE": "STRENGTH", "TUNNEL": "DIG", "E-COQUE": "SOFTBOILED"}


def submenu(slot):
    """Field moves of the party menu's submenu for `slot` (top to bottom)."""
    gx.start_menu("POKéMON")
    gx.until(lambda: "Sélectionnez" in gx.screen_text(0, 14), None, max_frames=900)
    gx.tick(20)
    gx.menu_select(slot)
    gx.press("a")
    gx.until_called(MENU, None, max_frames=300)
    gx.tick(20)
    words = []
    for r in range(18):
        for w in re.findall(r"[A-Z\-]+", gx.screen_text(8, r, 12)):
            w = FRENCH.get(w, w)
            if w in FIELD:
                words.append(w)
    return words


def close_menus():
    gx.press("b", after=20)
    gx.press("b", after=30)
    gx.settle()


def expected(sp, moves, with_hms):
    known = [m for m in moves if m in FIELD]
    extra = [m for m in HMS if with_hms and m not in moves and m in learnset(sp)]
    return (known + extra)[:4]


gx.caption = "No HM in the bag"
for slot, (sp, moves) in enumerate(PARTY[:2]):
    got = submenu(slot)
    check(f"{sp} without HMs", got == expected(sp, moves, False), got)
    close_menus()
before = gx.call("FindPartyMonForFieldMove", {"D": C("SURF")})
check("prompt helper: nobody without the HM", not before["F"] & 0x10, before["F"])

for hm in HMS:
    gx.give_machine(f"HM_{hm}")   # (in the TM case, as received in game)
for slot, (sp, moves) in enumerate(PARTY):
    gx.caption = f"HMs owned: {sp}"
    got = submenu(slot)
    exp = expected(sp, moves, True)
    check(f"{sp} with the HMs (learnset)", got == exp, f"{got} expected {exp}")
    gx.snap(f"submenu_{sp.lower()}")
    close_menus()
check("MEW: 4 field moves at most", len(expected("MEW", PARTY[2][1], True)) == 4)

for move, slot in (("CUT", None), ("STRENGTH", None), ("FLASH", None)):
    r = gx.call("FindPartyMonForFieldMove", {"D": C(move)})
    who = gx.r8("wWhichPokemon")
    first = next(i for i, (sp, mv) in enumerate(PARTY) if move in mv or move in learnset(sp))
    check(f"prompt helper: {move} by party mon {first}", r["F"] & 0x10 and who == first, f"carry {r['F'] & 0x10}, mon {who}")

gx.caption = "FLY from the party menu"
gx.start_menu("POKéMON")
gx.until(lambda: "Sélectionnez" in gx.screen_text(0, 14), None, max_frames=900)
gx.tick(20)
gx.menu_select(1)                                  # PIDGEOT
gx.press("a")
gx.until_called(MENU, None, max_frames=300)
gx.tick(10)
gx.menu_select(0)                                  # FLY (its only field move)
flies = gx.hits["ChooseFlyDestination"]
gx.press("a")
gx.until(lambda: gx.hits["ChooseFlyDestination"] > flies, None, max_frames=600)
gx.tick(60)
check("FLY opens the fly map", gx.hits["ChooseFlyDestination"] > flies)
gx.snap("fly_map")
gx.press("b", after=60)
gx.settle()

gx.caption = "SURF prompt with LAPRAS"
x, y, face = gx.find_water_spot()
gx.walk_to(x, y)
gx.press(face)
gx.settle(stable=20)
gx.press("a", after=20)
assert gx.until_called("DisplayTwoOptionMenu", max_frames=900), "no SURF prompt"
gx.until_called(MENU, None, max_frames=120)
gx.tick(20)
line = gx.screen_text(1, 14, 18) + gx.screen_text(1, 16, 18)
check("prompt names LAPRAS", "LAPRAS" in line, line)
gx.snap("surf_prompt")
gx.press("a")                                      # YES
gx.until(lambda: gx.r8("wWalkBikeSurfState") == 2, "a", max_frames=900)
gx.settle()
check("surfing without knowing SURF", gx.r8("wWalkBikeSurfState") == 2, gx.r8("wWalkBikeSurfState"))
gx.snap("surfing")
gx.close()
print("video:", gx.video_path)
print("ALL OK" if ok else "FAILURES")
