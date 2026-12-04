_GivePokemon::
; returns success in carry
; and whether the mon was added to the party in [wAddedToParty]
	call EnableAutoTextBoxDrawing
	xor a
	ld [wAddedToParty], a
	ld a, [wPartyCount]
	cp PARTY_LENGTH
	jr c, .addToParty
	ld a, [wBoxCount]
	cp MONS_PER_BOX
	jr nc, .boxFull
; add to box
	xor a
	ld [wEnemyBattleStatus3], a
	ld a, [wCurPartySpecies]
	ld [wEnemyMonSpecies2], a
	ld a, [wCurPartySpeciesHi]
	ld [wEnemyMonSpecies2Hi], a ; GX 11.4: LoadEnemyMonData takes the species word of the battle (a gift is none: cleared again below)
	callfar LoadEnemyMonData
	xor a
	ld [wEnemyMonSpecies2Hi], a
	call SetPokedexOwnedFlag
	callfar SendNewMonToBox
	xor a
	ld [wEnemyMonSpeciesHi], a ; (LoadEnemyMonData set it from wEnemyMonSpecies2Hi: 0 at rest outside a battle)
	ld hl, wStringBuffer
	ld a, [wCurrentBoxNum]
	and BOX_NUM_MASK
	cp 9
	jr c, .singleDigitBoxNum
	sub 9
	ld [hl], '1'
	inc hl
	add '0'
	jr .next
.singleDigitBoxNum
	add '1'
.next
	ld [hli], a
	ld [hl], '@'
	ld hl, SentToBoxText
	call PrintText
	scf
	ret
.boxFull
	ld hl, BoxIsFullText
	call PrintText
	and a
	ret
.addToParty
	call SetPokedexOwnedFlag
	call AddPartyMon
	ld a, 1
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a
	ld [wAddedToParty], a
	scf
	ret

SetPokedexOwnedFlag:
	call CurPartyToPokedexNum
	predef IndexToPokedex ; the number, a word
	ld hl, wPokedexOwned
	ld b, FLAG_SET
	call DexFlagActionNum
	xor a
	ld [wPokedexNumHi], a ; (11.4 e: the number's high byte)
	call CurPartyToNamedObject
	call GetMonName
	ld hl, GotMonText
	jp PrintText

GotMonText:
	text_far _GotMonText
	sound_get_item_1
	text_end

SentToBoxText:
	text_far _SentToBoxText
	text_end

BoxIsFullText:
	text_far _BoxIsFullText
	text_end
