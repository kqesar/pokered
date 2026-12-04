"""Helpers shared by the evolution tests of tools/gx/tests/happiness/ (B5.9, see
docs/happiness.md): a party mon of any species, the Rare Candy / stone flows through the
real menus, the evolution data read from the source, and Crystal's rules written again
independently of the game's code.
"""
import re
from pathlib import Path

import happiness_tools as H

ROOT = Path(__file__).resolve().parents[2]
PARTY_STRUCT = H.PARTY_STRUCT
HAPPINESS_TO_EVOLVE = 220            # Crystal's values, not read back from the game
TR_ANYTIME, TR_MORNDAY, TR_NITE = 1, 2, 3
LIST, MENU, PARTY = "DisplayListMenuID", "HandleMenuInput", "DisplayPartyMenu"


def _name_bytes(name):
    """Charmap bytes of an upper-case name, '@'-terminated."""
    out = []
    for ch in name:
        out.append(0x7F if ch == " " else 0x80 + ord(ch) - ord("A") if ch.isalpha() else 0xE8)
    return out + [0x50]


def camel(const):
    return "".join(w.capitalize() for w in const.split("_"))


def source_evos():
    """species const -> (evolutions, learnset) read from data/pokemon/evos_moves.asm:
    evolutions = [("EVOLVE_X", args...)], learnset = [(level, move)]."""
    text = (ROOT / "data/pokemon/evos_moves.asm").read_text()
    names = {camel(n): n for n in
             re.findall(r"^\s*const (\w+)\s*; \$", (ROOT / "constants/pokemon_constants.asm").read_text(), re.M)}
    parts = re.split(r"^(\w+)EvosMoves:\n", text, flags=re.M)[1:]
    out = {}
    for label, body in zip(parts[::2], parts[1::2]):
        evo_part, _, learn_part = body.partition("; Learnset")
        # an entry is "db EVOLVE_X, args" then "evo_species SPECIES" (11.4 d: the species is a word); the tuple keeps the old shape
        evos = [tuple(a.strip() for a in m.group(1).split(",")) + (m.group(2),)
                for m in re.finditer(r"^\tdb (EVOLVE_\w+, .*)\n\tevo_species (\w+)$", evo_part, re.M)]
        learn = [(int(m.group(1)), m.group(2)) for m in re.finditer(r"^\tdb (\d+), (\w+)$", learn_part, re.M)]
        out[names.get(label, label.upper())] = (evos, learn)
    return out


def growth_rate(species):
    text = (ROOT / f"data/pokemon/base_stats/{species.lower().replace('_', '')}.asm").read_text()
    return re.search(r"db (GROWTH_\w+) ; growth rate", text).group(1)


def exp_at(species, level):
    g, n = growth_rate(species), level
    if g == "GROWTH_MEDIUM_FAST":
        return n ** 3
    if g == "GROWTH_SLOW":
        return 5 * n ** 3 // 4
    if g == "GROWTH_FAST":
        return 4 * n ** 3 // 5
    if g == "GROWTH_MEDIUM_SLOW":
        return max(0, 6 * n ** 3 // 5 - 15 * n ** 2 + 100 * n - 140)
    raise ValueError(g)


def make_mon(gx, slot, species, level, happy, moves=None):
    """Turn party slot `slot` into `species` at `level` with happiness `happy`, the exp of
    that level, `moves` (default one move) and the species name as nickname."""
    base = slot * PARTY_STRUCT
    c = gx.const(species)
    gx.w8("wPartySpecies", c, slot)
    gx.w8("wPartyMon1Species", c, base)
    gx.w8("wPartyMon1Level", level, base)
    H.set_exp(gx, slot, exp_at(species, level))
    H.set_happy(gx, slot, happy)
    moves = moves or ["TACKLE"]
    for i in range(4):
        gx.w8("wPartyMon1Moves", gx.const(moves[i]) if i < len(moves) else 0, base + i)
        gx.w8("wPartyMon1PP", 20 if i < len(moves) else 0, base + i)
    gx.w16("wPartyMon1HP", 30, base)
    for i, b in enumerate(_name_bytes(species.replace("_", " "))):
        gx.w8("wPartyMonNicks", b, slot * 11 + i)


def species_of(gx, slot):
    return gx.species.get(gx.r8("wPartySpecies", slot))


def moves_of(gx, slot):
    """Move constants of party slot `slot` (non-empty ones, as names)."""
    names = {gx.const(m): m for m in {mv for _, (_, learn) in source_evos().items() for _, mv in learn}}
    return [names.get(v, v) for v in
            (gx.r8("wPartyMon1Moves", slot * PARTY_STRUCT + i) for i in range(4)) if v]


def bag_clear(gx):
    gx.w8("wNumBagItems", 0)
    gx.w8("wBagItems", 0xFF)


def _open_party_menu_with(gx, item, slot=None, qty=1):
    """START > ITEM > `item` (USE) > the party menu; with `slot`, the cursor goes there
    and A is pressed."""
    bag_clear(gx)
    idx = gx.give_item(item, qty)
    gx.watch(LIST, MENU, PARTY)
    gx.start_menu("OBJET")
    assert gx.until_called(LIST, None), "bag"
    gx.list_select(idx)
    gx.press("a")
    assert gx.until_called(MENU, None), "USE / TOSS"
    gx.press("a")
    assert gx.until_called(PARTY, None), "party menu"
    gx.until_called(MENU, None, max_frames=120)
    if slot is not None:
        gx.menu_select(slot)
        gx.press("a")


def use_item_on(gx, item, slot, button="a"):
    """Use `item` on party mon `slot` through the real menus and return on the map.
    button "a" lets an evolution run (B would cancel it)."""
    _open_party_menu_with(gx, item, slot)
    gx.tick(150)
    gx.settle(stable=30, button=button)
    if button != "b":
        gx.settle(stable=30, button="b")     # menus still open when nothing evolved


def candy(gx, slot):
    use_item_on(gx, "RARE_CANDY", slot)


def at_time(gx, hour, minute=0):
    """Set the clock and let the overworld loop refresh wTimeOfDay and finish the colors'
    fade of a period change (B5.7: it blocks the loop and swallows a START pressed too soon)."""
    gx.set_rtc(0, hour, minute, 0)
    gx.tick(120)


def party_menu_rows(gx, item):
    """Open the party menu with `item` (a stone): for each party mon the text next to
    its name ("APTE" / "PAS APTE"); returns to the map afterwards."""
    _open_party_menu_with(gx, item)
    gx.tick(20)
    rows = [gx.screen_text(12, 2 * i + 1, 8).strip() for i in range(gx.r8("wPartyCount"))]
    gx.press("b", after=20)
    gx.settle(stable=30, button="b")
    return rows


# ---- Crystal's rule, independent of the game's code
def expected_evolves(entry, happy, hour):
    """True if the happiness entry (TR_x) fires at `happy` and clock hour `hour`
    (night = 18:00-03:59, Crystal's TimesOfDay)."""
    night = hour < 4 or hour >= 18
    if happy < HAPPINESS_TO_EVOLVE:
        return False
    if entry == TR_ANYTIME:
        return True
    return night if entry == TR_NITE else not night


def base_moves(species):
    """The four starting moves of data/pokemon/base_stats/<species>.asm."""
    text = (ROOT / f"data/pokemon/base_stats/{species.lower().replace('_', '')}.asm").read_text()
    line = re.search(r"db ([\w, ]+) ; level 1 learnset", text).group(1)
    return [m.strip() for m in line.split(",") if m.strip() != "NO_MOVE"]


def expected_moves(species, level):
    """The moves a wild / trainer mon of `species` at `level` is created with (Gen 1
    WriteMonMoves): the starting moves, then each learnset move up to `level` in order,
    into a free slot or pushing the first move out."""
    moves = base_moves(species)
    for lv, mv in source_evos()[species][1]:
        if lv > level:
            break
        if mv in moves:
            continue
        if len(moves) == 4:
            moves.pop(0)
        moves.append(mv)
    return moves


def display_names(gx):
    """species constant -> the name the game shows (French, data/pokemon/names.asm,
    in internal index order)."""
    text = (ROOT / "data/pokemon/names.asm").read_text()
    names = re.findall(r'^\tdname "([^"]*)"', text, re.M)
    return {gx.species[i + 1]: n for i, n in enumerate(names) if i + 1 in gx.species}
