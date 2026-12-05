; Region 1's maps: SwitchToMapRomBank maps the bank of the current map for the header, the blocks, the script and the texts
; (docs/regions.md). Debug ROM only: maps.asm includes this file under IF DEF(_DEBUG).
SECTION "Region 1 Maps", ROMX

; the map script of a debug map: nothing (the VM's tick runs from the RunMapScript hook before it; the stub is in the bank of the
; debug maps that follow it, which is where RunMapScript looks for it). The 224 converted maps have a stub of their own.
Region1NoScript::
	ret

IF DEF(_DEBUG) ; the two test maps (12.3) are not in the release ROM
INCLUDE "data/maps/johto/GxjTestA.asm"
INCLUDE "data/maps/johto/GxjTestB.asm"
ENDC

; Lot 12.4: the 224 maps, each in its own section (the bank of its header, blocks, events, scripts and texts)
INCLUDE "data/maps/johto/r1_includes.asm"

; Lot 14w: the wild data of region 1 (data/wild/johto_wild.asm) is in main.asm, section "Wild Data": ReadWildByte reads the
; data of every map from the bank of NothingWildMons, so Johto's tables must share it.

SECTION "Region 1 Sprites", ROMX

INCLUDE "engine/overworld/johto_sprites.asm" ; Lot 14s: the loader and the tables of the pictures (docs/johto-sprites.md)
INCLUDE "data/sprites/johto_gfx.asm" ; the sheets, a few sections of their own
