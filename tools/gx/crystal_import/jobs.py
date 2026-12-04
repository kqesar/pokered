"""The subsets 10.5a builds (docs/crystal-import.md "Jobs").

A job is one tileset subset plus the maps drawn with it. Neighbours listed for a map are the connections whose
3-block strip the subset must be able to draw (Crystal and pokered both read the strip with the current tileset).
"""
from .subset import Job

# Crystal animates tile $14 (water) and $03 (flower) of its outdoor tilesets, exactly the two tiles pokered's
# TILEANIM_WATER_FLOWER hook rewrites: keeping those ids keeps the animation without engine changes.
OUTDOOR_PINS = {0x14: 0x14, 0x03: 0x03}

JOBS = [
    Job("johto_newbark", "JohtoNewBark", "johto", [("NewBarkTown", [("west", "Route29"), ("east", "Route27")])],
        "OVERWORLD", roof="new_bark", roof_group="group 24 (New Bark)", pins=OUTDOOR_PINS),
    Job("lab_elm", "LabElm", "lab", [("ElmsLab", [])], "LAB"),
    Job("house_players_1f", "HousePlayers1F", "players_house", [("PlayersHouse1F", [])], "HOUSE"),
    # InitDecorations: a new game has DECO_FEATHERY_BED and DECO_TOWN_MAP; ToggleMaptileDecorations writes their
    # blocks at tile (0, 4) and (6, 0), i.e. block (0, 2) and (3, 0). Scripted layer: see docs/crystal-import.md.
    Job("room_players_2f", "RoomPlayers2F", "players_room", [("PlayersHouse2F", [])], "REDS_HOUSE_2",
        scripted=[("PlayersHouse2F", 0, 2, 0x1B), ("PlayersHouse2F", 3, 0, 0x1F)]),
]

# Every block a player can place in the room (data/decorations/attributes.asm): beds $1b-$1e, carpets $08-$13
# (three blocks each), posters $1f $23-$25, plants $20-$22.
ALL_DECORATION_BLOCKS = [0x1B, 0x1C, 0x1D, 0x1E, *range(0x08, 0x14), 0x1F, 0x23, 0x24, 0x25, 0x20, 0x21, 0x22]

# Measured, not emitted: what the same subset costs with other neighbours (input for 10.6 and the clustering).
VARIANTS = [
    Job("newbark_alone", "NewBarkAlone", "johto", [("NewBarkTown", [])], "OVERWORLD",
        roof="new_bark", pins=OUTDOOR_PINS),
    Job("newbark_west_strip_only", "NewBarkWest", "johto", [("NewBarkTown", [("west", "Route29")])], "OVERWORLD",
        roof="new_bark", pins=OUTDOOR_PINS),
    Job("room_players_2f_raw", "Room2FRaw", "players_room", [("PlayersHouse2F", [])], "REDS_HOUSE_2"),
    Job("room_players_2f_all_decorations", "Room2FAll", "players_room", [("PlayersHouse2F", [])], "REDS_HOUSE_2",
        extra_blocks=ALL_DECORATION_BLOCKS),
    Job("route29_whole_with_newbark", "Route29Whole", "johto",
        [("NewBarkTown", [("west", "Route29"), ("east", "Route27")]), ("Route29", [("east", "NewBarkTown")])],
        "OVERWORLD",
        roof="new_bark", pins=OUTDOOR_PINS),
]
