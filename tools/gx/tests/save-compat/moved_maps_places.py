"""The places of the saves made by OLD releases (9.0 and 8.0) that b102_moved_maps.py loads with the current build.

Why these places (docs/save-v5.md, "ROM-derived fields refreshed on load"): CONTINUE used to take the map header, the
ROM addresses of the blocks, texts and script, and the tileset pointers from the save. A build that moved a map in ROM
broke the saves made there. The 9.0 -> 10.2 build moved Route 22's gate (it grew to 10 x 9) and Bill's house behind it;
the 8.0 -> 9.0 build had already moved 70 maps (the Day Care, Saffron's Pokémon Center, Victory Road 1F...).

Each place: the release that made the file, the map to enter (through warp 1 of it, from the first map of the base
save) and the cell to stand on when saving; `steps` are keys pressed before saving (a door, to be on the outside).
The file is tools/gx/tests/save-compat/fixtures/moved_<name>.sav (make_moved_maps_saves.py rebuilds them).
"""

# name, ver (release), enter = (map, warp id of the first map's warp 1 -> it), walk = cells walked to / keys pressed,
# cell = where the file is saved, at = the map it is saved in (default: `enter`), moved = the new build must move the player
PLACES = [
    # the old gate (5 x 4 blocks): cells that are floor in it, walls or carpet in the new hall
    dict(name="gate_4_5", ver="90", enter=("ROUTE_22_GATE", 1), walk=[(4, 5)], cell=(4, 5), moved=True),
    dict(name="gate_5_1", ver="90", enter=("ROUTE_22_GATE", 1), walk=[(5, 1)], cell=(5, 1), moved=True),
    dict(name="gate_1_3", ver="90", enter=("ROUTE_22_GATE", 1), walk=[(1, 3)], cell=(1, 3), moved=True),
    dict(name="gate_8_4", ver="90", enter=("ROUTE_22_GATE", 1), walk=[(8, 4)], cell=(8, 4), moved=True),
    # Bill's house moved in bank 7 behind the gate
    dict(name="bill_4_4", ver="90", enter=("BILLS_HOUSE", 1), walk=[(4, 4)], cell=(4, 4)),
    # the two routes, just outside the gate (their warps hold the old gate's warp ids)
    dict(name="r22_8_6", ver="90", enter=("ROUTE_22_GATE", 1), walk=[(4, 6), "down"], at="ROUTE_22", cell=(8, 6)),
    dict(name="r23_7_138", ver="90", enter=("ROUTE_23", 1), walk=[(7, 138)], cell=(7, 138)),
    # controls: three more banks (6, 0x12, 0x15), one with the GATE tileset (the dungeon-tileset path of LoadTilesetHeader)
    dict(name="pallet_7_10", ver="90", enter=("PALLET_TOWN", 1), walk=[(7, 10)], cell=(7, 10)),
    dict(name="diner_3_6", ver="90", enter=("CELADON_DINER", 1), walk=[(3, 6)], cell=(3, 6)),
    dict(name="forestgate_5_5", ver="90", enter=("VIRIDIAN_FOREST_SOUTH_GATE", 3), walk=[(5, 5)], cell=(5, 5)),
    # 8.0 saves in maps that 9.0 moved
    dict(name="daycare_2_4_v80", ver="80", enter=("DAYCARE", 1), walk=[(2, 4)], cell=(2, 4)),
    dict(name="saffron_pc_v80", ver="80", enter=("SAFFRON_POKECENTER", 1), walk=[(3, 5)], cell=(3, 5)),
    dict(name="victoryroad_v80", ver="80", enter=("VICTORY_ROAD_1F", 1), walk=[], cell=(8, 17)),
    # 7.0 saves (before 8.0 moved 75 maps, 9.0 another 70): Saffron's Pokémon Center, and Pewter's Gym, whose blocks alone moved
    dict(name="saffron_pc_v70", ver="70", enter=("SAFFRON_POKECENTER", 1), walk=[(3, 5)], cell=(3, 5)),
    dict(name="pewtergym_v70", ver="70", enter=("PEWTER_GYM", 1), walk=[(4, 11)], cell=(4, 11)),
]

# what the current build must do with the place (b102_moved_maps.py):
# the map, its sources, a text to read (the cell of an NPC or a sign that stays put, words of its text: the test
# walks next to it) and a way out (stand, key, map or "last": wLastMap, as the save has it)
MAPS = {
    "ROUTE_22_GATE": dict(sym="Route22Gate", blk="Route22Gate", text=((3, 6), ["MONT ARGENT"]),
                          out=((9, 16), "down", "ROUTE_22")),
    "BILLS_HOUSE": dict(sym="BillsHouse", blk="BillsHouse", text=((6, 5), ["Yhah"]),
                        out=((3, 6), "down", "last")),
    "ROUTE_22": dict(sym="Route22", blk="Route22", text=((7, 11), ["LIGUE"]),
                     out=((8, 6), "up", "ROUTE_22_GATE")),
    "ROUTE_23": dict(sym="Route23", blk="Route23", text=None, out=((7, 138), "down", "ROUTE_22_GATE")),
    "PALLET_TOWN": dict(sym="PalletTown", blk="PalletTown", text=((7, 9), ["BOURG PALETTE"]),
                        out=((12, 12), "up", "OAKS_LAB")),
    "CELADON_DINER": dict(sym="CeladonDiner", blk="CeladonDiner", text=((5, 3), ["Miam"]),
                          out=((3, 6), "down", "last")),
    "VIRIDIAN_FOREST_SOUTH_GATE": dict(sym="ViridianForestSouthGate", blk="ViridianForestSouthGate",
                                       text=((8, 4), ["JADE"]), out=((4, 6), "down", "last")),
    "DAYCARE": dict(sym="Daycare", blk="Daycare", text=((2, 3), ["évolué"]), out=((2, 6), "down", "last")),
    "PEWTER_GYM": dict(sym="PewterGym", blk="PewterGym", text=None, out=((4, 12), "down", "last")),
    "SAFFRON_POKECENTER": dict(sym="SaffronPokecenter", blk="SaffronPokecenter", text=None,
                               out=((3, 6), "down", "last")),
    "VICTORY_ROAD_1F": dict(sym="VictoryRoad1F", blk="VictoryRoad1F", text=None, out=None),
}
