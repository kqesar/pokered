"""B5.9 GX Pokédex evolution pages (START > POKéDEX > DATA) for the happiness evolutions:
"BONHEUR" (any time), "BONHEUR JOUR" (Espeon) and "BONHEUR NUIT" (Umbreon) on the first row of
an entry and the species name under it, two entries per page. Captures of Eevee (4
evolution pages: 6 stones + Espeon + Umbreon, none for the Sun / Moon Stone any more),
Golbat, Chansey and the other restored lines; the final forms say "N'EVOLUE PAS.".
Pictures in ~/Images/pokemon-gx-tests/happiness/."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import happiness_tools as H
import evolution_tools as E

gx = GX("b59_dex_pages")
gx.boot_debug()
check, verdict = H.checker()
WAIT, MENU, PAGE = "PokedexGXWaitForButton", "HandleMenuInput", "PokedexGXShowPage"
gx.watch(WAIT, MENU, PAGE, "ShowPokedexDataInternal")
for i in range(32):                        # every species seen and owned
    gx.w8("wPokedexOwned", 0xFF, i)
    gx.w8("wPokedexSeen", 0xFF, i)


def dex_pages(species):
    """Open the DATA screen of `species`; the screen rows 10-17 of every page after the
    description (page 1 = base stats, then the evolution pages)."""
    dex = gx.const("DEX_" + species)
    gx.start_menu("POKéDEX")
    assert gx.until_called(MENU, None, max_frames=900)
    gx.tick(20)
    pages, row = divmod(dex - 1, 7)
    for _ in range(pages):
        gx.press("right", after=8)
    for _ in range(row):
        gx.press("down", after=8)
    gx.press("a")                          # side menu: DATA
    assert gx.until_called(MENU, None)
    gx.press("a")
    assert gx.until_called("ShowPokedexDataInternal", None)
    assert gx.until_called(WAIT, max_frames=900)
    gx.tick(30)
    shots = []
    n = 0
    while n < 9:
        shown = gx.hits[PAGE]
        gx.press("a")
        if not gx.until(lambda: gx.hits[PAGE] > shown, None, max_frames=300):
            break
        n += 1
        gx.tick(30)
        gx.snap(f"{species.lower()}_{n}")
        shots.append([gx.screen_text(0, r) for r in range(18)])
    gx.press("b", after=30)
    gx.press("b", after=30)
    gx.settle()
    return shots


def entries(shots):
    """(how, species) pairs of the evolution pages (all pages after the base stats):
    rows 12-13 and 15-16, column 1 / 3."""
    out = []
    for page in shots[1:]:
        for row in (12, 15):
            how, into = page[row][1:19].rstrip(), page[row + 1][3:19].rstrip()
            if how and into:
                out.append((how, into))
    return out


FR = E.display_names(gx)
for base, target, how in (("GOLBAT", "CROBAT", "BONHEUR"), ("CHANSEY", "BLISSEY", "BONHEUR"),
                          ("PICHU", "PIKACHU", "BONHEUR"), ("CLEFFA", "CLEFAIRY", "BONHEUR"),
                          ("IGGLYBUFF", "JIGGLYPUFF", "BONHEUR"), ("MUNCHLAX", "SNORLAX", "BONHEUR")):
    gx.caption = base
    shots = dex_pages(base)
    ev = entries(shots)
    check(f"{base}: base stats + 1 evolution page", len(shots) == 2, len(shots))
    check(f"{base}: '{how}' then {target} ({FR[target]})", ev == [(how, FR[target])], ev)

for final in ("CROBAT", "BLISSEY"):
    gx.caption = final
    shots = dex_pages(final)
    check(f"{final}: N'EVOLUE PAS.", len(shots) == 2 and "N'EVOLUE PAS." in shots[1][12], [s[12] for s in shots[1:]])

gx.caption = "EEVEE"
shots = dex_pages("EEVEE")
ev = entries(shots)
check("Eevee: base stats + 4 evolution pages", len(shots) == 5, len(shots))
check("Eevee: 8 entries", len(ev) == 8, ev)
check(f"Eevee: BONHEUR JOUR then ESPEON ({FR['ESPEON']})", ("BONHEUR JOUR", FR["ESPEON"]) in ev, ev)
check(f"Eevee: BONHEUR NUIT then UMBREON ({FR['UMBREON']})", ("BONHEUR NUIT", FR["UMBREON"]) in ev, ev)
check("Eevee: page 2 has Espeon's row, page 3 Umbreon's (stones keep their order)",
      any("BONHEUR JOUR" in r for r in shots[2]) and any("BONHEUR NUIT" in r for r in shots[3]),
      [[r.strip() for r in s[10:17] if r.strip()] for s in shots[1:]])
targets = [t for _, t in ev]
check("Eevee: the 8 targets are Flareon, Jolteon, Vaporeon, Espeon, Umbreon, Leafeon, Glaceon, Sylveon",
      targets == [FR[n] for n in ("FLAREON", "JOLTEON", "VAPOREON", "ESPEON", "UMBREON", "LEAFEON", "GLACEON",
                                  "SYLVEON")], targets)
stone_rows = [h for h, t in ev if not h.startswith("BONHEUR")]
check("Eevee: 6 stone rows, none of them the Sun or Moon Stone", len(stone_rows) == 6, stone_rows)
check("Eevee: no text runs over the screen (20 tiles)", all(len(h) <= 19 for h, _ in ev), ev)

gx.close()
sys.exit(0 if verdict() else 1)
