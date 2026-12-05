; Abilities, stage V (Lot 13c, docs/abilities.md "Stage V"): the 17 abilities of the Johto species (128-144), MODERN rules,
; never in a link battle (every entry point below is reached through a routine that already tested ModernRulesActive, or
; reads the ability through AbilityOfSide, which answers 0 when abilities are off).
;
; Same section as held_items.asm and abilities.asm, so that these routines call HeldHeal, AbilityChangeStat, AbilityAnnounce...
; with a plain `call` (those take their arguments in bc and d: no `callfar` can pass them). Most abilities are a row or two in
; the stage I routines (SAP SIPPER is a row of AbilityTypeImmunities, COLOFORCE a case of AbilityDamageII, CONTESTATION the
; first lines of AbilityChangeStat): what is here are the abilities that need a routine, and the entry points the stage I code
; jumps to (AbilityHitTestV, AbilityBlockedV, AbilityEndTurnV, AbilityTurnStartV, AbilityPickpocket, AbilityPoisonHeal,
; AbilityCudChewAte / Clear) and the two hooks it retargets (PriorityV, CritBonusV).
;
; Inert in a single battle, on purpose: PLUS (it needs an ally with PLUS or MINUS), TELEPATHE (no damage from an ally) and
; CHERCHE MIEL (it picks Honey up in the overworld, which GX does not have). Their data, name and description are complete.

DEF BULLETPROOF_ENTRY_LENGTH EQU 2

; ---------------------------------------------------------------- small helpers

; Returns nz if the move of hWhoseTurn's Pokemon has the flag bits of b (MOVEFLAG_*), z if not. A move of 256 and above reads
; NewMoveFlags (AbilityMoveFlags). Clobbers a, hl.
AbilityMoveHasFlag:
	push bc
	call AbilityMoveId
	call AbilityMoveFlags
	pop bc
	and b
	ret

; Carry = the move of hWhoseTurn's Pokemon goes against the foe with a priority above 0: its bracket (JMovePriority, in the
; Johto Moves bank: HOOK_ABILITY_MOVE_PRIORITY), plus 1 for a status move of a holder of FARCEUR. Clobbers all.
AbilityMovePriorityRaised:
	call GetTurnMoveNumHi
	ld b, a
	call AbilityMoveOfTurn
	ld a, [hl]
	gxhook HOOK_ABILITY_MOVE_PRIORITY ; a = 4 + the bracket; clobbers b, d, hl
	ld b, a
	call AbilityMovePower
	and a
	jr nz, .compare
	call AbilityOfTurn
	cp ABILITY_PRANKSTER
	jr nz, .compare
	inc b
.compare
	ld a, b
	cp 5
	ccf ; carry = 5 or more
	ret

; ---------------------------------------------------------------- hit test: PARE-BALLES, ARMURE CAUDAL

; The damaging move of hWhoseTurn's Pokemon meets the ability e of its target (AbilityHitTest_, after the flag immunities).
; Carry = it makes the move miss (the caller says "TALENT de / <TARGET>!" and "Pas d'effet"). Keeps de.
AbilityHitTestV:
	ld a, e
	cp ABILITY_BULLETPROOF
	jr z, .bulletproof
	cp ABILITY_ARMOR_TAIL
	jr z, .armorTail
	and a
	ret
.armorTail
	push de
	call AbilityMovePriorityRaised
	pop de
	ret
.bulletproof
	call AbilityMoveOfTurn
	ld c, [hl]
	call GetTurnMoveNumHi
	ld b, a
	ld hl, BulletproofMoves
.loop
	ld a, [hli]
	and a
	ret z ; the end: no carry
	cp c
	ld a, [hli]
	jr nz, .loop
	cp b
	jr nz, .loop
	scf
	ret

; The ball and bomb moves PARE-BALLES stops (a low byte and the high bit): the GX ids of the moves that the games list
; (MoveFlags has no flag for them, and the list is short). AIR CANNON-style moves of later games are not in GX.
BulletproofMoves:
	db EGG_BOMB, 0
	db BARRAGE, 0
	db SHADOW_BALL, 0
	db LOW(SLUDGE_BOMB), 1
	db LOW(OCTAZOOKA), 1
	db LOW(ZAP_CANNON), 1
	db 0

; ---------------------------------------------------------------- the effect of a status move, before it runs

; AbilityEffectBlocked, at .target: b = the effect of hWhoseTurn's move, c = its power. Carry = skip the effect (the text was
; printed). Keeps bc. Clobbers the rest.
; - CONTESTATION (the user's own raise, or the stat drop of a foe's move on its holder): the change is made the other way round
;   here (AbilityChangeStat reverses it) and the effect is skipped. A move on its holder that misses, hits a substitute or
;   an invulnerable Pokemon is left to the effect (it fails the same way).
; - FARCEUR (status move with priority +1) fails against a Dark type (a reflectable status move: one that goes against the foe).
; - HERBIVORE absorbs a Grass status move that goes against it, VENTOUSE stops ROAR and WHIRLWIND, ARMURE CAUDAL stops a status
;   move with priority (FARCEUR's).
AbilityBlockedV:
	push bc
	call .main
	pop bc
	ret
.main
	ld a, c
	and a
	jp nz, .damaging
; ---- a status move
	call AbilityOfTurn
	cp ABILITY_CONTRARY
	jp z, .selfContrary
	cp ABILITY_PRANKSTER
	jr nz, .foe
	ld b, MOVEFLAG_REFLECTABLE
	call AbilityMoveHasFlag
	jr z, .foe
	ld b, DARK
	ldh a, [hWhoseTurn]
	xor 1
	call AbilityHasType
	jr nc, .foe
	ld hl, AbilityNoEffectText ; FARCEUR: a Dark type is not affected
	jp PrintText_Carry
.foe
	call AbilityOfFoe
	ld e, a
	and a
	ret z
	cp ABILITY_CONTRARY
	jr z, .foeContrary
	cp ABILITY_SAP_SIPPER
	jr z, .sapSipper
	cp ABILITY_SUCTION_CUPS
	jr z, .suctionCups
	cp ABILITY_ARMOR_TAIL
	jp nz, .none ; (a `ret nz` here would return the carry that `cp` leaves: the effect would be skipped)
; ARMURE CAUDAL: a reflectable status move with FARCEUR's priority
	ld b, MOVEFLAG_REFLECTABLE
	call AbilityMoveHasFlag
	ret z ; (and a: no carry)
	call AbilityMovePriorityRaised
	ret nc
	jr .announceBlocked
.sapSipper
	ld b, MOVEFLAG_REFLECTABLE
	call AbilityMoveHasFlag
	ret z
	call AbilityMoveType
	cp GRASS
	jp nz, .none
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a
	ld a, ABILITY_SAP_SIPPER
	call AbilityAnnounceSide
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a
	ld b, MOD_ATTACK
	ld c, 1
	ld e, 0
	call AbilityChangeStat
	scf
	ret
.suctionCups
	call AbilityMoveEffect
	cp SWITCH_AND_TELEPORT_EFFECT
	jp nz, .none
	call AbilityMoveId
	cp TELEPORT
	jp z, .none
.announceBlocked
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a
	call AbilityOfFoe
	call AbilityAnnounceSide
	ld hl, AbilityNoEffectText
	jp PrintText_Carry
.none
	and a
	ret
; ---- a damaging move: only the stat drop it may add to a holder of CONTESTATION
.damaging
	call AbilityOfFoe
	cp ABILITY_CONTRARY
	jp nz, .none
	call AbilityMoveEffect
	ld b, a
	call ContraryDecode
	jp nc, .none
	ld a, d
	cp 2
	jp nz, .none
	jr .sideEffect
; ---- CONTESTATION on the foe: its stat drops become raises
.foeContrary
	call AbilityMoveEffect
	ld b, a
	call ContraryDecode
	jp nc, .none
	ld a, d
	cp 1
	jr nz, .sideEffect
; a stat-lowering status move: the target must be hit first (the effect does its own accuracy test)
	ldh a, [hWhoseTurn]
	and a
	ld hl, wEnemyBattleStatus2
	jr z, .gotTarget2
	ld hl, wPlayerBattleStatus2
.gotTarget2
	bit HAS_SUBSTITUTE_UP, [hl]
	jp nz, .none
	push bc
	callfar MoveHitTest
	pop bc
	ldh a, [hWhoseTurn]
	and a
	ld hl, wEnemyBattleStatus1
	jr z, .gotTarget1
	ld hl, wPlayerBattleStatus1
.gotTarget1
	ld a, [hl]
	bit INVULNERABLE, a
	jr nz, .missed
	ld a, [wMoveMissed]
	and a
	jr z, .change
.missed
	callfar ConditionalPrintButItFailed
	scf
	ret
.sideEffect
; the 33 % chance of the side effect, then the change (the foe has to be on its feet)
	ldh a, [hWhoseTurn]
	xor 1
	call AbilitySideAlive
	jp z, .none
	push bc
	gxhook HOOK_ABILITY_SIDE_RANDOM
	pop bc
	cp 33 percent + 1
	jr nc, .silent
.change
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a
	ld e, 1
	call AbilityChangeStat
.silent
	scf
	ret
; ---- CONTESTATION on the user: its own raise becomes a drop
.selfContrary
	call AbilityMoveEffect
	ld b, a
	call ContraryDecode
	jp nc, .none
	ld a, d
	and a
	jp nz, .none
	ldh a, [hWhoseTurn]
	ld d, a
	ld e, 0
	call AbilityChangeStat
	scf
	ret

; b = a move effect. Returns carry if it changes a stat; then d = 0 a raise of the user, 1 a drop of the foe, 2 a drop of the foe
; as a secondary effect of a damaging move; b = the stat (MOD_*, as the effect would pick it with the special split), c = the
; stages (1 or 2). Clobbers a, hl.
ContraryDecode:
	ld hl, .rows
.row
	ld a, [hli]
	and a
	ret z ; not a stat effect (no carry)
	ld d, a ; the first effect of the row
	ld a, b
	sub d
	jr c, .skip
	cp [hl] ; the count of the row
	jr c, .found
.skip
	inc hl
	inc hl
	inc hl
	jr .row
.found
	inc hl
	ld d, [hl] ; the kind
	inc hl
	ld c, [hl] ; the stages
	ld b, a ; the stat, 0-5
	cp MOD_SPECIAL
	jr nz, .done
; the Special: SPECIAL_UP1 (GROWTH) raises it, AMNESIA and every drop of it take the Sp. Def (RemapSpecialStatMod)
	ld a, d
	and a
	jr nz, .spDef
	ld a, c
	cp 2
	jr nz, .done
.spDef
	ld b, MOD_SP_DEF
.done
	scf
	ret
.rows ; first effect, count, kind, stages
	db ATTACK_UP1_EFFECT,        6, 0, 1
	db ATTACK_UP2_EFFECT,        6, 0, 2
	db ATTACK_DOWN1_EFFECT,      6, 1, 1
	db ATTACK_DOWN2_EFFECT,      6, 1, 2
	db ATTACK_DOWN_SIDE_EFFECT,  4, 2, 1
	db 0

; hl = a text. Prints it and returns with carry set (the effect is skipped). Clobbers all.
PrintText_Carry:
	call PrintText
	scf
	ret

; ---------------------------------------------------------------- the end of a turn: TURBO, LUNATIQUE, RUMINANT

; AbilityEndTurn, for the holder (hWhoseTurn, alive, MODERN rules): a = its ability, which was neither MUE nor RECOLTE.
AbilityEndTurnV:
	cp ABILITY_SPEED_BOOST
	jr z, .speedBoost
	cp ABILITY_MOODY
	jr z, AbilityMoody
	cp ABILITY_CUD_CHEW
	ret nz
	jp AbilityCudChew
.speedBoost
; TURBO: Speed +1 at the end of each turn the holder moved in (the one a Pokemon comes in on has no move of its own: no boost)
	ldh a, [hWhoseTurn]
	ld d, a
	ld b, MOD_SPEED
	call MoodyStage
	cp MAX_STAT_LEVEL
	ret nc
	ld a, ABILITY_SPEED_BOOST
	call AbilityAnnounceSide
	ldh a, [hWhoseTurn]
	ld d, a
	ld b, MOD_SPEED
	ld c, 1
	ld e, 0
	jp AbilityChangeStat

; LUNATIQUE: a random stat that can still rise goes up 2 stages, then another one that can still fall goes down 1 (Attack,
; Defense, Speed, Special, Accuracy, Evasion, Sp. Def: each draw picks a start and takes the first stat that qualifies).
AbilityMoody:
	ldh a, [hWhoseTurn]
	ld d, a
	ld a, ABILITY_MOODY
	call AbilityAnnounceSide
	ldh a, [hWhoseTurn]
	ld d, a
	call MoodyDraw ; keeps bc, de
	ld b, a
	ld e, 7
.raiseScan
	call MoodyStage
	cp MAX_STAT_LEVEL
	jr c, .raise
	call MoodyNext
	dec e
	jr nz, .raiseScan
	ld b, 7 ; nothing can rise
	jr .lowerPhase
.raise
	push bc
	ld c, 2
	ld e, 0
	call AbilityChangeStat
	pop bc
	ldh a, [hWhoseTurn]
	ld d, a
.lowerPhase
	call MoodyDraw
	ld c, b ; the stat that rose
	ld b, a
	ld e, 7
.lowerScan
	ld a, b
	cp c
	jr z, .skip
	call MoodyStage
	cp 2
	jr nc, .lower
.skip
	call MoodyNext
	dec e
	jr nz, .lowerScan
	ret
.lower
	ld c, 1
	ld e, 1
	jp AbilityChangeStat

; a = a draw modulo 7 (0-6). Keeps bc, de, hl.
MoodyDraw:
	gxhook HOOK_BATTLE_RANDOM
.mod
	cp 7
	ret c
	sub 7
	jr .mod

; d = a side, b = a stat modifier. Returns a = its stage (1-13). Keeps bc, de.
MoodyStage:
	ld hl, wPlayerMonStatMods
	ld a, d
	and a
	jr z, .gotMods
	ld hl, wEnemyMonStatMods
.gotMods
	ld a, b
	add l
	ld l, a
	jr nc, .read
	inc h
.read
	ld a, [hl]
	ret

; b = the next stat modifier, 0-6, wrapping. Keeps all but a, b.
MoodyNext:
	inc b
	ld a, b
	cp 7
	ret c
	ld b, 0
	ret

; ---------------------------------------------------------------- RUMINANT

; The side of hWhoseTurn: its bit masks of wBattleGXFlags4. Returns b = the "ate" mask, c = the "armed" mask. Keeps de.
CudChewMasks:
	ldh a, [hWhoseTurn]
	and a
	ld bc, (1 << BIT_BATTLE_CUD_ATE_PLAYER) << 8 | (1 << BIT_BATTLE_CUD_ARMED_PLAYER)
	ret z
	ld bc, (1 << BIT_BATTLE_CUD_ATE_ENEMY) << 8 | (1 << BIT_BATTLE_CUD_ARMED_ENEMY)
	ret

; AbilityRecordBerry (HeldEatItem): hWhoseTurn's Pokemon has just eaten a berry. Clobbers a, bc, hl.
AbilityCudChewAte:
	call CudChewMasks
	ld hl, wBattleGXFlags4
	ld a, [hl]
	or b
	ld [hl], a
	ret

; AbilityLoad: e = a side (kept): the Pokemon that comes in has not eaten anything. Clobbers a, hl.
AbilityCudChewClear:
	ld hl, wBattleGXFlags4
	ld a, [hl]
	bit 0, e
	jr nz, .enemy
	and ~((1 << BIT_BATTLE_CUD_ATE_PLAYER) | (1 << BIT_BATTLE_CUD_ARMED_PLAYER))
	jr .store
.enemy
	and ~((1 << BIT_BATTLE_CUD_ATE_ENEMY) | (1 << BIT_BATTLE_CUD_ARMED_ENEMY))
.store
	ld [hl], a
	ret

; AbilityTurnStart (keeps all): the berry eaten during the last turn becomes armed: it comes back at the end of this turn.
AbilityTurnStartV:
	push af
	push bc
	push hl
	ld hl, wBattleGXFlags4
	ld a, [hl]
	ld b, a
	and (1 << BIT_BATTLE_CUD_ATE_PLAYER) | (1 << BIT_BATTLE_CUD_ATE_ENEMY)
	add a ; each "ate" bit is just below its "armed" bit
	ld c, a
	ld a, b
	and ~((1 << BIT_BATTLE_CUD_ATE_PLAYER) | (1 << BIT_BATTLE_CUD_ATE_ENEMY))
	or c
	ld [hl], a
	pop hl
	pop bc
	pop af
	ret
	ASSERT BIT_BATTLE_CUD_ARMED_PLAYER == BIT_BATTLE_CUD_ATE_PLAYER + 1 && BIT_BATTLE_CUD_ARMED_ENEMY == BIT_BATTLE_CUD_ATE_ENEMY + 1

; RUMINANT, at the end of the holder's turn (hWhoseTurn, alive): the berry it ate last turn is eaten again, with the effect
; the berry has (BAIE and BAIE DOREE heal 10 and 30 HP at any HP, BAIE MIRACLE cures a status or confusion) when that would do
; something. The record of the berry stays (AbilityBerryEaten reads it).
AbilityCudChew:
	call CudChewMasks
	ld a, [wBattleGXFlags4]
	and c
	ret z ; not armed
	ld a, c
	cpl
	ld c, a
	ld a, [wBattleGXFlags4]
	and c
	ld [wBattleGXFlags4], a ; the berry is eaten again once
	call AbilityBerryEaten ; a = the berry
	ret z
	push af
	cp MIRACLEBERRY
	jr z, .miracle
	ld bc, HELD_BERRY_HEAL
	cp BERRY
	jr z, .heal
	ld bc, HELD_GOLD_BERRY_HEAL
.heal
	call HeldLoadHP ; keeps bc
	ld a, [wHPBarMaxHP]
	ld hl, wHPBarOldHP
	cp [hl]
	jr nz, .announce
	ld a, [wHPBarMaxHP + 1]
	ld hl, wHPBarOldHP + 1
	cp [hl]
	jr z, .nothing ; full HP
.announce
	push bc
	ldh a, [hWhoseTurn]
	ld d, a
	ld a, ABILITY_CUD_CHEW
	call AbilityAnnounceSide
	pop bc
	call HeldHeal
	pop af
	ld hl, HeldRecoveredText
	jp HeldPrint
.nothing
	pop af
	ret
.miracle
; the same test as HeldMiracleBerry's: a status or confusion; the berry goes into the cache for it to cure and eat, and the
; item the Pokemon holds now (if any) comes back after
	held_side hl, wBattleMonStatus, wEnemyMonStatus
	ld a, [hl]
	ld d, a
	held_side hl, wPlayerBattleStatus1, wEnemyBattleStatus1
	ld a, [hl]
	bit CONFUSED, a
	jr nz, .cure
	ld a, d
	and a
	jr z, .nothing
.cure
	ldh a, [hWhoseTurn]
	ld d, a
	ld a, ABILITY_CUD_CHEW
	call AbilityAnnounceSide
	call HeldItemOfTurn
	push af ; the item it holds
	ld a, MIRACLEBERRY
	call .setItem
	call HeldMiracleBerry ; cures, eats (the cache and the struct are cleared)
	pop af
	and a
	jr z, .noItem
	call AbilityGiveBack ; the item comes back (cache and struct)
.noItem
	call CudChewMasks
	ld hl, wBattleGXFlags4 ; the eating above noted the berry again: it is not eaten a third time
	ld a, b
	or c
	cpl
	and [hl]
	ld [hl], a
	pop af
	ret
.setItem
	ld hl, wBattleMonItem
	ld b, a
	ldh a, [hWhoseTurn]
	and a
	jr z, .setIt
	inc hl
.setIt
	ld [hl], b
	ret

; ---------------------------------------------------------------- PICKPOCKET

; AbilityAfterDamage, .others: the defender (the holder) was hit by hWhoseTurn's contact move and stays up behind no
; substitute. It takes the attacker's item when it holds nothing itself and the attacker has an item that is not guarded by COLLANT
; (the ability STICKY_HOLD). The attacker loses it (DELESTAGE notes it), the holder gets it back in its struct.
AbilityPickpocket:
	ld b, MOVEFLAG_CONTACT
	call AbilityMoveHasFlag
	ret z
	call AbilityOfTurn
	cp ABILITY_STICKY_HOLD
	ret z
	call HeldItemOfTurn ; the attacker's item
	and a
	ret z
	push af
	ldh a, [hWhoseTurn]
	xor 1
	call HeldItemOfSide ; the holder must hold nothing
	and a
	jr z, .steal
	pop af
	ret
.steal
	ld a, ABILITY_PICKPOCKET
	call AbilityAnnounceFor_Defender
	call HeldDropItem ; the attacker loses its item (the cache and its struct)
	ld hl, wBattleGXFlags
	ldh a, [hWhoseTurn]
	and a
	jr nz, .unburdenEnemy
	set BIT_BATTLE_UNBURDEN_PLAYER, [hl]
	jr .noted
.unburdenEnemy
	set BIT_BATTLE_UNBURDEN_ENEMY, [hl]
.noted
	call HeldTurnFlip ; the holder
	pop af
	push af
	call AbilityGiveBack
	call HeldTurnFlip
	pop af
	ld [wNamedObjectIndex], a ; species-lo ok (an item id)
	call GetItemName
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a
	ld hl, AbilityPickpocketText
	jp AbilityPrintFor

; ---------------------------------------------------------------- SOIN POISON

; AbilityResidual (hl = the HP of hWhoseTurn's Pokemon, de = its status): a poisoned holder (poison and toxic) gains 1/8 of
; its max HP instead of losing any, so the hook skips the residual damage. A burned holder takes the burn as usual. Carry =
; skip. Keeps hl, de. (LEECH SEED, which the hook would skip with it, does not drain a poisoned holder: deviation, documented.)
AbilityPoisonHeal:
	ld a, [de]
	and 1 << PSN
	ret z ; (no carry)
	push hl
	push de
	ld a, 8
	call HeldMaxHPDivided
	call HeldHeal
	jr nc, .full
	ld hl, AbilityPoisonHealText
	ldh a, [hWhoseTurn]
	ld d, a
	call AbilityPrintFor
.full
	pop de
	pop hl
	scf
	ret

; ---------------------------------------------------------------- hooks that wrap an older routine

; HOOK_HELD_CRIT_BONUS: the stages that LENTILSCOPE, POING CHANCE and BATON add, plus 1 for CHANCEUX. a = the stages. Keeps bc, de, hl.
CritBonusV::
	call HeldCritBonus
	push hl
	push af
	call AbilityOfTurn
	cp ABILITY_SUPER_LUCK
	jr nz, .no
	pop af
	inc a
	pop hl
	ret
.no
	pop af
	pop hl
	ret

; HOOK_J_PRIORITY (MainInBattleLoop, once the moves are chosen): a = 0 the speeds decide, 1 the player moves first, 2 the enemy.
; Without a FARCEUR on the field it is JohtoPriority (the Johto Moves bank), which also answers under GEN 1 rules and in a link
; battle. With one, the same comparison on the brackets of the two selected moves, +1 for the status move of a holder of FARCEUR.
; Clobbers all.
PriorityV::
	call ModernRulesActive
	jr z, .johto
	xor a
	call AbilityOfSide
	cp ABILITY_PRANKSTER
	jr z, .compute
	ld a, 1
	call AbilityOfSide
	cp ABILITY_PRANKSTER
	jr nz, .johto
.compute
	xor a
	call SelectedMovePriority
	push af
	ld a, 1
	call SelectedMovePriority
	pop bc ; b = the player's
	cp b
	jr z, .equal
	jr c, .playerFirst
	ld a, 2
	ret
.playerFirst
	ld a, 1
	ret
.equal
	xor a
	ret
.johto
	gxhook HOOK_ABILITY_JOHTO_PRIORITY ; a = 0 / 1 / 2 (a jpfar would lose it)
	ret

; a = a side. Returns a = the priority (4 = normal) of the move that side selected, +1 for a status move of a FARCEUR holder.
; Clobbers all.
SelectedMovePriority:
	ld c, a
	and a
	jr nz, .enemy
	ld a, [wPlayerSelectedMoveHi]
	ld b, a
	ld a, [wPlayerSelectedMove]
	jr .got
.enemy
	ld a, [wEnemySelectedMoveHi]
	ld b, a
	ld a, [wEnemySelectedMove]
.got
	push bc
	push af
	gxhook HOOK_ABILITY_MOVE_PRIORITY ; a = 4 + the bracket (b = the high bit)
	ld d, a ; the priority
	pop af
	pop bc
	push de
	push bc
	push af
	ld a, c
	call AbilityOfSide
	cp ABILITY_PRANKSTER
	jr nz, .keep
; a status move: the power of its row is 0 (a move of 256 and above reads NewMoves)
	pop af
	pop bc
	cp NUM_ATTACKS + 1
	jr nc, .keepPop ; CANNOT_MOVE and the like
	and a
	jr z, .keepPop
	ld c, a
	ld a, b
	ld [wMoveArgHi], a
	ld a, c
	call MoveRowPointer
	inc hl
	inc hl
	ld a, BANK(Moves)
	call GetFarByte
	and a
	pop de
	ld a, d
	ret nz ; a damaging move
	inc a
	ret
.keep
	pop af
	pop bc
.keepPop
	pop de
	ld a, d
	ret

INCLUDE "data/text/text_gx_abilities_v.asm"
