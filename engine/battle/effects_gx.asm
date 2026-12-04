; B9.2 (docs/batch9-plan.md, "Battle Core room"): four rarely used move effects, moved out of the
; Battle Core (bank $0f) to make room for the Batch 9 hook sites. Each one keeps a 3-byte stub in
; effects.asm (gxhook HOOK_*, ret), so MoveEffectPointerTable is unchanged, and runs here with this
; bank mapped. The code is the original one, except for how it reaches the Battle Core:
; - BattleRandom: through HOOK_BATTLE_RANDOM, which returns a and keeps bc, de and hl like a call;
; - other Battle Core routines: callfar / jpfar, which clobber a, b, c and hl (never live here);
; - a routine that takes a (PlayBattleAnimation, PlayBattleAnimation2): the caller writes
;   wAnimationID, its first instruction, and calls the rest;
; - PrintText reads its text header in the mapped bank: the texts that only these effects use moved
;   with them, the shared ones are printed by their Battle Core routine (jpfar);
; - one jr became a jp: the callfars made the jump longer (same flags, same target).

BideEffect_:
	ld hl, wPlayerBattleStatus1
	ld de, wPlayerBideAccumulatedDamage
	ld bc, wPlayerNumAttacksLeft
	ldh a, [hWhoseTurn]
	and a
	jr z, .bideEffect
	ld hl, wEnemyBattleStatus1
	ld de, wEnemyBideAccumulatedDamage
	ld bc, wEnemyNumAttacksLeft
.bideEffect
	set STORING_ENERGY, [hl] ; mon is now using bide
	xor a
	ld [de], a
	inc de
	ld [de], a
	ld [wPlayerMoveEffect], a
	ld [wEnemyMoveEffect], a
	gxhook HOOK_BATTLE_RANDOM
	and $1
	inc a
	inc a
	ld [bc], a ; set Bide counter to 2 or 3 at random
	ldh a, [hWhoseTurn]
	add XSTATITEM_ANIM
	ld [wAnimationID], a ; jp PlayBattleAnimation2
	jpfar PlayBattleAnimation2.gotID

SwitchAndTeleportEffect_:
	ldh a, [hWhoseTurn]
	and a
	jr nz, .handleEnemy
	ld a, [wIsInBattle]
	dec a
	jr nz, .notWildBattle1
	ld a, [wCurEnemyLevel]
	ld b, a
	ld a, [wBattleMonLevel]
	cp b ; is the player's level greater than the enemy's level?
	jr nc, .playerMoveWasSuccessful ; if so, teleport will always succeed
	add b
	ld c, a
	inc c ; c = playerLevel + enemyLevel + 1
.rejectionSampleLoop1
	gxhook HOOK_BATTLE_RANDOM
	cp c ; get a random number between 0 and c
	jr nc, .rejectionSampleLoop1
	srl b
	srl b  ; b = enemyLevel / 4
	cp b ; is rand[0, playerLevel + enemyLevel] >= (enemyLevel / 4)?
	jr nc, .playerMoveWasSuccessful ; if so, allow teleporting
	ld c, 50
	call DelayFrames
	ld a, [wPlayerMoveNum] ; move-lo ok (the flee moves (TELEPORT, ROAR) are Kanto's: a new move with this effect is Lot 13's)
	cp TELEPORT
	jp nz, FarPrintDidntAffectText
	jp FarPrintButItFailedText
.playerMoveWasSuccessful
	callfar ReadPlayerMonCurHPAndStatus
	xor a
	ld [wAnimationType], a
	inc a
	ld [wEscapedFromBattle], a
	ld a, [wPlayerMoveNum] ; move-lo ok (the flee moves (TELEPORT, ROAR) are Kanto's: a new move with this effect is Lot 13's)
	jr .playAnimAndPrintText
.notWildBattle1
	ld c, 50
	call DelayFrames
	ld hl, IsUnaffectedText
	ld a, [wPlayerMoveNum] ; move-lo ok (the flee moves (TELEPORT, ROAR) are Kanto's: a new move with this effect is Lot 13's)
	cp TELEPORT
	jp nz, PrintText
	jp FarPrintButItFailedText
.handleEnemy
	ld a, [wIsInBattle]
	dec a
	jr nz, .notWildBattle2
	ld a, [wBattleMonLevel]
	ld b, a
	ld a, [wCurEnemyLevel]
	cp b
	jr nc, .enemyMoveWasSuccessful
	add b
	ld c, a
	inc c
.rejectionSampleLoop2
	gxhook HOOK_BATTLE_RANDOM
	cp c
	jr nc, .rejectionSampleLoop2
	srl b
	srl b
	cp b
	jr nc, .enemyMoveWasSuccessful
	ld c, 50
	call DelayFrames
	ld a, [wEnemyMoveNum] ; move-lo ok (the same)
	cp TELEPORT
	jp nz, FarPrintDidntAffectText
	jp FarPrintButItFailedText
.enemyMoveWasSuccessful
	callfar ReadPlayerMonCurHPAndStatus
	xor a
	ld [wAnimationType], a
	inc a
	ld [wEscapedFromBattle], a
	ld a, [wEnemyMoveNum] ; move-lo ok (the same)
	jr .playAnimAndPrintText
.notWildBattle2
	ld c, 50
	call DelayFrames
	ld hl, IsUnaffectedText
	ld a, [wEnemyMoveNum] ; move-lo ok (the same)
	cp TELEPORT
	jp nz, PrintText
	jpfar ConditionalPrintButItFailed
.playAnimAndPrintText
	push af
	ld [wAnimationID], a ; call PlayBattleAnimation
	callfar PlayBattleAnimationGotID
	ld c, 20
	call DelayFrames
	pop af
	ld hl, RanFromBattleText
	cp TELEPORT
	jr z, .printText
	ld hl, RanAwayScaredText
	cp ROAR ; move-lo ok (the same)
	jr z, .printText
	ld hl, WasBlownAwayText
.printText
	jp PrintText

RanFromBattleText:
	text_far _RanFromBattleText
	text_end

RanAwayScaredText:
	text_far _RanAwayScaredText
	text_end

WasBlownAwayText:
	text_far _WasBlownAwayText
	text_end

IsUnaffectedText:
	text_far _IsUnaffectedText
	text_end

MimicEffect_:
	ld c, 50
	call DelayFrames
	callfar MoveHitTest
	ld a, [wMoveMissed]
	and a
	jp nz, .mimicMissed ; jr in the Battle Core: the callfars made the jump longer
	ldh a, [hWhoseTurn]
	and a
	ld hl, wBattleMonMoves ; move-lo ok (a list base: SetMove9Bits and GetForeMove9 carry the high bit)
	ld a, [wPlayerBattleStatus1]
	jr nz, .enemyTurn
	ld a, [wLinkState]
	cp LINK_STATE_BATTLING
	jr nz, .letPlayerChooseMove
	ld hl, wEnemyMonMoves ; move-lo ok (the same)
	ld a, [wEnemyBattleStatus1]
.enemyTurn
	bit INVULNERABLE, a
	jp nz, .mimicMissed
.getRandomMove
	push hl
	gxhook HOOK_BATTLE_RANDOM
	and $3
	ld c, a
	ld b, $0
	add hl, bc
	ld a, [hl]
	pop hl
	and a
	jr z, .getRandomMove
	call GetForeMove9 ; GX 11.5: the mimicked move is d (low byte) and wMoveSpare (high bit) until it is written to the slot
	ld a, d
	ld [wMoveSpare], a
	ld d, e
	ldh a, [hWhoseTurn]
	and a
	ld hl, wBattleMonMoves ; move-lo ok (a list base: SetMove9Bits and GetForeMove9 carry the high bit)
	ld a, [wPlayerMoveListIndex]
	jr z, .playerTurn
	ld hl, wEnemyMonMoves ; move-lo ok (the same)
	ld a, [wEnemyMoveListIndex]
	jr .playerTurn
.letPlayerChooseMove
	ld a, [wEnemyBattleStatus1]
	bit INVULNERABLE, a
	jr nz, .mimicMissed
	ld a, [wCurrentMenuItem]
	push af
	ld a, $1
	ld [wMoveMenuType], a
	callfar MoveSelectionMenu
	call LoadScreenTilesFromBuffer1
	ld a, [wCurrentMenuItem]
	ld c, a
	call GetEnemyMonMove9
	ld a, d
	ld [wMoveSpare], a
	ld d, e
	pop af
	ld hl, wBattleMonMoves
.playerTurn
	ld c, a ; the slot of the user's move that becomes the mimicked move
	ld a, [wMoveSpare]
	ld e, d
	ld d, a ; de = the mimicked move
	ldh a, [hWhoseTurn]
	and a
	ld a, [wBattleMonMovesHi]
	jr z, .gotPacked
	ld a, [wEnemyMonMovesHi]
.gotPacked
	ld b, a
	call SetMove9Bits ; writes the low byte at hl + c and the high bit into b
	ldh a, [hWhoseTurn]
	and a
	ld a, b
	jr z, .storePlayerPacked
	ld [wEnemyMonMovesHi], a
	jr .storedPacked
.storePlayerPacked
	ld [wBattleMonMovesHi], a
.storedPacked
	ld a, e
	ld [wNamedObjectIndex], a ; species-lo ok (a move id)
	ld a, d
	ld [wMoveArgHi], a
	xor a
	ld [wMoveSpare], a
	call GetMoveName
	callfar PlayCurrentMoveAnimation
	ld hl, MimicLearnedMoveText
	jp PrintText
.mimicMissed
	jp FarPrintButItFailedText

MimicLearnedMoveText:
	text_far _MimicLearnedMoveText
	text_end

DisableEffect_:
	callfar MoveHitTest
	ld a, [wMoveMissed]
	and a
	jp nz, .moveMissed
	ld de, wEnemyDisabledMove
	ld hl, wEnemyMonMoves ; move-lo ok (the same)
	ldh a, [hWhoseTurn]
	and a
	jr z, .disableEffect
	ld de, wPlayerDisabledMove
	ld hl, wBattleMonMoves ; move-lo ok (a list base: SetMove9Bits and GetForeMove9 carry the high bit)
.disableEffect
; no effect if target already has a move disabled
	ld a, [de]
	and a
	jp nz, .moveMissed
.pickMoveToDisable
	push hl
	gxhook HOOK_BATTLE_RANDOM
	and $3
	ld c, a
	ld b, $0
	add hl, bc
	ld a, [hl]
	pop hl
	and a
	jr z, .pickMoveToDisable ; loop until a non-00 move slot is found
	ld [wNamedObjectIndex], a ; store move number ; species-lo ok (a move id)
	push de
	call GetForeMove9 ; GX 11.5: c = the slot; the high bit of the move waits in wMoveSpare
	ld a, d
	ld [wMoveSpare], a
	pop de
	push hl
	ldh a, [hWhoseTurn]
	and a
	ld hl, wBattleMonPP
	jr nz, .enemyTurn
	ld a, [wLinkState]
	cp LINK_STATE_BATTLING
	pop hl ; wEnemyMonMoves
	jr nz, .playerTurnNotLinkBattle
; player's turn, Link Battle
	push hl
	ld hl, wEnemyMonPP
.enemyTurn
	push hl
	ld a, [hli]
	or [hl]
	inc hl
	or [hl]
	inc hl
	or [hl]
	and PP_MASK
	pop hl ; wBattleMonPP or wEnemyMonPP
	jr z, .moveMissedPopHL ; nothing to do if all moves have no PP left
	add hl, bc
	ld a, [hl]
	pop hl
	and a
	jr z, .pickMoveToDisable ; pick another move if this one had 0 PP
.playerTurnNotLinkBattle
; non-link battle enemies have unlimited PP so the previous checks aren't needed
	gxhook HOOK_BATTLE_RANDOM
	and $7
	inc a ; 1-8 turns disabled
	inc c ; move 1-4 will be disabled
	swap c
	add c ; map disabled move to high nibble of wEnemyDisabledMove / wPlayerDisabledMove
	ld [de], a
	callfar PlayCurrentMoveAnimation2
	ld hl, wPlayerDisabledMoveNumber ; move-lo ok (the high bit is stored below)
	ldh a, [hWhoseTurn]
	and a
	jr nz, .printDisableText
	inc hl ; wEnemyDisabledMoveNumber
.printDisableText
	ld a, [wNamedObjectIndex] ; move number ; species-lo ok (a move id)
	ld [hl], a
	ld a, [wMoveSpare]
	ld [wMoveArgHi], a
	ld b, a
	xor a
	ld [wMoveSpare], a
	ldh a, [hWhoseTurn]
	and a
	ld a, b
	jr nz, .disablesPlayer
	ld [wEnemyDisabledMoveHi], a
	jr .disabledHiStored
.disablesPlayer
	ld [wPlayerDisabledMoveHi], a
.disabledHiStored
	call GetMoveName
	ld hl, MoveWasDisabledText
	jp PrintText
.moveMissedPopHL
	pop hl
.moveMissed
	jp FarPrintButItFailedText

MoveWasDisabledText:
	text_far _MoveWasDisabledText
	text_end

; The Battle Core prints these texts: its routines read the header in their own bank.
FarPrintButItFailedText:
	jpfar PrintButItFailedText_

FarPrintDidntAffectText:
	jpfar PrintDidntAffectText
