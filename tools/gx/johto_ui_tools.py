"""Helpers of the Lot 12.5 tests (tools/gx/tests/johto/b125_*.py): the Fly menu, the Town Map and the trainer card of the debug ROM
(docs/johto-town-map.md), and Crystal's data as the reference (landmarks, fly points, the French names)."""
import pathlib
import re

CRYSTAL = pathlib.Path("~/wd/pokecrystal").expanduser()
FRENCH = pathlib.Path("~/wd/pokecrystal-mobile-fra").expanduser()
JOHTO_FIRST, KANTO_FIRST = 1, 47  # Crystal's LANDMARK_NEW_BARK_TOWN .. LANDMARK_SILVER_CAVE, then LANDMARK_PALLET_TOWN


def landmarks():
    """[(constant, x, y, French name)] of Crystal's 46 Johto landmarks, from its own tables (the name's soft line break is a space)."""
    names = []
    for line in (CRYSTAL / "constants/landmark_constants.asm").read_text().splitlines():
        m = re.match(r"\s*const (LANDMARK_\w+)", line)
        if m:
            names.append(m.group(1))
    rows = []
    for line in (FRENCH / "data/maps/landmarks.asm").read_text().splitlines():
        m = re.match(r"\s*landmark\s+(-?\d+),\s*(-?\d+),\s*(\w+)", line)
        if m:
            rows.append((int(m.group(1)), int(m.group(2)), m.group(3)))
    fr = dict(re.findall(r'(\w+):\s*db "(.*)@"', (FRENCH / "data/maps/landmarks.asm").read_text()))
    out = []
    for i in range(JOHTO_FIRST, KANTO_FIRST):
        x, y, label = rows[i]
        out.append((names[i], x, y, fr[label].replace("¯", " ").replace("%", "")))
    return out


def fly_points():
    """Crystal's Johto Flypoints in its order: [(landmark constant, spawn constant)], and the spawn points {spawn: (map, x, y)}."""
    cr = CRYSTAL
    fly = [m.groups() for m in (re.match(r"\s*db (LANDMARK_\w+),\s*SPAWN_(\w+)", l) for l in (cr / "data/maps/flypoints.asm").read_text().splitlines()) if m]
    consts = [m.group(1) for m in (re.match(r"\s*const SPAWN_(\w+)", l) for l in (cr / "constants/map_data_constants.asm").read_text().splitlines()) if m]
    sp = [re.match(r"\s*spawn (\w+),\s*(-?\d+),\s*(-?\d+)", l) for l in (cr / "data/maps/spawn_points.asm").read_text().splitlines()]
    sp = [m for m in sp if m]
    spawns = {c: (m.group(1), int(m.group(2)), int(m.group(3))) for c, m in zip(consts, sp)}
    lm = [c for c, *_ in landmarks()]
    return [(a, b) for a, b in fly if a in lm], spawns


def field_move(gx, label):
    """START > POKéMON > the first Pokémon > `label` (a French move name in its submenu). Returns the submenu's entries."""
    gx.start_menu("POKéMON")
    gx.tick(40)
    gx.press("a", after=30)
    gx.tick(20)
    entries = []
    for r in range(0, 18):
        t = gx.screen_text(11, r, 8).strip()
        if t and "│" not in t and "─" not in t and gx.screen_text(9, r, 1) == "│":
            entries.append((r, t))
    rows = [t for _, t in entries]
    assert label in rows, rows
    row = [r for r, t in entries if t == label][0]
    first = entries[0][0]
    for _ in range((row - first) // 2):
        gx.press("down", after=6)
    gx.press("a", after=30)
    return rows


def open_town_map(gx):
    """The Town Map item from the bag (the bag index is a list index: list_select)."""
    gx.give_item("TOWN_MAP", 1)
    gx.start_menu("OBJET")
    gx.tick(40)
    gx.list_select(gx.bag_index("TOWN_MAP"))
    gx.press("a", after=20)
    gx.press("a", after=2)
    gx.tick(90)


def oam(gx, sprite):
    """(y, x, tile, attr) of OAM entry `sprite` in the shadow OAM."""
    a = gx.addr("wShadowOAM") + 4 * sprite
    return tuple(gx.mem(a + i) for i in range(4))


def landmark_oam(x, y):
    """The OAM Y, X of the top-left of a 16x16 sprite centred on a landmark of Crystal's table (x, y)."""
    return y + 16 - 8, x + 8 - 8
