; Attract and infatuation (Batch 9, step B9.14, docs/abilities.md "Attract and infatuation").
;
; ATTRACTION (ATTRACT_EFFECT) and JOLI SOURIRE set bit INFATUATED of the victim's wBattleStatus2. Each turn the victim's
; Check*StatusConditions asks InfatuationCheck (HOOK_INFATUATION): a text, the love animation and a 50 % draw that costs
; the turn. The bit ends with the Pokemon: its own send-out clears the status bytes, and the send-out of the foe
; (SendOutMon, EnemySendOutFirstMon) clears the other side's bit with one `res`. The move works under both rule sets
; (a move is content, like Hidden Power); BENET's immunity and JOLI SOURIRE are abilities, so MODERN rules only (the
; ability cache is 0 otherwise).
;
; This file and abilities_iv.asm are the section "Abilities IV" (main.asm): a floating section of their own, so
; "Held Items" and "Abilities" (full after B9.10 and B9.13) do not grow. Nothing here can `call` a routine of the other
; sections (another bank): `callfar` reaches the routines that return only flags, the small ones are reimplemented below.

; ---------------------------------------------------------------- the small routines of the other sections
; (they are reimplemented here: a call to another bank needs the home bank to switch, and callfar loses `a`)

; a = a side (0 player, 1 enemy). Returns a = its ability, z if 0: as AbilityOfSide, with the GAZ INHIBIT. filter.
; Keeps bc, de. Clobbers hl.
IvAbilityOfSide:
	ld hl, wPlayerAbility
	and a
	jr z, .read
	inc hl
.read
	call ModernRulesActive ; keeps hl
	jr z, .none
	ld a, [hl]
	call AbilityGasHook
	and a
	ret
.none
	xor a
	ret

; a = an ability. Returns a = its AbilityFlags byte. Keeps bc, de.
IvAbilityFlags:
	push hl
	dec a
	ld hl, AbilityFlags
	add l
	ld l, a
	jr nc, .read
	inc h
.read
	ld a, BANK(AbilityFlags)
	call GetFarByte
	pop hl
	ret

; a = a move number. Returns a = its MoveFlags byte. Keeps bc, de.
IvMoveFlags:
	and a
	jr nz, .kanto
	call IvMoveOfTurn ; a = 0: hWhoseTurn's move is one of 256 and above (IvMoveId): its flags (Lot 13c), 0 if there is no move
	call GetTurnMoveNumHi
	and a
	ret z
	ld a, [hl]
	jr IvNewMoveFlags
.kanto
	push hl
	dec a
	ld hl, MoveFlags
	add l
	ld l, a
	jr nc, .read
	inc h
.read
	ld a, BANK(MoveFlags)
	call GetFarByte
	pop hl
	ret

; a = the low byte of a move of 256 and above (Lot 13c). Returns a = its NewMoveFlags byte. Keeps bc, de.
IvNewMoveFlags:
	push hl
	dec a
	ld hl, NewMoveFlags
	add l
	ld l, a
	jr nc, .read
	inc h
.read
	ld a, BANK(NewMoveFlags)
	call GetFarByte
	pop hl
	ret

; a = a side. Returns a = its held item (z if none). Keeps bc, de. Clobbers hl.
IvHeldItem:
	ld hl, wBattleMonItem
	and a
	jr z, .read
	inc hl
.read
	ld a, [hl]
	and a
	ret
	ASSERT wEnemyMonItem == wBattleMonItem + 1

; a = a side. Returns a = its species (low byte; the high byte is in wCurSpeciesHi). Keeps bc, de. Clobbers hl.
IvSpecies:
	and a
	jr nz, .enemy
	ld a, [wBattleMonSpeciesHi]
	ld hl, wBattleMonSpecies
	jr .read
.enemy
	ld a, [wEnemyMonSpeciesHi]
	ld hl, wEnemyMonSpecies
.read
	ld [wCurSpeciesHi], a ; GX 11.4 c: its only caller (SideWeight) gives it to GetSpeciesWeight, which consumes the high byte
	ld a, [hl]
	ret

; a = an ability: "TALENT de / <USER>!" for hWhoseTurn's Pokemon. (callfar loses `a`: AbilityAnnounceFor takes d and e.)
; Clobbers all.
IvAnnounce:
	ld e, a
	ldh a, [hWhoseTurn]
	ld d, a
	jpfar AbilityAnnounceFor

; a = an ability: the same for the Pokemon that is not hWhoseTurn's. Clobbers all.
IvAnnounceDefender:
	ld e, a
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a
	jpfar AbilityAnnounceFor

; a = a side. Returns nz if its Pokemon has HP left. Keeps bc, de. Clobbers hl.
IvSideAlive:
	ld hl, wBattleMonHP
	and a
	jr z, .go
	ld hl, wEnemyMonHP
.go
	ld a, [hli]
	or [hl]
	ret

; hl = a text, d = a side. Prints it with that side as hWhoseTurn ("<USER>"); hWhoseTurn comes back. Clobbers all.
IvPrintFor:
	ldh a, [hWhoseTurn]
	push af
	ld a, d
	ldh [hWhoseTurn], a
	call PrintText
	pop af
	ldh [hWhoseTurn], a
	ret

; The move of hWhoseTurn's Pokemon: IvMoveOfTurn returns hl = Num, Effect, Power, Type. Keep bc, de.
IvMoveOfTurn:
	ld hl, wPlayerMoveNum ; move-lo ok (a pointer; the id is IvMoveId)
	ldh a, [hWhoseTurn]
	and a
	ret z
	ld hl, wEnemyMoveNum ; move-lo ok
	ret
; The Kanto id of the move in use, 0 for a move of 256 and above (its low byte would match another move's constant; 11.5).
IvMoveId:
	call IvMoveOfTurn
	call GetTurnMoveNumHi
	and a
	ld a, [hl]
	ret z
	xor a
	ret
IvMoveEffect:
	call IvMoveOfTurn
	inc hl
	ld a, [hl]
	ret
IvMovePower:
	call IvMoveOfTurn
	inc hl
	inc hl
	ld a, [hl]
	ret
	ASSERT wPlayerMoveEffect == wPlayerMoveNum + 1 && wPlayerMovePower == wPlayerMoveNum + 2 ; move-lo ok (a pointer: the id with its high bit is IvMoveId)
	ASSERT wEnemyMoveEffect == wEnemyMoveNum + 1 && wEnemyMovePower == wEnemyMoveNum + 2 ; move-lo ok (the same)

; ---------------------------------------------------------------- ATTRACTION

DEF ATTRACT_OK        EQU 0
DEF ATTRACT_ALREADY   EQU 1 ; the victim is already infatuated
DEF ATTRACT_GENDERS   EQU 2 ; a genderless Pokemon, or the same gender
DEF ATTRACT_OBLIVIOUS EQU 3 ; BENET (MODERN rules)

; d = a side (0 the player's Pokemon, 1 the enemy's). Returns a = 0 female, 1 male, $ff genderless. Keeps d.
; The player's gender comes from its party struct (Transform and Mega Evolution leave it alone), the enemy's from
; wEnemyMonDVs, or from the DVs it had before it transformed (docs/breeding.md "Gender"). Clobbers bc, hl.
IvGender:
	ld a, d
	and a
	jr nz, .enemy
	ld a, [wPlayerMonNumber]
	ld hl, wPartyMons
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	push de ; (IvGender keeps d)
	call GetStructSpecies16 ; GX 11.4 c: the species word of the struct (keeps hl and bc)
	ld a, d
	ld [wCurSpeciesHi], a
	ld a, e
	pop de
	ld bc, MON_DVS
	add hl, bc
	jr .go
.enemy
	ld hl, wEnemyMonDVs
	ld a, [wEnemyBattleStatus3]
	bit TRANSFORMED, a
	jr z, .gotDVs
	ld hl, wTransformedEnemyMonOriginalDVs
.gotDVs
	ld a, [wEnemyMonSpecies2Hi]
	ld [wCurSpeciesHi], a
	ld a, [wEnemyMonSpecies2]
.go
	gxhook HOOK_GET_GENDER
	jr c, .none
	ld a, 0
	ret z
	inc a
	ret
.none
	ld a, $ff
	ret

; a = a side. Returns a = its effective ability, 0 when the other side's BRISE MOULE ignores it (the ability is
; breakable). Keeps bc, de. Clobbers hl.
AbilityOfSideBroken:
	push de
	ld d, a
	call IvAbilityOfSide
	jr z, .done
	ld e, a
	ld a, d
	xor 1
	call IvAbilityOfSide
	cp ABILITY_MOLD_BREAKER
	ld a, e
	jr nz, .done
	call IvAbilityFlags
	bit BIT_ABILITY_BREAKABLE, a
	ld a, e
	jr z, .done
	xor a
.done
	pop de
	ret

; d = the side that would be infatuated. Returns a = ATTRACT_OK, or why it fails. Clobbers all but d.
AttractReason:
	ld hl, wPlayerBattleStatus2
	ld a, d
	and a
	jr z, .gotStatus
	ld hl, wEnemyBattleStatus2
.gotStatus
	bit INFATUATED, [hl]
	ld a, ATTRACT_ALREADY
	ret nz
	call IvGender ; the victim
	ld e, a
	ld a, d
	xor 1
	ld d, a
	call IvGender ; the one that attracts
	ld c, a
	ld a, d
	xor 1
	ld d, a
	ld a, e
	inc a
	jr z, .genders ; genderless
	ld a, c
	inc a
	jr z, .genders
	ld a, c
	cp e
	jr z, .genders ; the same gender
	ld a, d
	call AbilityOfSideBroken
	cp ABILITY_OBLIVIOUS
	ld a, ATTRACT_OBLIVIOUS
	ret z
	xor a ; ATTRACT_OK
	ret
.genders
	ld a, ATTRACT_GENDERS
	ret

; The effect of ATTRACT_EFFECT (hook HOOK_ATTRACT_EFFECT, stub AttractEffect in effects.asm; hWhoseTurn = the user).
; It ignores a substitute (the move is "authentic"), fails like the other status moves, and rolls the usual accuracy.
AttractEffect_:
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a ; the victim
	call AttractReason
	and a
	jr z, .test
	cp ATTRACT_OBLIVIOUS
	jr nz, .failed
	ld hl, AttractObliviousText
	jp IvPrintFor
.test
	push de
	callfar MoveHitTest
	pop de
	ld a, [wMoveMissed]
	and a
	jr nz, .failed
	ld hl, wPlayerBattleStatus2
	ld a, d
	and a
	jr z, .set
	ld hl, wEnemyBattleStatus2
.set
	set INFATUATED, [hl]
	push de
	callfar PlayCurrentMoveAnimation
	pop de
	ld hl, AttractedText
	jp IvPrintFor
.failed
	ld hl, AttractFailedText
	jp PrintText

; HOOK_INFATUATION: Check*StatusConditions, after confusion and before Disable and full paralysis (the Gen 2 order).
; hWhoseTurn = the Pokemon that is about to move. Returns carry = its love paralyses it (the site takes the full
; paralysis exit: a charge, a rampage or a stored BIDE is cancelled as by paralysis). Clobbers all.
InfatuationCheck:
	ld hl, wPlayerBattleStatus2
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotStatus
	ld hl, wEnemyBattleStatus2
.gotStatus
	bit INFATUATED, [hl]
	jr nz, .inLove
	and a
	ret
.inLove
	ld hl, AttractInLoveText
	call PrintText
	xor a
	ld [wAnimationType], a
	ld a, LOVELY_KISS ; (PlayMoveAnimation of the Battle Core: callfar would lose `a`)
	ld [wAnimationID], a
	call Delay3
	predef MoveAnimation
	gxhook HOOK_BATTLE_RANDOM
	cp 50 percent
	jr nc, .moves
	ld hl, AttractImmobileText
	call PrintText
	scf
	ret
.moves
	and a
	ret

; JOLI SOURIRE, after the damage (AfterDamageIV; hWhoseTurn = the attacker): a contact move that hits makes the attacker
; fall in love, 30 % of the time, under the conditions of ATTRACTION. The defender is alive and has no substitute.
AbilityCuteCharm:
	ldh a, [hWhoseTurn]
	xor 1
	call IvAbilityOfSide
	cp ABILITY_CUTE_CHARM
	ret nz
	call IvMoveId
	call IvMoveFlags
	and MOVEFLAG_CONTACT
	ret z
	gxhook HOOK_BATTLE_RANDOM
	cp ABILITY_CONTACT_RATE
	ret nc
	ldh a, [hWhoseTurn]
	ld d, a ; the victim is the attacker
	call AttractReason
	and a
	jr z, .infatuate
	cp ATTRACT_OBLIVIOUS
	ret nz
	ld a, ABILITY_CUTE_CHARM
	call IvAnnounceDefender
	ldh a, [hWhoseTurn]
	ld d, a
	ld hl, AttractObliviousText
	jp IvPrintFor
.infatuate
	ld a, ABILITY_CUTE_CHARM
	call IvAnnounceDefender
	ldh a, [hWhoseTurn]
	ld d, a
	ld hl, wPlayerBattleStatus2
	and a
	jr z, .set
	ld hl, wEnemyBattleStatus2
.set
	set INFATUATED, [hl]
	ld hl, AttractedText
	jp IvPrintFor

INCLUDE "data/text/text_gx_attract.asm"
