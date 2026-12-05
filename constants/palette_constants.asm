; pal/blk packets
; SetPalFunctions indexes (see engine/gfx/palettes.asm)
	const_def
	const SET_PAL_BATTLE_BLACK         ; $00
    const SET_PAL_BATTLE               ; $01
    const SET_PAL_TOWN_MAP             ; $02
    const SET_PAL_STATUS_SCREEN        ; $03
    const SET_PAL_POKEDEX              ; $04
    const SET_PAL_SLOTS                ; $05
    const SET_PAL_TITLE_SCREEN         ; $06
    const SET_PAL_NIDORINO_INTRO       ; $07
    const SET_PAL_GENERIC              ; $08
    const SET_PAL_OVERWORLD            ; $09
    const SET_PAL_PARTY_MENU           ; $0A
    const SET_PAL_POKEMON_WHOLE_SCREEN ; $0B
    const SET_PAL_GAME_FREAK_INTRO     ; $0C
    const SET_PAL_TRAINER_CARD         ; $0D
    const SET_PAL_OAK_INTRO            ; $0E
    const SET_PAL_NAMING_SCREEN        ; $0F
    const SET_PAL_BATTLE_AFTER_BLACK   ; $10

DEF SET_PAL_PARTY_MENU_HP_BARS EQU $fc
DEF SET_PAL_DEFAULT EQU $ff

; sgb palettes
; SuperPalettes indexes (see data/sgb/sgb_palettes.asm)
	const_def
    const PAL_ROUTE     ; $00
    const PAL_PALLET    ; $01
    const PAL_VIRIDIAN  ; $02
    const PAL_PEWTER    ; $03
    const PAL_CERULEAN  ; $04
    const PAL_LAVENDER  ; $05
    const PAL_VERMILION ; $06
    const PAL_CELADON   ; $07
    const PAL_FUCHSIA   ; $08
    const PAL_CINNABAR  ; $09
    const PAL_INDIGO    ; $0A
    const PAL_SAFFRON   ; $0B
    const PAL_TOWNMAP   ; $0C
    const PAL_LOGO1     ; $0D
    const PAL_LOGO2     ; $0E
    const PAL_EXP       ; $0F
	const PAL_MEWMON    ; $10
	const PAL_BLUEMON   ; $11
	const PAL_REDMON    ; $12
	const PAL_CYANMON   ; $13
	const PAL_PURPLEMON ; $14
	const PAL_BROWNMON  ; $15
	const PAL_GREENMON  ; $16
	const PAL_PINKMON   ; $17
	const PAL_YELLOWMON ; $18
	const PAL_GRAYMON   ; $19
	const PAL_SLOTS1    ; $1A
	const PAL_SLOTS2    ; $1B
	const PAL_SLOTS3    ; $1C
	const PAL_SLOTS4    ; $1D
	const PAL_BLACK     ; $1E
	const PAL_GREENBAR  ; $1F
	const PAL_YELLOWBAR ; $20
	const PAL_REDBAR    ; $21
	const PAL_BADGE     ; $22
	const PAL_CAVE      ; $23
	const PAL_GAMEFREAK ; $24
; first entries shared with the original games (see data/sgb/sgb_palettes_classic.asm)
DEF NUM_CLASSIC_PALS EQU const_value
	const PAL_MON        ; GX 11.3: neutral base of the species palettes, colours 1-2 come from MonColors
    	const PAL_YOUNGSTER
    	const PAL_BUGCATCHER
    	const PAL_LASS
    	const PAL_SAILOR
    	const PAL_JR_TRAINER_M
    	const PAL_JR_TRAINER_F
    	const PAL_POKEMANIAC
    	const PAL_SUPERNERD
    	const PAL_HIKER
    	const PAL_BIKER
    	const PAL_BURGLAR
    	const PAL_ENGINEER
    	const PAL_JUGGLER
    	const PAL_FISHERMAN
    	const PAL_SWIMMER
    	const PAL_CUEBALL
    	const PAL_GAMBLER
    	const PAL_BEAUTY
    	const PAL_PSYCHIC
    	const PAL_ROCKER
    	const PAL_JUGGLER2
    	const PAL_TAMER
    	const PAL_BIRDKEEPER
    	const PAL_BLACKBELT
    	const PAL_GARY1
    	const PAL_OAK
    	const PAL_CHIEF
    	const PAL_SCIENTIST
    	const PAL_GIOVANNI
    	const PAL_ROCKET
    	const PAL_COOLTRAINER_M
    	const PAL_COOLTRAINER_F
    	const PAL_BRUNO
    	const PAL_BROCK
    	const PAL_MISTY
    	const PAL_LT_SURGE
    	const PAL_ERIKA
    	const PAL_KOGA
    	const PAL_BLAINE
    	const PAL_SABRINA
    	const PAL_GENTLEMAN
    	const PAL_GARY2
    	const PAL_GARY3
    	const PAL_LORELEI
    	const PAL_CHANNELER
    	const PAL_AGATHA
    	const PAL_LANCE
    	const PAL_HERO
    	const PAL_EGG
    	const PAL_STRAW_HAT ; GX 11.x: the trainer class YELLOW (docs/yellow.md)
INCLUDE "constants/johto_trainer_palettes.asm" ; GX 14t: the Johto trainer classes' palettes (r1_classes.py)
DEF NUM_SGB_PALS EQU const_value

; LoadMonColors (color/mon_colors.asm) gets its parameters in d and e, the only registers a far call keeps:
; d = the low byte of the species id, e = the palette and the rest of the id.
DEF BIT_MON_COLORS_OBJECT EQU 3 ; e bit 3: an object palette, else a background palette
DEF BIT_MON_COLORS_SHINY  EQU 4 ; e bit 4: the shiny pair, else the normal one (GBC sprite style only)
DEF MON_COLORS_HI_SHIFT   EQU 5 ; e bits 5-7: the high byte of the species id (0 now, 1 for Johto)
; MonColors entries for species ids $0100 and above (the high byte of a 16-bit species id is the block):
; 11.4: one entry per new species (the debug ROM's test species; Lot 13 fills the real ones), from id $0101
DEF NUM_MON_COLORS_JOHTO EQU NUM_NEW_SPECIES
; the rows of data/pokemon/mon_colors_johto.asm (the Johto import's 94 species): included when NUM_NEW_SPECIES says they are the species
DEF NUM_JOHTO_STAGED_COLORS EQU 94
