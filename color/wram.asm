DEF W2_BgPaletteData  EQU $d000
DEF W2_SprPaletteData EQU $d040

DEF W2_LastBGP  EQU $d080
DEF W2_LastOBP0 EQU $d081
DEF W2_LastOBP1 EQU $d082

; If W2_TileBasedPalettes is set, each number corresponds to a tile. (takes $180 bytes)
; Otherwise this is a 20x18 map of palettes. (takes $168 bytes)
DEF W2_TilesetPaletteMap           EQU $d200

; Each number here corresponds to a tile, but this isn't used for
; overworld sprites. I've got a better system for that.
DEF W2_SpritePaletteMap            EQU $d400

; Palette calculations for wTileMap are stored here before vblank.
DEF W2_ScreenPalettesBuffer        EQU $d500 ; 32x6 bytes (DMA-able), $d500-$d5c0

DEF W2_TownMapLoaded               EQU $d700
DEF W2_TileBasedPalettes           EQU $d701
DEF W2_StaticPaletteMapChanged     EQU $d702 ; Set to a number >=3 if palette map is modified, since the window is drawn in thirds. Only for when TileBasedPalettes == 0.
DEF W2_UseOBP1                     EQU $d703 ; If set, sprite palettes 4-7 use OBP1 instead of OBP0

; These are like W2_BgPaletteData/SprPaletteData, but they account for BGP/OBP0/OBP1.
DEF W2_BgPaletteDataBuffer         EQU $d704
DEF W2_SprPaletteDataBuffer        EQU $d744

DEF W2_BgPaletteDataModified       EQU $d784
DEF W2_SprPaletteDataModified      EQU $d785

; Analagous to StaticPaletteMapChanged, but only used between Pre-vblank and
; actual-vblank routines.
DEF W2_StaticPaletteMapChanged_vbl EQU $d786

; Former value of [hAutoBGTransferDest + 1]. Should be $98 or $9c.
DEF W2_LastAutoCopyDest            EQU $d787

DEF W2_ForceBGPUpdate              EQU $d788
DEF W2_ForceOBPUpdate              EQU $d789

; Set to 0 when vblank has updated W2_PreVBlankWindowPortion. Used to make sure that the
; pre-vblank routines are in sync with the vblank routines.
DEF W2_UpdatedWindowPortion        EQU $d78a

; Set if a row or column on the map was drawn during the current vblank.
DEF W2_DrewRowOrColumn             EQU $d78b

; Palette of the current pokemon (remembered here so pokemon have correct palette when
; transformed)
DEF W2_BattleMonPalette            EQU $d78c

; Used by "WindowTransferBgRowsAndColors" function. Analagous to H_VBCOPYBGNUMROWS.
DEF W2_VBCOPYBGNUMROWS             EQU $d78d

; Set (B8.7) to flip the window's tile map ($9800 / $9C00, LCDC bit 6) at the end of the
; next VBlank: the evolution's swap of the two silhouettes, in one frame. GbcVBlankHook.
DEF W2_FlipWindowMap               EQU $d78e

; Time-of-day colours (B5.7, color/time_of_day.asm). SetColor tints a palette colour
; through these tables when W2_TintOn is set (outdoor maps at morning / night); 0 = off.
DEF W2_TintOn     EQU $d800
; Per channel (R, G, B), 32 bytes each, the new 5-bit value for each old one. The
; page is fixed: SetColor indexes it with d = HIGH, e = value + $00 / $20 / $40.
DEF W2_TintTables EQU $d900 ; $d900-$d95f

; In bank 1, the stack starts at $dfff. So, that's also the stack here when bank 2 is
; loaded. Don't use anything too close to there.

; WRAM bank 3 (GX). Same rules as bank 2: map it without pushing anything, the
; stack is at the top of switchable WRAM.

; Tiles under a list menu (rows 12-17) while its move info box is shown, see
; engine/menus/list_menu_info.asm.
DEF W3_ListMenuBottomTiles EQU $d000 ; 20x6 bytes

; WRAM bank 4 (B8.7, free otherwise): the work map of the evolution silhouettes, see
; engine/movie/evolution.asm. A row of walls, 58 x 58 cells (a 56 x 56 picture in a ring
; of free ones), a row of walls: $d000-$dd97. Then the seeds of the fill: a software stack
; of 127 cell addresses in one page, so the CPU stack stays shallow (an interrupt runs its
; handler on bank 1 with the SP it finds). $df00-$dfff is left to the CPU stack.
DEF W4_SilhouetteMap EQU $d03a
DEF W4_SilhouetteLost EQU $dd98 ; not 0: a seed was dropped, the page was full
DEF W4_SilhouetteSeeds EQU $de00 ; $de00-$deff, indexed by e

; WRAM bank 5 (B8.7, free otherwise): the BG map $9800-$9a3f (tile ids, then attributes)
; as it was before the evolution scene, which uses it for the second silhouette.
DEF W5_EvoBGMap EQU $d000 ; $d000-$d47f
