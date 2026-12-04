; Region 1's maps, in one bank: SwitchToMapRomBank maps the bank of the current map for the header, the blocks, the
; script and the texts (docs/regions.md). Debug ROM only: maps.asm includes this file under IF DEF(_DEBUG).
SECTION "Region 1 Maps", ROMX

INCLUDE "data/maps/johto/NewBarkTown.asm"
INCLUDE "data/maps/johto/ElmsLab.asm"
INCLUDE "data/maps/johto/PlayersHouse1F.asm"
INCLUDE "data/maps/johto/PlayersHouse2F.asm"
