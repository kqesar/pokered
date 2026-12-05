DEF W2_BgPaletteData  EQU $d000
DEF W2_SprPaletteData EQU $d040

DEF W2_LastBGP  EQU $d080
DEF W2_LastOBP0 EQU $d081
DEF W2_LastOBP1 EQU $d082

; GX 12.2, T1 (docs/t1-renderer.md): a map in Crystal's 192-tile format keeps VRAM tile numbers in wTileMap (the bank
; bit stripped) and its CGB attribute per cell here, in the hole of this bank ($d083-$d1ff, unused by anything else).
DEF W2_T1AttrMap    EQU $d083 ; 20x18 attributes of the map cells of wTileMap ($d083-$d1ea)
DEF W2_T1Active     EQU $d1eb ; 1: the current map is in Crystal's format (set by LoadTilesetHeader, 0 in Kanto)
DEF W2_T1RowCount   EQU $d1ec ; loop counter (no stack use while this bank is mapped)
DEF W2_T1Tmp        EQU $d1ed ; 2 bytes
DEF W2_T1AttrPage   EQU $d1ef ; HIGH of the attribute table of the current tileset (256 bytes, page aligned)
DEF W2_T1VramTileset EQU $d1f0 ; the Johto tileset whose tiles are in VRAM (JohtoT1Tiles): a connection reloads when it differs
DEF W2_T1AttrSrc    EQU $d960 ; 40 attributes of the row or column a step exposes ($d960-$d987)
DEF W2_T1MapAttr    EQU $d1f1 ; byte 0 of Region1MapAttributes for the current map (environment, palette mode): the loaders of 12.6 read it here
DEF W2_T1PalDst     EQU $d1f2 ; JohtoT1LoadPalettes: the offset of the palette being written
DEF W2_T1PalSrc     EQU $d1f3 ; 2 bytes: its next row number in JohtoEnvColors
; $d1f5-$d1ff are still free

; The animated tiles of a Johto tileset (docs/t1-renderer.md "Animated tiles"): its program, copied by JohtoT1Tileset from
; the 52-byte image of the tileset (JohtoT1Anims) so that GbcVBlankHook reads it with plain loads, in VBlank, without a
; ROM bank switch unless a tile is due: cycle length (0 = nothing animates), the frame the timer ticks at, which entry
; runs at each frame of the cycle (entry + 1, 0 = none), and up to 10 entries: tile number (VRAM bank 0), frames pointer.
DEF W2_T1AnimCycle   EQU $d990
DEF W2_T1AnimTick    EQU $d991
DEF W2_T1AnimSched   EQU $d992 ; 20 bytes, $d992-$d9a5: no carry when a frame (0-19) is added to the low byte
DEF W2_T1AnimEntries EQU $d9a6 ; 10 x 3 bytes, $d9a6-$d9c3
DEF W2_T1AnimTimer   EQU $d9c4 ; 0-7, the frame of the water, flowers and the others
DEF W2_T1AnimImageLength EQU 2 + 20 + 3 * 10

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

; GX 11.3 (docs/mon-colors.md): the PAL_* the enemy mon was given (with W2_BattleMonPalette: PAL_MON says "this is a
; species, write its colors"), and the player mon's two normal colors, kept like its palette so that a mon that
; transformed keeps its own colors.
DEF W2_EnemyMonPalette             EQU $d78f
DEF W2_BattleMonColors             EQU $d790 ; 4 bytes, $d790-$d793

; Time-of-day colours (B5.7, color/time_of_day.asm). SetColor tints a palette colour
; through these tables when W2_TintOn is set (outdoor maps at morning / night); 0 = off.
; GX 11.0 (docs/ezflash-goomba.md): the Goomba flags (BIT_EZ_*), set by InitGbcMode, kept by ClearGbcMemory. Not saved.
DEF W2_EzFlags EQU $d7fe

DEF W2_TintOn     EQU $d800
; Per channel (R, G, B), 32 bytes each, the new 5-bit value for each old one. The
; page is fixed: SetColor indexes it with d = HIGH, e = value + $00 / $20 / $40.
DEF W2_TintTables EQU $d900 ; $d900-$d95f

; Crystal's night and morning colours (10.6b, color/time_of_day.asm). Which palette set
; the current map's BG palettes 0-6 take (0 = the day's, from MapPalettes): 1 = morning, 2 = night,
; 3 = morning in Viridian Forest, 4 = night in Viridian Forest. Even and not 0 = night.
; Only the GBC colour style sets it; the RED and YELLOW styles keep the computed filter.
DEF W2_PeriodRows EQU $d801
; The period a fade is going to, and 1 when it blends the palettes of the GBC colour style
DEF W2_FadeTarget EQU $d802
DEF W2_FadeBlend  EQU $d803
DEF W2_BlendStep  EQU $d804 ; 1-8, the part of the way from W2_FadeFrom to W2_FadeTo, in eighths
; One byte per palette (BG 0-7, then objects 0-7): not 0 = SetColor runs this palette's colours
; through W2_TintTables. RED / YELLOW: all but the text palette. GBC: only object palette 6, the
; follower's, when there is one (the other palettes hold Crystal's colours of the period).
DEF W2_TintPalMask EQU $d820 ; $d820-$d82f: SetColor indexes it with e = LOW + palette (no carry)
; Scratch of BlendPalettes: a colour's R, G, B before the blend and after, and the target's
DEF W2_BlendFrom  EQU $d810 ; 3 bytes, the blend is written here
DEF W2_BlendTo    EQU $d813 ; 3 bytes
; The 128 bytes of palette data (W2_BgPaletteData, W2_SprPaletteData) as a fade starts and as
; it ends, one page each; BlendPalettes indexes the three with the same low byte
DEF W2_FadeFrom   EQU $db00 ; $db00-$db7f
DEF W2_FadeTo     EQU $dc00 ; $dc00-$dc7f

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
