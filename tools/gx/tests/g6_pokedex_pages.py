"""G6: extra Pokédex pages (base stats, evolutions), through START > POKéDEX >
DATA for a few species (video)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from harness import GX

gx = GX("g6_pokedex_pages", video=True)
gx.boot_debug()
WAIT, MENU = "PokedexGXWaitForButton", "HandleMenuInput"
gx.watch(WAIT, MENU, "ShowPokedexDataInternal")
for i in range(25):                        # every species seen and owned
    gx.w8("wPokedexOwned", 0xFF, i)
    gx.w8("wPokedexSeen", 0xFF, i)

for species, dex in (("BULBASAUR", 1), ("KADABRA", 64), ("EEVEE", 133), ("TYROGUE", 165)):
    gx.caption = species
    gx.start_menu(0)                       # POKéDEX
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
    page = 0
    while gx.until_called(WAIT, max_frames=900):
        gx.tick(30)
        gx.snap(f"{species.lower()}_{page}")
        page += 1
        gx.press("a")
        if page > 8:
            break
    print(f"{species}: {page} pages after the description")
    gx.press("b", after=30)                # leave the Pokédex
    gx.press("b", after=30)
    gx.settle()
gx.close()
print("video:", gx.video_path)
