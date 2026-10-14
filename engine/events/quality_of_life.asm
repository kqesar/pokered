; Small modern conveniences (roadmap phase 3), see docs/quality-of-life.md.

; Repel wore off (TEXT_REPEL_WORE_OFF): if the bag still has the kind of Repel
; that was used, offer to use another one (Gen 5+).
RepelWoreOffPrompt::
	ld a, [wLastRepelUsed]
	and a
	jr z, .woreOff
	ld b, a
	predef GetQuantityOfItemInBag
	ld a, b
	and a
	jr z, .woreOff
	ld a, [wLastRepelUsed]
	ld [wCurItem], a
	ld [wNamedObjectIndex], a
	call GetItemName
	call CopyToStringBuffer
	ld hl, .UseAnotherText
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	ret nz
; remove one from the bag
	ld a, [wCurItem]
	ld b, a
	ld hl, wBagItems
	ld c, 0
.findInBag
	ld a, [hli]
	cp b
	jr z, .foundInBag
	inc hl
	inc c
	jr .findInBag
.foundInBag
	ld a, c
	ld [wWhichPokemon], a
	ld a, 1
	ld [wItemQuantity], a
	ld hl, wNumBagItems
	call RemoveItemFromInventory
; same steps as ItemUseRepel / SuperRepel / MaxRepel
	ld a, [wCurItem]
	ld b, 100
	cp REPEL
	jr z, .gotSteps
	ld b, 200
	cp SUPER_REPEL
	jr z, .gotSteps
	ld b, 250
.gotSteps
	ld a, b
	ld [wRepelRemainingSteps], a
	ld hl, .UsedText
	jp PrintText
.woreOff
	ld hl, RepelWoreOffText
	jp PrintText

.UseAnotherText:
	text "REPEL's effect"
	line "wore off."
	para "Use another"
	line "@"
	text_ram wStringBuffer
	text "?"
	done

.UsedText:
	text "<PLAYER> used"
	line "@"
	text_ram wStringBuffer
	text "!"
	done

; Bag (GX): TMs are reusable like HMs, so the second row of a TM / HM entry shows
; its move instead of a quantity. de = where the item name was printed.
PrintMachineMoveName::
	push de
	ld a, [wCurItem]
	sub TM01 ; underflows below 0 for HM items (before TM items)
	jr nc, .gotNumber
	add NUM_TMS + NUM_HMS ; HMs come after the TMs
.gotNumber
	inc a
	ld [wTempTMHM], a
	predef TMToMove
	ld a, [wTempTMHM]
	ld [wNamedObjectIndex], a
	call GetMoveName
	pop hl
	ld bc, SCREEN_WIDTH
	add hl, bc
	jp PlaceString

; BOX LINK (key item from Bill): Bill's PC, i.e. the Pokémon storage, from the
; bag anywhere outside battles.
BoxLinkPC::
	call SaveScreenTilesToBuffer2
	ld hl, wMiscFlags
	set BIT_USING_GENERIC_PC, [hl] ; no "switched on the PC" text
	farcall BillsPC_
	ld hl, wMiscFlags
	res BIT_USING_GENERIC_PC, [hl]
	ret

; Day Care (GX), after the mon is back in the party (last slot) with its new
; level: each level-up move it missed is offered like at a level up (choosing a
; move to forget), instead of Gen 1's silent overwrite; then it evolves if its
; level allows it. See docs/daycare.md.
DaycareLearnAndEvolve::
	call SaveScreenTilesToBuffer2
	ld a, [wPartyCount]
	dec a
	ld [wWhichPokemon], a
	ld hl, wPartyMon1Level
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld a, [hl]
	ld [wCurEnemyLevel], a ; new level
; learnset: skip the evolutions, then (level, move) pairs sorted by level
	ld a, [wCurPartySpecies]
	dec a
	ld c, a
	ld b, 0
	ld hl, EvosMovesPointerTable
	add hl, bc
	add hl, bc
	ld a, BANK(EvosMovesPointerTable)
	call GetFarByte
	ld e, a
	inc hl
	ld a, BANK(EvosMovesPointerTable)
	call GetFarByte
	ld h, a
	ld l, e
.skipEvolutions
	ld a, BANK(EvosMovesPointerTable)
	call GetFarByte
	inc hl
	and a
	jr nz, .skipEvolutions
.learnset
	ld a, BANK(EvosMovesPointerTable)
	call GetFarByte
	inc hl
	and a
	jr z, .evolve
	ld b, a
	ld a, [wCurEnemyLevel]
	cp b
	jr c, .evolve ; above the new level: done
	ld a, BANK(EvosMovesPointerTable)
	call GetFarByte
	inc hl
	ld c, a
	ld a, [wDayCareStartLevel]
	cp b
	jr nc, .learnset ; learned before it was deposited
	push hl
	call .learnIfNew
	pop hl
	jr .learnset

.evolve
	xor a
	ld [wCurItem], a ; (TryEvolvingMon also tries item evolutions with wCurItem)
	ld [wForceEvolution], a
	ld [wEvolutionOccurred], a
	callfar TryEvolvingMon
	ld a, [wEvolutionOccurred]
	and a
	ret z
	call GBPalWhiteOutWithDelay3
	call RestoreScreenTilesAndReloadTilePatterns
	jp LoadGBPal

; c = move: LearnMove unless the mon knows it already
.learnIfNew
	ld a, [wWhichPokemon]
	ld hl, wPartyMon1Moves
	push bc
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	pop bc
	ld b, NUM_MOVES
.knownLoop
	ld a, [hli]
	cp c
	ret z
	dec b
	jr nz, .knownLoop
	ld a, c
	ld [wMoveNum], a
	ld [wNamedObjectIndex], a
	call GetMoveName
	call CopyToStringBuffer
	predef_jump LearnMove
