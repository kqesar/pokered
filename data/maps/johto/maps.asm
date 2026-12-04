; Region 1's maps, in one bank: SwitchToMapRomBank maps the bank of the current map for the header, the blocks, the
; script and the texts (docs/regions.md). Debug ROM only: maps.asm includes this file under IF DEF(_DEBUG).
SECTION "Region 1 Maps", ROMX

; the map script of a region-1 map: nothing (the VM's tick runs from the RunMapScript hook before it; one stub a bank)
Region1NoScript::
	ret

INCLUDE "data/maps/johto/NewBarkTown.asm"
	t1_includes ; Lot 12.2
INCLUDE "data/maps/johto/ElmsLab.asm"
INCLUDE "data/maps/johto/PlayersHouse1F.asm"
INCLUDE "data/maps/johto/PlayersHouse2F.asm"
INCLUDE "data/maps/johto/GxjTestA.asm"
INCLUDE "data/maps/johto/GxjTestB.asm"
