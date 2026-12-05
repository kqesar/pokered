; Held items in battle (Batch 9, step B9.5, docs/held-items.md).
;
; The Battle Core only carries `gxhook HOOK_HELD_*` sites (2 bytes each, constants/gx_hook_constants.asm); every
; routine here is reached through them, in this floating section. The held item of each active Pokémon is cached
; in wBattleMonItem / wEnemyMonItem (HeldLoadPlayer / HeldLoadEnemy, at each send-out). An item is read by exact
; comparison with a constant, so a byte that is no held item (v5 bytes are not trusted, review M4) does nothing.
;
; - Items are off in a link battle: every hook starts with HeldItemsActive (z = wLinkState is LINK_STATE_BATTLING).
;   They stay on under both rule sets (plan D3).
; - "side" is hWhoseTurn's value: 0 = the player's Pokémon, 1 = the enemy's. The texts print "<USER>" as the holder,
;   so a routine that holds an item of the other side flips hWhoseTurn while it prints (HeldTurnFlip).
; - The hook wrappers (held_hook) keep af, bc, de and hl; the hooks that return something are written by hand.

DEF HELD_FOCUS_BAND_RATE EQU 26 ; out of 256: 10 %
DEF HELD_QUICK_CLAW_RATE EQU 51 ; 20 %
DEF HELD_KINGS_ROCK_RATE EQU 26 ; 10 %
DEF HELD_WILD_COMMON_RATE EQU 128 ; the wild roll: below this the common item (50 %), then the rare one (below + RARE: 5 %)
DEF HELD_WILD_RARE_RATE   EQU 13
DEF HELD_BERRY_HEAL       EQU 10
DEF HELD_GOLD_BERRY_HEAL  EQU 30

; Runs \2 (clobbers anything) for the hook \1, with af, bc, de and hl kept. \3 = the value given to it in a.
MACRO held_hook
\1::
	call HeldItemsActive
	ret z
	push af
	push bc
	push de
	push hl
IF _NARG > 2
	ld a, \3
ENDC
	call \2
	pop hl
	pop de
	pop bc
	pop af
	ret
ENDM

; \1 = a 16-bit register, \2 = what it points at for the player, \3 = for the enemy, by hWhoseTurn. Clobbers a, f.
MACRO held_side
	ldh a, [hWhoseTurn]
	and a
	ld \1, \2
	jr z, .held\@
	ld \1, \3
.held\@
ENDM

; Returns z in a link battle (no item effect, both sides).
HeldItemsActive:
	ld a, [wLinkState]
	cp LINK_STATE_BATTLING
	ret

; a = a side (0 player, 1 enemy). Returns a = its held item, hl = the cache byte.
HeldItemOfSide:
	ld hl, wBattleMonItem
	and a
	jr z, .read
	inc hl
.read
	ld a, [hl]
	ret
	ASSERT wEnemyMonItem == wBattleMonItem + 1

HeldItemOfTurn:
	ldh a, [hWhoseTurn]
	jr HeldItemOfSide

HeldTurnFlip:
	ldh a, [hWhoseTurn]
	xor 1
	ldh [hWhoseTurn], a
	ret

; a = a side. Returns a = its species, keeps de, bc. GX 11.4 c: every caller compares it with a species of the first 255
; (METAL POWDER: DITTO, LIGHT BALL: PIKACHU, THICK CLUB: CUBONE and MAROWAK, LUCKY PUNCH: CHANSEY, STICK: FARFETCH'D), so a
; species of 256 and above returns 0, which none of them is.
HeldSpeciesOfSide:
	and a
	jr nz, .enemy
	ld a, [wBattleMonSpeciesHi]
	ld hl, wBattleMonSpecies
	jr .read
.enemy
	ld a, [wEnemyMonSpeciesHi]
	ld hl, wEnemyMonSpecies
.read
	and a
	ld a, [hl]
	ret z
	xor a
	ret

; Carry = the move being used (hWhoseTurn's) is special (the rule of the current rule set). Clobbers a, bc, hl.
HeldMoveIsSpecial:
	ldh a, [hWhoseTurn]
	and a
	ld a, [wPlayerMoveNum] ; move-lo ok (GetTurnMoveNumHi follows)
	ld hl, wPlayerMoveType
	jr z, .go
	ld a, [wEnemyMoveNum]
	ld hl, wEnemyMoveType
.go
	ld b, a
	call GetTurnMoveNumHi ; GX 11.5: SpecialMoveFlagsPointer (below) consumes it
	ld [wMoveArgHi], a
	call ModernRulesActive
	jr nz, .byMove
	xor a
	ld [wMoveArgHi], a
	ld a, [hl] ; GEN 1 rules: by type
	cp SPECIAL
	ccf
	ret
.byMove
; MODERN rules: bit (move - 1) of SpecialMoveFlags, as IsSpecialAttack (Battle Core, another bank: the table is read
; with GetFarByte rather than calling it, which would need the bank switch from a ROMX routine)
	ld a, b
	dec a
	ld b, a
	and 7
	ld c, a
	ld a, b
	srl a
	srl a
	srl a
	ld e, a
	ld d, 0
	call SpecialMoveFlagsPointer
	add hl, de
	ld a, BANK(SpecialMoveFlags)
	call GetFarByte
	inc c
.shift
	rrca
	dec c
	jr nz, .shift
	ret

; a = the item, hl = a text (it may use wNameBuffer, the item's name). Prints it for the side of hWhoseTurn.
HeldPrint:
	push hl
	ld [wNamedObjectIndex], a ; species-lo ok (an item id)
	call GetItemName
	pop hl
	jp PrintText

; hWhoseTurn's Pokémon loses its item: the cache and, for a party Pokémon (the player's, a trainer's), the struct.
HeldEatItem:
	call AbilityRecordBerry ; B9.8: RECOLTE brings the berry back
HeldDropItem: ; Lot 13c: the same without the berry record (PICKPOCKET: a stolen item is not an eaten berry)
	ldh a, [hWhoseTurn]
	and a
	jr nz, .enemy
	ld [wBattleMonItem], a
	ld a, [wPlayerMonNumber]
	ld hl, wPartyMon1Item
	jr .clear
.enemy
	xor a
	ld [wEnemyMonItem], a
	ld a, [wIsInBattle]
	cp TRAINER_BATTLE
	ret nz ; a wild Pokémon: only the cache (a catch then finds nothing)
	ld a, [wEnemyMonPartyPos]
	ld hl, wEnemyMon1Item
.clear
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	xor a
	ld [hl], a
	ret

; ---------------------------------------------------------------- HP

; hWhoseTurn's Pokémon: hl = its HP (big-endian word), wHPBarOldHP = its HP and wHPBarMaxHP = its max HP, as the
; HP bar wants them (high byte at +1). Keeps bc. Clobbers a, de.
HeldLoadHP:
	held_side hl, wBattleMonHP, wEnemyMonHP
	ld a, [hli]
	ld [wHPBarOldHP + 1], a
	ld a, [hld]
	ld [wHPBarOldHP], a
	push hl
	ld de, wBattleMonMaxHP - wBattleMonHP
	add hl, de
	ld a, [hli]
	ld [wHPBarMaxHP + 1], a
	ld a, [hl]
	ld [wHPBarMaxHP], a
	pop hl
	ret
	ASSERT wBattleMonMaxHP - wBattleMonHP == wEnemyMonMaxHP - wEnemyMonHP

; bc = HP to add (1 or more) to hWhoseTurn's Pokémon, up to its max HP, and its HP bar moves.
; Returns carry set if it healed (not at 0 HP, not at full HP). Clobbers all.
HeldHeal:
	call HeldLoadHP
	ld a, [wHPBarOldHP + 1]
	ld d, a
	ld a, [wHPBarOldHP]
	ld e, a ; de = HP
	or d
	jr z, .none ; fainted
	ld a, e
	add c
	ld c, a
	ld a, d
	adc b
	ld b, a ; bc = the new HP
	ld a, [wHPBarMaxHP]
	sub c
	ld a, [wHPBarMaxHP + 1]
	sbc b
	jr nc, .capped
	ld a, [wHPBarMaxHP + 1]
	ld b, a
	ld a, [wHPBarMaxHP]
	ld c, a
.capped
	ld a, b
	cp d
	jr nz, .store
	ld a, c
	cp e
	jr z, .none ; it was full
.store
	ld a, b
	ld [hli], a
	ld [wHPBarNewHP + 1], a
	ld a, c
	ld [hl], a
	ld [wHPBarNewHP], a
	callfar UpdateCurMonHPBar
	scf
	ret
.none
	and a
	ret

; bc = HP to take from hWhoseTurn's Pokémon (down to 0), and its HP bar moves. Clobbers all.
HeldHurt:
	call HeldLoadHP
	ld a, [wHPBarOldHP + 1]
	ld d, a
	ld a, [wHPBarOldHP]
	ld e, a
	sub c
	ld c, a
	ld a, d
	sbc b
	ld b, a
	jr nc, .store
	ld bc, 0
.store
	ld a, b
	ld [hli], a
	ld [wHPBarNewHP + 1], a
	ld a, c
	ld [hl], a
	ld [wHPBarNewHP], a
	callfar UpdateCurMonHPBar
	ret

; bc = max HP / 2^a (at least 1) of hWhoseTurn's Pokémon... the shift count is in a.
HeldMaxHPShifted:
	push af
	call HeldLoadHP
	ld a, [wHPBarMaxHP + 1]
	ld b, a
	ld a, [wHPBarMaxHP]
	ld c, a
	pop af
.shift
	srl b
	rr c
	dec a
	jr nz, .shift
	ld a, b
	or c
	ret nz
	inc c
	ret

; ---------------------------------------------------------------- sending out

held_hook HeldLoadPlayer, HeldLoadPlayer_
held_hook HeldLoadEnemy, HeldLoadEnemy_

; LoadBattleMonFromParty is done: the held item of the Pokémon at wPlayerMonNumber (not run in a link battle, where every
; hook is off: the caches keep the last single-player battle's items, and nothing may read them there).
HeldLoadPlayer_:
	call AbilityLoadPlayer ; B9.8: the ability cache
	ld a, [wPlayerMonNumber]
	ld hl, wPartyMon1Item
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld a, [hl]
	ld [wBattleMonItem], a
	cp AMULET_COIN
	ret nz
	ld hl, wBattleGXFlags
	set BIT_BATTLE_AMULET_COIN, [hl]
	ret

; LoadEnemyMonData is done (not in a link battle, which loads its enemy elsewhere).
; - a trainer's Pokémon: the item of its party struct (boss_items.asm decided it when the party was made);
; - a wild Pokémon, once per encounter (a Transformed one is the Ditto being caught: its item stays): the roll;
; - anything else (a gift sent to a box outside a battle): none, so a capture never finds a stale item.
HeldLoadEnemy_:
	call AbilityLoadEnemy ; B9.8: the ability cache
	ld a, [wIsInBattle]
	cp TRAINER_BATTLE
	jr z, .trainer
	cp WILD_BATTLE
	jr nz, .none
	ld a, [wEnemyBattleStatus3]
	bit TRANSFORMED, a
	ret nz
	jr HeldWildRoll
.trainer
	ld a, [wWhichPokemon]
	ld hl, wEnemyMon1Item
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld a, [hl]
	jr .store
.none
	xor a
.store
	ld [wEnemyMonItem], a
	ret

; The item of a wild Pokémon: WildHeldItems (data/pokemon/wild_items.asm) holds a common and a rare item per species.
; One Random draw: below HELD_WILD_COMMON_RATE the common item (50 %), the next HELD_WILD_RARE_RATE values the rare
; one (5 %). A species whose two bytes are equal (RESTES for RONFLEX, BAIE MIRACLE for MEW) always holds it.
; B9.10: OEIL COMPOSE on the lead raises the two rates to 60 % / 20 % under MODERN rules (153 and 51).
HeldWildRoll:
	ld a, [wEnemyMonSpecies2]
	ld e, a
	ld a, [wEnemyMonSpecies2Hi]
	ld d, a
	call SpeciesIsReal
	jr nc, HeldLoadEnemy_.none
	ld hl, WildHeldItems
	ld bc, 2
	call GetSpeciesTableEntry
	ld a, [hli]
	ld b, a ; b = the common item
	ld c, [hl] ; c = the rare one
	cp c
	jr z, .store ; the same twice: sure
	ld d, HELD_WILD_COMMON_RATE
	ld e, HELD_WILD_COMMON_RATE + HELD_WILD_RARE_RATE
	push bc
	callfar WildItemRates ; B9.10: OEIL COMPOSE (de = the thresholds)
	pop bc
	call Random
	cp d
	jr c, .store ; the common item (a = the draw: reload it)
	cp e
	ld b, c
	jr c, .store
	ld b, 0
.store
	ld a, b
	ld [wEnemyMonItem], a
	ret

INCLUDE "data/pokemon/wild_items.asm"

; ---------------------------------------------------------------- end of the turn: RESTES, berries

held_hook HeldEndTurn, HeldEndTurn_

; HandlePoisonBurnLeechSeed is done for the Pokémon that just moved (hWhoseTurn): its RESTES, then the berries of
; both Pokémon (the one that was hit eats right away, as in Gen 3+).
HeldEndTurn_:
	call AbilityEndTurn ; B9.8: MUE, RECOLTE
	call HeldItemOfTurn
	cp LEFTOVERS
	call z, HeldLeftovers
	call HeldBerry
	call HeldTurnFlip
	call HeldBerry
	jp HeldTurnFlip

HeldLeftovers:
	ld a, 4
	call HeldMaxHPShifted ; bc = max HP / 16
	call HeldHeal
	ret nc
	ld a, LEFTOVERS
	ld hl, HeldRecoveredText
	jp HeldPrint

; hWhoseTurn's Pokémon eats its berry when it needs it: BAIE and BAIE DOREE at half HP or less, BAIE MIRACLE with a
; status or confusion. The berry is gone for good (HeldEatItem).
HeldBerry:
	ldh a, [hWhoseTurn]
	xor 1
	call AbilityOfSide
	cp ABILITY_UNNERVE
	ret z ; B9.8: TENSION: the foe cannot eat its berry
	call HeldItemOfTurn
	cp BERRY
	ld bc, HELD_BERRY_HEAL
	jr z, .healer
	cp GOLD_BERRY
	ld bc, HELD_GOLD_BERRY_HEAL
	jr z, .healer
	cp MIRACLEBERRY
	jr z, HeldMiracleBerry
	sub FIRST_STATUS_BERRY ; Lot 14i: Crystal's status berries (PSNCUREBERRY .. BITTER_BERRY)
	ret c
	cp LAST_STATUS_BERRY - FIRST_STATUS_BERRY + 1
	ret nc
	ld c, a
	ld b, 0
	ld hl, HeldCureBerries
	add hl, bc
	add hl, bc
	ld a, [hli]
	ld b, a ; the status bits it cures
	ld c, [hl] ; 1 << CONFUSED if it cures confusion
	jr HeldCureBerry
.healer
	call HeldLoadHP ; keeps bc
	ld a, [wHPBarOldHP + 1]
	ld d, a
	ld a, [wHPBarOldHP]
	ld e, a ; de = HP
	or d
	ret z
	sla e
	rl d ; de = 2 * HP
	ld a, [wHPBarMaxHP]
	sub e
	ld a, [wHPBarMaxHP + 1]
	sbc d
	ret c ; more than half
	call HeldHeal
	ret nc
	call HeldItemOfTurn
	push af
	call HeldEatItem
	pop af
	ld hl, HeldRecoveredText
	jp HeldPrint

; What each of PSNCUREBERRY .. BITTER_BERRY cures, in item order: the status bits, then 1 << CONFUSED or 0
HeldCureBerries:
	db 1 << PSN, 0 ; PSNCUREBERRY
	db 1 << PAR, 0 ; PRZCUREBERRY
	db 1 << FRZ, 0 ; BURNT_BERRY
	db 1 << BRN, 0 ; ICE_BERRY
	db SLP_MASK, 0 ; MINT_BERRY
	db 0, 1 << CONFUSED ; BITTER_BERRY
	ASSERT @ - HeldCureBerries == 2 * (LAST_STATUS_BERRY - FIRST_STATUS_BERRY + 1)

HeldMiracleBerry:
	ld b, $ff ; any status
	ld c, 1 << CONFUSED
; b = the status bits the berry cures, c = 1 << CONFUSED if it cures confusion (Lot 14i: BAIE MIRACLE is the "all" case)
HeldCureBerry:
	held_side hl, wBattleMonHP, wEnemyMonHP
	ld a, [hli]
	or [hl]
	ret z ; fainted (by poison, before this hook): the berry is kept
	held_side hl, wBattleMonStatus, wEnemyMonStatus
	ld a, [hl]
	and b
	ld d, a ; d = the status the berry cures
	held_side hl, wPlayerBattleStatus1, wEnemyBattleStatus1
	ld a, [hl]
	and c
	ld e, a ; e = the confusion it cures
	or d
	ret z ; nothing to cure
	ld a, e
	and a
	jr z, .notConfused
	res CONFUSED, [hl]
.notConfused
	ld a, d
	and a
	jr z, .eat
	held_side hl, wBattleMonStatus, wEnemyMonStatus
	xor a
	ld [hl], a
	held_side hl, wPlayerBattleStatus3, wEnemyBattleStatus3
	res BADLY_POISONED, [hl]
; the penalties the status put on the stats (paralysis: Speed, burn: Attack): the stats are recomputed from the unmodified
; stats and the stages, as Crystal's CalcPlayerStats does (a shift of the current value is wrong after a stat move,
; which recomputes a stat without the penalty or applies it twice), then the player's badge boosts come back
	ld a, d
	and (1 << PAR) | (1 << BRN)
	jr z, .eat
	ldh a, [hWhoseTurn]
	ld [wCalculateWhoseStats], a
	callfar CalculateModifiedStats
	ldh a, [hWhoseTurn]
	and a
	jr nz, .eat
	callfar ApplyBadgeStatBoosts
.eat
	call HeldItemOfTurn
	push af
	call HeldEatItem
	pop af
	ld hl, HeldRecoveredText
	jp HeldPrint

; ---------------------------------------------------------------- BANDEAU

held_hook HeldSurviveEnemy, HeldSurvive_, 1
held_hook HeldSurvivePlayer, HeldSurvive_, 0

; a = the side that is hit. A hit that would faint it leaves 1 HP, one time in ten, if it holds BANDEAU.
HeldSurvive_:
	ld b, a
	call AbilitySturdy ; B9.8: FERMETE
	ret c
	ld a, b
	call HeldItemOfSide
	cp FOCUS_BAND
	ret nz
	ld a, b
	and a
	ld hl, wBattleMonHP
	jr z, .gotHP
	ld hl, wEnemyMonHP
.gotHP
	ld a, [hli]
	ld d, a
	ld e, [hl] ; de = its HP
	or e
	ret z
	ld a, [wDamage + 1]
	sub e
	ld a, [wDamage]
	sbc d
	ret c ; the hit leaves it standing
	gxhook HOOK_BATTLE_RANDOM
	cp HELD_FOCUS_BAND_RATE
	ret nc
	dec de
	ld a, d
	ld [wDamage], a
	ld a, e
	ld [wDamage + 1], a ; 1 HP left (0 damage for a Pokémon that was at 1 HP)
	ld a, [wCriticalHitOrOHKO]
	cp 2
	jr nz, .notOHKO
	xor a
	ld [wCriticalHitOrOHKO], a ; an OHKO move that was survived: no "one-hit KO!" text (Crystal's False Swipe rule)
.notOHKO
	ldh a, [hWhoseTurn]
	push af
	ld a, b
	ldh [hWhoseTurn], a
	ld a, FOCUS_BAND
	ld hl, HeldHungOnText
	call HeldPrint
	pop af
	ldh [hWhoseTurn], a
	ret

; ---------------------------------------------------------------- damage

held_hook HeldDamage, HeldDamage_

; AdjustDamageForMoveType is done: wDamage is the damage with STAB and the type chart. hWhoseTurn = the attacker.
; d = the attacker's item, e = the defender's. Each multiplier rounds down, at least 1 damage.
HeldDamage_:
	call AbilityDamage ; B9.8: the ability multipliers come first
	ld a, [wDamage]
	ld hl, wDamage + 1
	or [hl]
	ret z
	ldh a, [hWhoseTurn]
	call HeldItemOfSide
	ld d, a
	ldh a, [hWhoseTurn]
	xor 1
	call HeldItemOfSide
	ld e, a
	ld a, d
	cp LIFE_ORB
	jr z, .lifeOrb
	cp EXPERT_BELT
	jr z, .expertBelt
	cp METAL_COAT
	jr z, .metalCoat
	cp LIGHT_BALL
	jr z, .lightBall
	cp THICK_CLUB
	jr z, .thickClub
	ld hl, HeldTypeBoostTypes
	sub FIRST_TYPE_BOOST ; Lot 14i: Crystal's type boosters (CHARCOAL .. PINK_BOW): x11/10 for a move of their type
	jr c, .defender
	cp LAST_TYPE_BOOST - FIRST_TYPE_BOOST + 1
	jr c, .boostTable
	sub FIRST_TYPE_BOOST_2 - FIRST_TYPE_BOOST ; Lot 15d: BLACKBELT_I .. SPELL_TAG, after the two treasures
	jr c, .defender
	cp LAST_TYPE_BOOST_2 - FIRST_TYPE_BOOST_2 + 1
	jr nc, .defender
	ld hl, HeldTypeBoostTypes2
.boostTable
	ld c, a
	ld b, 0
	add hl, bc
	ld a, [wMoveType]
	cp [hl]
	jr nz, .defender
	ld a, 11
	ld c, 10
	call HeldMulDamage
.defender
	ld a, e
	cp METAL_POWDER
	ret nz
	ldh a, [hWhoseTurn]
	xor 1
	call HeldSpeciesOfSide
	cp DITTO ; species-lo ok (HeldSpeciesOfSide returns 0 for a species of 256 and above)
	ret nz
	push de
	call HeldMoveIsSpecial
	pop de
	ret c ; a Defense item
	ld a, 1
	ld c, 2
	jp HeldMulDamage
.lifeOrb
	ld a, 13
	ld c, 10
	call HeldMulDamage
	jr .defender
.expertBelt
	ld a, [wDamageMultipliers]
	and $7f ; without BIT_STAB_DAMAGE
	cp EFFECTIVE + 1
	jr c, .defender
	jr .times6over5
.metalCoat
	ld a, [wMoveType]
	cp STEEL
	jr nz, .defender
.times6over5
	ld a, 6
	ld c, 5
	call HeldMulDamage
	jr .defender
.lightBall
	ldh a, [hWhoseTurn]
	call HeldSpeciesOfSide
	cp PIKACHU ; species-lo ok (HeldSpeciesOfSide returns 0 for a species of 256 and above)
	jr nz, .defender
	jr .doubled
.thickClub
	ldh a, [hWhoseTurn]
	call HeldSpeciesOfSide
	cp CUBONE ; species-lo ok (HeldSpeciesOfSide returns 0 for a species of 256 and above)
	jr z, .club
	cp MAROWAK ; species-lo ok (HeldSpeciesOfSide returns 0 for a species of 256 and above)
	jr nz, .defender
.club
	push de
	call HeldMoveIsSpecial
	pop de
	jr c, .defender
.doubled
	ld a, 2
	ld c, 1
	call HeldMulDamage
	jr .defender

; The type each of CHARCOAL .. PINK_BOW boosts, in item order (Crystal: 10 %)
HeldTypeBoostTypes:
	db FIRE     ; CHARCOAL
	db ROCK     ; HARD_STONE
	db ELECTRIC ; MAGNET
	db GRASS    ; MIRACLE_SEED
	db WATER    ; MYSTIC_WATER
	db POISON   ; POISON_BARB
	db FLYING   ; SHARP_BEAK
	db GROUND   ; SOFT_SAND
	db NORMAL   ; PINK_BOW
	ASSERT @ - HeldTypeBoostTypes == LAST_TYPE_BOOST - FIRST_TYPE_BOOST + 1

; Lot 15d: the second range, BLACKBELT_I .. SPELL_TAG
HeldTypeBoostTypes2:
	db FIGHTING ; BLACKBELT_I
	db DARK     ; BLACKGLASSES
	db DRAGON   ; DRAGON_FANG
	db ICE      ; NEVERMELTICE
	db GHOST    ; SPELL_TAG
	ASSERT @ - HeldTypeBoostTypes2 == LAST_TYPE_BOOST_2 - FIRST_TYPE_BOOST_2 + 1

; wDamage = wDamage * a / c (at least 1). Keeps de.
HeldMulDamage:
	push de
	ldh [hMultiplier], a
	xor a
	ldh [hMultiplicand], a
	ld a, [wDamage]
	ldh [hMultiplicand + 1], a
	ld a, [wDamage + 1]
	ldh [hMultiplicand + 2], a
	call Multiply
	ld a, c
	ldh [hDivisor], a
	ld b, 4
	call Divide
	ldh a, [hQuotient]
	ld b, a
	ldh a, [hQuotient + 1]
	or b
	ld bc, $ffff
	jr nz, .store ; more than 16 bits (an OHKO move's $ffff): saturate
	ldh a, [hQuotient + 2]
	ld b, a
	ldh a, [hQuotient + 3]
	ld c, a
	or b
	jr nz, .store
	inc c
.store
	ld a, b
	ld [wDamage], a
	ld a, c
	ld [wDamage + 1], a
	pop de
	ret

; ---------------------------------------------------------------- after the damage

held_hook HeldAfterDamage, HeldAfterDamage_

; The hit was applied (hWhoseTurn = the attacker): GRELOT COQUE heals it, ORBE VIE costs it, ROCHE ROYALE may flinch the foe.
HeldAfterDamage_:
	call AbilityAfterDamage ; B9.8: contact abilities, CORPS MAUDIT, PHOBIQUE, PUANTEUR
	ld a, [wDamage]
	ld hl, wDamage + 1
	or [hl]
	ret z
	call HeldItemOfTurn
	cp SHELL_BELL
	jr z, .shellBell
	cp LIFE_ORB
	jr z, .lifeOrb
	cp KINGS_ROCK
	ret nz
; ROCHE ROYALE: 10 % to flinch the target, unless the move already can, or the target fainted
	ldh a, [hWhoseTurn]
	and a
	ld a, [wPlayerMoveEffect]
	ld hl, wEnemyBattleStatus1
	ld de, wEnemyMonHP
	ld bc, wEnemyBattleStatus2
	jr z, .gotSide
	ld a, [wEnemyMoveEffect]
	ld hl, wPlayerBattleStatus1
	ld de, wBattleMonHP
	ld bc, wPlayerBattleStatus2
.gotSide
	cp FLINCH_SIDE_EFFECT1
	ret z
	cp FLINCH_SIDE_EFFECT2
	ret z
	ld a, [bc]
	bit HAS_SUBSTITUTE_UP, a
	ret nz ; the substitute is still up: no flinch through it (FlinchSideEffect)
	push hl
	call AbilityOfFoe ; ATTENTION and ECRAN POUDRE stop it
	pop hl
	cp ABILITY_INNER_FOCUS
	ret z
	cp ABILITY_SHIELD_DUST
	ret z
	ld a, [de]
	inc de
	ld b, a
	ld a, [de]
	or b
	ret z
	gxhook HOOK_BATTLE_RANDOM
	cp HELD_KINGS_ROCK_RATE
	ret nc
	set FLINCHED, [hl]
	inc hl
	res NEEDS_TO_RECHARGE, [hl] ; status 2: as ClearHyperBeam
	ret
.shellBell
	call HeldMoveEnded ; once per move: bc = the damage of all its hits
	ret nc
	ld a, 3
.eighth
	srl b
	rr c
	dec a
	jr nz, .eighth
	ld a, b
	or c
	jr nz, .heal
	inc c
.heal
	call HeldHeal
	ret nc
	ld a, SHELL_BELL
	ld hl, HeldShellBellText
	jp HeldPrint
.lifeOrb
	call AbilityOfTurn
	cp ABILITY_MAGIC_GUARD
	ret z ; B9.8: GARDE MAGIK takes no recoil
	cp ABILITY_SHEER_FORCE
	jr nz, .once
	call AbilityMovePower
	and a
	jr z, .once
	call AbilityMoveEffect
	ld b, a
	call AbilitySecondaryEffect
	ret c ; SANS LIMITE removed the secondary effect: no recoil, as in Gen 5+
.once
	call HeldMoveEnded
	ret nc
	ld a, 10
	call HeldMaxHPDivided
	ld a, [wHPBarOldHP + 1]
	ld d, a
	ld a, [wHPBarOldHP]
	or d
	ret z ; fainted already
	call HeldHurt
	ld a, LIFE_ORB
	ld hl, HeldLifeOrbText
	jp HeldPrint

; HOOK_HELD_AFTER_DAMAGE runs after every hit. Carry = this hit ends hWhoseTurn's move: the only hit of a single-hit
; move, the last hit of a multi-hit one, or the hit that fainted the target; then bc = the damage of all the hits
; (the damage of one hit is rolled once: x the hits so far; AMOUR FILIAL's second hit is a quarter of the first: x5).
; On the first hit the bit and the count are not set yet (AlwaysHappenSideEffects comes after the hook): the move
; goes on when it is a multi-hit move or AMOUR FILIAL doubles it. Clobbers all.
HeldMoveEnded:
	held_side hl, wEnemyMonHP, wBattleMonHP
	ld a, [hli]
	or [hl]
	ld e, a ; e = 0: the target fainted
	held_side hl, wPlayerBattleStatus1, wEnemyBattleStatus1
	bit ATTACKING_MULTIPLE_TIMES, [hl]
	jr nz, .later
	ld a, e
	and a
	jr z, .single
	call HeldMultiHitMove
	jr c, .goesOn
	callfar ParentalBondWillDouble
	jr c, .goesOn
.single
	ld a, [wDamage]
	ld b, a
	ld a, [wDamage + 1]
	ld c, a
	scf
	ret
.later
	held_side hl, wPlayerNumAttacksLeft, wEnemyNumAttacksLeft
	ld d, [hl] ; d = the hits left, this one included
	ld a, e
	and a
	jr z, .ended
	dec d
	jr nz, .goesOn
.ended
	call HeldMultiHitMove
	ld a, 5
	jr nc, .total
	held_side hl, wPlayerNumAttacksLeft, wEnemyNumAttacksLeft
	ld d, [hl]
	held_side hl, wPlayerNumHits, wEnemyNumHits
	ld a, [hl]
	sub d
	inc a ; the hits so far
.total
	ld d, a
	ld a, [wDamage]
	ld b, a
	ld a, [wDamage + 1]
	ld c, a
	ld hl, 0
.add
	add hl, bc
	dec d
	jr nz, .add
	ld b, h
	ld c, l
	scf
	ret
.goesOn
	and a
	ret

; Carry = hWhoseTurn's move is one of the vanilla multi-hit moves (two to five hits, twice, Twineedle). Twineedle is
; known by its number: its first hit rewrites its effect byte to the poison one.
HeldMultiHitMove:
	call AbilityMoveEffect
	cp TWO_TO_FIVE_ATTACKS_EFFECT
	jr z, .yes
	cp ATTACK_TWICE_EFFECT
	jr z, .yes
	call AbilityMoveId
	cp TWINEEDLE
	jr z, .yes
	and a
	ret
.yes
	scf
	ret

; bc = max HP / a (at least 1) of hWhoseTurn's Pokémon; wHPBarOldHP / wHPBarMaxHP are loaded. Clobbers all.
HeldMaxHPDivided:
	push af
	call HeldLoadHP
	xor a
	ldh [hDividend], a
	ldh [hDividend + 1], a
	ld a, [wHPBarMaxHP + 1]
	ldh [hDividend + 2], a
	ld a, [wHPBarMaxHP]
	ldh [hDividend + 3], a
	pop af
	ldh [hDivisor], a
	ld b, 4
	call Divide
	ldh a, [hQuotient + 2]
	ld b, a
	ldh a, [hQuotient + 3]
	ld c, a
	or b
	ret nz
	inc c
	ret

; ---------------------------------------------------------------- accuracy and critical hits

; b = the accuracy the move is rolled against. The defender (the other side than hWhoseTurn) holding POUDRE CLAIRE
; takes 1/16 + 1/32 of it off: 255 becomes 233, about 0.9. Keeps every register but b.
HeldAccuracy::
	call HeldItemsActive
	ret z
	call AbilityAccuracy ; B9.8: OEIL COMPOSE (keeps all but b)
	ret c ; B9.10 review: ANNULE GARDE is a sure hit, BRIGHTPOWDER cannot lower it
	push bc
	push de
	push hl
	ldh a, [hWhoseTurn]
	xor 1
	call HeldItemOfSide
	cp BRIGHTPOWDER
	jr nz, .done
	ld a, b
	swap a
	and $0f
	ld c, a ; b / 16
	ld a, b
	srl a
	srl a
	srl a
	srl a
	srl a ; b / 32
	add c
	ld c, a
	ld a, b
	sub c
	pop hl
	pop de
	pop bc
	ld b, a
	ret
.done
	pop hl
	pop de
	pop bc
	ret

; a = the critical stages the attacker's item adds: LENTILSCOPE 1, POING CHANCE (LEVEINARD) and BATON (CANARTICHO) 2.
; 0 in a link battle (the hook returns early). Keeps bc, de, hl.
HeldCritBonus::
	call HeldItemsActive
	jr z, .none
	push hl
	push bc
	call HeldItemOfTurn
	cp SCOPE_LENS
	ld b, 1
	jr z, .got
	ld b, CHANSEY ; species-lo ok (HeldSpeciesOfSide returns 0 for a species of 256 and above)
	cp LUCKY_PUNCH
	jr z, .species
	ld b, FARFETCHD ; species-lo ok (HeldSpeciesOfSide returns 0 for a species of 256 and above)
	cp STICK
	jr nz, .zero
.species
	push bc
	ldh a, [hWhoseTurn]
	call HeldSpeciesOfSide
	pop bc
	cp b
	jr nz, .zero
	ld b, 2
	jr .got
.zero
	ld b, 0
.got
	ld a, b
	pop bc
	pop hl
	ret
.none
	xor a
	ret

; GEN 1 rules: b = the critical hit threshold; it doubles for each stage the item adds, capped at 255.
; (The caller's b is saved around HeldCritBonus, which uses it.)
HeldCritGen1::
	call HeldCritBonus ; (keeps bc)
	and a
	ret z
.double
	sla b
	jr nc, .next
	ld b, $ff
	ret
.next
	dec a
	jr nz, .double
	ret

; ---------------------------------------------------------------- VIVE GRIFFE, BOULE FUMEE, OEUF CHANCE, PIECE RUNE

; Same priority, speeds compared next: a = 0 nothing happens, 1 the player moves first, 2 the enemy. A holder rolls
; 20 %; both rolling cancels out. Keeps bc, de, hl.
HeldQuickClaw::
	call HeldItemsActive
	jr nz, .active
	jp AbilitySpeedOrder ; (the abilities have their own switch)
.active
	push bc
	push de
	push hl
	ld d, 0 ; bit 0 = the player rolled the claw, bit 1 = the enemy
	ld a, [wBattleMonItem]
	cp QUICK_CLAW
	jr nz, .enemy
	xor a
	call HeldWillMove
	jr nc, .enemy
	call .roll
	jr nc, .enemy
	set 0, d
.enemy
	ld a, [wEnemyMonItem]
	cp QUICK_CLAW
	jr nz, .decide
	ld a, 1
	call HeldWillMove
	jr nc, .decide
	call .roll
	jr nc, .decide
	set 1, d
.decide
	ld a, d
	and a
	jr z, .speed
	cp 3
	jr nz, .claw
	jr .speed ; both claws: they cancel out, the Speeds decide
.claw
	ld b, a ; the answer
	dec a ; the holder's side
	ld c, a
	ldh a, [hWhoseTurn]
	push af
	push bc
	ld a, c
	ldh [hWhoseTurn], a
	ld a, QUICK_CLAW
	ld hl, HeldQuickClawText
	call HeldPrint
	pop bc
	pop af
	ldh [hWhoseTurn], a
	ld a, b
.out
	pop hl
	pop de
	pop bc
	ret
.speed
	call AbilitySpeedOrder ; B9.10 PIED VELOCE, DELESTAGE and B9.13 CHLOROPHYLLE, GLISSADE, BAIGNE SABLE (0: the stat comparison decides)
	jr .out
; carry = this holder gets the claw this turn
.roll
	gxhook HOOK_BATTLE_RANDOM
	cp HELD_QUICK_CLAW_RATE
	ret

; a = a side. Carry = it uses a move this turn (Crystal's DetermineMoveOrder rolls the claw for a move only): not after a
; switch or an item, not with no move to use (trapped, CANNOT_MOVE, recharging), not asleep or frozen under GEN 1.
; The foe's trainer AI may still use an item after the order is decided: unknown here. Clobbers a, bc, hl.
HeldWillMove:
	and a
	jr nz, .enemy
	ld a, [wActionResultOrTookBattleTurn]
	and a
	jr nz, .no
	ld a, [wPlayerBattleStatus2]
	ld b, a
	ld a, [wBattleMonStatus]
	ld c, a
	ld a, [wPlayerSelectedMove] ; move-lo ok (compared with CANNOT_MOVE and effects)
	jr .check
.enemy
	ld a, [wEnemyBattleStatus2]
	ld b, a
	ld a, [wEnemyMonStatus]
	ld c, a
	ld a, [wEnemySelectedMove] ; move-lo ok (the same)
.check
	cp CANNOT_MOVE
	jr z, .no
	cp $ff
	jr z, .no
	bit NEEDS_TO_RECHARGE, b
	jr nz, .no
	ld a, c
	and (1 << FRZ) | SLP_MASK
	jr z, .yes
	call ModernRulesActive
	jr z, .no ; GEN 1: asleep or frozen, no move
.yes
	scf
	ret
.no
	and a
	ret

; carry = the player's Pokémon holds BOULE FUMEE: it escapes a wild battle for sure. Keeps all but a.
HeldEscape::
	call HeldItemsActive
	jr z, .no
	ld a, [wBattleMonItem]
	cp SMOKE_BALL
	jr nz, .no
	scf
	ret
.no
	and a
	ret

; carry = party Pokémon wWhichPokemon holds OEUF CHANCE. Keeps bc, de, hl.
HeldLuckyEgg::
	call HeldItemsActive
	jr z, .no
	push hl
	push bc
	ld a, [wWhichPokemon]
	ld hl, wPartyMon1Item
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld a, [hl]
	pop bc
	pop hl
	cp LUCKY_EGG
	jr nz, .no
	scf
	ret
.no
	and a
	ret

held_hook HeldPrize, HeldPrize_

; The prize money of a trainer battle is doubled if a Pokémon holding PIECE RUNE was sent out (HeldLoadPlayer_).
HeldPrize_:
	ld a, [wBattleGXFlags]
	bit BIT_BATTLE_AMULET_COIN, a
	ret z
	ld de, wAmountMoneyWon + 2
	ld hl, wAmountMoneyWon + 2
	ld c, 3
	predef AddBCDPredef
	ret

INCLUDE "data/text/text_gx_items.asm"
INCLUDE "engine/battle/abilities.asm" ; B9.8: the abilities in battle share the section
INCLUDE "engine/battle/abilities_v.asm" ; Lot 13c: the 17 abilities of the Johto species, the same section
