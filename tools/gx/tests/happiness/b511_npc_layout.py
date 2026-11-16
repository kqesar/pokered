"""B5.11: the new NPCs fit their maps and did not shift anything: the Fan Club's rater
(7th object, text IDs of the two signs moved up by one: both signs and the other NPCs
still say what they said), the Route 5 and Route 6 entrance houses (their old
residents, including the Route 5 trader, still answer; the brothers' cells are free of
walls, warps and each other, reachable from the door, and the object tables and text
tables agree), Blue's house (Daisy's walking sprite and the TOWN MAP object intact).
Captures in ~/Images/pokemon-gx-tests/happiness/."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import happiness_tools as H

gx = GX("b511_npc_layout")
gx.boot_debug()
gx.encounters = False
check, verdict = H.checker()


def sprites():
    """(picture id, map x, map y) of the NPC slots of the map, as the game loaded them."""
    out = []
    for i in range(1, gx.r8("wNumSprites") + 1):
        out.append((gx.r8("wSprite%02dStateData1PictureID" % i), gx.r8("wSprite%02dStateData2MapX" % i) - 4,
                    gx.r8("wSprite%02dStateData2MapY" % i) - 4))
    return out


def talk_to(cell, face, answers=()):
    gx.walk_to(*cell)
    gx.press(face, after=8)
    gx.press("a", after=30)
    return H.Dialog(gx, answers).run()


def warps():
    return {(gx.r8("wWarpEntries", 4 * i + 1), gx.r8("wWarpEntries", 4 * i)) for i in range(gx.r8("wNumberOfWarps"))}


S = gx.const

# ---------------------------------------------------------------- Pokémon Fan Club
check("the Fan Club is one door from Vermilion", H.enter(gx, "POKEMON_FAN_CLUB", 1), gx.cur_map())
sp = sprites()
check("7 NPCs, the 7th is the middle-aged woman at (4, 5)",
      len(sp) == 7 and sp[6] == (S("SPRITE_MIDDLE_AGED_WOMAN"), 4, 5), sp)
cells = [(x, y) for _, x, y in sp]
check("no two NPCs share a cell", len(set(cells)) == 7, cells)
check("no NPC on a warp", not set(cells) & warps(), (cells, warps()))
grid = gx._walk_grid()
check("the cell in front of the rater (4, 6) and the one at her left (3, 5) are walkable",
      bool(grid.get((4, 6))) and bool(grid.get((3, 5))), (grid.get((4, 6)), grid.get((3, 5))))
gx.snap("fan_club_walk")
d = talk_to((4, 6), "up")
check("the rater answers", "Si tu traites bien" in d.text, d.pages[:1])
gx.settle(stable=10)
d = talk_to((6, 5), "up")
check("the Pikachu fan's neighbour still talks (Pikachu text, cry)", d.pages and "PIKACHU" in d.text.upper(), d.pages)
gx.settle(stable=10)
d = talk_to((1, 1), "up")
check("Fan Club sign 1 still reads its own text", "Ecoutons" in d.text, d.pages)
gx.settle(stable=10)
d = talk_to((2, 1), "right", answers=["n"])           # the chairman (object 5), at (3, 1)
check("the chairman still talks (his offer of the story, or his last words)", bool(d.pages), d.pages)
gx.settle(stable=10)
gx.walk_to(6, 5)                                    # round the south, past the rater, up the east side
gx.walk_to(7, 2)
d = talk_to((6, 1), "up")                           # the way round the table goes by the south, past the rater
check("Fan Club sign 2 still reads its own text (reached from the other side of the room)", "nargue" in d.text, d.pages)
gx.settle(stable=10)
d = talk_to((6, 1), "left")                         # the receptionist, at (5, 1)
check("the receptionist still talks", "bavard" in d.text, d.pages)
gx.settle(stable=10)

# ---------------------------------------------------------------- Route 5 and Route 6 entrance houses
for name, map_const, old_cell, old_key, brother in (
        ("Route 5", "UNDERGROUND_PATH_ROUTE_5", (2, 3), None, "younger"),
        ("Route 6", "UNDERGROUND_PATH_ROUTE_6", (2, 3), "SOUTERRAIN", "older")):
    check(f"{name} entrance: one door from Vermilion", H.enter(gx, map_const, 1), gx.cur_map())
    sp = sprites()
    cells = [(x, y) for _, x, y in sp]
    check(f"{name}: 2 NPCs, the old resident at (2, 3) and the Super Nerd at (5, 3)",
          len(sp) == 2 and sp[0][1:] == (2, 3) and sp[1] == (S("SPRITE_SUPER_NERD"), 5, 3), sp)
    check(f"{name}: no NPC on a warp or the stairs", not set(cells) & warps(), (cells, warps()))
    gx.walk_to(4, 3)
    check(f"{name}: the brother's front cell (4, 3) is reachable from the door", gx.pos() == (4, 3), gx.pos())
    gx.snap(f"{name.lower().replace(' ', '')}_house")
    d = talk_to((4, 3), "right", answers=["n"])
    check(f"{name}: the {brother} brother talks (closed or open, one of his texts)",
          "fermés" in d.text or "Bienvenue" in d.text, d.pages[:2])
    gx.settle(stable=10)
    if old_key:
        d = talk_to((3, 3), "left")
        check(f"{name}: the old girl still says her line", old_key in d.text, d.pages)
        gx.settle(stable=10)
    else:
        gx.watch("DoInGameTradeDialogue")
        d = talk_to((3, 3), "left", answers=["n"])
        check(f"{name}: the trader still opens her trade (a yes / no, then a refusal)",
              d.menus and d.menus[0][0] == "yesno", (d.menus, d.pages[:2]))
        gx.settle(stable=10)

# ---------------------------------------------------------------- Blue's house
check("Blue's house: one door from Pallet Town", H.enter(gx, "BLUES_HOUSE", 1, town="PALLET_TOWN", warp_index=1),
      gx.cur_map())
sp = sprites()
check("Blue's house keeps 3 objects (two Daisys and the TOWN MAP)", len(sp) == 3 and sp[0][0] == S("SPRITE_DAISY")
      and sp[1][0] == S("SPRITE_DAISY") and sp[2][0] == S("SPRITE_POKEDEX"), sp)
gx.set_event("EVENT_GOT_POKEDEX", False)
gx.set_event("EVENT_GOT_TOWN_MAP", False)
gx.set_rtc(0, 15, 0)
gx.tick(12)
d = talk_to((2, 4), "up")
check("Daisy sitting, no Pokédex yet, at 15:00: the old text, no grooming", "labo" in d.text and not d.menus, d.pages)
gx.settle(stable=10)
gx.close()
ok = verdict()
sys.exit(0 if ok else 1)
