; Abilities in battle, stages I and II (Batch 9, steps B9.8 and B9.10, docs/abilities.md "In battle").
;
; The 96 first abilities (ABILITY_LAST_ACTIVE) under MODERN rules. The Battle Core only carries `gxhook HOOK_ABILITY_*`
; sites (constants/gx_hook_constants.asm) and the item hooks of B9.5, which call the routines below at the sites they
; share: damage, accuracy, after damage, end of turn, survive, the send-out loads. This file shares the section of
; held_items.asm (plain calls to HeldHeal, HeldHurt, HeldMulDamage...).
;
; - Abilities act only when ModernRulesActive says so (MODERN rules, never in a link battle). Every hook starts with it,
;   and AbilityOfSide answers 0 otherwise, so a GEN 1 battle or a cable battle never reads an ability.
; - "side" is hWhoseTurn's value: 0 = the player's Pokemon, 1 = the enemy's. hWhoseTurn is the ATTACKER (the Pokemon
;   whose move or turn it is) in every hook. The texts print "<USER>" as hWhoseTurn's Pokemon and "<TARGET>" as the other:
;   the routines that make the holder speak flip hWhoseTurn to it while they print (AbilityAnnounceFor).
; - The ability of each side is cached at send-out (wPlayerAbility, wEnemyAbility: CacheBattleAbility in the Abilities
;   section); TRACE and a Mega form rewrite the cache.
; - AbilityAnnounce ("TALENT de / <USER>!") is the one routine that names an ability in a text: B9.10 and B9.13 call it.
; - PrintText and the routines that print clobber every register: the code keeps what it needs on the stack.

DEF ABILITY_CONTACT_RATE   EQU 77  ; out of 256: 30 %
DEF ABILITY_STENCH_RATE    EQU 26  ; 10 %
DEF ABILITY_SHED_SKIN_RATE EQU 85  ; 1/3
DEF ABILITY_HARVEST_RATE   EQU 128 ; 50 %
DEF ABILITY_DISABLE_TURNS  EQU 4
DEF ABILITY_ANNOUNCE_FRAMES EQU 45 ; the announce text waits this long instead of a button (an 18-tile row has no room for a "▼")

; Runs \2 (clobbers anything) for the hook \1, with af, bc, de and hl kept, when abilities are on.
MACRO ability_hook
\1::
	push af
	call ModernRulesActive
	jr nz, .on
	pop af
	ret
.on
	push bc
	push de
	push hl
	call \2
	pop hl
	pop de
	pop bc
	pop af
	ret
ENDM

; ---------------------------------------------------------------- the ability of a side, the move of a turn

; a = a side (0 player, 1 enemy). Returns a = its ability, 0 when abilities are off. Keeps bc, de. Clobbers hl.
AbilityOfSide:
	ld hl, wPlayerAbility
	and a
	jr z, .read
	inc hl
.read
	call ModernRulesActive ; keeps hl
	ld a, 0
	ret z
	ld a, [hl]
	and a
	ret z
; merge: the hook only when a GAZ INHIBIT. is in a cache (a dispatch on every read cost a frame in b92's MIMIC run)
	ld a, [wPlayerAbility]
	cp ABILITY_NEUTRALIZING_GAS
	jr z, .gas
	ld a, [wEnemyAbility]
	cp ABILITY_NEUTRALIZING_GAS
	ld a, [hl]
	ret nz
.gas
	ld a, [hl]
	gxhook HOOK_ABILITY_GAS ; B9.14: a = 0 while the foe's GAZ INHIBIT. is on the field (abilities_iv.asm)
	ret
	ASSERT wEnemyAbility == wPlayerAbility + 1

AbilityOfTurn:
	ldh a, [hWhoseTurn]
	jr AbilityOfSide

; The ability of the foe of hWhoseTurn's Pokemon, 0 when abilities are off. BRISE MOULE (B9.10): a user that has it
; ignores a "breakable" ability of the foe (the BREAKABLE flag of AbilityFlags), so every move-time reader of the
; defender's ability goes through here and sees none. Keeps bc, de. Clobbers hl.
AbilityOfFoe:
	ldh a, [hWhoseTurn]
	xor 1
	call AbilityOfSide
	and a
	ret z
	push af
	call AbilityOfTurn
	cp ABILITY_MOLD_BREAKER
	jr nz, .keep
	pop af
	push af
	call AbilityFlagsOf
	bit BIT_ABILITY_BREAKABLE, a
	jr z, .keep
	pop af
	xor a
	ret
.keep
	pop af
	ret

; hl = the move of hWhoseTurn's Pokemon: number, effect, power, type.
AbilityMoveOfTurn:
	ld hl, wPlayerMoveNum ; move-lo ok (a pointer: the id with its high bit is AbilityMoveId, or AbilityMoveOfTurn + GetTurnMoveNumHi)
	ldh a, [hWhoseTurn]
	and a
	ret z
	ld hl, wEnemyMoveNum ; move-lo ok
	ret
	ASSERT wPlayerMoveEffect == wPlayerMoveNum + 1 && wPlayerMovePower == wPlayerMoveNum + 2 && wPlayerMoveType == wPlayerMoveNum + 3 ; move-lo ok
	ASSERT wEnemyMoveEffect == wEnemyMoveNum + 1 && wEnemyMovePower == wEnemyMoveNum + 2 && wEnemyMoveType == wEnemyMoveNum + 3 ; move-lo ok

; The Kanto id of the move in use: 0 (no move) for a move of 256 and above, whose low byte would match another move's constant. Keep bc, de.
AbilityMoveId:
	call AbilityMoveOfTurn
	call GetTurnMoveNumHi
	and a
	ld a, [hl]
	ret z
	xor a
	ret
AbilityMoveEffect:
	call AbilityMoveOfTurn
	inc hl
	ld a, [hl]
	ret
AbilityMovePower:
	call AbilityMoveOfTurn
	inc hl
	inc hl
	ld a, [hl]
	ret
; The type of the move of hWhoseTurn, from its own bytes: wMoveType shares its address with wTypeEffectiveness and the name
; buffers, so it is only good during the damage routine, not after the hit.
AbilityMoveType:
	call AbilityMoveOfTurn
	inc hl
	inc hl
	inc hl
	ld a, [hl]
	ret

; a = a move number (AbilityMoveId: 0 for a move of 256 and above). Returns a = its MoveFlags byte (MOVEFLAG_*); a = 0 asks for the
; flags of hWhoseTurn's move when it is a new move (NewMoveFlags, Lot 13c), 0 when there is none. Keeps bc, de.
AbilityMoveFlags:
	and a
	jr nz, .kanto
	call AbilityMoveOfTurn
	call GetTurnMoveNumHi
	and a
	ret z
	ld a, [hl]
	push hl
	ld hl, NewMoveFlags
	push bc
	ld b, BANK(NewMoveFlags)
	jr .index
.kanto
	push hl
	ld hl, MoveFlags
	push bc
	ld b, BANK(MoveFlags)
.index
	dec a
	add l
	ld l, a
	jr nc, .read
	inc h
.read
	ld a, b
	pop bc
	call GetFarByte
	pop hl
	ret

; a = an ability. Returns a = its AbilityFlags byte. Keeps bc, de.
AbilityFlagsOf:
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

; a = a side, b = a type. Returns carry if its Pokemon has the type. Keeps bc, de.
AbilityHasType:
	ld hl, wBattleMonType
	and a
	jr z, .go
	ld hl, wEnemyMonType
.go
	ld a, [hli]
	cp b
	jr z, .yes
	ld a, [hl]
	cp b
	jr z, .yes
	and a
	ret
.yes
	scf
	ret

; a = a side. Returns nz if its Pokemon has HP left. Keeps bc, de. Clobbers hl.
AbilitySideAlive:
	ld hl, wBattleMonHP
	and a
	jr z, .go
	ld hl, wEnemyMonHP
.go
	ld a, [hli]
	or [hl]
	ret

; ---------------------------------------------------------------- names and texts

; a = an ability: its name in wNameBuffer ("TALENT"). Clobbers all.
AbilityLoadName:
	dec a
	ld hl, AbilityNames
	ld bc, ABILITY_NAME_LENGTH
	call AddNTimes
	ld de, wNameBuffer
	ld bc, ABILITY_NAME_LENGTH
	ld a, BANK(AbilityNames)
	jp FarCopyData

; a = an ability, hWhoseTurn = the side that holds it: prints "TALENT de / <USER>!". Clobbers all.
AbilityAnnounce:
	call AbilityLoadName
	ld hl, AbilityAnnounceText
	call PrintText
	ld c, ABILITY_ANNOUNCE_FRAMES
	jp DelayFrames

; e = an ability (a is not read), d = the side that holds it. As AbilityAnnounce for that side; hWhoseTurn comes back.
; Clobbers all.
AbilityAnnounceFor:
	ldh a, [hWhoseTurn]
	push af
	ld a, d
	ldh [hWhoseTurn], a
	ld a, e
	call AbilityAnnounce
	pop af
	ldh [hWhoseTurn], a
	ret

; a = an ability, d = the side that holds it. Clobbers all.
AbilityAnnounceSide:
	ld e, a
	jr AbilityAnnounceFor

; hl = a text, d = a side. Prints it with that side as hWhoseTurn ("<USER>"); hWhoseTurn comes back. Clobbers all.
AbilityPrintFor:
	ldh a, [hWhoseTurn]
	push af
	ld a, d
	ldh [hWhoseTurn], a
	call PrintText
	pop af
	ldh [hWhoseTurn], a
	ret

; ---------------------------------------------------------------- loading and entering the battle

AbilityLoadPlayer:
	ld e, 0
	jr AbilityLoad

AbilityLoadEnemy:
	ld e, 1
; e = a side: its ability goes to the cache; what the previous Pokemon of the side left (TORCHE, the berry it ate for
; RECOLTE) is cleared. The enemy of the first send-out waits for the player's Pokemon (wBattleMonSpecies is 0 until it is
; loaded) to use its entry ability: HOOK_ABILITY_ENTRY_PLAYER does it.
AbilityLoad:
	callfar CacheBattleAbility
	call AbilityCudChewClear ; Lot 13c (e = the side, kept)
	ld hl, wBattleGXFlags
	ld a, e
	and a
	jr nz, .enemy
	res BIT_BATTLE_FLASH_FIRE_PLAYER, [hl]
	res BIT_BATTLE_UNBURDEN_PLAYER, [hl]
	ld hl, wBattleGXFlags2
	res 0, [hl]
	res 1, [hl]
	ret
.enemy
	res BIT_BATTLE_FLASH_FIRE_ENEMY, [hl]
	res BIT_BATTLE_UNBURDEN_ENEMY, [hl]
	ld hl, wBattleGXFlags2
	res BATTLE_BERRY_SHIFT_ENEMY, [hl]
	res BATTLE_BERRY_SHIFT_ENEMY + 1, [hl]
	ld hl, wBattleGXFlags
	ld a, [wBattleMonSpecies] ; species-lo ok (0 = not loaded yet: no species has a low byte of 0)
	and a
	ret nz
	set BIT_BATTLE_ENEMY_ENTRY, [hl]
	ret

ability_hook AbilityEntryPlayer, AbilityEntryPlayer_
ability_hook AbilityEntryEnemy, AbilityEntryEnemy_
ability_hook AbilityMega, AbilityMega_
ability_hook AbilityWithdrawPlayer, AbilityWithdrawPlayer_
ability_hook AbilityPressure, AbilityPressure_
ability_hook AbilityMoveLoad, AbilityMoveLoad_

; The player's Pokemon is sent out. Its entry ability needs a foe on the field: after a double KO it waits for the next
; one (AbilityEntryEnemy_). The enemy's own entry, pending since the battle start or a shift-style switch, comes after.
AbilityEntryPlayer_:
	ld a, 1
	call AbilitySideAlive
	ld hl, wBattleGXFlags
	jr nz, .foeOut
	set BIT_BATTLE_PLAYER_ENTRY, [hl]
	ret
.foeOut
	res BIT_BATTLE_PLAYER_ENTRY, [hl]
	bit BIT_BATTLE_ENEMY_ENTRY, [hl]
	jr z, .playerOnly
	res BIT_BATTLE_ENEMY_ENTRY, [hl]
	call WeatherEnemyFirst ; B9.13: both enter (the battle start): the faster side acts first, so the slower setter's weather wins
	jr c, .enemyFirst
	xor a
	call AbilityEntry
	ld a, 1
	jr AbilityEntry
.enemyFirst
	ld a, 1
	call AbilityEntry
.playerOnly
	xor a
	jr AbilityEntry

; The enemy's Pokemon is sent out. At the battle start, and when the player chose to switch (shift style, wCurrentMenuItem
; is 0: SwitchPlayerMon follows and the foe's entry must hit the new Pokemon), the entry waits for AbilityEntryPlayer_.
AbilityEntryEnemy_:
	ld hl, wBattleGXFlags
	bit BIT_BATTLE_ENEMY_ENTRY, [hl]
	ret nz ; the player's Pokemon is not out yet
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .now
	set BIT_BATTLE_ENEMY_ENTRY, [hl]
	ret
.now
	push af
	ld a, 1
	call AbilityEntry
	ld hl, wBattleGXFlags
	bit BIT_BATTLE_PLAYER_ENTRY, [hl]
	jr z, .done
	res BIT_BATTLE_PLAYER_ENTRY, [hl]
	xor a
	call AbilityEntry
.done
	pop af
	ld [wCurrentMenuItem], a
	ret

; hWhoseTurn = the side of a Mega Evolution that just happened: the cache is recomputed (CacheBattleAbility knows the Mega
; form of each side, stage I abilities only; the others keep the ability of the Pokemon). The entry effect runs only if
; the ability changed (CALQUE; a form that keeps INTIMIDATION does not intimidate twice).
AbilityMega_:
	ldh a, [hWhoseTurn]
	ld d, a
	call AbilityOfSide
	ld b, a ; the ability before the form
	ld e, d
	push bc
	callfar CacheBattleAbility ; keeps de
	pop bc
	ld a, d
	call AbilityOfSide
	cp b
	ret z
	ld a, d
; fall through

; a = a side: its entry ability, if it has one (INTIMIDATION, CALQUE, PRESSION, TENSION, TELECHARGE, BRISE MOULE).
; Clobbers all.
AbilityEntry:
	ld d, a
	call AbilityOfSide
	and a
	ret z
	ld e, a
	ldh a, [hWhoseTurn]
	push af
	ld a, d
	ldh [hWhoseTurn], a
	ld a, e
	call AbilityEntryEffect
	pop af
	ldh [hWhoseTurn], a
	ret

; a = an ability, hWhoseTurn = the side that holds it.
AbilityEntryEffect:
	gxhook HOOK_ABILITY_ENTRY_IV ; B9.14: FOUILLE, PREDICTION, ANTICIPATION, IMPOSTEUR, GAZ INHIBIT. (keeps a)
	cp ABILITY_INTIMIDATE
	jr z, AbilityIntimidate
	cp ABILITY_TRACE
	jp z, AbilityTrace
	cp ABILITY_PRESSURE
	jr z, .pressure
	cp ABILITY_DOWNLOAD
	jr z, AbilityDownload
	cp ABILITY_MOLD_BREAKER
	jp z, AbilityAnnounce ; "BRISE MOULE de / <USER>!": it changes nothing now, the foe's abilities are ignored when it attacks
	cp ABILITY_UNNERVE
	jp nz, WeatherEntryAbility ; B9.13: SECHERESSE, CRACHIN, SABLE VOLANT, CIEL GRIS (anything else: ret)
	call AbilityAnnounce
	ld hl, AbilityUnnerveText
	jp PrintText
.pressure
	ld hl, AbilityPressureText
	jp PrintText

; INTIMIDATION: the foe's Attack drops by 1, unless it has a substitute, an ability that stops it (the NO_INTIMIDATE
; flag, CORPS SAIN, HYPER CUTTER) or its Attack is at -6. BATTANT and PHOBIQUE react to the drop.
AbilityIntimidate:
	ld a, ABILITY_INTIMIDATE
	call AbilityAnnounce
	call AbilityOfFoe
	ld e, a ; e = the foe's ability
	and a
	jr z, .afterGuard
	cp ABILITY_CLEAR_BODY
	jr z, .guard
	cp ABILITY_HYPER_CUTTER
	jr z, .guard
	call AbilityFlagsOf
	bit BIT_ABILITY_NO_INTIMIDATE, a
	jr z, .afterGuard
.guard
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a
	ld a, e
	call AbilityAnnounceSide
	ld hl, AbilityNoEffectText
	jp PrintText
.afterGuard
	ldh a, [hWhoseTurn]
	and a
	ld a, [wEnemyBattleStatus2]
	jr z, .gotSub
	ld a, [wPlayerBattleStatus2]
.gotSub
	bit HAS_SUBSTITUTE_UP, a
	jr z, .lower
	ld hl, AbilityNoEffectText
	jp PrintText
.lower
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a
	ld b, MOD_ATTACK
	ld c, 1
	ld e, 1
	call AbilityChangeStat
	ret nc
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a
	jp AbilityStatDropped

; TELECHARGE: Attack +1 when the foe's Defense is lower than its Sp. Def, else Sp. Atk +1 (Gen 4).
AbilityDownload:
	ld a, ABILITY_DOWNLOAD
	call AbilityAnnounce
	ldh a, [hWhoseTurn]
	and a
	ld hl, wEnemyMonDefense
	ld de, wEnemyMonSpDef
	jr z, .gotStats
	ld hl, wBattleMonDefense
	ld de, wBattleMonSpDef
.gotStats
	ld a, [de]
	ld b, [hl]
	cp b
	inc de
	inc hl
	jr c, .special ; Sp. Def (high byte) below Defense: Special
	jr nz, .attack
	ld a, [de]
	cp [hl]
	jr c, .special
	jr z, .special ; tied: Special
.attack
	ld b, MOD_ATTACK
	jr .raise
.special
	ld b, MOD_SPECIAL
.raise
	ldh a, [hWhoseTurn]
	ld d, a
	ld c, 1
	ld e, 0
	jp AbilityChangeStat

; CALQUE: it copies the foe's ability (not the ones flagged NO_TRACE) and that ability's entry effect works.
AbilityTrace:
	call AbilityOfFoe
	and a
	ret z
	ld e, a
	call AbilityFlagsOf
	bit BIT_ABILITY_NO_TRACE, a
	ret nz
	ld hl, wPlayerAbility
	ldh a, [hWhoseTurn]
	and a
	jr z, .store
	inc hl
.store
	ld [hl], e
	push de
	ld a, ABILITY_TRACE
	call AbilityAnnounce
	pop de
	ld a, e
	push af
	call AbilityLoadName
	ld hl, AbilityTraceText
	call PrintText
	pop af
	cp ABILITY_TRACE
	ret z
	jp AbilityEntryEffect

; d = the side whose stat was just lowered by the foe: BATTANT (+2 Sp. Atk), ACHARNE (+2 Attack) and PHOBIQUE (+1 Speed) react.
AbilityStatDropped:
	ld a, d
	call AbilityOfSide
	cp ABILITY_COMPETITIVE
	jr z, .competitive
	cp ABILITY_DEFIANT
	jr z, .defiant
	cp ABILITY_RATTLED
	ret nz
	ld c, 1
	ld b, MOD_SPEED
	jr .react
.defiant
	ld c, 2
	ld b, MOD_ATTACK
	jr .react
.competitive
	ld c, 2
	ld b, MOD_SPECIAL
.react
	push bc
	push de
	ld a, d
	call AbilityOfSide
	call AbilityAnnounceSide
	pop de
	pop bc
	ld e, 0
	jp AbilityChangeStat

; ---------------------------------------------------------------- stat changes

AbilityRecalcStats: ; a = a side
	ld [wCalculateWhoseStats], a
	push af
	callfar CalculateModifiedStats
	pop af
	ldh a, [hWhoseTurn]
	push af
	ld a, [wCalculateWhoseStats]
	and a
	jr nz, .enemy
	callfar ApplyBurnAndParalysisPenaltiesToPlayer
	callfar ApplyBadgeStatBoosts
	jr .done
.enemy
	callfar ApplyBurnAndParalysisPenaltiesToEnemy
.done
	pop af
	ldh [hWhoseTurn], a
	ret

; b = a stat modifier (MOD_*): its name in wStringBuffer, from the Battle Core's StatModTextStrings (what PrintStatText
; copies: "FOR", "DEF"... and "ATQ.SPE" for the Special, abilities being MODERN only). Keeps all but a, hl.
AbilityStatName:
	push bc
	push de
	ld a, b
	inc a ; the strings are counted from 1
	cp MOD_SPECIAL + 1
	jr nz, .count
	ld a, NUM_STAT_MODS ; "ATQ.SPE"
.count
	ld b, a
	ld hl, StatModTextStrings
.next
	dec b
	jr z, .found
.skip
	ld a, BANK(StatModTextStrings)
	call GetFarByte
	inc hl
	cp "@"
	jr nz, .skip
	jr .next
.found
	ld de, wStringBuffer
	ld b, STAT_NAME_LENGTH
.copy
	ld a, BANK(StatModTextStrings)
	call GetFarByte
	inc hl
	ld [de], a
	inc de
	dec b
	jr nz, .copy
	pop de
	pop bc
	ret

; d = a side, b = a stat modifier (MOD_*), c = the amount (1 or 2), e = 0 raise, 1 lower. The stat moves and its stats are
; recomputed, the text says it. Returns carry if it changed (not already at +6 / -6). Clobbers all.
AbilityChangeStat:
	ld a, d
	call AbilityOfSide ; Lot 13c: CONTESTATION reverses the change (keeps bc, de)
	cp ABILITY_CONTRARY
	jr nz, .notContrary
	ld a, e
	xor 1
	ld e, a
.notContrary
	push de
	push bc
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
	ld b, a ; b = the old stage
	ld a, e
	and a
	ld a, b
	jr nz, .lowering
	add c
	cp MAX_STAT_LEVEL + 1
	jr c, .store
	ld a, MAX_STAT_LEVEL
	jr .store
.lowering
	sub c
	jr z, .floor
	jr nc, .store
.floor
	ld a, 1
.store
	cp b
	jr nz, .changed
	pop bc
	pop de
	and a
	ret
.changed
	ld [hl], a
	pop bc
	pop de
	push de
	push bc
; recompute the stats the stage affects (Accuracy and Evasion are read from the stages)
	ld a, b
	cp MOD_ACCURACY
	jr c, .recalc
	cp MOD_SP_DEF
	jr nz, .text
.recalc
	ld a, d
	call AbilityRecalcStats
.text
	pop bc
	pop de
	push de
	push bc
; the stat's name
	call AbilityStatName
	pop bc
	pop de
	push de
	push bc
; "<USER> gagne FOR!" for the side that rose, "<TARGET> perd FOR!" (<TARGET> = the side) when it fell
	ld a, d
	bit 0, e
	jr z, .up
	xor 1
.up
	ld d, a
	ld hl, AbilityStatUpText
	ld a, e
	and a
	jr z, .gotText
	ld hl, AbilityStatDownText
.gotText
	ld a, c
	cp 2
	jr c, .print
	inc hl
	inc hl ; the "greatly" form (2 stages or more): the second pointer of the pair
.print
	ld a, [hli]
	ld h, [hl]
	ld l, a
	call AbilityPrintFor
	pop bc
	pop de
	scf
	ret

; ---------------------------------------------------------------- status

; d = a side, e = a status (1 << PSN, 1 << BRN, 1 << PAR, SLP_MASK for a sleep). Returns carry if the side can get it:
; no status yet, not immune by type or by ability. Keeps de.
AbilityCanInflict:
	push de
	ld a, d
	and a
	ld hl, wBattleMonStatus
	jr z, .gotStatus
	ld hl, wEnemyMonStatus
.gotStatus
	ld a, [hl]
	and a
	jr nz, .no
	ld a, d
	call AbilityOfSide
	cp ABILITY_LEAF_GUARD ; B9.13: FEUILLE GARDE in the sun takes no status
	jr nz, .notLeafGuard
	call WeatherSunActive
	jr c, .no
.notLeafGuard
	ld a, e
	cp 1 << PSN
	jr z, .poison
	cp 1 << BRN
	jr z, .burn
	cp 1 << PAR
	jr z, .paralysis
	ld b, ABILITY_INSOMNIA
	ld c, ABILITY_VITAL_SPIRIT
	jr .byAbility
.poison
	ld b, POISON
	ld a, d
	call AbilityHasType
	jr c, .no
	ld b, STEEL
	ld a, d
	call AbilityHasType
	jr c, .no
	ld b, ABILITY_IMMUNITY
	ld c, b
	jr .byAbility
.burn
	ld b, FIRE
	ld a, d
	call AbilityHasType
	jr c, .no
	ld b, ABILITY_WATER_VEIL
	ld c, b
	jr .byAbility
.paralysis
	ld b, ELECTRIC ; M1: an Electric type cannot be paralysed (STATIK, SYNCHRO, POSE SPORE...)
	ld a, d
	call AbilityHasType
	jr c, .no
	ld b, ABILITY_LIMBER
	ld c, b
.byAbility
	ld a, d
	call AbilityOfSide
	cp b
	jr z, .no
	cp c
	jr z, .no
	pop de
	scf
	ret
.no
	pop de
	and a
	ret

; a = a sleep counter, d = the side that falls asleep: halved (rounded up) if that side has MATINAL. Keeps bc, de, hl.
AbilityEarlyBirdSleep:
	push bc
	push hl
	ld b, a
	ld a, d
	call AbilityOfSide
	pop hl
	cp ABILITY_EARLY_BIRD
	ld a, b
	pop bc
	ret nz
	inc a
	srl a
	ret

; d = a side, e = a status (as AbilityCanInflict), b = 1 when the side's SYNCHRO may pass it back. The status is set,
; the stats take its penalty, the text is printed. Returns carry if it was set. Clobbers all.
AbilityInflict:
	push bc
	push de
	call AbilityCanInflict
	jr c, .set
	pop de
	pop bc
	and a
	ret
.set
	ld a, d
	and a
	ld hl, wBattleMonStatus
	jr z, .gotStatus
	ld hl, wEnemyMonStatus
.gotStatus
	ld a, e
	cp SLP_MASK
	jr nz, .store
	gxhook HOOK_BATTLE_RANDOM
	and %11
	jr nz, .counter
	inc a
.counter
	inc a ; 2-4 turns, as the modern SleepEffect
	call AbilityEarlyBirdSleep
.store
	ld [hl], a
	ld a, d
	call AbilityRecalcStats
	pop de
	push de
	ld hl, AbilityPoisonedText
	ld a, e
	cp 1 << PSN
	jr z, .print
	ld hl, AbilityBurnedText
	cp 1 << BRN
	jr z, .print
	ld hl, AbilityParalyzedText
	cp 1 << PAR
	jr z, .print
	ld hl, AbilitySleepText
.print
	ld a, d
	xor 1
	ld d, a ; <TARGET> = the victim
	call AbilityPrintFor
	pop de
	pop bc
	ld a, b
	and a
	jr z, .done
; SYNCHRO: the victim passes a poison, a burn or a paralysis back to the one that gave it
	ld a, e
	cp SLP_MASK
	jr z, .done
	push de
	ld a, d
	call AbilityOfSide
	pop de
	cp ABILITY_SYNCHRONIZE
	jr nz, .done
	ld a, d
	xor 1
	ld b, a ; b = the side it goes back to
	push de
	push bc
	ld d, b
	call AbilityCanInflict
	pop bc
	pop de
	jr nc, .done
	push bc
	push de
	ld a, ABILITY_SYNCHRONIZE
	call AbilityAnnounceSide ; (d = the victim, who holds it)
	pop de
	pop bc
	ld d, b
	ld b, 0
	call AbilityInflict
.done
	scf
	ret

; d = a side: its status is cured (MUE, MEDIC NATURE), with the penalty it put on the stats. Clobbers all.
AbilityCureStatus:
	ld hl, wBattleMonStatus
	ld a, d
	and a
	jr z, .go
	ld hl, wEnemyMonStatus
.go
	xor a
	ld [hl], a
	push de
	ld hl, wPlayerBattleStatus3
	ld a, d
	and a
	jr z, .res
	ld hl, wEnemyBattleStatus3
.res
	res BADLY_POISONED, [hl]
	pop de
	ld a, d
	jp AbilityRecalcStats

; ---------------------------------------------------------------- hit test: type immunities, SOUNDPROOF, MOITEUR, FERMETE

; the immunity rows: ability, move type, what happens to the move
DEF ABILITY_ACT_NONE   EQU 0
DEF ABILITY_ACT_HEAL   EQU 1
DEF ABILITY_ACT_FLASH  EQU 2
DEF ABILITY_ACT_SPATK  EQU 3
DEF ABILITY_ACT_SPEED  EQU 4
DEF ABILITY_ACT_ATTACK EQU 5 ; Lot 13c: HERBIVORE
AbilityTypeImmunities:
	db ABILITY_WATER_ABSORB,  WATER,    ABILITY_ACT_HEAL
	db ABILITY_DRY_SKIN,      WATER,    ABILITY_ACT_HEAL
	db ABILITY_VOLT_ABSORB,   ELECTRIC, ABILITY_ACT_HEAL
	db ABILITY_FLASH_FIRE,    FIRE,     ABILITY_ACT_FLASH
	db ABILITY_LIGHTNING_ROD, ELECTRIC, ABILITY_ACT_SPATK
	db ABILITY_MOTOR_DRIVE,   ELECTRIC, ABILITY_ACT_SPEED
	db ABILITY_SAP_SIPPER,    GRASS,    ABILITY_ACT_ATTACK
	db ABILITY_LEVITATE,      GROUND,   ABILITY_ACT_NONE
	db 0

; Carry = an ability makes the damaging move of hWhoseTurn miss. Keeps all but a.
AbilityHitTest::
	call ModernRulesActive
	jr nz, .on
	and a
	ret
.on
	push bc
	push de
	push hl
	call AbilityHitTest_
	pop hl
	pop de
	pop bc
	ret

AbilityHitTest_:
	ld hl, wBattleGXFlags
	res BIT_BATTLE_ABILITY_TEXT, [hl]
	call AbilityMovePower
	and a
	ret z ; a status move: the effect checks its own immunities (AbilityEffectPre)
	call AbilityMoveEffect
	ld b, a ; b = the effect
	call AbilityOfFoe
	ld e, a ; e = the defender's ability
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a ; d = the defender's side
	ld a, b
	cp EXPLODE_EFFECT
	jr nz, .notExplode
; MOITEUR: neither side may explode
	call AbilityOfTurn
	cp ABILITY_DAMP
	jr nz, .foeDamp
	ldh a, [hWhoseTurn]
	ld d, a
	jr .damp
.foeDamp
	ld a, e
	cp ABILITY_DAMP
	jr nz, .notExplode
.damp
	ld a, ABILITY_DAMP
	call AbilityAnnounceSide
	ld hl, AbilityButFailedText
	call PrintText
	jp .blocked
.notExplode
	ld a, e
	and a
	ret z ; no ability: no immunity
	cp ABILITY_STURDY
	jr nz, .notSturdy
	ld a, b
	cp OHKO_EFFECT
	jr nz, .notSturdy
	jr .noEffect
.notSturdy
	call AbilityFlagImmunity ; ANTI-BRUIT (sound), ENVELOCAPE (powder)
	jr c, .noEffect
	call AbilityHitTestV ; Lot 13c: PARE-BALLES, ARMURE CAUDAL
	jr c, .noEffect
	ld a, e
.types
	ld hl, AbilityTypeImmunities
	ld b, a ; b = the ability
.row
	ld a, [hli]
	and a
	ret z
	cp b
	jr nz, .skipRow
	push hl
	push de
	call AbilityMoveOfTurn
	inc hl
	inc hl
	inc hl
	ld a, [hl] ; the move's type
	pop de
	pop hl
	cp [hl]
	jr z, .found
.skipRow
	inc hl
	inc hl
	jr .row
.found
	inc hl
	ld a, [hl]
	push af
	ld a, e
	call AbilityAnnounceSide
	pop af
	and a ; ABILITY_ACT_NONE
	jr z, .afterAnnounce
	cp ABILITY_ACT_HEAL
	jr z, .heal
	cp ABILITY_ACT_FLASH
	jr z, .flash
	ld b, MOD_ATTACK
	cp ABILITY_ACT_ATTACK
	jr z, .raise
	ld b, MOD_SPECIAL
	cp ABILITY_ACT_SPATK
	jr z, .raise
	ld b, MOD_SPEED
.raise
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a
	ld c, 1
	ld e, 0
	call AbilityChangeStat
	jr .blocked
.heal
	call AbilityHealQuarter
	jr c, .blocked
	ld hl, AbilityNoEffectText ; at full HP
	call PrintText
	jr .blocked
.flash
	ldh a, [hWhoseTurn]
	xor 1
	inc a ; bit 0 for the player, bit 1 for the enemy
	ld b, a
	ld a, [wBattleGXFlags]
	or b
	ld [wBattleGXFlags], a
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a
	ld hl, AbilityFlashFireText
	call AbilityPrintFor
	jr .blocked
.noEffect
	ld a, e
	call AbilityAnnounceSide
.afterAnnounce
	ld hl, AbilityNoEffectText
	call PrintText
.blocked
	ld hl, wBattleGXFlags
	set BIT_BATTLE_ABILITY_TEXT, [hl]
	scf
	ret

; The defender (the side that is not hWhoseTurn) recovers 1/4 of its max HP; the text says it when it did.
AbilityHealQuarter:
	call HeldTurnFlip
	ld a, 4
	call HeldMaxHPDivided
	call HeldHeal
	push af
	call HeldTurnFlip
	pop af
	ret nc
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a
	ld hl, AbilityHealedText
	call AbilityPrintFor
	scf
	ret

; Carry = the move of the failed attack already has its text. Keeps all but a.
AbilityMissText::
	ld a, [wBattleGXFlags]
	bit BIT_BATTLE_ABILITY_TEXT, a
	jr z, .no
	res BIT_BATTLE_ABILITY_TEXT, a
	ld [wBattleGXFlags], a
	scf
	ret
.no
	and a
	ret

; c = 14 - the target's evasion stage: REGARD VIF and LUMIATTIRANCE ignore it. Keeps all but c.
AbilityEvasion::
	call ModernRulesActive
	ret z
	push hl
	call AbilityOfTurn
	pop hl
	cp ABILITY_KEEN_EYE
	jr z, .ignore
	cp ABILITY_ILLUMINATE
	ret nz
.ignore
	ld c, 7
	ret

; b = the accuracy the move rolls against (out of 255), changed by the user's ability (OEIL COMPOSE x1.3, AGITATION x0.8 on
; a physical move) and the target's (PIEDS CONFUS x0.5 while confused, PEAU MIRACLE at most 50 % for a status move); ANNULE
; GARDE on either side makes it 255, which hits for sure under the modern rules, and carry (nothing lowers it, not even
; BRIGHTPOWDER). Keeps all but b.
AbilityAccuracy:
	call ModernRulesActive
	jr nz, .rules
	and a
	ret
.rules
	push hl
	push de
	push bc
	call AbilityOfTurn
	ld d, a ; d = the user's ability
	call AbilityOfFoe
	ld e, a ; e = the target's ability
	cp ABILITY_NO_GUARD
	jr z, .always
	ld a, d
	cp ABILITY_NO_GUARD
	jr z, .always
	cp ABILITY_COMPOUND_EYES
	jr z, .compound
	cp ABILITY_HUSTLE
	jr nz, .target
	call AbilityMovePower
	and a
	jr z, .target
	push bc
	call HeldMoveIsSpecial ; (clobbers b)
	pop bc
	jr c, .target
; AGITATION: x0.8 (b - b / 5)
	ld a, b
	ld c, 0
.fifth
	sub 5
	jr c, .fifthDone
	inc c
	jr .fifth
.fifthDone
	ld a, b
	sub c
	ld b, a
	jr .target
.compound
; OEIL COMPOSE: b + b / 4 + b / 16 (x1.3), 255 at most
	ld a, b
	srl a
	srl a
	ld c, a
	srl a
	srl a
	add c
	add b
	jr nc, .compoundStore
	ld a, $ff
.compoundStore
	ld b, a
.target
	ld a, e
	cp ABILITY_TANGLED_FEET
	jr z, .tangled
	cp ABILITY_WONDER_SKIN
	jr nz, .done
	call AbilityMovePower
	and a
	jr nz, .done
	ld a, b
	cp 128
	jr c, .done
	ld b, 127 ; a status move aimed at PEAU MIRACLE: 50 % at most
	jr .done
.tangled
	ldh a, [hWhoseTurn]
	and a
	ld a, [wEnemyBattleStatus1]
	jr z, .gotStatus
	ld a, [wPlayerBattleStatus1]
.gotStatus
	bit CONFUSED, a
	jr z, .done
	srl b
	jr nz, .done
	inc b
	jr .done
.always
	pop bc
	pop de
	pop hl
	ld b, $ff
	scf ; ANNULE GARDE: a sure hit, nothing lowers it
	ret
.done
	ld a, b
	pop bc
	ld b, a
	pop de
	pop hl
	and a ; (carry = 0: the target's item may still lower it)
	ret

; Carry = no critical hit (ARMURBASTON, COQUE ARMURE of the defender). Keeps all but a.
AbilityCritBlock::
	call ModernRulesActive
	jr nz, .on
	and a
	ret
.on
	push hl
	call AbilityOfFoe
	pop hl
	cp ABILITY_BATTLE_ARMOR
	jr z, .block
	cp ABILITY_SHELL_ARMOR
	jr z, .block
	and a
	ret
.block
	scf
	ret

; Carry = skip the poison, burn and leech seed damage of hWhoseTurn's Pokemon (GARDE MAGIK). Keeps hl, de.
AbilityResidual::
	call ModernRulesActive
	jr nz, .on
	and a
	ret
.on
	push hl
	call AbilityOfTurn
	pop hl
	cp ABILITY_MAGIC_GUARD
	jr z, .skip
	cp ABILITY_POISON_HEAL
	jp z, AbilityPoisonHeal ; Lot 13c: SOIN POISON (hl, de kept)
	and a
	ret
.skip
	scf
	ret

; ---------------------------------------------------------------- damage

; The damage after STAB and the type chart (wDamage, hWhoseTurn = the attacker), before the items: the pinch abilities
; (x1.5 at 1/3 HP or less), TORCHE, CRAN, ADAPTABILITE (the STAB x2 instead of x1.5), SNIPER (a critical hit x1.5 more),
; ISOGRAISSE (Fire and Ice taken x0.5), then stage II's multipliers (AbilityDamageII).
AbilityDamage:
	ld a, [wDamage]
	ld hl, wDamage + 1
	or [hl]
	ret z
	call ModernRulesActive
	ret z
	ld hl, wBattleGXFlags2
	res BIT_BATTLE2_CRIT_TAKEN, [hl]
	call AbilityOfTurn
	ld d, a
	call AbilityOfFoe
	ld e, a
	cp ABILITY_ANGER_POINT
	jr nz, .noAnger
	ld a, [wCriticalHitOrOHKO]
	cp 1
	jr nz, .noAnger
	ld hl, wBattleGXFlags2 ; (the ability routines clobber hl)
	set BIT_BATTLE2_CRIT_TAKEN, [hl] ; COLERIQUE reacts after the hit (the critical text clears wCriticalHitOrOHKO)
.noAnger
	ld a, d
	and a
	jp z, .defender
; the pinch abilities
	ld hl, .pinch
.pinchRow
	ld a, [hli]
	and a
	jr z, .notPinch
	cp d
	ld a, [hli]
	jr nz, .pinchRow
	ld b, a
	ld a, [wMoveType]
	cp b
	jr nz, .notPinch
	call AbilityAtMostThird
	jr nc, .notPinch
	ld a, 3
	ld c, 2
	call HeldMulDamage
.notPinch
	ld a, d
	cp ABILITY_FLASH_FIRE
	jr nz, .notFlash
	ld a, [wMoveType]
	cp FIRE
	jr nz, .notFlash
	ldh a, [hWhoseTurn]
	inc a
	ld b, a
	ld a, [wBattleGXFlags]
	and b
	jr z, .notFlash
	ld a, 3
	ld c, 2
	call HeldMulDamage
.notFlash
	ld a, d
	cp ABILITY_GUTS
	jr nz, .notGuts
	ldh a, [hWhoseTurn]
	and a
	ld a, [wBattleMonStatus]
	jr z, .gutsStatus
	ld a, [wEnemyMonStatus]
.gutsStatus
	and a
	jr z, .notGuts
	ld b, a
	push bc
	push de
	call HeldMoveIsSpecial
	pop de
	pop bc
	jr c, .notGuts
	ld a, 3
	ld c, 2
	push bc
	call HeldMulDamage
	pop bc
	bit BRN, b
	jr z, .notGuts
	ld a, [wCriticalHitOrOHKO]
	and a
	jr nz, .notGuts ; a critical hit already reads the Attack of the party struct, without the burn
	ld a, 2
	ld c, 1
	call HeldMulDamage ; the halved Attack of the burn counts for nothing
.notGuts
	ld a, d
	cp ABILITY_ADAPTABILITY
	jr nz, .notAdaptability
	ld a, [wDamageMultipliers]
	bit BIT_STAB_DAMAGE, a
	jr z, .notAdaptability
	ld a, 4
	ld c, 3
	call HeldMulDamage ; 1.5 x 4/3 = 2
.notAdaptability
	ld a, d
	cp ABILITY_SNIPER
	jr nz, .defender
	ld a, [wCriticalHitOrOHKO]
	cp 1
	jr nz, .defender
	ld a, 3
	ld c, 2
	call HeldMulDamage
.defender
	call AbilityDamageII
	ld a, e
	cp ABILITY_THICK_FAT
	ret nz
	ld a, [wMoveType]
	cp FIRE
	jr z, .halve
	cp ICE
	ret nz
.halve
	ld a, 1
	ld c, 2
	jp HeldMulDamage

.pinch
	db ABILITY_OVERGROW, GRASS
	db ABILITY_BLAZE,    FIRE
	db ABILITY_TORRENT,  WATER
	db ABILITY_SWARM,    BUG
	db 0

; Carry = the HP of hWhoseTurn's Pokemon is 1/3 of its max HP or less. Keeps de.
AbilityAtMostThird:
	push de
	call HeldLoadHP
	ld hl, wHPBarOldHP + 1
	ld a, [wHPBarOldHP]
	ld e, a
	ld d, [hl] ; de = HP
	ld h, d
	ld l, e
	add hl, hl
	add hl, de ; hl = 3 * HP
	ld a, [wHPBarMaxHP]
	ld e, a
	ld a, [wHPBarMaxHP + 1]
	ld d, a
	ld a, e
	sub l
	ld a, d
	sbc h ; carry = 3 * HP > max
	ccf
	pop de
	ret

; ---------------------------------------------------------------- damage, stage II (B9.10)

; The multipliers of stage II, run from AbilityDamage. d = the attacker's ability, e = the defender's (the foe's, with BRISE
; MOULE applied); wDamage is the damage so far. Each rounds down, at least 1 (HeldMulDamage). Keeps de.
; Attacker: TECHNICIEN (power 1-60) x1.5, SANS LIMITE (a secondary effect) x1.3, AGITATION (physical) x1.5, POING DE FER
; (punch) x1.2, TEMERAIRE (recoil, crash) x1.2, RIVALITE (same gender x1.25, opposite x0.75), LENTITEINTEE (not very effective)
; x2, ANALYSTE (the foe has moved) x1.3, MEGA BLASTER (pulse) x1.5, GRIFFE DURE (contact) x1.3.
; Defender: PEAU SECHE (Fire) x1.25, FILTRE and SOLIDE ROC (super effective) x0.75, MULTIECAILLE (full HP) x0.5, ECAILLE SPE.
; (a physical hit on a statused holder) x2/3.
AbilityDamageII:
	push de
	ld a, d
	and a
	jp z, .foe
	cp ABILITY_TECHNICIAN
	jr z, .technician
	cp ABILITY_SHEER_FORCE
	jr z, .sheerForce
	cp ABILITY_HUSTLE
	jr z, .hustle
	cp ABILITY_HUGE_POWER
	jr z, .hugePower
	cp ABILITY_RECKLESS
	jr z, .reckless
	cp ABILITY_RIVALRY
	jp z, .rivalry
	cp ABILITY_TINTED_LENS
	jp z, .tinted
	cp ABILITY_ANALYTIC
	jp z, .analytic
	ld hl, .flagRows
.flagRow
	ld a, [hli]
	and a
	jp z, .foe
	cp d
	jr z, .flagFound
	inc hl
	inc hl
	inc hl
	jr .flagRow
.flagFound
	ld a, [hli]
	ld b, a ; the move flag the ability wants
	push hl
	call AbilityMoveId
	call AbilityMoveFlags
	pop hl
	and b
	jp z, .foe
	ld a, [hli]
	ld c, [hl]
	call HeldMulDamage
	jp .foe
.technician
	call AbilityMovePower
	and a
	jp z, .foe
	cp 61
	jp nc, .foe
	jr .threeHalves
.sheerForce
	call AbilityMovePower
	and a
	jp z, .foe
	call AbilityMoveEffect
	ld b, a
	call AbilitySecondaryEffect
	jp nc, .foe
	ld a, 13
	ld c, 10
	call HeldMulDamage ; x1.3: the effect itself is removed by AbilityEffectBlocked
	jp .foe
.hustle
	call HeldMoveIsSpecial
	jp c, .foe
.threeHalves
	ld a, 3
	ld c, 2
	call HeldMulDamage
	jp .foe
.hugePower
	call HeldMoveIsSpecial ; COLOFORCE: the Attack x2 (a physical move), as a damage factor like AGITATION's
	jp c, .foe
	ld a, 2
	ld c, 1
	call HeldMulDamage
	jp .foe
.reckless
	call AbilityMoveEffect
	cp JUMP_KICK_EFFECT
	jr z, .sixFifths
	cp RECOIL_EFFECT
	jp nz, .foe
	call AbilityMoveId
	cp STRUGGLE
	jp z, .foe
.sixFifths
	ld a, 6
	ld c, 5
	call HeldMulDamage
	jp .foe
.tinted
	call AbilityEffectiveness
	cp EFFECTIVE
	jp nc, .foe
	ld a, 2
	ld c, 1
	call HeldMulDamage
	jp .foe
.analytic
	ld a, [wBattleGXFlags2]
	ld b, a
	ldh a, [hWhoseTurn]
	and a
	jr nz, .analyticEnemy
	bit BIT_BATTLE2_MOVED_ENEMY, b
	jr .analyticTest
.analyticEnemy
	bit BIT_BATTLE2_MOVED_PLAYER, b
.analyticTest
	jp z, .foe
	ld a, 13
	ld c, 10
	call HeldMulDamage
	jp .foe
.rivalry
; the two genders (GetBattleMonGender: carry genderless, z female); the same: x5/4, opposite: x3/4
	ldh a, [hWhoseTurn]
	ld e, a
	callfar GetBattleMonGender
	jr c, .foe
	push af
	ldh a, [hWhoseTurn]
	xor 1
	ld e, a
	callfar GetBattleMonGender
	jr c, .rivalryNone
	push af
	pop hl ; l = the foe's flags
	pop bc ; c = the user's flags
	ld a, c
	xor l
	and %10000000 ; the z bit
	ld a, 5
	ld c, 4
	jr z, .rivalryApply
	ld a, 3
.rivalryApply
	call HeldMulDamage
	jr .foe
.rivalryNone
	pop af
.foe
	pop de ; (the genders wrote e: the saved de is the abilities again)
	push de
	ld a, e
	and a
	jp z, .end
	cp ABILITY_DRY_SKIN
	jr z, .drySkin
	cp ABILITY_FILTER
	jr z, .filter
	cp ABILITY_SOLID_ROCK
	jr z, .filter
	cp ABILITY_MULTISCALE
	jr z, .multiscale
	cp ABILITY_MARVEL_SCALE
	jr nz, .end
; ECAILLE SPE.: Defense x1.5 for a physical hit while statused
	ldh a, [hWhoseTurn]
	and a
	ld a, [wEnemyMonStatus]
	jr z, .gotStatus
	ld a, [wBattleMonStatus]
.gotStatus
	and a
	jr z, .end
	call HeldMoveIsSpecial
	jr c, .end
	ld a, 2
	ld c, 3
	call HeldMulDamage
	jr .end
.drySkin
	ld a, [wMoveType]
	cp FIRE
	jr nz, .end
	ld a, 5
	ld c, 4
	call HeldMulDamage
	jr .end
.filter
	call AbilityEffectiveness
	cp EFFECTIVE + 1
	jr c, .end
	ld a, 3
	ld c, 4
	call HeldMulDamage
	jr .end
.multiscale
	ldh a, [hWhoseTurn]
	and a
	ld hl, wEnemyMonHP
	ld de, wEnemyMonMaxHP
	jr z, .gotHP
	ld hl, wBattleMonHP
	ld de, wBattleMonMaxHP
.gotHP
	ld a, [de]
	cp [hl]
	jr nz, .end
	inc de
	inc hl
	ld a, [de]
	cp [hl]
	jr nz, .end ; not at full HP
	ld a, 1
	ld c, 2
	call HeldMulDamage
.end
	pop de
	ret

.flagRows ; ability, move flag, numerator, denominator
	db ABILITY_IRON_FIST,     MOVEFLAG_PUNCH,   6, 5
	db ABILITY_MEGA_LAUNCHER, MOVEFLAG_PULSE,   3, 2
	db ABILITY_TOUGH_CLAWS,   MOVEFLAG_CONTACT, 13, 10
	db 0

; a = the type effectiveness of hWhoseTurn's move on its target (EFFECTIVE = neutral, 20 super effective, 5 not very), the
; chart of the AI with every matching pair applied; the damage is not 0 when it is called, so no immunity. Keeps de.
AbilityEffectiveness:
	push de
	ldh a, [hWhoseTurn]
	and a
	ld hl, wEnemyMonType
	jr z, .gotTypes
	ld hl, wBattleMonType
.gotTypes
	ld a, [hli]
	ld [wBuffer + 1], a
	ld a, [hl]
	ld [wBuffer + 2], a
	ld a, [wMoveType]
	ld d, a
	callfar CalcTypeEffectivenessFar ; (keeps de) it writes wTypeEffectiveness, which is wMoveType: give the type back
	ld a, [wTypeEffectiveness]
	push af
	ld a, d
	ld [wMoveType], a
	pop af
	pop de
	ret

; b = an effect. Carry = it is a secondary effect of a damaging move (the list ECRAN POUDRE stops). Keeps bc, de.
AbilitySecondaryEffect:
	ld hl, AbilityShieldDustEffects
.row
	ld a, [hli]
	cp -1
	jr z, .no
	cp b
	jr nz, .row
	scf
	ret
.no
	and a
	ret

; e = an ability. Carry = it makes the move of hWhoseTurn fail through a flag of the move: ANTI-BRUIT (sound), ENVELOCAPE
; (powder). Keeps bc, de.
AbilityFlagImmunity:
	push de
	ld hl, .rows
.row
	ld a, [hli]
	and a
	jr z, .no
	cp e
	ld a, [hli]
	jr nz, .row
	ld d, a ; the flag
	push de
	call AbilityMoveId
	call AbilityMoveFlags
	pop de
	and d
	jr z, .no
	pop de
	scf
	ret
.no
	pop de
	and a
	ret
.rows
	db ABILITY_SOUNDPROOF, MOVEFLAG_SOUND
	db ABILITY_OVERCOAT,   MOVEFLAG_POWDER
	db 0

; ---------------------------------------------------------------- after a hit: contact, CORPS MAUDIT, PHOBIQUE, PUANTEUR

; The hit was applied (hWhoseTurn = the attacker, wDamage is not 0): the defender's reaction, then PUANTEUR.
AbilityAfterDamage:
	ld a, [wDamage]
	ld hl, wDamage + 1
	or [hl]
	ret z
	call ModernRulesActive
	ret z
	ldh a, [hWhoseTurn]
	xor 1
	call AbilitySideAlive
	jp z, AbilityFainted ; the defender fainted: only the attacker's IMPUDENCE and the holder's BOOM FINAL act
	ld hl, wPlayerBattleStatus2
	ldh a, [hWhoseTurn]
	and a
	jr nz, .gotDefender
	ld hl, wEnemyBattleStatus2
.gotDefender
	bit HAS_SUBSTITUTE_UP, [hl]
	ret nz ; the substitute took the hit: nothing reacts (a broken one lets the hit through)
; PUANTEUR: the attacker's damaging move can make the defender flinch; TOXITOUCHE poisons it
	call AbilityOfTurn
	cp ABILITY_POISON_TOUCH
	jp z, .poisonTouch
	cp ABILITY_STENCH
	jr nz, .reaction
	call AbilityOfFoe
	cp ABILITY_INNER_FOCUS
	jr z, .reaction
	cp ABILITY_SHIELD_DUST
	jr z, .reaction
	call AbilityMoveEffect
	cp FLINCH_SIDE_EFFECT1
	jr z, .reaction
	cp FLINCH_SIDE_EFFECT2
	jr z, .reaction
	gxhook HOOK_BATTLE_RANDOM
	cp ABILITY_STENCH_RATE
	jr nc, .reaction
	ldh a, [hWhoseTurn]
	and a
	ld hl, wEnemyBattleStatus1
	jr z, .flinch
	ld hl, wPlayerBattleStatus1
.flinch
	set FLINCHED, [hl]
	inc hl
	res NEEDS_TO_RECHARGE, [hl] ; wPlayerBattleStatus2: as ClearHyperBeam
.reaction
	call AbilityOfFoe
	and a
	ret z
	ld d, a ; d = the defender's ability
	ld hl, .contact
.contactRow
	ld a, [hli]
	and a
	jr z, .others
	cp d
	ld a, [hli]
	jr nz, .contactRow
	ld e, a ; e = its status (0: POSE SPORE picks one)
	push de
	call AbilityMoveId
	call AbilityMoveFlags
	pop de
	bit 0, a ; MOVEFLAG_CONTACT
	ret z
	gxhook HOOK_BATTLE_RANDOM
	cp ABILITY_CONTACT_RATE
	ret nc
	ld a, e
	and a
	jr nz, .gotStatus
; POSE SPORE: poison, paralysis or sleep, 1/3 each
	gxhook HOOK_BATTLE_RANDOM
	ld e, 1 << PSN
	cp 85
	jr c, .gotStatus
	ld e, 1 << PAR
	cp 170
	jr c, .gotStatus
	ld e, SLP_MASK
.gotStatus
	push de
	ldh a, [hWhoseTurn]
	ld d, a
	call AbilityCanInflict ; the attacker (the side of hWhoseTurn) gets it
	pop de
	ret nc
	push de
	ld a, d
	call AbilityAnnounceFor_Defender
	pop de
	ldh a, [hWhoseTurn]
	ld d, a
	ld b, 1
	jp AbilityInflict
.others
	ld a, d
	cp ABILITY_CURSED_BODY
	jp z, .cursed
	cp ABILITY_JUSTIFIED
	jp z, .justified
	cp ABILITY_ANGER_POINT
	jp z, .angerPoint
	cp ABILITY_WEAK_ARMOR
	jp z, .weakArmor
	cp ABILITY_PICKPOCKET
	jp z, AbilityPickpocket ; Lot 13c
	cp ABILITY_RATTLED
	ret nz
	call AbilityMoveType ; (wMoveType is a scratch byte by now)
	cp BUG
	jr z, .rattled
	cp GHOST
	jr z, .rattled
	cp DARK
	ret nz
.rattled
	ld a, ABILITY_RATTLED
	call AbilityAnnounceFor_Defender
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a
	ld b, MOD_SPEED
	ld c, 1
	ld e, 0
	jp AbilityChangeStat
.cursed
	gxhook HOOK_BATTLE_RANDOM
	cp ABILITY_CONTACT_RATE
	ret nc
	call AbilityMoveId
	cp STRUGGLE
	ret z
	ldh a, [hWhoseTurn]
	and a
	ld hl, wPlayerDisabledMove
	ld de, wPlayerMoveListIndex
	jr z, .gotDisable
	ld hl, wEnemyDisabledMove
	ld de, wEnemyMoveListIndex
.gotDisable
	ld a, [hl]
	and a
	ret nz ; a move is already disabled
	ld a, [de]
	inc a
	swap a
	or ABILITY_DISABLE_TURNS
	ld [hl], a
	ld hl, wPlayerDisabledMoveNumber ; move-lo ok (the disabled number's high bit is written below from GetTurnMoveNumHi)
	ldh a, [hWhoseTurn]
	and a
	jr z, .gotNumber
	inc hl ; wEnemyDisabledMoveNumber
.gotNumber
	push hl
	call AbilityMoveOfTurn
	ld e, [hl]
	call GetTurnMoveNumHi ; GX 11.5: the disabled move is the low byte and the high bit of the move in use
	ld d, a
	pop hl
	ld [hl], e
	ldh a, [hWhoseTurn]
	and a
	ld hl, wPlayerDisabledMoveHi
	jr z, .gotDisabledHi
	ld hl, wEnemyDisabledMoveHi
.gotDisabledHi
	ld [hl], d
	ld a, ABILITY_CURSED_BODY
	call AbilityAnnounceFor_Defender
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a
	ld hl, AbilityDisabledText
	jp AbilityPrintFor
.justified
; COEUR NOBLE: a Dark hit gives Attack +1
	call AbilityMoveType ; (wMoveType is a scratch byte by now)
	cp DARK
	ret nz
	ld c, 1
	jr .raiseAttack
.angerPoint
; COLERIQUE: a critical hit (noted by AbilityDamage) gives Attack +6, to the maximum
	ld hl, wBattleGXFlags2
	bit BIT_BATTLE2_CRIT_TAKEN, [hl]
	ret z
	res BIT_BATTLE2_CRIT_TAKEN, [hl]
	ld c, MAX_STAT_LEVEL
.raiseAttack
	push bc
	ld a, d
	call AbilityAnnounceFor_Defender
	pop bc
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a
	ld b, MOD_ATTACK
	ld e, 0
	jp AbilityChangeStat
.weakArmor
; ARMUROUILLEE: a physical hit gives Defense -1 and Speed +2
	call HeldMoveIsSpecial
	ret c
	ld a, ABILITY_WEAK_ARMOR
	call AbilityAnnounceFor_Defender
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a
	ld b, MOD_DEFENSE
	ld c, 1
	ld e, 1
	call AbilityChangeStat
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a
	ld b, MOD_SPEED
	ld c, 2
	ld e, 0
	jp AbilityChangeStat
.poisonTouch
; TOXITOUCHE: a contact move of the holder poisons the foe 30 % of the time (ECRAN POUDRE stops it, and the foe's own
; immunities), then the defender's reaction goes on
	call AbilityMoveId
	call AbilityMoveFlags
	bit 0, a ; MOVEFLAG_CONTACT
	jp z, .reaction
	call AbilityOfFoe
	cp ABILITY_SHIELD_DUST
	jp z, .reaction
	gxhook HOOK_BATTLE_RANDOM
	cp ABILITY_CONTACT_RATE
	jp nc, .reaction
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a
	ld e, 1 << PSN
	call AbilityCanInflict
	jp nc, .reaction
	ld a, ABILITY_POISON_TOUCH
	call AbilityAnnounce
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a
	ld e, 1 << PSN
	ld b, 1
	call AbilityInflict
	jp .reaction

.contact ; ability, status
	db ABILITY_STATIC,       1 << PAR
	db ABILITY_POISON_POINT, 1 << PSN
	db ABILITY_FLAME_BODY,   1 << BRN
	db ABILITY_EFFECT_SPORE, 0
	db 0

; The hit knocked the defender out (hWhoseTurn = the attacker): IMPUDENCE gives the attacker Attack +1, BOOM FINAL costs a
; contact attacker 1/4 of its max HP (not with MOITEUR on the field). Clobbers all.
AbilityFainted:
	ldh a, [hWhoseTurn]
	call AbilitySideAlive
	ret z
	call AbilityOfTurn
	cp ABILITY_MOXIE
	jr z, .moxie
	call AbilityOfFoe
	cp ABILITY_AFTERMATH
	ret nz
	call AbilityMoveId
	call AbilityMoveFlags
	bit 0, a ; MOVEFLAG_CONTACT
	ret z
	ld a, [wPlayerAbility]
	cp ABILITY_DAMP
	ret z
	ld a, [wEnemyAbility]
	cp ABILITY_DAMP
	ret z
	call AbilityOfTurn
	cp ABILITY_MAGIC_GUARD ; no indirect damage for the attacker
	ret z
	ld a, ABILITY_AFTERMATH
	call AbilityAnnounceFor_Defender
	ld a, 4
	call HeldMaxHPDivided
	call HeldHurt
	ld hl, AbilityAftermathText
	jp PrintText
.moxie
	ld a, ABILITY_MOXIE
	call AbilityAnnounce
	ldh a, [hWhoseTurn]
	ld d, a
	ld b, MOD_ATTACK
	ld c, 1
	ld e, 0
	jp AbilityChangeStat

; a = an ability of the side that is not hWhoseTurn (the defender): "TALENT de / <DEFENDER>!". Clobbers all.
AbilityAnnounceFor_Defender:
	ld e, a
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a
	ld a, e
	jp AbilityAnnounceSide

; ---------------------------------------------------------------- end of the turn: MUE, RECOLTE

; HandlePoisonBurnLeechSeed is done for hWhoseTurn's Pokemon, after the items' end of turn.
AbilityEndTurn:
	call ModernRulesActive
	ret z
	ldh a, [hWhoseTurn]
	call AbilitySideAlive
	ret z
	call AbilityOfTurn
	cp ABILITY_SHED_SKIN
	jr z, .shedSkin
	cp ABILITY_HARVEST
	jp nz, AbilityEndTurnV ; Lot 13c: TURBO, LUNATIQUE, RUMINANT
; RECOLTE: the berry eaten comes back, 1 time in 2, when the Pokemon holds nothing
	call HeldItemOfTurn
	and a
	ret nz
	call AbilityBerryEaten
	ret z
	push af
	gxhook HOOK_BATTLE_RANDOM
	cp ABILITY_HARVEST_RATE
	jr c, .harvest
	pop af
	ret
.harvest
	pop af
	call AbilityGiveBack
	ldh a, [hWhoseTurn]
	ld d, a
	ld a, ABILITY_HARVEST
	call AbilityAnnounceSide
	ldh a, [hWhoseTurn]
	ld d, a
	ld hl, AbilityHarvestText
	jp AbilityPrintFor
.shedSkin
	ldh a, [hWhoseTurn]
	and a
	ld a, [wBattleMonStatus]
	jr z, .haveStatus
	ld a, [wEnemyMonStatus]
.haveStatus
	and a
	ret z
	gxhook HOOK_BATTLE_RANDOM
	cp ABILITY_SHED_SKIN_RATE
	ret nc
	ldh a, [hWhoseTurn]
	ld d, a
	ld a, ABILITY_SHED_SKIN
	call AbilityAnnounceSide
	ldh a, [hWhoseTurn]
	ld d, a
	push de
	call AbilityCureStatus
	pop de
	ld hl, AbilityShedSkinText
	jp AbilityPrintFor

; Returns a = the berry hWhoseTurn's Pokemon ate (the item number), z if none. Keeps de.
AbilityBerryEaten:
	ld a, [wBattleGXFlags2]
	ld b, a
	ldh a, [hWhoseTurn]
	and a
	ld a, b
	jr z, .mask
	srl a
	srl a
.mask
	and %11
	ret z
	dec a
	ld hl, .berries
	add l
	ld l, a
	jr nc, .read
	inc h
.read
	ld a, [hl]
	and a ; nz
	ret
.berries
	db BERRY, GOLD_BERRY, MIRACLEBERRY

; a = the item hWhoseTurn's Pokemon gets back (RECOLTE): the cache, the struct, and the record is cleared.
AbilityGiveBack:
	push af
	ldh a, [hWhoseTurn]
	and a
	jr nz, .enemy
	pop af
	ld [wBattleMonItem], a
	ld hl, wPartyMon1Item
	ld a, [wPlayerMonNumber]
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld a, [wBattleMonItem]
	ld [hl], a
	ld hl, wBattleGXFlags2
	res 0, [hl]
	res 1, [hl]
	ld hl, wBattleGXFlags
	res BIT_BATTLE_UNBURDEN_PLAYER, [hl] ; DELESTAGE ends with the item back
	ret
.enemy
	pop af
	ld [wEnemyMonItem], a
	ld hl, wBattleGXFlags2
	res BATTLE_BERRY_SHIFT_ENEMY, [hl]
	res BATTLE_BERRY_SHIFT_ENEMY + 1, [hl]
	ld hl, wBattleGXFlags
	res BIT_BATTLE_UNBURDEN_ENEMY, [hl]
	ld a, [wIsInBattle]
	cp TRAINER_BATTLE
	ret nz
	ld hl, wEnemyMon1Item
	ld a, [wEnemyMonPartyPos]
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld a, [wEnemyMonItem]
	ld [hl], a
	ret

; HeldEatItem calls it before the item goes: DELESTAGE notes it, the berry is kept for RECOLTE. hWhoseTurn's Pokemon.
AbilityRecordBerry:
	ld hl, wBattleGXFlags
	ldh a, [hWhoseTurn]
	and a
	jr nz, .unburdenEnemy
	set BIT_BATTLE_UNBURDEN_PLAYER, [hl]
	jr .noted
.unburdenEnemy
	set BIT_BATTLE_UNBURDEN_ENEMY, [hl]
.noted
	call HeldItemOfTurn
	ld b, 1
	cp BERRY
	jr z, .record
	inc b
	cp GOLD_BERRY
	jr z, .record
	inc b
	cp MIRACLEBERRY
	ret nz
.record
	ldh a, [hWhoseTurn]
	and a
	ld a, b
	jr z, .gotValue
	sla a
	sla a
.gotValue
	ld b, a
	ldh a, [hWhoseTurn]
	and a
	ld a, %11
	jr z, .gotMask
	ld a, %11 << BATTLE_BERRY_SHIFT_ENEMY
.gotMask
	cpl
	ld c, a
	ld a, [wBattleGXFlags2]
	and c
	or b
	ld [wBattleGXFlags2], a
	jp AbilityCudChewAte ; Lot 13c: RUMINANT notes that the berry was eaten

; ---------------------------------------------------------------- survive: FERMETE

; b = the side that is hit, wDamage = the damage. At full HP, a hit that would faint leaves 1 HP. Returns carry if it did.
; Keeps b.
AbilitySturdy:
	call ModernRulesActive
	jr nz, .on
	and a
	ret
.on
	ldh a, [hWhoseTurn]
	xor 1
	cp b
	jr nz, .own
	call AbilityOfFoe ; the attacker's BRISE MOULE ignores it
	jr .gotAbility
.own
	ld a, b
	call AbilityOfSide
.gotAbility
	cp ABILITY_STURDY
	jr z, .sturdy
	and a
	ret
.sturdy
	ld a, b
	and a
	ld hl, wBattleMonHP
	ld de, wBattleMonMaxHP
	jr z, .gotHP
	ld hl, wEnemyMonHP
	ld de, wEnemyMonMaxHP
.gotHP
	ld a, [de]
	cp [hl]
	jr nz, .no
	inc de
	inc hl
	ld a, [de]
	cp [hl]
	jr nz, .no ; not at full HP
	ld a, [wDamage + 1]
	sub [hl]
	dec hl
	ld a, [wDamage]
	sbc [hl]
	jr c, .no ; the hit leaves it standing
; the damage is HP - 1
	ld a, [hli]
	ld d, a
	ld e, [hl]
	dec de
	ld a, d
	ld [wDamage], a
	ld a, e
	ld [wDamage + 1], a
	push bc
	ld d, b
	ld a, ABILITY_STURDY
	call AbilityAnnounceSide
	pop bc
	push bc
	ld d, b
	ld hl, AbilityHeldOnText
	call AbilityPrintFor
	pop bc
	scf
	ret
.no
	and a
	ret

; ---------------------------------------------------------------- leaving: MEDIC NATURE, REGE-FORCE, the traps

AbilityWithdrawPlayer_:
	xor a

; a = a side whose Pokemon leaves (voluntary switch): MEDIC NATURE cures its status, REGE-FORCE heals 1/3 of its max HP,
; in its party struct. Clobbers all.
AbilityWithdraw:
	ld d, a
	call AbilityOfSide
	cp ABILITY_NATURAL_CURE
	jr z, .cure
	cp ABILITY_REGENERATOR
	ret nz
	push de ; d = the side
	ldh a, [hWhoseTurn]
	push af
	ld a, d
	ldh [hWhoseTurn], a
	ld a, 3
	call HeldMaxHPDivided ; bc = max HP / 3
	pop af
	ldh [hWhoseTurn], a
	ld a, [wHPBarOldHP]
	ld e, a
	ld a, [wHPBarOldHP + 1]
	ld h, a
	ld l, e
	or e
	jr z, .fainted
	add hl, bc ; hl = HP + 1/3
	ld a, [wHPBarMaxHP]
	ld e, a
	ld a, [wHPBarMaxHP + 1]
	ld d, a
	ld a, e
	sub l
	ld a, d
	sbc h
	jr nc, .capped
	ld h, d
	ld l, e
.capped
	pop de
	push hl
	call AbilityPartyStruct
	inc hl ; MON_HP
	pop bc
	ld a, b
	ld [hli], a
	ld [hl], c
	ret
.fainted
	pop de
	ret
.cure
	push de
	call AbilityPartyStruct
	ld de, MON_STATUS
	add hl, de
	xor a
	ld [hl], a
	pop de
	ld hl, wBattleMonStatus
	ld a, d
	and a
	jr z, .clearBattle
	ld hl, wEnemyMonStatus
.clearBattle
	xor a
	ld [hl], a
	ret

; d = a side. Returns hl = the party struct of its active Pokemon. Keeps d.
AbilityPartyStruct:
	ld a, d
	and a
	ld hl, wPartyMon1
	ld a, [wPlayerMonNumber]
	jr z, .go
	ld hl, wEnemyMon1
	ld a, [wEnemyMonPartyPos]
.go
	ld bc, PARTYMON_STRUCT_LENGTH
	jp AddNTimes

; AI side: the enemy leaves. Carry = a trap holds it (no text: the AI would repeat it every turn), else its withdraw
; effects happen. Keeps all but a.
AbilityWithdrawEnemy::
	call ModernRulesActive
	jr nz, .on
	and a
	ret
.on
	push bc
	push de
	push hl
	ld a, 1
	call AbilityTrappedBy
	and a
	jr nz, .trapped
	ld a, 1
	call AbilityWithdraw
	pop hl
	pop de
	pop bc
	and a
	ret
.trapped
	pop hl
	pop de
	pop bc
	scf
	ret

; a = a side that would leave. Returns a = the ability of its foe that traps it (PIEGE SABLE on a grounded Pokemon,
; MAGNEPIEGE on a Steel one, MARQUE OMBRE on anything), 0 if none. Keeps bc, de.
AbilityTrappedBy:
	push bc
	push de
	ld e, a
	xor 1
	call AbilityOfSide
	ld d, a ; d = the trapper's ability
	cp ABILITY_ARENA_TRAP
	jr z, .arena
	cp ABILITY_SHADOW_TAG
	jr z, .shadow
	cp ABILITY_MAGNET_PULL
	jr nz, .none
	ld b, STEEL
	ld a, e
	call AbilityHasType
	jr c, .trapped
	jr .none
.shadow
; MARQUE OMBRE traps everything but another holder of it (Gen 3-5)
	ld a, e
	call AbilityOfSide
	cp ABILITY_SHADOW_TAG
	jr z, .none
	jr .trapped
.arena
	ld b, FLYING
	ld a, e
	call AbilityHasType
	jr c, .none
	ld a, e
	call AbilityOfSide
	cp ABILITY_LEVITATE
	jr z, .none
.trapped
	ld a, d
	pop de
	pop bc
	ret
.none
	xor a
	pop de
	pop bc
	ret

; TryRunningFromBattle (wild, after the Smoke Ball): a = 0 nothing, 1 the player's Pokemon escapes (FUITE, even
; trapped), 2 it is trapped (the trapper is announced; the Battle Core says "Fuite impossible!" and the turn is not lost,
; as in Gen 3). Keeps hl, de.
AbilityEscape::
	call ModernRulesActive
	jr nz, .on
	xor a
	ret
.on
	push bc
	push de
	push hl
	xor a
	call AbilityOfSide
	cp ABILITY_RUN_AWAY
	ld a, 1
	jr z, .done
	xor a
	call AbilityTrappedBy
	and a
	jr z, .done
	ld d, 1
	call AbilityAnnounceSide
	ld a, 2
.done
	pop hl
	pop de
	pop bc
	ret

; SwitchPlayerMon: carry = the player's Pokemon is trapped (the text says it). Keeps all but a.
AbilityTrap::
	call ModernRulesActive
	jr nz, .on
	and a
	ret
.on
	push bc
	push de
	push hl
	xor a
	call AbilityTrappedBy
	and a
	jr z, .free
	ld d, 1
	call AbilityAnnounceSide
	ld d, 0
	ld hl, AbilityTrappedText
	call AbilityPrintFor
	pop hl
	pop de
	pop bc
	scf
	ret
.free
	pop hl
	pop de
	pop bc
	and a
	ret

; PRESSION: the player's move costs the foe's PP one more (a move that cost none, or that has no PP left, does not).
AbilityPressure_:
	ld a, 1
	call AbilityOfSide
	cp ABILITY_PRESSURE
	ret nz
	ld a, [wPlayerMoveNum] ; move-lo ok (compared with STRUGGLE)
	cp STRUGGLE
	ret z
	ld hl, wPlayerBattleStatus1
	ld a, [hli]
	and (1 << STORING_ENERGY) | (1 << THRASHING_ABOUT) | (1 << ATTACKING_MULTIPLE_TIMES)
	ret nz
	bit USING_RAGE, [hl]
	ret nz
	ld a, [wPlayerMoveListIndex]
	ld c, a
	ld b, 0
	ld hl, wBattleMonPP
	add hl, bc
	ld a, [hl]
	and PP_MASK
	ret z
	dec [hl]
	ld a, [wPlayerBattleStatus3]
	bit TRANSFORMED, a
	ret nz
	ld hl, wPartyMon1PP
	ld a, [wPlayerMonNumber]
	push bc
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	pop bc
	add hl, bc
	dec [hl]
	ret

; ---------------------------------------------------------------- the move loader: PEAU FEERIQUE

; Every move loaded is one the side has used this turn (ANALYSTE reads it), and COLERIQUE's note of a critical hit is
; forgotten. A damaging Normal move becomes Fairy (PEAU FEERIQUE) or Flying (PEAU CELESTE), with 6/5 of its power (at
; least +1, 255 at most).
AbilityMoveLoad_:
	ld hl, wBattleGXFlags2
	res BIT_BATTLE2_CRIT_TAKEN, [hl]
	ldh a, [hWhoseTurn]
	and a
	jr nz, .enemyMoved
	set BIT_BATTLE2_MOVED_PLAYER, [hl]
	jr .skin
.enemyMoved
	set BIT_BATTLE2_MOVED_ENEMY, [hl]
.skin
	call AbilityOfTurn
	ld d, FAIRY
	cp ABILITY_PIXILATE
	jr z, .typed
	ld d, FLYING
	cp ABILITY_AERILATE
	ret nz
.typed
	call AbilityMoveOfTurn
	inc hl
	inc hl
	ld a, [hl] ; the power
	and a
	ret z
	ld b, a
	inc hl
	ld a, [hl]
	and a ; NORMAL
	ret nz
	ld [hl], d
	dec hl
	ld c, 0 ; c = power / 5
	ld a, b
.divide
	sub 5
	jr c, .divided
	inc c
	jr .divide
.divided
	ld a, c
	and a
	jr nz, .add
	inc a
.add
	add b
	jr nc, .store
	ld a, $ff
.store
	ld [hl], a
	ret

; ---------------------------------------------------------------- the trainer AI

; Carry = the move the enemy is about to rate (wEnemyMove*) is useless against the player's ability: a sound move against
; ANTI-BRUIT, a status move whose effect the ability stops (AbilityEffectRules: INSOMNIA, VACCIN, ECHAUFFEMENT...), or a
; damaging move of a type the ability absorbs or is immune to. Keeps all but a.
AbilityAI::
	call ModernRulesActive
	jr nz, .on
	and a
	ret
.on
	push bc
	push de
	push hl
	call AbilityAI_
	pop hl
	pop de
	pop bc
	ret

AbilityAI_:
	ldh a, [hWhoseTurn]
	ld b, a
	ld a, 1
	ldh [hWhoseTurn], a ; the move is the enemy's (AbilityOfFoe and AbilityFlagImmunity read it)
	push bc
	call .check
	pop bc
	ld a, b
	ldh [hWhoseTurn], a ; (no flag touched)
	ret
.check
	call AbilityOfFoe ; the player's ability, a breaker of the AI's side ignored
	and a
	jr z, .no
	ld b, a ; b = the player's ability
	ld e, a
	call AbilityFlagImmunity ; ANTI-BRUIT, ENVELOPE (flag of the move)
	jr c, .yes
	ld a, [wEnemyMovePower]
	and a
	jr z, .status
	ld a, b
	cp ABILITY_STURDY
	jr nz, .rows
	ld a, [wEnemyMoveEffect]
	cp OHKO_EFFECT
	jr z, .yes
.rows
	ld hl, AbilityTypeImmunities
	ld a, [wEnemyMoveType]
	ld c, a
.row
	ld a, [hli]
	and a
	jr z, .no
	cp b
	jr nz, .skip
	ld a, [hl]
	cp c
	jr z, .yes
.skip
	inc hl
	inc hl
	jr .row
.status
	ld a, [wEnemyMoveEffect]
	ld c, a
	ld hl, AbilityEffectRules
.rule
	ld a, [hli]
	cp -1
	jr z, .no
	cp c
	jr z, .ruleFound
	inc hl
	inc hl
	inc hl
	jr .rule
.ruleFound
	ld a, [hli]
	cp b
	jr z, .yes
	ld a, [hli]
	cp b
	jr z, .yes
	ld a, [hl]
	cp b
	jr z, .yes
.no
	and a
	ret
.yes
	scf
	ret

; ---------------------------------------------------------------- the effects of a move: JumpMoveEffect

; The effects an ability of the target stops: effect, then up to 3 abilities.
AbilityEffectRules:
	db SLEEP_EFFECT,           ABILITY_INSOMNIA,    ABILITY_VITAL_SPIRIT, 0
	db POISON_EFFECT,          ABILITY_IMMUNITY,    0, 0
	db POISON_SIDE_EFFECT1,    ABILITY_IMMUNITY,    0, 0
	db POISON_SIDE_EFFECT2,    ABILITY_IMMUNITY,    0, 0
	db BURN_SIDE_EFFECT1,      ABILITY_WATER_VEIL,  0, 0
	db BURN_SIDE_EFFECT2,      ABILITY_WATER_VEIL,  0, 0
	db PARALYZE_EFFECT,        ABILITY_LIMBER,      0, 0
	db PARALYZE_SIDE_EFFECT1,  ABILITY_LIMBER,      0, 0
	db PARALYZE_SIDE_EFFECT2,  ABILITY_LIMBER,      0, 0
	db CONFUSION_EFFECT,       ABILITY_OWN_TEMPO,   0, 0
	db CONFUSION_SIDE_EFFECT,  ABILITY_OWN_TEMPO,   0, 0
	db PARALYZE_100_EFFECT,    ABILITY_LIMBER,      0, 0 ; Lot 13c: the effects of the new moves (13c review minor 5)
	db CONFUSION_100_EFFECT,   ABILITY_OWN_TEMPO,   0, 0
	db SWAGGER_EFFECT,         ABILITY_OWN_TEMPO,   0, 0
	db SNORE_EFFECT,           ABILITY_INNER_FOCUS, 0, 0
	db MUD_SLAP_EFFECT,        ABILITY_CLEAR_BODY,  ABILITY_KEEN_EYE, ABILITY_ILLUMINATE
	db OCTAZOOKA_EFFECT,       ABILITY_CLEAR_BODY,  ABILITY_KEEN_EYE, ABILITY_ILLUMINATE
	db FLINCH_SIDE_EFFECT1,    ABILITY_INNER_FOCUS, 0, 0
	db FLINCH_SIDE_EFFECT2,    ABILITY_INNER_FOCUS, 0, 0
	db ATTACK_DOWN1_EFFECT,    ABILITY_CLEAR_BODY,  ABILITY_HYPER_CUTTER, 0
	db ATTACK_DOWN2_EFFECT,    ABILITY_CLEAR_BODY,  ABILITY_HYPER_CUTTER, 0
	db ATTACK_DOWN_SIDE_EFFECT, ABILITY_CLEAR_BODY, ABILITY_HYPER_CUTTER, 0
	db DEFENSE_DOWN1_EFFECT,   ABILITY_CLEAR_BODY, ABILITY_BIG_PECKS, 0
	db DEFENSE_DOWN2_EFFECT,   ABILITY_CLEAR_BODY, ABILITY_BIG_PECKS, 0
	db DEFENSE_DOWN_SIDE_EFFECT, ABILITY_CLEAR_BODY, ABILITY_BIG_PECKS, 0
	db SPEED_DOWN1_EFFECT,     ABILITY_CLEAR_BODY,  0, 0
	db SPEED_DOWN2_EFFECT,     ABILITY_CLEAR_BODY,  0, 0
	db SPEED_DOWN_SIDE_EFFECT, ABILITY_CLEAR_BODY,  0, 0
	db SPECIAL_DOWN1_EFFECT,   ABILITY_CLEAR_BODY,  0, 0
	db SPECIAL_DOWN2_EFFECT,   ABILITY_CLEAR_BODY,  0, 0
	db SPECIAL_DOWN_SIDE_EFFECT, ABILITY_CLEAR_BODY, 0, 0
	db ACCURACY_DOWN1_EFFECT,  ABILITY_CLEAR_BODY,  ABILITY_KEEN_EYE, ABILITY_ILLUMINATE
	db ACCURACY_DOWN2_EFFECT,  ABILITY_CLEAR_BODY,  ABILITY_KEEN_EYE, ABILITY_ILLUMINATE
	db EVASION_DOWN1_EFFECT,   ABILITY_CLEAR_BODY,  0, 0
	db EVASION_DOWN2_EFFECT,   ABILITY_CLEAR_BODY,  0, 0
	db -1

; The effects ECRAN POUDRE stops when they come with a damaging move (the secondary effects).
AbilityShieldDustEffects:
	db POISON_SIDE_EFFECT1, POISON_SIDE_EFFECT2, BURN_SIDE_EFFECT1, BURN_SIDE_EFFECT2
	db FREEZE_SIDE_EFFECT1, FREEZE_SIDE_EFFECT2, PARALYZE_SIDE_EFFECT1, PARALYZE_SIDE_EFFECT2
	db FLINCH_SIDE_EFFECT1, FLINCH_SIDE_EFFECT2, CONFUSION_SIDE_EFFECT
	db PARALYZE_100_EFFECT, CONFUSION_100_EFFECT, SNORE_EFFECT, MUD_SLAP_EFFECT, OCTAZOOKA_EFFECT ; Lot 13c
	db ATTACK_DOWN_SIDE_EFFECT, DEFENSE_DOWN_SIDE_EFFECT, SPEED_DOWN_SIDE_EFFECT, SPECIAL_DOWN_SIDE_EFFECT
	db -1

; JumpMoveEffect, before the effect: carry = skip it; else bc = a snapshot of the target (b = the sum of its stat stages,
; c = its status) that AbilityEffectPost compares. Keeps de, hl.
AbilityEffectPre::
	call ModernRulesActive
	jr nz, .on
	ld bc, 0
	and a
	ret
.on
	push de
	push hl
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a
	call AbilitySnapshot
	push bc
	call AbilityEffectBlocked
	pop bc
	pop hl
	pop de
	ret

; d = a side. Returns b = the sum of its 7 stat stages, c = its status. Keeps d.
AbilitySnapshot:
	ld hl, wBattleMonStatus
	ld a, d
	and a
	jr z, .gotStatus
	ld hl, wEnemyMonStatus
.gotStatus
	ld c, [hl]
	ld hl, wPlayerMonStatMods
	and a
	jr z, .gotMods
	ld hl, wEnemyMonStatMods
.gotMods
	ld b, 0
	ld e, NUM_STAT_MODS - 1
.sum
	ld a, [hli]
	add b
	ld b, a
	dec e
	jr nz, .sum
	ret

; Carry = an ability stops the effect of hWhoseTurn's move. A status move says so (TALENT de / <TARGET>, "Pas d'effet");
; a secondary effect of a damaging move is silent.
AbilityEffectBlocked:
	call AbilityMoveEffect
	ld b, a ; b = the effect
	call AbilityMovePower
	ld c, a ; c = the power
	call AbilityOfTurn
	ld e, a ; e = the user's ability
	cp ABILITY_SHEER_FORCE
	jr nz, .notSheerForce
	ld a, c
	and a
	jr z, .notSheerForce
	call AbilitySecondaryEffect ; SANS LIMITE: the secondary effects of its damaging moves are removed
	jp c, .skip
.notSheerForce
	ld a, b
	cp EXPLODE_EFFECT
	jr nz, .notExplode
; MOITEUR already said it in the hit test
	ld a, e
	cp ABILITY_DAMP
	jp z, .skip
	call AbilityOfFoe
	cp ABILITY_DAMP
	jp z, .skip
.notExplode
	ld a, b
	cp RECOIL_EFFECT
	jr nz, .notRecoil
	ld a, e
	cp ABILITY_ROCK_HEAD
	jr z, .noStruggle
	cp ABILITY_MAGIC_GUARD
	jr nz, .notRecoil
.noStruggle
	push bc
	call AbilityMoveId
	pop bc
	cp STRUGGLE
	jp nz, .skip
.notRecoil
	ld a, b
	cp HEAL_EFFECT
	jr nz, .target
	ld a, e
	cp ABILITY_INSOMNIA
	jr z, .rest
	cp ABILITY_VITAL_SPIRIT
	jr z, .rest
	cp ABILITY_LEAF_GUARD ; B9.13: and FEUILLE GARDE in the sun
	jr nz, .target
	call WeatherSunActive
	jr nc, .target
.rest
	push bc
	call AbilityMoveId
	pop bc
	cp REST
	jr nz, .target
	ldh a, [hWhoseTurn]
	ld d, a
	ld a, e
	call AbilityAnnounceSide
	ld hl, AbilityButFailedText
	call PrintText
	jr .skip
.target
	call AbilityBlockedV ; Lot 13c: CONTESTATION, FARCEUR, HERBIVORE, VENTOUSE, ARMURE CAUDAL (keeps bc)
	jp c, .skip
	ld a, b
	cp DRAIN_HP_EFFECT
	jr z, .drain
	cp DREAM_EATER_EFFECT
	jr nz, .afterDrain
.drain
	call AbilityOfFoe
	cp ABILITY_LIQUID_OOZE
	jr nz, .afterDrain
	call AbilityLiquidOoze ; SUINTEMENT: the drain hurts the user instead of healing it
	jr .skip
.afterDrain
	call AbilityOfFoe
	and a
	jr z, .free
	ld d, a ; d = the target's ability
; ANTI-BRUIT, ENVELOCAPE: the sound and powder moves of Kanto are mostly status moves (a damaging one is stopped by the hit test)
	ld e, a
	ld a, c
	and a
	jr nz, .rules
	push bc
	push de
	call AbilityFlagImmunity
	pop de
	pop bc
	jr c, .statusMove
.rules
	call WeatherLeafGuardStops ; B9.13: FEUILLE GARDE in the sun stops the status effects
	jr c, .stopped
	ld hl, AbilityEffectRules
.rule
	ld a, [hli]
	cp -1
	jr z, .shield
	cp b
	jr z, .ruleFound
	inc hl
	inc hl
	inc hl
	jr .rule
.ruleFound
	ld a, [hli]
	cp d
	jr z, .stopped
	ld a, [hli]
	cp d
	jr z, .stopped
	ld a, [hl]
	cp d
	jr nz, .shield
.stopped
	ld a, c
	and a
	jr z, .statusMove
	jr .skip ; a secondary effect: silent
.statusMove
	ldh a, [hWhoseTurn]
	xor 1
	ld e, a
	ld a, d
	ld d, e
	call AbilityAnnounceSide
	ld hl, AbilityNoEffectText
	call PrintText
	jr .skip
.shield
	ld a, d
	cp ABILITY_SHIELD_DUST
	jr nz, .free
	ld a, c
	and a
	jr z, .free
	ld hl, AbilityShieldDustEffects
.shieldRow
	ld a, [hli]
	cp -1
	jr z, .free
	cp b
	jr nz, .shieldRow
.skip
	scf
	ret
.free
	and a
	ret

; SUINTEMENT: hWhoseTurn's Pokemon drained a foe that has it: the foe announces it and the user loses what it would have
; gained, half the damage (at least 1). Clobbers all.
AbilityLiquidOoze:
	call AbilityOfTurn
	cp ABILITY_MAGIC_GUARD ; no indirect damage for the drainer (and no healing either)
	ret z
	ld a, ABILITY_LIQUID_OOZE
	call AbilityAnnounceFor_Defender
	ld a, [wDamage]
	ld b, a
	ld a, [wDamage + 1]
	ld c, a
	srl b
	rr c
	ld a, b
	or c
	jr nz, .hurt
	inc c
.hurt
	call HeldHurt
	ld hl, AbilityOozeText
	jp PrintText

; JumpMoveEffect, after the effect (hWhoseTurn = the user, bc = AbilityEffectPre's snapshot of the target).
AbilityEffectPost::
	push af
	call ModernRulesActive
	jr nz, .on
	pop af
	ret
.on
	push bc
	push de
	push hl
	call AbilityEffectPost_
	pop hl
	pop de
	pop bc
	pop af
	ret

; REPOS: the user's sleep of the move that just ran is halved if it has MATINAL (the sleep of a foe's move: AbilityEffectPost_).
; Keeps bc.
AbilityRestEarlyBird:
	call AbilityMoveEffect
	cp HEAL_EFFECT
	ret nz
	call AbilityMoveId
	cp REST
	ret nz
	ldh a, [hWhoseTurn]
	ld d, a
	call AbilityOfSide
	cp ABILITY_EARLY_BIRD
	ret nz
	ld hl, wBattleMonStatus
	ld a, d
	and a
	jr z, .gotStatus
	ld hl, wEnemyMonStatus
.gotStatus
	ld a, [hl]
	ld e, a
	and SLP_MASK
	ret z
	inc a
	srl a
	ld d, a
	ld a, e
	and ~SLP_MASK
	or d
	ld [hl], a
	ret

; TRANSFORM: the user takes the ability of the foe it copied (Gen 3 and later). Keeps bc.
AbilityTransform:
	call AbilityMoveEffect
	cp TRANSFORM_EFFECT
	ret nz
	ldh a, [hWhoseTurn]
	ld hl, wPlayerBattleStatus3
	and a
	jr z, .gotStatus
	ld hl, wEnemyBattleStatus3
.gotStatus
	bit TRANSFORMED, [hl]
	ret z
	call AbilityOfFoe
	ld e, a
	ldh a, [hWhoseTurn]
	ld hl, wPlayerAbility
	and a
	jr z, .store
	inc hl
.store
	ld [hl], e
	ret

; MULTI-COUPS: the multi-hit move of a holder hits 5 times. It runs right after TwoToFiveAttacksEffect has drawn the count of
; the first hit: the count and the hits left are equal only then (the later hits find the hits left one lower). Keeps bc.
AbilitySkillLink:
	call AbilityMoveEffect
	cp TWO_TO_FIVE_ATTACKS_EFFECT
	ret nz
	call AbilityOfTurn
	cp ABILITY_SKILL_LINK
	ret nz
	ldh a, [hWhoseTurn]
	and a
	jr nz, .enemy
	ld a, [wPlayerNumAttacksLeft]
	ld hl, wPlayerNumHits
	cp [hl]
	ret nz
	ld a, 5
	ld [hl], a
	ld [wPlayerNumAttacksLeft], a
	ret
.enemy
	ld a, [wEnemyNumAttacksLeft]
	ld hl, wEnemyNumHits
	cp [hl]
	ret nz
	ld a, 5
	ld [hl], a
	ld [wEnemyNumAttacksLeft], a
	ret

AbilityEffectPost_:
	call AbilityRestEarlyBird ; keeps bc
	call AbilityTransform ; keeps bc
	call AbilitySkillLink ; keeps bc
	push bc
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a ; d = the target's side
	call AbilitySnapshot ; b = the stages now, c = the status now
	pop hl ; h = the stages before, l = the status before
	push bc
	push hl
	ld a, d
	call AbilityOfSide
	pop hl
	pop bc
	and a
	ret z
	cp ABILITY_EARLY_BIRD
	jr z, .earlyBird
	cp ABILITY_SYNCHRONIZE
	jr z, .synchronize
	cp ABILITY_COMPETITIVE
	jr z, .statDrop
	cp ABILITY_DEFIANT
	ret nz
.statDrop
; BATTANT (Sp. Atk +2), ACHARNE (Attack +2): a stat of the target went down
	ld e, a
	ld a, h
	cp b
	ret z
	ret c ; the stages rose
	call AbilityMoveEffect ; keeps bc, de
	cp HAZE_EFFECT ; not a drop of the foe's move: it resets both sides
	ret z
	ld a, e
	push af
	call AbilityAnnounceSide
	pop af
	ld b, MOD_SPECIAL
	cp ABILITY_DEFIANT
	jr nz, .raiseStat
	ld b, MOD_ATTACK
.raiseStat
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a
	ld c, 2
	ld e, 0
	jp AbilityChangeStat
.earlyBird
; MATINAL: it fell asleep: the sleep counter is halved (rounded up)
	ld a, l
	and SLP_MASK
	ret nz
	ld a, c
	and SLP_MASK
	ret z
	inc a
	srl a
	ld b, a
	ld hl, wBattleMonStatus
	ld a, d
	and a
	jr z, .gotStatus
	ld hl, wEnemyMonStatus
.gotStatus
	ld a, [hl]
	and ~SLP_MASK
	or b
	ld [hl], a
	ret
.synchronize
; SYNCHRO: a poison, burn or paralysis it just got goes back to the user
	ld a, l
	and (1 << PSN) | (1 << BRN) | (1 << PAR)
	ret nz
	ld a, c
	and (1 << PSN) | (1 << BRN) | (1 << PAR)
	ret z
	ld e, a ; e = the status
	ldh a, [hWhoseTurn]
	ld d, a ; the user would get it
	call AbilityCanInflict ; keeps de
	ret nc
	push de
	ldh a, [hWhoseTurn]
	xor 1
	ld d, a ; the holder
	ld a, ABILITY_SYNCHRONIZE
	call AbilityAnnounceSide
	pop de
	ld b, 0
	jp AbilityInflict

; ---------------------------------------------------------------- B9.10: turn start, flinch, order, type chart, leech seed

; MegaTurnStart, before the order of the turn is decided: nobody has moved yet (ANALYSTE) and no critical hit is waiting
; (COLERIQUE). Keeps all.
AbilityTurnStart::
	push af
	push hl
	call AbilityTurnStartV ; Lot 13c: RUMINANT arms the berry eaten last turn (keeps all)
	ld hl, wBattleGXFlags2
	ld a, [hl]
	and ~((1 << BIT_BATTLE2_MOVED_PLAYER) | (1 << BIT_BATTLE2_MOVED_ENEMY) | (1 << BIT_BATTLE2_CRIT_TAKEN))
	ld [hl], a
	pop hl
	pop af
	ret

ability_hook AbilityFlinch, AbilityFlinched_

; The Pokemon of hWhoseTurn flinched (the text is printed): IMPASSIBLE gives it Speed +1.
AbilityFlinched_:
	call AbilityOfTurn
	cp ABILITY_STEADFAST
	ret nz
	ldh a, [hWhoseTurn]
	ld d, a
	ld a, ABILITY_STEADFAST
	call AbilityAnnounceSide
	ldh a, [hWhoseTurn]
	ld d, a
	ld b, MOD_SPEED
	ld c, 1
	ld e, 0
	jp AbilityChangeStat

; AdjustDamageForMoveType, before the chart: d and e = the defender's types. QUERELLEUR: a Normal or Fighting move of the
; holder treats a Ghost type as any other (the type becomes one no row of the chart names). Keeps all but d, e.
AbilityTypeChart::
	push af
	call ModernRulesActive
	jr z, .out
	push hl
	call AbilityOfTurn
	pop hl
	cp ABILITY_SCRAPPY
	jr nz, .out
	ld a, [wMoveType]
	and a ; NORMAL
	jr z, .scrappy
	cp FIGHTING
	jr nz, .out
.scrappy
	ld a, d
	cp GHOST
	jr nz, .second
	ld d, $fe
.second
	ld a, e
	cp GHOST
	jr nz, .out
	ld e, $fe
.out
	pop af
	ret

; HandlePoisonBurnLeechSeed: the seeded Pokemon (hWhoseTurn) just lost bc HP. Carry = it has SUINTEMENT: the seeder loses
; them instead, and nothing is healed. Keeps all but a (and the flags).
AbilityLeechSeed::
	call ModernRulesActive
	jr nz, .on
	and a
	ret
.on
	push bc ; (for the return)
	push de
	push hl
	push bc ; (the damage, for HeldHurt)
	call AbilityOfTurn
	cp ABILITY_LIQUID_OOZE
	jr nz, .no
	ldh a, [hWhoseTurn]
	xor 1
	call AbilityOfSide ; the seeder
	cp ABILITY_MAGIC_GUARD ; no indirect damage for it, and no healing either
	jr z, .guarded
	ld a, ABILITY_LIQUID_OOZE
	call AbilityAnnounce
	call HeldTurnFlip
	pop bc
	call HeldHurt ; (the seeder at 0 HP: the main loop faints it, core.asm "seeder")
	ld hl, AbilityOozeText
	call PrintText ; "<USER>" is the seeder
	call HeldTurnFlip
.restore
	pop hl
	pop de
	pop bc
	scf
	ret
.guarded
	pop bc
	jr .restore
.no
	pop bc
	pop hl
	pop de
	pop bc
	and a
	ret

; The draw of the chance of a side effect (poison, burn, freeze, paralysis, flinch, confusion, a stat drop: the side
; effects of a damaging move). SERENITE halves it, so the effect happens twice as often. a = the draw, keeps bc, de, hl.
AbilitySideRandom::
	gxhook HOOK_BATTLE_RANDOM
	push af
	call ModernRulesActive
	jr z, .plain
	push hl
	call AbilityOfTurn
	cp ABILITY_SERENE_GRACE
	pop hl
	jr nz, .plain
	pop af
	srl a
	ret
.plain
	pop af
	ret

; HOOK_HELD_QUICK_CLAW's other half, the turn order of equal priorities: PIED VELOCE (a status: Speed x1.5, the paralysis
; cut taken back), DELESTAGE (its item used up: Speed x2) and B9.13's CHLOROPHYLLE, GLISSADE, BAIGNE SABLE (Speed x2 in their
; weather) change who moves first, not the stat the escape formula reads. A side has one ability, so both sides' effective
; Speeds are compared here, never one side's factor against the other's raw Speed.
; a = 0 nothing (no ability changes a Speed: the engine's own comparison and tie draw decide), 1 the player first, 2 the enemy;
; a tie of the effective Speeds is drawn (WeatherEnemyFirst). Keeps bc, de, hl.
AbilitySpeedOrder::
	call ModernRulesActive
	jr nz, .on
	xor a
	ret
.on
	push bc
	push de
	push hl
	xor a
	call AbilityEffectiveSpeed ; hl = the player's speed, b = 1 if an ability changed it
	ld a, b
	push af
	push hl
	ld a, 1
	call AbilityEffectiveSpeed ; hl = the enemy's, b = 1 if changed
	pop de ; de = the player's speed
	pop af ; a = the player's flag
	or b
	jr z, .none
	ld a, d
	cp h
	jr nz, .decide
	ld a, e
	cp l
	jr nz, .decide
	call WeatherEnemyFirst ; the same Speed: drawn (the engine's comparison would use the raw stats)
.decide
	ld a, 2 ; (carry: the player is slower)
	jr c, .out
	dec a
	jr .out
.none
	xor a
.out
	pop hl
	pop de
	pop bc
	ret

; a = a side. Returns hl = its Speed with its ability's factor, b = 1 if the ability changed it. Clobbers a, c, d, e.
AbilityEffectiveSpeed:
	ld d, a
	call AbilityOfSide
	ld e, a ; e = its ability
	ld hl, wBattleMonSpeed
	ld a, d
	and a
	jr z, .gotSpeed
	ld hl, wEnemyMonSpeed
.gotSpeed
	ld a, [hli]
	ld l, [hl]
	ld h, a ; hl = the Speed
	ld b, 0
	ld a, e
	cp ABILITY_QUICK_FEET
	jr z, .quickFeet
	cp ABILITY_UNBURDEN
	jr z, .unburden
	push hl ; B9.13: CHLOROPHYLLE in the sun, GLISSADE in the rain, BAIGNE SABLE in the sand
	ld a, d
	call WeatherDoublesSpeed
	pop hl
	ret nc
	add hl, hl ; x2
	inc b
	ret
.unburden
	ld a, [wBattleGXFlags]
	ld c, 1 << BIT_BATTLE_UNBURDEN_PLAYER
	bit 0, d
	jr z, .gotBit
	ld c, 1 << BIT_BATTLE_UNBURDEN_ENEMY
.gotBit
	and c
	ret z
	add hl, hl ; x2
	inc b
	ret
.quickFeet
	ld a, [wBattleMonStatus]
	bit 0, d
	jr z, .gotStatus
	ld a, [wEnemyMonStatus]
.gotStatus
	and a
	ret z
	bit PAR, a
	jr z, .times1_5
	add hl, hl ; under MODERN rules (the only ones an ability runs in) the paralysis halves the Speed: back to the stat
.times1_5
	ld d, h
	ld e, l
	srl d
	rr e
	add hl, de ; x1.5
	inc b
	ret

; ---------------------------------------------------------------- tables

AbilityStatUpText:
	dw AbilityRoseText, AbilityGreatlyRoseText
AbilityStatDownText:
	dw AbilityFellText, AbilityGreatlyFellText

INCLUDE "data/text/text_gx_abilities.asm"
