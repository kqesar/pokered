; creates a set of moves that may be used and returns its address in hl
; unused slots are filled with 0, all used slots may be chosen with equal probability
AIEnemyTrainerChooseMoves:
	ld a, $a
	ld hl, wBuffer ; init temporary move selection array. Only the moves with the lowest numbers are chosen in the end
	ld [hli], a   ; move 1
	ld [hli], a   ; move 2
	ld [hli], a   ; move 3
	ld [hl], a    ; move 4
	ld a, [wEnemyDisabledMove] ; forbid disabled move (if any)
	swap a
	and $f
	jr z, .noMoveDisabled
	ld hl, wBuffer
	dec a
	ld c, a
	ld b, $0
	add hl, bc    ; advance pointer to forbidden move
	ld [hl], $50  ; forbid (highly discourage) disabled move
.noMoveDisabled
	ld hl, TrainerClassMoveChoiceModifications
	ld a, [wTrainerClass]
	ld b, a
.loopTrainerClasses
	dec b
	jr z, .readTrainerClassData
.loopTrainerClassData
	ld a, [hli]
	and a
	jr nz, .loopTrainerClassData
	jr .loopTrainerClasses
.readTrainerClassData
	call IsHardMode ; HARD: every trainer uses all the layers
	jr z, .gotMoveChoices
	ld hl, HardModeMoveChoices
.gotMoveChoices
	ld a, [hl]
	and a
	jp z, .useOriginalMoveSet
	push hl
.nextMoveChoiceModification
	pop hl
	ld a, [hli]
	and a
	jr z, .loopFindMinimumEntries
	push hl
	ld hl, AIMoveChoiceModificationFunctionPointers
	dec a
	add a
	ld c, a
	ld b, 0
	add hl, bc    ; skip to pointer
	ld a, [hli]   ; read pointer into hl
	ld h, [hl]
	ld l, a
	ld de, .nextMoveChoiceModification  ; set return address
	push de
	jp hl         ; execute modification function
.loopFindMinimumEntries ; all entries will be decremented sequentially until one of them is zero
	ld hl, wBuffer  ; temp move selection array
	ld de, wEnemyMonMoves  ; enemy moves ; move-lo ok (the list is walked for its low bytes; ReadMove takes the high bit from the slot)
	ld c, NUM_MOVES
.loopDecrementEntries
	ld a, [de]
	inc de
	and a
	jr z, .loopFindMinimumEntries
	dec [hl]
	jr z, .minimumEntriesFound
	inc hl
	dec c
	jr z, .loopFindMinimumEntries
	jr .loopDecrementEntries
.minimumEntriesFound
	ld a, c
.loopUndoPartialIteration ; undo last (partial) loop iteration
	inc [hl]
	dec hl
	inc a
	cp NUM_MOVES + 1
	jr nz, .loopUndoPartialIteration
	ld hl, wBuffer  ; temp move selection array
	ld de, wEnemyMonMoves  ; enemy moves ; move-lo ok (the list is walked for its low bytes; ReadMove takes the high bit from the slot)
	ld c, NUM_MOVES
.filterMinimalEntries ; all minimal entries now have value 1. All other slots will be disabled (move set to 0)
	ld a, [de]
	and a
	jr nz, .moveExisting
	ld [hl], a
.moveExisting
	ld a, [hl]
	dec a
	jr z, .slotWithMinimalValue
	xor a
	ld [hli], a     ; disable move slot
	jr .next
.slotWithMinimalValue
	ld a, [de]
	ld [hli], a     ; enable move slot
.next
	inc de
	dec c
	jr nz, .filterMinimalEntries
	ld hl, wBuffer    ; use created temporary array as move set
	ret
.useOriginalMoveSet
	ld hl, wEnemyMonMoves    ; use original move set ; move-lo ok (the same)
	ret

HardModeMoveChoices:
	db 1, 2, 3, 4, 0

AIMoveChoiceModificationFunctionPointers:
	dw AIMoveChoiceModification1
	dw AIMoveChoiceModification2
	dw AIMoveChoiceModification3
	dw AIMoveChoiceModification4 ; unused, does nothing

; discourages moves that cause no damage but only a status ailment if player's mon already has one
AIMoveChoiceModification1:
	ld a, [wBattleMonStatus]
	and a
	ret z ; return if no status ailment on player's mon
	ld hl, wBuffer - 1 ; temp move selection array (-1 byte offset)
	ld de, wEnemyMonMoves ; enemy moves ; move-lo ok (the list is walked for its low bytes; ReadMove takes the high bit from the slot)
	ld b, NUM_MOVES + 1
.nextMove
	dec b
	ret z ; processed all 4 moves
	inc hl
	ld a, [de]
	and a
	ret z ; no more moves in move set
	inc de
	call ReadMove
	ld a, [wEnemyMovePower]
	and a
	jr nz, .nextMove
	ld a, [wEnemyMoveEffect]
	push hl
	push de
	push bc
	ld hl, StatusAilmentMoveEffects
	ld de, 1
	call IsInArray
	pop bc
	pop de
	pop hl
	jr nc, .nextMove
	ld a, [hl]
	add $5 ; heavily discourage move
	ld [hl], a
	jr .nextMove

StatusAilmentMoveEffects:
	db EFFECT_01 ; unused sleep effect
	db SLEEP_EFFECT
	db POISON_EFFECT
	db PARALYZE_EFFECT
	db -1 ; end

; slightly encourage moves with specific effects.
; in particular, stat-modifying moves and other move effects
; that fall in-between
AIMoveChoiceModification2:
	ld a, [wAILayer2Encouragement]
	cp $1
	ret nz
	ld hl, wBuffer - 1 ; temp move selection array (-1 byte offset)
	ld de, wEnemyMonMoves ; enemy moves ; move-lo ok (the list is walked for its low bytes; ReadMove takes the high bit from the slot)
	ld b, NUM_MOVES + 1
.nextMove
	dec b
	ret z ; processed all 4 moves
	inc hl
	ld a, [de]
	and a
	ret z ; no more moves in move set
	inc de
	call ReadMove
	ld a, [wEnemyMoveEffect]
	cp ATTACK_UP1_EFFECT
	jr c, .nextMove
	cp BIDE_EFFECT
	jr c, .preferMove
	cp ATTACK_UP2_EFFECT
	jr c, .nextMove
	cp POISON_EFFECT
	jr c, .preferMove
	jr .nextMove
.preferMove
	dec [hl] ; slightly encourage this move
	jr .nextMove

; encourages moves that are effective against the player's mon (even if non-damaging).
; discourage damaging moves that are ineffective or not very effective against the player's mon,
; unless there's no damaging move that deals at least neutral damage
AIMoveChoiceModification3:
	ld hl, wBuffer - 1 ; temp move selection array (-1 byte offset)
	ld de, wEnemyMonMoves ; enemy moves ; move-lo ok (the list is walked for its low bytes; ReadMove takes the high bit from the slot)
	ld b, NUM_MOVES + 1
.nextMove
	dec b
	ret z ; processed all 4 moves
	inc hl
	ld a, [de]
	and a
	ret z ; no more moves in move set
	inc de
	call ReadMove
; GX (B9.12): ATTRACTION has the SPLASH_EFFECT placeholder until B9.14 gives it an effect: it does nothing, so its type must not
; make the AI favour it. B9.13: a weather move has WEATHER_EFFECT, and layer 4 rates the cast (HOOK_WEATHER_AI), not its type
	ld a, [wEnemyMoveEffect]
	cp SPLASH_EFFECT
	jr z, .nextMove
	cp WEATHER_EFFECT
	jr z, .nextMove
	cp ATTRACT_EFFECT ; B9.14: its type (Normal) is no effectiveness either
	jr z, .nextMove
	cp FIRST_JOHTO_EFFECT ; Lot 13c: the status moves of the new set (their type is no effectiveness either)
	jr c, .notNewStatus
	cp LAST_JOHTO_RESIDUAL1 + 1
	jr c, .nextMove
.notNewStatus
	push hl
	push bc
	push de
	callfar AIGetTypeEffectiveness
	pop de
	pop bc
	pop hl
	ld a, [wTypeEffectiveness]
	cp EFFECTIVE
	jr z, .nextMove
	jr c, .notEffectiveMove
	dec [hl] ; slightly encourage this move
	jr .nextMove
.notEffectiveMove ; discourages non-effective moves if better moves are available
	push hl
	push de
	push bc
	ld a, [wEnemyMoveType]
	ld d, a
	ld hl, wEnemyMonMoves  ; enemy moves ; move-lo ok (the same)
	ld b, NUM_MOVES + 1
	ld c, $0
.loopMoves
	dec b
	jr z, .done
	ld a, [hli]
	and a
	jr z, .done
	call ReadMove
	ld a, [wEnemyMoveEffect]
	cp SUPER_FANG_EFFECT
	jr z, .betterMoveFound ; Super Fang is considered to be a better move
	cp SPECIAL_DAMAGE_EFFECT
	jr z, .betterMoveFound ; any special damage moves are considered to be better moves
	cp FLY_EFFECT
	jr z, .betterMoveFound ; Fly is considered to be a better move
	ld a, [wEnemyMoveType]
	cp d
	jr z, .loopMoves
	ld a, [wEnemyMovePower]
	and a
	jr nz, .betterMoveFound ; damaging moves of a different type are considered to be better moves
	jr .loopMoves
.betterMoveFound
	ld c, a
.done
	ld a, c
	pop bc
	pop de
	pop hl
	and a
	jr z, .nextMove
	inc [hl] ; slightly discourage this move
	jr .nextMove
; smart layer (GX): discourages moves that cannot work in the current situation
; and encourages 4x super effective moves, see docs/trainer-ai.md
AIMoveChoiceModification4:
	ld hl, wBuffer - 1 ; temp move selection array (-1 byte offset)
	ld de, wEnemyMonMoves ; enemy moves ; move-lo ok (the list is walked for its low bytes; ReadMove takes the high bit from the slot)
	ld b, NUM_MOVES + 1
.nextMove
	dec b
	ret z ; processed all 4 moves
	inc hl
	ld a, [de]
	and a
	ret z ; no more moves in move set
	inc de
	call ReadMove
	push hl
	push bc
	push de
	call AISmartMoveAdjustment
	ld b, a
	gxhook HOOK_WEATHER_AI ; B9.13: a = the weather's adjustment of this move (keeps bc, de, hl)
	add b
	ld b, a
	gxhook HOOK_J_AI ; Lot 13c: the new moves (keeps bc, de, hl)
	add b
	pop de
	pop bc
	pop hl
	add [hl] ; signed adjustment: + discourages, - encourages
	ld [hl], a
	jr .nextMove

; Returns in a the adjustment for the move in wEnemyMove*: 0, AI_USELESS_MOVE (a
; move that cannot work now) or AI_VERY_GOOD_MOVE (-2, 4x effective).
DEF AI_USELESS_MOVE EQU 10
DEF AI_VERY_GOOD_MOVE EQU -2
AISmartMoveAdjustment:
	ld a, [wEnemyMoveEffect]
	cp DREAM_EATER_EFFECT
	jr nz, .notDreamEater
	ld a, [wBattleMonStatus]
	and SLP_MASK
	jr z, .useless ; misses if the target is awake
	jr .typeCheck
.notDreamEater
	cp OHKO_EFFECT
	jr nz, .notOHKO
; OHKO moves fail against a faster target
	ld hl, wEnemyMonSpeed
	ld a, [wBattleMonSpeed]
	cp [hl]
	jr c, .typeCheck
	jr nz, .useless
	inc hl
	ld a, [wBattleMonSpeed + 1]
	cp [hl]
	jr z, .typeCheck
	jr nc, .useless
	jr .typeCheck
.notOHKO
	cp SPECIAL_DAMAGE_EFFECT ; fixed damage: not affected by types under the GEN 1 rules (NIGHT SHADE has no power)
	jr z, .fixedDamage
	cp SUPER_FANG_EFFECT
	jr z, .fixedDamage
	ld a, [wEnemyMovePower]
	and a
	jr z, .statusMove
.typeCheck
	callfar AIGetTypeEffectiveness
	gxhook HOOK_ABILITY_AI ; GX: the player's ability can make the move useless (LEVITATION, PARATONNERRE...)
	jr c, .useless
	ld a, [wTypeEffectiveness]
	and a
	jr z, .useless
	cp 4 * EFFECTIVE
	jr c, .neutral
	ld a, AI_VERY_GOOD_MOVE
	ret
.neutral
	xor a
	ret
.useless
	ld a, AI_USELESS_MOVE
	ret
.fixedDamage
; M1: the MODERN rules give them the type immunities (Dragon Rage vs Fairy, Sonic Boom vs Ghost...), but no x4 bonus
	call ModernRulesActive
	jr z, .neutral
	callfar AIGetTypeEffectiveness
	ld a, [wTypeEffectiveness]
	and a
	jr nz, .neutral
	jr .useless

.statusMove
	gxhook HOOK_ABILITY_AI ; GX: ANTI-BRUIT, INSOMNIA, VACCIN... stop the effect
	jr c, .useless
	ld a, [wEnemyMoveEffect]
	cp WEATHER_EFFECT
	jp z, .neutral ; B9.13: HOOK_WEATHER_AI rates a weather move
	cp FIRST_JOHTO_EFFECT
	jp nc, .neutral ; Lot 13c: HOOK_J_AI rates the new status moves (johto_ai.asm)
	cp POISON_EFFECT
	ld b, STEEL
	jr z, .statusTypeCheck ; e.g. Poison types can't be poisoned
	cp PARALYZE_EFFECT
	ld b, ELECTRIC
	jr nz, .notStatusByType
.statusTypeCheck
; M1: under the MODERN rules a Steel target cannot be poisoned nor an Electric one paralysed (b = that type)
	call ModernRulesActive
	jp z, .typeCheck
	ld hl, wBattleMonType
	ld a, [hli]
	cp b
	jr z, .useless
	ld a, [hl]
	cp b
	jr z, .useless
	jp .typeCheck ; e.g. Thunder Wave vs Ground
.notStatusByType
	ld a, [wEnemyMoveEffect]
	ld hl, wPlayerBattleStatus1
	ld c, CONFUSED
	cp CONFUSION_EFFECT
	jr z, .testBit
	ld hl, wEnemyBattleStatus2
	ld c, PROTECTED_BY_MIST
	cp MIST_EFFECT
	jr z, .testBit
	ld c, GETTING_PUMPED
	cp FOCUS_ENERGY_EFFECT
	jr z, .testBit
	ld c, HAS_SUBSTITUTE_UP
	cp SUBSTITUTE_EFFECT
	jr z, .testBit
	ld hl, wEnemyBattleStatus3
	ld c, HAS_LIGHT_SCREEN_UP
	cp LIGHT_SCREEN_EFFECT
	jr z, .testBit
	ld c, HAS_REFLECT_UP
	cp REFLECT_EFFECT
	jr z, .testBit
	cp LEECH_SEED_EFFECT
	jr z, .leechSeed
	cp HEAL_EFFECT
	jr z, .heal
; stat changes: useless if the stat is already at its limit
	ld hl, wEnemyMonStatMods
	ld c, MAX_STAT_LEVEL
	sub ATTACK_UP1_EFFECT
	cp EVASION_UP1_EFFECT + 1 - ATTACK_UP1_EFFECT
	jr c, .statMod
	sub ATTACK_UP2_EFFECT - ATTACK_UP1_EFFECT
	cp EVASION_UP2_EFFECT + 1 - ATTACK_UP2_EFFECT
	jr c, .statMod
	ld hl, wPlayerMonStatMods
	ld c, 1 ; minimum stat level
	add ATTACK_UP2_EFFECT - ATTACK_DOWN1_EFFECT
	cp EVASION_DOWN1_EFFECT + 1 - ATTACK_DOWN1_EFFECT
	jr c, .statMod
	sub ATTACK_DOWN2_EFFECT - ATTACK_DOWN1_EFFECT
	cp EVASION_DOWN2_EFFECT + 1 - ATTACK_DOWN2_EFFECT
	jp nc, .neutral
.statMod ; a = MOD_* index, hl = stat mods, c = limit
	cp MOD_SPECIAL
	jr nz, .gotStatMod
	push af
	ld a, [wEnemyMoveEffect] ; Amnesia and the Special-lowering moves
	cp SPECIAL_UP1_EFFECT    ; target Sp. Def with the modern rules
	jr z, .notSpDef
	call ModernRulesActive
	jr z, .notSpDef
	pop af
	ld a, MOD_SP_DEF
	jr .gotStatMod
.notSpDef
	pop af
.gotStatMod
	ld e, a
	ld d, 0
	add hl, de
	ld a, [hl]
	cp c
	jp z, .useless
	jp .neutral
.testBit ; useless if bit c of [hl] is already set
	ld a, [hl]
	inc c
.shift
	rrca
	dec c
	jr nz, .shift
	jp c, .useless
	jp .neutral
.leechSeed ; useless on a seeded or Grass type target
	ld a, [wPlayerBattleStatus2]
	bit SEEDED, a
	jp nz, .useless
	ld a, [wBattleMonType1]
	cp GRASS
	jp z, .useless
	ld a, [wBattleMonType2]
	cp GRASS
	jp z, .useless
	jp .neutral
.heal ; useless at full HP
	ld hl, wEnemyMonHP
	ld de, wEnemyMonMaxHP
	ld a, [de]
	cp [hl]
	jp nz, .neutral
	inc hl
	inc de
	ld a, [de]
	cp [hl]
	jp z, .useless
	jp .neutral

ReadMove:
; a = a move of wEnemyMonMoves, b = the loop counter of the caller (NUM_MOVES + 1 - slot, after its `dec b`): the slot gives
; the high bit (GX 11.5)
	push hl
	push de
	push bc
	ld a, NUM_MOVES
	sub b
	ld c, a
	ld hl, wEnemyMonMoves
	ld a, [wEnemyMonMovesHi]
	ld b, a
	call GetMove9Bits
	ld a, d
	ld [wEnemyMoveNumHi], a
	ld [wMoveArgHi], a
	ld a, e
	ld de, wEnemyMoveNum
	call LoadMoveRow9
	callfar HiddenPowerEnemyMove ; GX: Hidden Power takes the type of the DVs
	pop bc
	pop de
	pop hl
	ret

INCLUDE "data/trainers/move_choices.asm"

INCLUDE "data/trainers/pic_pointers_money.asm"

INCLUDE "data/trainers/names.asm"

INCLUDE "engine/battle/misc.asm"

TrainerAI:
	and a
	ld a, [wIsInBattle]
	dec a
	ret z ; if not a trainer, we're done here
	ld a, [wLinkState]
	cp LINK_STATE_BATTLING
	ret z ; if in a link battle, we're done as well
	call SmartAIConsiderSwitch ; GX: switch out of a bad matchup
	ret c
	ld a, [wTrainerClass] ; what trainer class is this?
	dec a
	ld c, a
	ld b, 0
	ld hl, TrainerAIPointers
	add hl, bc
	add hl, bc
	add hl, bc
	ld a, [wAICount]
	and a
	ret z ; if no AI uses left, we're done here
	inc hl
	inc a
	jr nz, .getpointer
	dec hl
	ld a, [hli]
	ld [wAICount], a
.getpointer
	ld a, [hli]
	ld h, [hl]
	ld l, a
	call Random
	jp hl

INCLUDE "data/trainers/ai_pointers.asm"

JugglerAI:
	cp 25 percent + 1
	ret nc
	jp AISwitchIfEnoughMons

BlackbeltAI:
	cp 13 percent - 1
	ret nc
	jp AIUseXAttack

GiovanniAI:
	cp 25 percent + 1
	ret nc
	jp AIUseGuardSpec

CooltrainerMAI:
	cp 25 percent + 1
	ret nc
	jp AIUseXAttack

CooltrainerFAI:
	; The intended 25% chance to consider switching will not apply.
	; Uncomment the line below to fix this.
	cp 25 percent + 1
	; ret nc
	ld a, 10
	call AICheckIfHPBelowFraction
	jp c, AIUseHyperPotion
	ld a, 5
	call AICheckIfHPBelowFraction
	ret nc
	jp AISwitchIfEnoughMons

BrockAI:
; if his active monster has a status condition, use a full heal
	ld a, [wEnemyMonStatus]
	and a
	ret z
	jp AIUseFullHeal

MistyAI:
	cp 25 percent + 1
	ret nc
	jp AIUseXDefend

LtSurgeAI:
	cp 25 percent + 1
	ret nc
	jp AIUseXSpeed

ErikaAI:
	cp 50 percent + 1
	ret nc
	ld a, 10
	call AICheckIfHPBelowFraction
	ret nc
	jp AIUseSuperPotion

KogaAI:
	cp 25 percent + 1
	ret nc
	jp AIUseXAttack

BlaineAI:
	cp 25 percent + 1
	ret nc
	jp AIUseSuperPotion

SabrinaAI:
	cp 25 percent + 1
	ret nc
	ld a, 10
	call AICheckIfHPBelowFraction
	ret nc
	jp AIUseHyperPotion

Rival2AI:
	cp 13 percent - 1
	ret nc
	ld a, 5
	call AICheckIfHPBelowFraction
	ret nc
	jp AIUsePotion

Rival3AI:
	cp 13 percent - 1
	ret nc
	ld a, 5
	call AICheckIfHPBelowFraction
	ret nc
	jp AIUseFullRestore

LoreleiAI:
	cp 50 percent + 1
	ret nc
	ld a, 5
	call AICheckIfHPBelowFraction
	ret nc
	jp AIUseSuperPotion

BrunoAI:
	cp 25 percent + 1
	ret nc
	jp AIUseXDefend

AgathaAI:
	cp 8 percent
	jp c, AISwitchIfEnoughMons
	cp 50 percent + 1
	ret nc
	ld a, 4
	call AICheckIfHPBelowFraction
	ret nc
	jp AIUseSuperPotion

LanceAI:
	cp 50 percent + 1
	ret nc
	ld a, 5
	call AICheckIfHPBelowFraction
	ret nc
	jp AIUseHyperPotion

GenericAI:
	and a ; clear carry
	ret

; end of individual trainer AI routines

DecrementAICount:
	ld hl, wAICount
	dec [hl]
	scf
	ret

AIPlayRestoringSFX:
	ld a, SFX_HEAL_AILMENT
	jp PlaySoundWaitForCurrent

AIUseFullRestore:
	call AICureStatus
	ld a, FULL_RESTORE
	ld [wAIItem], a
	ld de, wHPBarOldHP
	ld hl, wEnemyMonHP + 1
	ld a, [hld]
	ld [de], a
	inc de
	ld a, [hl]
	ld [de], a
	inc de
	ld hl, wEnemyMonMaxHP + 1
	ld a, [hld]
	ld [de], a
	inc de
	ld [wHPBarMaxHP], a
	ld [wEnemyMonHP + 1], a
	ld a, [hl]
	ld [de], a
	ld [wHPBarMaxHP+1], a
	ld [wEnemyMonHP], a
	jr AIPrintItemUseAndUpdateHPBar

AIUsePotion:
; enemy trainer heals his monster with a potion
	ld a, POTION
	ld b, 20
	jr AIRecoverHP

AIUseSuperPotion:
; enemy trainer heals his monster with a super potion
	ld a, SUPER_POTION
	ld b, 50
	jr AIRecoverHP

AIUseHyperPotion:
; enemy trainer heals his monster with a hyper potion
	ld a, HYPER_POTION
	ld b, 200
	; fallthrough

AIRecoverHP:
; heal b HP and print "trainer used $(a) on pokemon!"
	ld [wAIItem], a
	ld hl, wEnemyMonHP + 1
	ld a, [hl]
	ld [wHPBarOldHP], a
	add b
	ld [hld], a
	ld [wHPBarNewHP], a
	ld a, [hl]
	ld [wHPBarOldHP+1], a
	ld [wHPBarNewHP+1], a
	jr nc, .next
	inc a
	ld [hl], a
	ld [wHPBarNewHP+1], a
.next
	inc hl
	ld a, [hld]
	ld b, a
	ld de, wEnemyMonMaxHP + 1
	ld a, [de]
	dec de
	ld [wHPBarMaxHP], a
	sub b
	ld a, [hli]
	ld b, a
	ld a, [de]
	ld [wHPBarMaxHP+1], a
	sbc b
	jr nc, AIPrintItemUseAndUpdateHPBar
	inc de
	ld a, [de]
	dec de
	ld [hld], a
	ld [wHPBarNewHP], a
	ld a, [de]
	ld [hl], a
	ld [wHPBarNewHP+1], a
	; fallthrough

AIPrintItemUseAndUpdateHPBar:
	call AIPrintItemUse_
	hlcoord 2, 2
	xor a
	ld [wHPBarType], a
	predef UpdateHPBar2
	jp DecrementAICount

AISwitchIfEnoughMons:
; enemy trainer switches if there are 2 or more unfainted mons in party
	ld a, [wEnemyPartyCount]
	ld c, a
	ld hl, wEnemyMon1HP

	ld d, 0 ; keep count of unfainted monsters

	; count how many monsters haven't fainted yet
.loop
	ld a, [hli]
	ld b, a
	ld a, [hld]
	or b
	jr z, .Fainted ; has monster fainted?
	inc d
.Fainted
	push bc
	ld bc, PARTYMON_STRUCT_LENGTH
	add hl, bc
	pop bc
	dec c
	jr nz, .loop

	ld a, d ; how many available monsters are there?
	cp 2    ; don't bother if only 1
	jp nc, SwitchEnemyMon
	and a
	ret

SwitchEnemyMon:

; prepare to withdraw the active monster: copy HP, party pos, and status to roster

	ld a, [wEnemyMonPartyPos]
	ld hl, wEnemyMon1HP
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld d, h
	ld e, l
	ld hl, wEnemyMonHP
	ld bc, MON_STATUS + 1 - MON_HP ; also copies party pos in-between HP and status
	call CopyData
	ld a, 1
	gxhook HOOK_J_TRAP ; Lot 13c: REGARD NOIR / TOILE hold the enemy's Pokemon too
	jr c, .heldIn
	gxhook HOOK_ABILITY_AI_WITHDRAW ; GX: PIEGE SABLE / MAGNEPIEGE keep it in, MEDIC NATURE and REGE-FORCE on the way out
	jr nc, .notTrapped
.heldIn
	and a ; no switch: the AI plays a move
	ret
.notTrapped

	ld hl, AIBattleWithdrawText
	call PrintText

	; This wFirstMonsNotOutYet variable is abused to prevent the player from
	; switching in a new mon in response to this switch.
	ld a, 1
	ld [wFirstMonsNotOutYet], a
	callfar EnemySendOut
	xor a
	ld [wFirstMonsNotOutYet], a

	ld a, [wLinkState]
	cp LINK_STATE_BATTLING
	ret z
	scf
	ret

AIBattleWithdrawText:
	text_far _AIBattleWithdrawText
	text_end

AIUseFullHeal:
	call AIPlayRestoringSFX
	call AICureStatus
	ld a, FULL_HEAL
	jp AIPrintItemUse

AICureStatus:
; cures the status of enemy's active pokemon
	ld a, [wEnemyMonPartyPos]
	ld hl, wEnemyMon1Status
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	xor a
	ld [hl], a ; clear status in enemy team roster
	ld [wEnemyMonStatus], a ; clear status of active enemy
	ld hl, wEnemyBattleStatus3
	res BADLY_POISONED, [hl]
	ret

AIUseXAccuracy: ; unreferenced
	call AIPlayRestoringSFX
	ld hl, wEnemyBattleStatus2
	set USING_X_ACCURACY, [hl]
	ld a, X_ACCURACY
	jp AIPrintItemUse

AIUseGuardSpec:
	call AIPlayRestoringSFX
	ld hl, wEnemyBattleStatus2
	set PROTECTED_BY_MIST, [hl]
	ld a, GUARD_SPEC
	jp AIPrintItemUse

AIUseDireHit: ; unreferenced
	call AIPlayRestoringSFX
	ld hl, wEnemyBattleStatus2
	set GETTING_PUMPED, [hl]
	ld a, DIRE_HIT
	jp AIPrintItemUse

AICheckIfHPBelowFraction:
; return carry if enemy trainer's current HP is below 1 / a of the maximum
	ldh [hDivisor], a
	ld hl, wEnemyMonMaxHP
	ld a, [hli]
	ldh [hDividend], a
	ld a, [hl]
	ldh [hDividend + 1], a
	ld b, 2
	call Divide
	ldh a, [hQuotient + 3]
	ld c, a
	ldh a, [hQuotient + 2]
	ld b, a
	ld hl, wEnemyMonHP + 1
	ld a, [hld]
	ld e, a
	ld a, [hl]
	ld d, a
	ld a, d
	sub b
	ret nz
	ld a, e
	sub c
	ret

AIUseXAttack:
	ld b, ATTACK_UP1_EFFECT
	ld a, X_ATTACK
	jr AIIncreaseStat

AIUseXDefend:
	ld b, DEFENSE_UP1_EFFECT
	ld a, X_DEFEND
	jr AIIncreaseStat

AIUseXSpeed:
	ld b, SPEED_UP1_EFFECT
	ld a, X_SPEED
	jr AIIncreaseStat

AIUseXSpecial:
	ld b, SPECIAL_UP1_EFFECT
	ld a, X_SPECIAL
	; fallthrough

AIIncreaseStat:
	ld [wAIItem], a
	push bc
	call AIPrintItemUse_
	pop bc
	ld hl, wEnemyMoveEffect
	ld a, [hld]
	push af
	ld a, [hl]
	push af
	push hl
	ld a, XSTATITEM_DUPLICATE_ANIM
	ld [hli], a
	ld [hl], b
	callfar StatModifierUpEffect
	pop hl
	pop af
	ld [hli], a
	pop af
	ld [hl], a
	jp DecrementAICount

AIPrintItemUse:
	ld [wAIItem], a
	call AIPrintItemUse_
	jp DecrementAICount

AIPrintItemUse_:
; print "x used [wAIItem] on z!"
	ld a, [wAIItem]
	ld [wNamedObjectIndex], a ; species-lo ok (an item id)
	call GetItemName
	ld hl, AIBattleUseItemText
	jp PrintText

AIBattleUseItemText:
	text_far _AIBattleUseItemText
	text_end
