"""B5.3 (data): the GX species, items and moves in French.
Data level (no emulator): every species name fits the 10-tile field, items 13, moves 13 (B8.2: the real 13-letter names),
the Pokédex categories 10, every Pokédex text is 6 lines of at most 18 tiles (17 on the last
line of a page) and none of the names is the old English one.
Screens: the Pokédex entry of Crobat, Blissey, Espeon, Tyranitar and Annihilape (name,
category, both text pages), the bag (items), a battle against a GX species (name on the
HUD, "sauvage"), and the move list of a mega-evolved Mewtwo with the GX moves
(captures in ~/Images/pokemon-gx-tests/french/b53_data_*.png)."""
import re
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO
from check_text import width
from gx_dex import EXTRA

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def table(path, kind):
    return re.findall(r'^\s*%s "((?:[^"\\]|\\.)*)"' % kind, (REPO / path).read_text(encoding="utf-8"), re.M)


species = table("data/pokemon/names.asm", "dname")
items = table("data/items/names.asm", "li")
moves = table("data/moves/names.asm", "li")
GX_SPECIES = ("STEELIX PICHU MELO TOUDOUDOU NOSTENFER JOLIFLOR TARPAUD MENTALI NOCTALI ROIGADA CIZAYOX HYPOROI PORYGON2 "
              "DEBUGANT KAPOERA LIPPOUTI ELEKID MAGBY LEUPHORIE EMBRYLEX YMPHECT TYRANOCIF GALEKID GALEGON GALEKING DRABY "
              "DRACKHAUS DRATTAK MIME_JR PTIRAVI GOINFREX MAGNEZONE COUDLANGUE RHINASTOC BOULDENEU ELEKABLE MAGANON "
              "PHYLLALI GIVRALI PORYGON-Z NYMPHALI COURROUSIN").replace("MIME_JR", "MIME~JR.").split()
gx_species = [n.replace("~", " ") for n in GX_SPECIES if n.replace("~", " ") in species]
gx_items = items[items.index("PEAU METAL"):][:35] + ["CABLE LINK"]
gx_moves = moves[moves.index("MACHOUILLE"):][:24]

# ---------------------------------------------------------------- data level
check("42 GX species (Steelix included), 24 moves, 36 items found", (len(gx_species), len(gx_moves), len(gx_items)) == (42, 24, 36),
      (len(gx_species), len(gx_moves), len(gx_items), gx_items[-3:], gx_moves[-2:]))
check("species names fit 10 tiles", all(width(n) <= 10 for n in species), [n for n in species if width(n) > 10])
check("item names fit 13 tiles", all(width(n) <= 13 for n in items), [n for n in items if width(n) > 13])
check("move names fit 13 tiles", all(width(n) <= 13 for n in moves), [n for n in moves if width(n) > 13])
check("Hidden Power (B8.3) is PUISS. CACHEE, exactly 13 tiles, followed by the five moves of B9.12 (the last is ATTRACTION)",
      moves[-6] == "PUISS. CACHEE" and width(moves[-6]) == 13 and moves[-5:] == ["DANSE PLUIE", "ZENITH", "TEMPETESABLE", "CHUTE NEIGE", "ATTRACTION"],
      (moves[-6:], width(moves[-6])))
old_english = {"CROBAT", "BLISSEY", "ESPEON", "TYRANITAR", "ANNIHILAPE", "SLOWKING", "SALAMENCE", "LEAFEON",
               "SYLVEON", "SCIZOR", "KINGDRA", "BAGON", "MUNCHLAX", "HAPPINY", "IGGLYBUFF", "CLEFFA"}
check("no GX species keeps its English name", not old_english & set(species), old_english & set(species))
english_words = re.findall(r"\b(?:STONE|CASE|CHARM|KEY|SCALE|COAT|ROCK|DISC|KISS|CLAW|TAIL|HEAD|WIND|PULSE|SLASH|BLAST|GLEAM|ROUGH|"
                           r"MASH|CANNON|OUTRAGE|BREATH|SCISSOR|FEINT|SHADOW|DARK|IRON|FAIRY|SWEET|DRAIN|NIGHT)\b",
                           " ".join(gx_items + gx_moves))
check("no English word in the GX item and move names", not english_words, english_words)
check("French names in the tables", "NOSTENFER" in species and "GEMME SESAME" in items and "DRACO-GRIFFE" in moves)

entries = (REPO / "data/pokemon/dex_entries.asm").read_text(encoding="utf-8")
cats = dict(re.findall(r"\n(\w+)DexEntry:\n\tdb \"([^\"@]*)@\"", entries))
gx_cats = {k: v for k, v in cats.items() if k.upper() in
           {c.replace("_", "") for c, _ in EXTRA}}
check("Pokédex category of every GX species, at most 10 tiles", len(gx_cats) == 42 and all(width(c) <= 10 for c in gx_cats.values()),
      (len(gx_cats), {k: v for k, v in gx_cats.items() if width(v) > 10}))
check("categories are French", not {"BAT", "FROG", "SUN", "MOONLIGHT", "VIRTUAL", "ARMOR", "FLOWER", "KISS"} & set(gx_cats.values()))

text = (REPO / "data/pokemon/dex_text_gx.asm").read_text(encoding="utf-8") + (REPO / "data/pokemon/dex_text.asm").read_text(encoding="utf-8")
texts = dict(re.findall(r"_(\w+)DexEntry::\n((?:[^_\n][^\n]*\n|\n)*?\tdex)", text))
gx_texts = {k: v for k, v in texts.items() if k.upper() in {c.replace("_", "") for c, _ in EXTRA}}
bad = []
for k, body in gx_texts.items():
    lines = re.findall(r'\t(?:text|next|page) "([^"]*)"', body)
    limits = [18, 18, 17, 18, 18, 18]  # the last line holds the final period
    if not (4 <= len(lines) <= 6) or not lines[-1].endswith(".") or any(width(l) > limits[i] for i, l in enumerate(lines)):
        bad.append((k, [(l, width(l)) for l in lines]))
check("every GX Pokédex text: at most 2 pages of 3 lines, 18 tiles (17 before the ▼), ends with a period", len(gx_texts) == 42 and not bad, (len(gx_texts), bad))
english = re.compile(r"\b(the|and|its|it's|with|that|when|from)\b", re.I)
check("no English in the Pokédex texts", not any(english.search(l) for b in gx_texts.values()
                                                  for l in re.findall(r'"([^"]*)"', b)), None)

# ---------------------------------------------------------------- screens
gx = GX("b53_data")
gx.boot_debug()
gx.encounters = False
C = gx.const
MENU = "HandleMenuInput"
gx.watch(MENU, "ShowPokedexDataInternal", "PokedexGXWaitForButton", "DisplayListMenuID", "DisplayBattleMenu")
gx.fill_dex_flags()  # (11.4 e: the flags of the debug ROM's second range too, or the list ends at 195 and the rows the test counts to are not there)


def screen():
    return [gx.screen_text(0, r, 20) for r in range(18)]


def dump():
    return " | ".join(r.rstrip() for r in screen() if r.strip(" ?"))


def has(*needles):
    text = "\n".join(screen())
    return all(n in text for n in needles)


def leave_dex():
    gx.press("b", after=30)
    gx.press("b", after=30)
    gx.settle()


order = [c for c, _ in EXTRA]
EXPECT = {
    "CROBAT": ("NOSTENFER", "CHOVSOURIS", ["Il vole en silence", "dans l'obscurité"], ["ailes. Même très", "l'entend pas"]),
    "BLISSEY": ("LEUPHORIE", "BONHEUR", ["Celui qui mange un", "peu de l'oeuf de"], ["plaisant avec tout", "le monde"]),
    "ESPEON": ("MENTALI", "SOLEIL", ["En analysant les", "courants d'air"], ["climat ou les", "adversaire"]),
    "TYRANITAR": ("TYRANOCIF", "ARMURE", ["Son corps ne peut", "être blessé par"], ["physique. Il pense", "battre"]),
    "ANNIHILAPE": ("COURROUSIN", "SINGEFURAX", ["Il anéantit ses", "adversaires"], ["animés par la rage", "enfouie au fond de"]),
}
for sp, (name, cat, page1, page2) in EXPECT.items():
    dex = 152 + order.index(sp)
    gx.caption = sp
    gx.start_menu("POKéDEX")
    assert gx.until_called(MENU, None, max_frames=900)
    gx.tick(20)
    pages, row = divmod(dex - 1, 7)
    for _ in range(pages):
        gx.press("right", after=8)
    for _ in range(row):
        gx.press("down", after=8)
    gx.press("a")
    assert gx.until_called(MENU, None)
    gx.press("a")                                   # INFO
    assert gx.until_called("ShowPokedexDataInternal", None)
    gx.tick(240)
    gx.snap(f"{sp.lower()}_1")
    d = dump()
    check(f"{sp}: name, category, TAI / PDS", has(name, cat, "TAI", "PDS"), d)
    check(f"{sp}: first page of the text", all(s in "\n".join(screen()) for s in page1), d)
    gx.press("a", after=10)
    gx.tick(120)
    gx.snap(f"{sp.lower()}_2")
    d = dump()
    check(f"{sp}: second page of the text", all(s in "\n".join(screen()) for s in page2), d)
    leave_dex()

# bag: item names (scroll the list to its end)
gx.caption = "Bag"
for it in ("KEY_STONE", "MEWTWONITE_X", "SHINY_CHARM", "SUN_STONE", "KINGS_ROCK", "DRAGON_SCALE"):
    gx.give_item(it)
gx.start_menu("OBJET")
assert gx.until_called("DisplayListMenuID", None)
gx.tick(20)
shown = set()
for i in range(40):
    for r in (4, 6, 8, 10):
        shown.add(gx.screen_text(6, r, 13).strip())
    if i in (0, 20, 38):
        gx.snap(f"bag_{i}")
    gx.press("down", after=6)
for name in ("GEMME SESAME", "MEWTWOITE X", "CHARME CHROMA", "PIERRE SOLEIL", "ROCHE ROYALE", "ECAILLE DRACO"):
    check(f"bag lists {name}", name in shown, sorted(shown))
gx.settle()

# a mega-evolved Mewtwo against a GX species: names on the HUD, GX moves in the FIGHT menu
gx.caption = "Battle: NOSTENFER, MEGA MEWTWO X"
gx.give_item("KEY_STONE")
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.w8("wCurEnemyLevel", 100)
gx.w8("wCurOpponent", C("CROBAT"))
assert gx.battle_menu(), "no battle"
check("battle: NOSTENFER on the enemy HUD", has("NOSTENFER"), dump())
gx.w8("wBattleMonMoves", C("GROWL"), 0)
gx.w8("wBattleMonMoves", C("DRAGON_CLAW"), 1)
gx.w8("wBattleMonMoves", C("DRAGON_PULSE"), 2)
gx.w8("wBattleMonMoves", C("ZEN_HEADBUTT"), 3)
for i in range(4):
    gx.w8("wBattleMonPP", 40, i)
gx.press("a", after=10)                             # FIGHT
gx.until_called(MENU, None, max_frames=120)
gx.tick(20)
gx.snap("moves")
check("FIGHT menu lists the French GX moves", has("DRACO-GRIFFE", "DRACO-CHOC", "PSYKOUD'BOUL"), dump())
gx.press("start", after=20)                         # MEGA X chosen
check("mega chosen (MEWTWO X)", gx.r8("wPlayerMegaChoice") == C("MEGA_MEWTWO_X"), gx.r8("wPlayerMegaChoice"))
gx.press("a")                                       # GROWL
gx.until(lambda: gx.r8("wPlayerMegaForm") == C("MEGA_MEWTWO_X"), "a", max_frames=2500)
gx.until_called("DisplayBattleMenu", "a", max_frames=2500)
gx.until_called(MENU, None, max_frames=120)
gx.tick(20)
gx.snap("mega_battle")
check("mega Mewtwo: ◆ mark, MEWTWO and NOSTENFER on the HUDs", gx.tile(9, 7) == 0xDD and has("MEWTWO", "NOSTENFER"), dump())
gx.press("a", after=10)
gx.until_called(MENU, None, max_frames=120)
gx.tick(20)
gx.snap("mega_moves")
check("mega: GX moves still French", has("DRACO-GRIFFE", "DRACO-CHOC", "PSYKOUD'BOUL"), dump())
gx.press("b", after=10)
gx.run_away()
gx.close()
print("ALL OK" if ok else "FAILURES")
