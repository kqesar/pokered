; HAX: This is the super gameboy palette command handler.
; I hijaxed a jump table so I can reimplement all SGB colorization functions.
; Value of b is the "command". Jumps to function "XX" of SetPalFunctions where X is the command.
_RunPaletteCommand:
	call GetPredefRegisters
	ld a, b
	cp SET_PAL_DEFAULT
	jr nz, .not_default
	ld a, [wDefaultPaletteCommand]
.not_default
	cp SET_PAL_PARTY_MENU_HP_BARS
	jp z, UpdatePartyMenuBlkPacket
	cp SET_PAL_OVERWORLD
	call nz, ClearTimeTint ; GX: only the overworld palettes follow the time of day
	cp SET_PAL_TOWN_MAP
	call z, GXT1Suspend ; GX 12.5: these two full screens are not the map: Crystal's attribute map must not colour them
	cp SET_PAL_TRAINER_CARD
	call z, GXT1Suspend
	ld l, a
	ld h, 0
	add hl, hl
	ld de, SetPalFunctions
	add hl, de
	ld a, [hli]
	ld h, [hl]
	ld l, a

	ld de, SetPalRet
	push de
 	jp hl

SetPalRet:
	ret

; GX 12.5 (docs/t1-renderer.md, "Full screens"): W2_T1Active says the screen shows a map in Crystal's tile format, and every BG
; path then takes the attributes from W2_T1AttrMap and the text palette for tiles >= $60. The town map and the trainer card are full
; screens with tile-based palettes of their own, so their palette commands turn it off. It comes back with the map: JohtoT1MapView (a map
; view drawn) and SetPal_Overworld (the overworld's palettes) set it from the tileset in use. The other full screens (party, Pokedex, bag,
; battle) keep the flag: 12.2 tested their return to the map with it set, and a suspension made the evolution's return draw the map with
; the wrong attributes (b122_render).
; Keeps a, b and the flags' meaning for the caller (the stack is not touched while WRAM bank 2 is mapped).
GXT1Suspend:
	push af
	ld a, 2
	ldh [rWBK], a
	xor a
	ld [W2_T1Active], a
	ldh [rWBK], a
	pop af
	ret


; HAX: Custom functions squeezed in here
; Before, SetPal functions were here

; Palette commands are moved to the end of the bank (in color/color.asm)
SetPalFunctions:
; entries correspond to SET_PAL_* constants
	dw SetPal_BattleBlack
	dw SetPal_Battle
	dw SetPal_TownMap
	dw SetPal_StatusScreen
	dw SetPal_Pokedex
	dw SetPal_Slots
	dw SetPal_TitleScreen
	dw SetPal_NidorinoIntro
	dw SetPal_Generic
	dw SetPal_Overworld
	dw SetPal_PartyMenu
	dw SetPal_PokemonWholeScreen
	dw SetPal_GameFreakIntro
	dw SetPal_TrainerCard
	; Past here are codes which didn't previously exist.
	dw SetPal_OakIntro	   ; Set prof oak's color
	dw SetPal_NameEntry	   ; Name entry (partially replaces 08)
	dw SetPal_BattleAfterBlack ; Like SetPal_Battle but specifically for clearing the black palettes

; GX 11.3: a species has no PAL_* of its own in the GBC sprite style: PAL_MON is its base, and the
; callers write the species' two colours over it (LoadMonColors, data/pokemon/mon_colors.asm).
; The RED and YELLOW sprite styles keep the classic PAL_* of the 151 (MonsterPalettesGen1).
; a = Pokédex number of a species (not 0) -> its PAL_*; a number past NUM_POKEMON (a new species, 11.4) has no classic palette
GetSpeciesPaletteID:
	ld e, a
	ld a, [wOptions2]
	and SPRITE_STYLE_MASK
	ld a, PAL_MON
	ret z ; GBC sprite style
	ld a, e
	cp NUM_POKEMON + 1 ; species-lo ok (a Pokédex number below 256: the high byte took GetNewSpeciesPaletteID)
	ld a, PAL_MON
	ret nc
	ld d, $00
	ld hl, MonsterPalettesGen1
	add hl, de
	ld a, [hl]
	ret

GetNewSpeciesPaletteID:
	ld a, PAL_MON
	ret

; HAXed to give trainers palettes independently
; Also skips the "transform" check, caller does that instead
DeterminePaletteID:
	cp EGG ; GX: the egg is no Pokédex species
	ld [wPokedexNum], a ; species-lo ok (wPokedexNumHi is set below)
	jr nz, .notEgg
	xor a
	ld [wCurSpeciesHi], a ; (consumed on every path)
	ld a, PAL_EGG
	ret
.notEgg
	ld a, [wCurSpeciesHi] ; GX 11.4: the species argument is 16 bits (consumed)
	ld [wPokedexNumHi], a
	ld hl, wPokedexNum ; species-lo ok (or-ed with the high byte already in a: the word)
	or [hl] ; the species word 0 is a trainer (or the player's back picture): no Pokédex lookup at all
	ld hl, wCurSpeciesHi
	ld [hl], 0 ; (keeps the flags)
	jr z, .noSpecies
	ld a, [wPokedexNumHi]
	and a
	jr nz, .convert ; 256 and above: IndexToPokedex reads no table
	ld a, [wPokedexNum] ; species-lo ok (the high byte is 0)
	cp NUM_POKEMON_INDEXES + 1 ; species-lo ok (the high byte is 0): never read PokedexOrder past its end
	jp nc, GetNewSpeciesPaletteID
.convert

	push bc
	predef IndexToPokedex ; turn Pokemon ID number into Pokedex number
	pop bc

	ld hl, wPokedexNumHi
	ld a, [hl]
	ld [hl], 0
	and a
	jr nz, GetNewSpeciesPaletteID ; a number of 256 and above
	ld a, [wPokedexNum] ; species-lo ok (the high byte was consumed above)
	and a
	jr z, .trainer ; a species with no Pokédex number (the ghost, a fossil)
	jr GetSpeciesPaletteID

.noSpecies
	; GX 11.4: 10.0 sent the species 0 through IndexToPokedex, which reads PokedexOrder[255] ($D5, past its table), then read the
	; palette table at $D5, past its end too. That luck gave PAL_PSYCHIC (GBC sprite style) or PAL_VERMILION (RED / YELLOW) to every
	; trainer. The RED / YELLOW sprite styles keep PAL_VERMILION, now as a constant; the GBC style gets the class palettes.
	ld a, [wOptions2]
	and SPRITE_STYLE_MASK
	ld a, PAL_VERMILION
	ret nz
.trainer
IF GEN_2_GRAPHICS ; Trainers are given individualized palettes
	; In link battle, don't rely in wTrainerClass (for some reason it's set to
	; OPP_GARY, so ignore it)
	ld a, [wLinkState]
	cp LINK_STATE_BATTLING
	ld a, PAL_HERO
	ret z

	ld a, [wTrainerClass] ; Get trainer ID
	cp NUM_TRAINERS + 1 ; never read past TrainerPalettes (a stale or glitched class)
	ld a, PAL_HERO
	ret nc
	ld a, [wTrainerClass]
	ld hl, TrainerPalettes
ELSE
	; Trainers are given a single palette (PAL_MEWMON)
	; However, check specifically for the player's sprite in linked battle
	ld e, a
	ld a, [wLinkState]
	cp LINK_STATE_BATTLING
	ld a, PAL_REDMON
	ret z

	ld a, e
	ld hl, MonsterPalettesGen1
ENDC

	ld e, a
	ld d, $00
	add hl, de
	ld a, [hl]
	ret

; GX follower Pokémon: [wFollowerPalette] = PAL_* of the lead party mon
StoreFollowerPaletteID::
	ld a, [wPartyMon1 + MON_SPECIES_HI] ; GX 11.4 g: the lead's species word (an egg: DeterminePaletteID takes EGG first)
	ld [wCurSpeciesHi], a
	ld a, [wPartySpecies]
	call DeterminePaletteID
	ld [wFollowerPalette], a
	ret

DetermineBackSpritePaletteID:
	cp EGG ; GX: the hatching scene shows an egg alone on the screen (B6.7)
	jr nz, .notEgg
	xor a
	ld [wCurSpeciesHi], a ; (consumed on every path)
	ld a, PAL_EGG
	ret
.notEgg
	ld [wPokedexNum], a ; species-lo ok (wPokedexNumHi is set below)
	ld a, [wCurSpeciesHi] ; GX 11.4: the species argument is 16 bits (consumed)
	ld [wPokedexNumHi], a
	ld hl, wPokedexNum ; species-lo ok (or-ed with the high byte already in a: the word)
	or [hl] ; the species word 0 is the player: no Pokédex lookup (see DeterminePaletteID)
	ld hl, wCurSpeciesHi
	ld [hl], 0 ; (keeps the flags)
	jr z, .player
	ld a, [wPokedexNumHi]
	and a
	jr nz, .convert ; 256 and above: IndexToPokedex reads no table
	ld a, [wPokedexNum] ; species-lo ok (the high byte is 0)
	cp NUM_POKEMON_INDEXES + 1 ; species-lo ok (the high byte is 0): never read PokedexOrder past its end
	jp nc, GetNewSpeciesPaletteID
.convert

	push bc
	predef IndexToPokedex ; turn Pokemon ID number into Pokedex number
	pop bc

	ld hl, wPokedexNumHi
	ld a, [hl]
	ld [hl], 0
	and a
	jp nz, GetNewSpeciesPaletteID ; a number of 256 and above
	ld a, [wPokedexNum] ; species-lo ok (the high byte was consumed above)
	and a
	jp nz, GetSpeciesPaletteID ; a species with no Pokédex number is the player too

IF GEN_2_GRAPHICS
	jr .hero
.player
	ld a, [wOptions2]
	and SPRITE_STYLE_MASK
	ld a, PAL_VERMILION ; the RED / YELLOW sprite styles: what 10.0 showed (see DeterminePaletteID)
	ret nz
.hero
	ld a, PAL_HERO
ELSE
.player
	ld a, PAL_REDMON
ENDC
	ret


SECTION "InitPartyMenuBlkPacket", ROMX

InitPartyMenuBlkPacket:
	ld hl, BlkPacket_PartyMenu
	ld de, wPartyMenuBlkPacket
	ld bc, $30
	jp CopyData

UpdatePartyMenuBlkPacket:
; Update the blk packet with the palette of the HP bar that is
; specified in [wWhichPartyMenuHPBar].
	ld hl, wPartyMenuHPBarColors
	ld a, [wWhichPartyMenuHPBar]
	ld e, a
	ld d, 0
	add hl, de
	ld e, l
	ld d, h
	ld a, [de]
	and a
	ld e, (1 << 2) | 1 ; green
	jr z, .next
	dec a
	ld e, (2 << 2) | 2 ; yellow
	jr z, .next
	ld e, (3 << 2) | 3 ; red
.next
	push de
	ld hl, wPartyMenuBlkPacket + 8 + 1
	ld bc, 6
	ld a, [wWhichPartyMenuHPBar]
	call AddNTimes
	pop de
	ld [hl], e
	ret

SendSGBPacket:
;check number of packets
	ld a, [hl]
	and $07
	ret z
; store number of packets in B
	ld b, a
.loop2
; save B for later use
	push bc
; disable ReadJoypad to prevent it from interfering with sending the packet
	ld a, 1
	ldh [hDisableJoypadPolling], a
; send RESET signal (P14=LOW, P15=LOW)
	xor a ; JOYP_SGB_START
	ldh [rJOYP], a
; set P14=HIGH, P15=HIGH
	ld a, JOYP_SGB_FINISH
	ldh [rJOYP], a
;load length of packets (16 bytes)
	ld b, 16
.nextByte
;set bit counter (8 bits per byte)
	ld e, 8
; get next byte in the packet
	ld a, [hli]
	ld d, a
.nextBit0
	bit 0, d
; if 0th bit is not zero set P14=HIGH, P15=LOW (send bit 1)
	ld a, JOYP_SGB_ONE
	jr nz, .next0
; else (if 0th bit is zero) set P14=LOW, P15=HIGH (send bit 0)
	ld a, JOYP_SGB_ZERO
.next0
	ldh [rJOYP], a
; must set P14=HIGH,P15=HIGH between each "pulse"
	ld a, JOYP_SGB_FINISH
	ldh [rJOYP], a
; rotation will put next bit in 0th position (so  we can always use command
; "bit 0, d" to fetch the bit that has to be sent)
	rr d
; decrease bit counter so we know when we have sent all 8 bits of current byte
	dec e
	jr nz, .nextBit0
	dec b
	jr nz, .nextByte
; send bit 0 as a "stop bit" (end of parameter data)
	ld a, JOYP_SGB_ZERO
	ldh [rJOYP], a
; set P14=HIGH,P15=HIGH
	ld a, JOYP_SGB_FINISH
	ldh [rJOYP], a
	xor a
	ldh [hDisableJoypadPolling], a
; wait for about 70000 cycles
	call Wait7000
; restore (previously pushed) number of packets
	pop bc
	dec b
; return if there are no more packets
	ret z
; else send 16 more bytes
	jr .loop2

; This function is HAXed to always set the SGB Flag.
; This helps with palette flashing effects in battle.
; It also lets me hijack RunPaletteCommand.
LoadSGB:
	xor a
	ld [wOnSGB], a
	call CheckSGB
	;ret nc
	nop
	ld a, $1
	ld [wOnSGB], a
	ld a, [wOnCGB]
	and a
	;jr z, .notCGB
	nop
	nop
	ret
	; Deleted the end of this function which loads the SGB border and stuff

SECTION "PrepareSuperNintendoVRAMTransfer", ROMX

CheckSGB:
; Returns whether the game is running on an SGB in carry.
	ld hl, MltReq2Packet
	di
	call SendSGBPacket
	ld a, 1
	ldh [hDisableJoypadPolling], a
	ei
	call Wait7000
	ldh a, [rJOYP]
	and JOYP_SGB_MLT_REQ
	cp JOYP_SGB_MLT_REQ
	jr nz, .isSGB
	ld a, JOYP_SGB_ZERO
	ldh [rJOYP], a
	ldh a, [rJOYP]
	ldh a, [rJOYP]
	call Wait7000
	call Wait7000
	ld a, JOYP_SGB_FINISH
	ldh [rJOYP], a
	call Wait7000
	call Wait7000
	ld a, JOYP_SGB_ONE
	ldh [rJOYP], a
	ldh a, [rJOYP]
	ldh a, [rJOYP]
	ldh a, [rJOYP]
	ldh a, [rJOYP]
	ldh a, [rJOYP]
	ldh a, [rJOYP]
	call Wait7000
	call Wait7000
	ld a, JOYP_SGB_FINISH
	ldh [rJOYP], a
	ldh a, [rJOYP]
	ldh a, [rJOYP]
	ldh a, [rJOYP]
	call Wait7000
	call Wait7000
	ldh a, [rJOYP]
	and JOYP_SGB_MLT_REQ
	cp JOYP_SGB_MLT_REQ
	jr nz, .isSGB
	call SendMltReq1Packet
	and a
	ret
.isSGB
	call SendMltReq1Packet
	scf
	ret

SendMltReq1Packet:
	ld hl, MltReq1Packet
	call SendSGBPacket
	jp Wait7000

Wait7000:
; Each loop takes 9 cycles so this routine actually waits 63000 cycles.
	ld de, 7000
.loop
	nop
	nop
	nop
	dec de
	ld a, d
	or e
	jr nz, .loop
	ret

INCLUDE "data/sgb/sgb_packets.asm"

INCLUDE "data/pokemon/palettes.asm"

; SGB border not needed in color hack
;INCLUDE "data/sgb/sgb_palettes.asm"

;INCLUDE "data/sgb/sgb_border.asm"
