TransformEffect_:
	ld hl, wBattleMonSpecies ; species-lo ok (the high byte is copied just after the low one)
	ld de, wEnemyMonSpecies ; species-lo ok (the high byte is copied just after the low one)
	ld bc, wEnemyBattleStatus3
	; bug: on enemy's turn, a is overloaded with hWhoseTurn,
	; before the check for INVULNERABLE
	ld a, [wEnemyBattleStatus1]
	ldh a, [hWhoseTurn]
	and a
	jr nz, .hitTest
; player's turn
	ld hl, wEnemyMonSpecies ; species-lo ok (the high byte is copied just after the low one)
	ld de, wBattleMonSpecies ; species-lo ok (the high byte is copied just after the low one)
	ld bc, wPlayerBattleStatus3
	ld [wPlayerMoveListIndex], a
	; bug: this should be target's BattleStatus1 (i.e. wEnemyBattleStatus1)
	ld a, [wPlayerBattleStatus1]
.hitTest
	bit INVULNERABLE, a ; is mon invulnerable to typical attacks? (fly/dig)
	                    ; this check doesn't work due to above bugs
	jp nz, .failed
	push hl
	push de
	push bc
	ld hl, wPlayerBattleStatus2
	ldh a, [hWhoseTurn]
	and a
	jr z, .transformEffect
	ld hl, wEnemyBattleStatus2
.transformEffect
; animation(s) played are different if target has Substitute up
	bit HAS_SUBSTITUTE_UP, [hl]
	push af
	ld hl, HideSubstituteShowMonAnim
	ld b, BANK(HideSubstituteShowMonAnim)
	call nz, Bankswitch
	ld a, [wOptions]
	add a
	ld hl, PlayCurrentMoveAnimation
	ld b, BANK(PlayCurrentMoveAnimation)
	jr nc, .gotAnimToPlay
	ld hl, AnimationTransformMon
	ld b, BANK(AnimationTransformMon)
.gotAnimToPlay
	call Bankswitch
	ld hl, ReshowSubstituteAnim
	ld b, BANK(ReshowSubstituteAnim)
	pop af
	call nz, Bankswitch
	pop bc
	ld a, [bc]
	set TRANSFORMED, a ; mon is now transformed
	ld [bc], a
	pop de
	pop hl
	push hl
; transform user into opposing Pokemon
; species
	ld a, [hl]
	ld [de], a
	ldh a, [hWhoseTurn] ; GX 11.4 c: and its high byte (the species word is copied whole)
	and a
	jr nz, .enemyTurnHi
	ld a, [wEnemyMonSpeciesHi]
	ld [wBattleMonSpeciesHi], a
	jr .hiCopied
.enemyTurnHi
	ld a, [wBattleMonSpeciesHi]
	ld [wEnemyMonSpeciesHi], a
.hiCopied
	ldh a, [hWhoseTurn] ; GX 11.5: the high bits of the four moves are copied with them
	and a
	jr nz, .enemyTurnMovesHi
	ld a, [wEnemyMonMovesHi]
	ld [wBattleMonMovesHi], a
	jr .movesHiCopied
.enemyTurnMovesHi
	ld a, [wBattleMonMovesHi]
	ld [wEnemyMonMovesHi], a
.movesHiCopied
; type 1, type 2 and moves
	ld bc, $5
	add hl, bc
	inc de
	inc de
	inc de
	inc de
	inc de
	ld c, 2
	call CopyData
	; GX: not the happiness (Gen 1's catch rate byte): the user keeps its own, as in
	; Crystal (Return / Frustration, a capture into a box), docs/happiness.md
	inc hl
	inc de
	ld c, NUM_MOVES
	call CopyData
	ldh a, [hWhoseTurn]
	and a
	jr z, .next
; save enemy mon DVs at wTransformedEnemyMonOriginalDVs
	ld a, [de]
	ld [wTransformedEnemyMonOriginalDVs], a
	inc de
	ld a, [de]
	ld [wTransformedEnemyMonOriginalDVs + 1], a
	dec de
.next
; DVs
	ld a, [hli]
	ld [de], a
	inc de
	ld a, [hli]
	ld [de], a
	inc de
; Skip level and max HP
	inc hl
	inc hl
	inc hl
	inc de
	inc de
	inc de
; Attack, Defense, Speed, and Special stats
	ld bc, (NUM_STATS - 1) * 2
	call CopyData
	ld bc, wBattleMonMoves - wBattleMonPP ; move-lo ok (PP of the copied moves: the high bits were copied above)
	add hl, bc ; ld hl, wBattleMonMoves
	ld b, NUM_MOVES
.copyPPLoop
; 5 PP for all moves
	ld a, [hli]
	and a
	jr z, .lessThanFourMoves
	ld a, 5
	ld [de], a
	inc de
	dec b
	jr nz, .copyPPLoop
	jr .copyStats
.lessThanFourMoves
; 0 PP for blank moves
	xor a
	ld [de], a
	inc de
	dec b
	jr nz, .lessThanFourMoves
.copyStats
; original (unmodified) stats and stat mods
	pop hl
	ldh a, [hWhoseTurn] ; GX 11.4 c: the name of the species word that was just copied
	and a
	ld a, [wBattleMonSpeciesHi]
	jr z, .gotNameHi
	ld a, [wEnemyMonSpeciesHi]
.gotNameHi
	ld [wNamedObjectIndexHi], a
	ld a, [hl]
	ld [wNamedObjectIndex], a
	call GetMonName
	ld hl, wEnemyMonUnmodifiedAttack
	ld de, wPlayerMonUnmodifiedAttack
	call .copyBasedOnTurn ; original (unmodified) stats
	ld hl, wEnemyMonStatMods
	ld de, wPlayerMonStatMods
	call .copyBasedOnTurn ; stat mods (Sp. Def mod included)
	ld hl, wEnemyMonSpDef
	ld de, wBattleMonSpDef
	call .copySpDefBasedOnTurn
	ld hl, wEnemyMonUnmodifiedSpDef
	ld de, wPlayerMonUnmodifiedSpDef
	call .copySpDefBasedOnTurn
	ld hl, TransformedText
	jp PrintText

.copyBasedOnTurn
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotStatsOrModsToCopy
	push hl
	ld h, d
	ld l, e
	pop de
.gotStatsOrModsToCopy
	ld bc, (NUM_STATS - 1) * 2
	jp CopyData

.copySpDefBasedOnTurn
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotSpDefToCopy
	push hl
	ld h, d
	ld l, e
	pop de
.gotSpDefToCopy
	ld bc, 2
	jp CopyData

.failed
	ld hl, PrintButItFailedText_
	jp EffectCallBattleCore

TransformedText:
	text_far _TransformedText
	text_end
