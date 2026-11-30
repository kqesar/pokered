"""G17: Shiny Charm (video). The Game Designer (Celadon Mansion 3F) gives it once,
with the Diploma, when the Pokédex is complete; every text line is checked against
the ▼ column. Unit part: RollWildMonDVs rolls the DVs once without the charm, up
to 3 times with it, and stops at the first shiny roll."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, PROMPT

gx = GX("g17_shiny_charm", video=True)
gx.boot_debug()
gx.encounters = False
C = gx.const
gx.watch("IsShinyDVs", "IsLeadShiny", "DisplayDiploma", "GiveItem")
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def bag_qty(item):
    n = gx.r8("wNumBagItems")
    return sum(gx.r8("wBagItems", 2 * i + 1) for i in range(n) if gx.r8("wBagItems", 2 * i) == C(item))


def rolls():
    gx.w8("wIsInBattle", 0)                        # not an alpha context
    n, lead = gx.hits["IsShinyDVs"], gx.hits["IsLeadShiny"]
    gx.call("RollWildMonDVs")
    # (the follower asks IsLeadShiny, which ends in IsShinyDVs, on every OverworldLoop iteration: not a roll)
    return (gx.hits["IsShinyDVs"] - n) - (gx.hits["IsLeadShiny"] - lead)


# ---------------------------------------------------------------- unit
check("one roll without the charm", rolls() == 1)

# ---------------------------------------------------------------- the gift
for i in range(25):                                # every species owned
    gx.w8("wPokedexOwned", 0xFF, i)
x, y = gx.warp_door(0, "CELADON_MANSION_3F", 1)   # (6, 1): the stairs that reach the room
gx.walk_to(x, y)
gx.wait_ready(extra=30)
gx.walk_to(2, 4)
gx.press("up")
gx.caption = "Game Designer: Diploma + Shiny Charm"
gx.press("a", after=10)
bad, pages, diplomas = [], 0, gx.hits["DisplayDiploma"]
for _ in range(40):
    prompts = gx.hits[PROMPT]
    gx.until(lambda: gx.hits[PROMPT] > prompts or gx.hits["DisplayDiploma"] > diplomas, None, max_frames=900)
    if gx.hits["DisplayDiploma"] > diplomas:
        break
    gx.tick(20)
    lines = [gx.screen_text(0, r) for r in (14, 16)]
    print("   ", " / ".join(l[1:19].rstrip() for l in lines))
    bad += [l for l in lines[1:] if l[18] not in " ▼"]      # the ▼ column of the bottom line
    if not gx.box_borders_intact():                     # nothing over the borders
        bad.append("border overwritten: " + " / ".join(lines))
    gx.snap(f"text_{pages}")
    pages += 1
    gx.press("a", after=10)
check("texts within the box", not bad, bad)
check("Diploma shown", gx.hits["DisplayDiploma"] > diplomas)
gx.tick(90)
gx.snap("diploma")
gx.settle()
check("SHINY CHARM received once", bag_qty("SHINY_CHARM") == 1 and gx.event("EVENT_GOT_SHINY_CHARM"),
      f"in bag {bag_qty('SHINY_CHARM')}")
gives = gx.hits["GiveItem"]
gx.press("a", after=10)
gx.settle()
check("no second charm", bag_qty("SHINY_CHARM") == 1 and gx.hits["GiveItem"] == gives)

# ---------------------------------------------------------------- unit, with the charm
counts = [rolls() for _ in range(20)]
check("three rolls with the charm (no shiny met)", all(c == 3 for c in counts), counts)
bank, addr = gx.sym["IsShinyDVs"]
shiny = bytes([0xFA, 0xAA])                        # Atk 15, Def/Spd/Spc 10


def force_shiny(_):
    gx.w8("wEnemyMonDVs", shiny[0])
    gx.w8("wEnemyMonDVs", shiny[1], 1)


gx.pb.hook_deregister(bank, addr)
gx.pb.hook_register(bank, addr, force_shiny, None)
gx.w8("wIsInBattle", 0)
gx.call("RollWildMonDVs")
dvs = gx.r8("wEnemyMonDVs") << 8 | gx.r8("wEnemyMonDVs", 1)
check("a shiny roll is kept", dvs == 0xFAAA, hex(dvs))
gx.close()
print("video:", gx.video_path)
print("ALL OK" if ok else "FAILURES")
