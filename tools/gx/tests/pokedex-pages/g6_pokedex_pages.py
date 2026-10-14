"""G6: extra Pokédex pages (base stats, evolutions), through START > POKéDEX >
DATA for a few species (video)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("g6_pokedex_pages", video=True)
gx.boot_debug()
# PokedexGXWaitForButton loops on its own label, so its hook counts iterations, not
# waits: the pages are counted with PokedexGXShowPage (once per page drawn)
WAIT, MENU, PAGE = "PokedexGXWaitForButton", "HandleMenuInput", "PokedexGXShowPage"
gx.watch(WAIT, MENU, PAGE, "ShowPokedexDataInternal")
for i in range(25):                        # every species seen and owned
    gx.w8("wPokedexOwned", 0xFF, i)
    gx.w8("wPokedexSeen", 0xFF, i)

ok = True
# base stats page + one evolution page per 2 evolutions
for species, dex, expected in (("BULBASAUR", 1, 2), ("KADABRA", 64, 2), ("EEVEE", 133, 5),
                               ("TYROGUE", 165, 3)):
    gx.caption = species
    gx.start_menu("POKéDEX")                       # POKéDEX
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
    assert gx.until_called(WAIT, max_frames=900)  # the description
    gx.tick(30)
    gx.snap(f"{species.lower()}_0")
    page = 0
    while page < 8:
        shown = gx.hits[PAGE]
        gx.press("a")
        if not gx.until(lambda: gx.hits[PAGE] > shown, None, max_frames=300):
            break                          # A on the last page left the data screen
        page += 1
        gx.tick(30)
        gx.snap(f"{species.lower()}_{page}")
    print(f"{'OK  ' if page == expected else 'FAIL'} {species}: {page} pages after the description (expected {expected})")
    ok &= page == expected
    gx.press("b", after=30)                # leave the Pokédex
    gx.press("b", after=30)
    gx.settle()
gx.close()
print("video:", gx.video_path)
print("ALL OK" if ok else "FAILURES")
