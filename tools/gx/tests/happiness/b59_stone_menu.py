"""B5.9 party menu "APTE" / "PAS APTE" check when a stone is used (the menu reads the
evolution entries one at a time because Eevee has 8, more than wEvoDataBuffer holds, and
now has 3-byte happiness entries between 4-byte stone ones). For every stone that any
species uses, the text next to each party mon must be "APTE" exactly when the evolution
data has that stone for it; happiness entries (Golbat, Pichu, Eevee's Espeon / Umbreon)
never make a stone usable, whatever the happiness. Eevee is checked in several slots."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import happiness_tools as H
import evolution_tools as E

gx = GX("b59_stone_menu")
gx.boot_debug()
gx.encounters = False
check, verdict = H.checker()
src = E.source_evos()

STONES = sorted({e[1] for evos, _ in src.values() for e in evos if e[0] == "EVOLVE_ITEM" and e[1].endswith("_STONE")})
check("the stones used by the evolution data", STONES == sorted(["FIRE_STONE", "THUNDER_STONE", "WATER_STONE",
                                                               "LEAF_STONE", "ICE_STONE", "SHINY_STONE", "SUN_STONE",
                                                               "MOON_STONE", "OVAL_STONE"]), STONES)


def wants(species, stone):
    return any(e[0] == "EVOLVE_ITEM" and e[1] == stone for e in src[species][0])


PARTIES = (
    # Eevee first, last and in the middle; happy mons that evolve by happiness
    (("EEVEE", 70), ("GOLBAT", 255), ("PICHU", 255), ("NIDORINA", 100), ("GLOOM", 100), ("EEVEE", 255)),
    (("CLEFAIRY", 100), ("EEVEE", 220), ("MUNCHLAX", 255), ("CHANSEY", 255), ("EEVEE", 0), ("VULPIX", 100)),
    (("ESPEON", 255), ("UMBREON", 255), ("CROBAT", 255), ("PIKACHU", 100), ("RAICHU", 100), ("EEVEE", 255)),
)
for n, party in enumerate(PARTIES):
    for slot, (species, happy) in enumerate(party):
        E.make_mon(gx, slot, species, 30, happy)
    gx.w8("wPartyCount", 6)
    for stone in STONES:
        gx.caption = f"party {n}, {stone}"
        rows = E.party_menu_rows(gx, stone)
        expected = ["APTE" if wants(sp, stone) else "PAS APTE" for sp, _ in party]
        check(f"party {n} + {stone}: {', '.join(r for r in rows)}", rows == expected, f"expected {expected}")
    if n == 0:
        gx.snap("eevee_sun_stone_menu")

# the menu screens, for the record: Eevee with a Fire Stone and a Sun Stone
for species, happy in (("EEVEE", 255),):
    for slot in range(6):
        E.make_mon(gx, slot, species if slot == 1 else "GOLBAT", 30, happy)
for stone in ("FIRE_STONE", "SUN_STONE"):
    E._open_party_menu_with(gx, stone)
    gx.tick(20)
    gx.snap(f"menu_{stone.lower()}")
    rows = [gx.screen_text(12, 2 * i + 1, 8).strip() for i in range(6)]
    check(f"Eevee in slot 1, {stone}: only Eevee is {'APTE' if stone == 'FIRE_STONE' else 'never APTE'}",
          rows[1] == ("APTE" if stone == "FIRE_STONE" else "PAS APTE") and rows[0] == rows[2] == "PAS APTE", rows)
    gx.press("b", after=20)
    gx.settle(stable=30, button="b")

gx.close()
sys.exit(0 if verdict() else 1)
