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
	ld [wNamedObjectIndex], a ; species-lo ok (an item id)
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
	text "L'effet REPOUSSE"
	line "est terminé."
	para "Réutiliser"
	line "@"
	text_ram wStringBuffer
	text "?"
	done

.UsedText:
	text "<PLAYER> utilise"
	line "@"
	text_ram wStringBuffer
	text "!"
	done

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
	call GetCurPartySpecies ; GX 11.4: the species word
	ld hl, EvosMovesPointerTable
	ld bc, 2
	call GetSpeciesTableEntry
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
	ld hl, wPartyMon1Moves ; move-lo ok (StructKnowsMove9 reads the high bits)
	push bc
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	pop bc
	ld e, c ; GX 11.5: the move c is below 256
	ld d, 0
	call StructKnowsMove9
	ret c
	ld a, c
	ld [wMoveNum], a
	ld [wNamedObjectIndex], a ; species-lo ok (a move id)
	xor a
	ld [wMoveNumHi], a
	call GetMoveName
	call CopyToStringBuffer
	predef_jump LearnMove
