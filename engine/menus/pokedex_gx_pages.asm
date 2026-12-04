; GX: two more pages after the Pokédex description of an owned Pokémon (A: next
; page, B: leave): its base stats, then how it evolves. See docs/pokedex-pages.md.
; Called from ShowPokedexDataInternal with wCurSpecies = the species.

; scratch: wBuffer is free in the Pokédex (byte 0 is FarCopyData's)
DEF wDexTotal  EQUS "(wBuffer + 1)" ; 2 bytes, big endian
DEF wDexValue  EQUS "(wBuffer + 3)"
DEF wDexEvoPtr EQUS "(wBuffer + 4)" ; 2 bytes, little endian
DEF wDexEvoRow EQUS "(wBuffer + 6)"
DEF wDexEvoAny EQUS "(wBuffer + 7)"

ShowPokedexGXPages::
	ld a, [wIsInBattle]
	and a
	jr nz, .waitToLeave ; after a capture: keep the battle flow short
	call PokedexGXWaitForButton
	ret c
	call PokedexGXBaseStatsPage
	call PokedexGXWaitForButton
	ret c
	jp PokedexGXEvolutionPages
.waitToLeave
	call PokedexGXWaitForButton
	ret

; Waits for A or B. Returns carry for B.
PokedexGXWaitForButton:
	call JoypadLowSensitivity
	ldh a, [hJoy5]
	bit B_PAD_B, a
	jr nz, .b
	bit B_PAD_A, a
	jr z, PokedexGXWaitForButton
	and a
	ret
.b
	scf
	ret

; clears the description area (inside the frame, below the divider line)
PokedexGXClearArea:
	hlcoord 1, 10
	lb bc, 7, 18
	jp ClearScreenArea

PokedexGXBaseStatsPage:
	call PokedexGXClearArea
	ld a, [wCurPartySpeciesHi] ; GX 11.4 e: the species of the page is a word (set by the data screen)
	ld [wCurSpeciesHi], a
	ld a, [wCurSpecies] ; species-lo ok (the high byte just above)
	push af
	call GetMonHeader
	pop af
	ld [wCurSpecies], a
	hlcoord 1, 10
	ld de, .BaseStatsText
	call PlaceString
	xor a
	ld [wDexTotal], a
	ld [wDexTotal + 1], a
	hlcoord 1, 12
	ld de, .HPText
	ld a, [wMonHBaseHP]
	call .statField
	hlcoord 10, 12
	ld de, .AttackText
	ld a, [wMonHBaseAttack]
	call .statField
	hlcoord 1, 13
	ld de, .DefenseText
	ld a, [wMonHBaseDefense]
	call .statField
	hlcoord 10, 13
	ld de, .SpeedText
	ld a, [wMonHBaseSpeed]
	call .statField
	call ModernRulesActive
	jr z, .gen1Special
	hlcoord 1, 14
	ld de, .SpAtkText
	ld a, [wMonHBaseSpecial]
	call .statField
; base Sp. Def: BaseSpecialDefense, by Pokédex number
	ld a, [wPokedexNum]
	push af
	ld a, [wCurPartySpeciesHi]
	ld [wPokedexNumHi], a
	ld a, [wCurSpecies] ; species-lo ok (the high byte just above)
	ld [wPokedexNum], a
	predef IndexToPokedex
	ld a, [wPokedexNum]
	ld e, a
	ld a, [wPokedexNumHi]
	ld d, a
	xor a
	ld [wPokedexNumHi], a
	ld hl, BaseSpecialDefense
	ld bc, 1
	call GetTableEntry16 ; a Pokédex number is its own slot (11.4 e: 16 bits)
	ld a, BANK(BaseSpecialDefense)
	call GetFarByte
	ld b, a
	pop af
	ld [wPokedexNum], a
	ld a, b
	hlcoord 10, 14
	ld de, .SpDefText
	call .statField
	jr .total
.gen1Special
	hlcoord 1, 14
	ld de, .SpecialText
	ld a, [wMonHBaseSpecial]
	call .statField
.total
	hlcoord 1, 16
	ld de, .TotalText
	call PlaceString
	hlcoord 7, 16
	ld de, wDexTotal
	lb bc, LEFT_ALIGN | 2, 3
	call PrintNumber
	jp PokedexGXShowPage

; hl = screen position, de = label, a = value: label, value at +5 (3 digits),
; and adds the value to the total
.statField
	ld [wDexValue], a
	push hl
	call PlaceString
	pop hl
	ld bc, 5
	add hl, bc
	push hl
	ld hl, wDexTotal + 1
	ld a, [wDexValue]
	add [hl]
	ld [hld], a
	jr nc, .noCarry
	inc [hl]
.noCarry
	pop hl
	ld de, wDexValue
	lb bc, 1, 3
	jp PrintNumber

.BaseStatsText: db "STATS DE BASE@"
.HPText:        db "PV@"
.AttackText:    db "FOR@"
.DefenseText:   db "DEF@"
.SpeedText:     db "VIT@"
.SpAtkText:     db "A.SP@"
.SpDefText:     db "D.SP@"
.SpecialText:   db "SPE@"
.TotalText:     db "TOTAL@"

PokedexGXShowPage:
	ld a, 1
	ldh [hAutoBGTransferEnabled], a
	jp Delay3

; One or more pages, two evolutions per page.
PokedexGXEvolutionPages:
	ld a, [wCurSpecies] ; species-lo ok (its high byte next: GX 11.4 d, the species of the page is the persistent pair)
	ld e, a
	ld a, [wCurPartySpeciesHi]
	ld d, a
	ld hl, EvosMovesPointerTable
	ld bc, 2
	call GetSpeciesTableEntry
	ld a, BANK(EvosMovesPointerTable)
	call GetFarByte
	ld [wDexEvoPtr], a
	inc hl
	ld a, BANK(EvosMovesPointerTable)
	call GetFarByte
	ld [wDexEvoPtr + 1], a
	xor a
	ld [wDexEvoAny], a
.newPage
	call PokedexGXClearArea
	hlcoord 1, 10
	ld de, .EvolutionText
	call PlaceString
	ld a, 12
	ld [wDexEvoRow], a
.entryLoop
	call .readByte ; evolution type, 0 = end
	and a
	jr z, .done
	call .printEntry
	ld a, 1
	ld [wDexEvoAny], a
	ld a, [wDexEvoRow]
	add 3
	ld [wDexEvoRow], a
	cp 12 + 2 * 3
	jr c, .entryLoop
; page full: another page if there are more evolutions
	call .peekByte
	and a
	jr z, .done
	call PokedexGXShowPage
	call PokedexGXWaitForButton
	ret c
	jr .newPage
.done
	ld a, [wDexEvoAny]
	and a
	jr nz, .lastPage
	hlcoord 1, 12
	ld de, .NoEvolutionText
	call PlaceString
.lastPage
	call PokedexGXShowPage
	jp PokedexGXWaitForButton

; a = evolution type; reads the rest of the entry and prints two rows:
; how it evolves, then into what
.printEntry
	cp EVOLVE_ITEM
	jr z, .item
	cp EVOLVE_TRADE
	jr z, .trade
	cp EVOLVE_HAPPINESS
	jr z, .happiness
	push af
	call .readByte ; level
	ld [wDexValue], a
	ld c, 1
	call .rowCoord
	ld de, .LevelText
	call PlaceString
	ld h, b
	ld l, c
	ld de, wDexValue
	lb bc, LEFT_ALIGN | 1, 3
	call PrintNumber
	pop af
	cp EVOLVE_STAT
	jr nz, .species
; Tyrogue: how Attack compares to Defense
	call .readByte
	ld de, .IfAttackText
	cp ATK_GT_DEF
	jr z, .gotComparison
	ld de, .IfDefenseText
	cp ATK_LT_DEF
	jr z, .gotComparison
	ld de, .IfEvenText
.gotComparison
	ld c, 10
	call .rowCoord
	call PlaceString
	jr .species
.item
	call .readByte ; item
	ld [wNamedObjectIndex], a
	call GetItemName
	call .readByte ; (minimum level, always 1)
	ld c, 1
	call .rowCoord
	ld de, wNameBuffer
	call PlaceString
	jr .species
.happiness
	call .readByte ; time condition
	ld de, .HappinessDayText
	cp TR_MORNDAY
	jr z, .placeHappiness
	ld de, .HappinessNightText
	cp TR_NITE
	jr z, .placeHappiness
	ld de, .HappinessText
.placeHappiness
	ld c, 1
	call .rowCoord
	call PlaceString
	jr .species
.trade
	call .readByte ; (level)
	ld c, 1
	call .rowCoord
	ld de, .TradeText
	call PlaceString
.species
	call .readByte ; the species word: low byte, then the high byte plus one (evo_species)
	ld [wNamedObjectIndex], a ; species-lo ok (the high byte next)
	call .readByte
	dec a
	ld [wNamedObjectIndexHi], a ; (GetMonName consumes it)
	call GetMonName
	ld a, [wDexEvoRow]
	inc a
	ld [wDexEvoRow], a
	ld c, 3
	call .rowCoord
	call PlaceString ; de = wNameBuffer
	ld hl, wDexEvoRow
	dec [hl]
	ret

; hl = tile map position of row [wDexEvoRow], column c
.rowCoord
	push de
	ld a, [wDexEvoRow]
	ld hl, wTileMap
	ld de, SCREEN_WIDTH
.rowLoop
	add hl, de
	dec a
	jr nz, .rowLoop
	ld b, 0
	add hl, bc
	pop de
	ret

; next byte of the evolution data (and advance)
.readByte
	call .peekByte
	push hl
	ld hl, wDexEvoPtr
	inc [hl]
	jr nz, .noCarry
	inc hl
	inc [hl]
.noCarry
	pop hl
	ret

.peekByte
	push hl
	ld hl, wDexEvoPtr
	ld a, [hli]
	ld h, [hl]
	ld l, a
	ld a, BANK(EvosMovesPointerTable)
	call GetFarByte
	pop hl
	ret

.EvolutionText:   db "EVOLUTION@"
.NoEvolutionText: db "N'EVOLUE PAS.@"
.LevelText:       db "NIV. @"
.TradeText:       db "ECHANGE@"
.HappinessText:    db "BONHEUR@"
.HappinessDayText: db "BONHEUR JOUR@"
.HappinessNightText: db "BONHEUR NUIT@"
.IfAttackText:    db "SI FOR@"
.IfDefenseText:   db "SI DEF@"
.IfEvenText:      db "SI EGAL@"
