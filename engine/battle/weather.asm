; Weather (Batch 9, step B9.13, docs/weather.md; design: docs/batch9-abilities-complete.md "Weather").
;
; Four weathers (rain, sun, sand, snow) in wBattleWeather: the type, the turns left, a "tick pending" bit. The Battle Core only
; carries `gxhook HOOK_WEATHER_*` sites (constants/gx_hook_constants.asm); every routine is here, in the section of
; held_items.asm and abilities.asm (plain calls to HeldHeal, HeldHurt, HeldMulDamage, AbilityAnnounce...).
;
; - The MOVES (DANSE PLUIE, ZENITH, TEMPETESABLE, CHUTE NEIGE) and what a weather does to moves work under both rule sets, and
;   in a link battle between two 9.0 games: nothing here draws a random number except a Speed tie at the tick, which uses the
;   turn order's own link rule (both Game Boys draw the same BattleRandom).
; - What an ABILITY does (setters, CIEL GRIS, Speed doublers, the heals and losses of the tick, FEUILLE GARDE...) is MODERN
;   only: AbilityOfSide answers 0 under GEN 1 rules and in a link battle, so those paths never see an ability.
; - Every reader asks GetEffectiveWeather, which is WEATHER_NONE while a CIEL GRIS is out. The tick reads the raw byte, so the
;   counter keeps running.
; - "side" is hWhoseTurn's value, as in abilities.asm: 0 = the player's Pokemon, 1 = the enemy's.

DEF WEATHER_AI_USELESS EQU 10 ; trainer AI: a weather move while its weather is on (trainer_ai.asm: AI_USELESS_MOVE)

; ---------------------------------------------------------------- the state

; Returns a = the weather the field has for the readers, z if none. Keeps bc, de, hl.
GetEffectiveWeather::
	push hl
	push bc
	ld a, [wBattleWeather]
	and WEATHER_TYPE_MASK
	jr z, .done
	ld c, a
	xor a
	call AbilityOfSide ; (0 when abilities are off) keeps bc, de
	cp ABILITY_CLOUD_NINE
	jr z, .none
	ld a, 1
	call AbilityOfSide
	cp ABILITY_CLOUD_NINE
	jr nz, .keep
.none
	ld c, 0
.keep
	ld a, c
.done
	and a
	pop bc
	pop hl
	ret

; Carry if the field's weather is the sun. Keeps bc, de. Clobbers a.
WeatherSunActive:
	call GetEffectiveWeather
	cp WEATHER_SUN
	jr nz, .no
	scf
	ret
.no
	and a
	ret

; a = a weather, c = its turns: starts it (the tick's pending bit stays). Clobbers a, b.
WeatherStart:
	ld b, a
	ld a, c
	add a
	add a
	add a ; WEATHER_TURNS_SHIFT
	or b
	ld b, a
	ld a, [wBattleWeather]
	and 1 << BIT_WEATHER_TICK_PENDING
	or b
	ld [wBattleWeather], a
	ret

; a = a weather, hl = a table of four text pointers (WeatherStartTexts...): prints its text.
WeatherPrintText:
	dec a
	add a
	ld e, a
	ld d, 0
	add hl, de
	ld a, [hli]
	ld h, [hl]
	ld l, a
	jp PrintText

; ---------------------------------------------------------------- the turn

; MainInBattleLoop, once both moves are chosen (callfar, replaces the call of MegaTurnStart): the two "came in after the start
; of the turn" bits are cleared, then the Mega Evolutions (a Mega setter starts its weather before the tick is pending: it gets
; its full five turns), then the tick becomes pending.
WeatherTurnStart::
	ld hl, wBattleGXFlags3 ; first: a Mega setter must not read the bit of last turn's replacement
	res BIT_BATTLE3_PLAYER_ARRIVED, [hl]
	res BIT_BATTLE3_ENEMY_ARRIVED, [hl]
	callfar MegaTurnStart
	ld hl, wBattleWeather
	set BIT_WEATHER_TICK_PENDING, [hl]
	ret

; LoadBattleMonFromParty / LoadEnemyMonData are done: a Pokemon that comes in while the tick is pending (a replacement after a
; faint, the trainer AI's switch) takes no part in this turn's tick. Keeps all.
MACRO weather_loaded
\1::
	push af
	ld a, [wBattleWeather]
	bit BIT_WEATHER_TICK_PENDING, a
	jr z, .done
IF \3
	ld a, [wFirstMonsNotOutYet] ; the trainer AI's voluntary switch (SwitchEnemyMon) is not a replacement after a faint
	and a
	jr nz, .done
ENDC
	ld a, [wBattleGXFlags3]
	set \2, a
	ld [wBattleGXFlags3], a
.done
	pop af
	ret
ENDM
	weather_loaded WeatherLoadedPlayer, BIT_BATTLE3_PLAYER_ARRIVED, 0
	weather_loaded WeatherLoadedEnemy, BIT_BATTLE3_ENEMY_ARRIVED, 1

; ---------------------------------------------------------------- Speed (the tick order, the entry order, the doublers)

; a = a side. Carry if its Speed is doubled by the weather: CHLOROPHYLLE in the sun, GLISSADE in the rain, BAIGNE SABLE in
; the sand (MODERN rules). Keeps bc, de. Clobbers a, hl.
WeatherDoublesSpeed:
	push bc
	call AbilityOfSide
	ld c, a
	call GetEffectiveWeather
	ld b, a
	ld hl, .rows
.row
	ld a, [hli]
	and a
	jr z, .no
	cp c
	ld a, [hli]
	jr nz, .row
	cp b
	jr nz, .no
	pop bc
	scf
	ret
.no
	pop bc
	and a
	ret
.rows
	db ABILITY_CHLOROPHYLL, WEATHER_SUN
	db ABILITY_SWIFT_SWIM,  WEATHER_RAIN
	db ABILITY_SAND_RUSH,   WEATHER_SAND
	db 0

; a = a side. Returns bc = its Speed with its ability's factor (AbilityEffectiveSpeed: the weather doublers, PIED VELOCE,
; DELESTAGE). Clobbers a, d, e, hl.
WeatherSpeedOf:
	call AbilityEffectiveSpeed
	ld b, h
	ld c, l
	ret

; Carry if the enemy's Pokemon is the faster. A tie is broken as the turn order breaks it (the link clock decides which Game Boy
; reads the draw the other way round), so a cable battle stays in step. Clobbers all.
WeatherEnemyFirst::
	xor a
	call WeatherSpeedOf
	push bc
	ld a, 1
	call WeatherSpeedOf
	pop hl ; hl = the player's Speed, bc = the enemy's
	ld a, h
	cp b
	ret nz
	ld a, l
	cp c
	ret nz
	ldh a, [hSerialConnectionStatus]
	cp USING_INTERNAL_CLOCK
	jr z, .invert
	gxhook HOOK_BATTLE_RANDOM
	cp 50 percent + 1
	ccf
	ret
.invert
	gxhook HOOK_BATTLE_RANDOM
	cp 50 percent + 1
	ret

; ---------------------------------------------------------------- the move: DANSE PLUIE, ZENITH, TEMPETESABLE, CHUTE NEIGE

; HOOK_WEATHER_EFFECT: hWhoseTurn = the user. The weather is set to five turns, even when it replaces another; the same weather
; again fails ("Mais échoue!", no animation). Clobbers all.
WeatherEffect_::
	call AbilityMoveId
	sub RAIN_DANCE - 1 ; the four moves are in WEATHER_RAIN..WEATHER_SNOW order
	ld b, a
	ld a, [wBattleWeather]
	and WEATHER_TYPE_MASK
	cp b
	jr z, .failed
	push bc
	callfar PlayCurrentMoveAnimation
	pop bc
	ld c, WEATHER_DURATION
	ld a, b
	push bc
	call WeatherStart
	pop bc
	ld a, b
	ld hl, WeatherStartTexts
	jp WeatherPrintText
.failed
	ld hl, AbilityButFailedText
	jp PrintText

; ---------------------------------------------------------------- the abilities that act on entry (AbilityEntryEffect)

; a = an ability, hWhoseTurn = its holder: SECHERESSE, CRACHIN and SABLE VOLANT set their weather (a weather that is already on
; stays untouched, Gen 6+), CIEL GRIS says so. A setter that came in after a faint adds one turn: the tick of that turn is over
; (the games send it out afterwards). CALQUE and the Mega Evolutions get here through AbilityEntryEffect too.
WeatherEntryAbility:
	ld b, WEATHER_SUN
	cp ABILITY_DROUGHT
	jr z, .setter
	ld b, WEATHER_RAIN
	cp ABILITY_DRIZZLE
	jr z, .setter
	ld b, WEATHER_SAND
	cp ABILITY_SAND_STREAM
	jr z, .setter
	cp ABILITY_CLOUD_NINE
	ret nz
	call AbilityAnnounce
	ld hl, WeatherCloudNineText
	jp PrintText
.setter
	ld c, a
	ld a, [wBattleWeather]
	and WEATHER_TYPE_MASK
	cp b
	ret z
	push bc
	ld a, c
	call AbilityAnnounce
	pop bc
	ld c, WEATHER_DURATION
	ldh a, [hWhoseTurn]
	and a
	ld a, [wBattleGXFlags3]
	jr nz, .enemy
	bit BIT_BATTLE3_PLAYER_ARRIVED, a
	jr .gotBit
.enemy
	bit BIT_BATTLE3_ENEMY_ARRIVED, a
.gotBit
	jr z, .start
	inc c
.start
	ld a, b
	push bc
	call WeatherStart
	pop bc
	ld a, b
	ld hl, WeatherStartTexts
	jp WeatherPrintText

; ---------------------------------------------------------------- the tick: the end of a turn

; HOOK_WEATHER_TICK, top of MainInBattleLoop: once per turn (the pending bit WeatherTurnStart set). One turn less; "continues"
; and the move's animation, then, in Speed order, the effects of the weather on each Pokemon: the sand, CUVETTE, CORPS GEL,
; PEAU SECHE, FORCE SOLEIL, HYDRATATION. At zero turns the weather ends instead, with its text and no effect. Returns carry if a
; Pokemon fainted (the loop's own HP checks then run the usual faint paths). Clobbers all; hWhoseTurn comes back.
WeatherTick::
	ld a, [wBattleWeather]
	bit BIT_WEATHER_TICK_PENDING, a
	jr nz, .tick
	and a
	ret
.tick
	res BIT_WEATHER_TICK_PENDING, a
	res BIT_WEATHER_SOLAR_FAST, a
	ld [wBattleWeather], a
	and WEATHER_TYPE_MASK
	ret z ; (no carry)
	ld b, a ; b = the weather
	ld a, [wBattleWeather]
	sub WEATHER_TURN
	ld [wBattleWeather], a
	and WEATHER_TURNS_MASK
	jr z, .ends
	push bc
	ld a, b
	ld hl, WeatherContinueTexts
	call WeatherPrintText
	pop bc
	ld a, b
	call WeatherPlayAnimation
	ldh a, [hWhoseTurn]
	push af
	call WeatherEnemyFirst
	jr c, .enemyFirst
	xor a
	call WeatherTickSide
	ld a, 1
	call WeatherTickSide
	jr .tickDone
.enemyFirst
	ld a, 1
	call WeatherTickSide
	xor a
	call WeatherTickSide
.tickDone
	pop af
	ldh [hWhoseTurn], a
	callfar ReadPlayerMonCurHPAndStatus ; the sand, a heal or a cure reach the party struct (run, switch, Potion, end of battle)
	ld a, [wBattleMonHP]
	ld hl, wBattleMonHP + 1
	or [hl]
	jr z, .fainted
	ld a, [wEnemyMonHP]
	ld hl, wEnemyMonHP + 1
	or [hl]
	jr z, .fainted
	and a
	ret
.fainted
	scf
	ret
.ends
	xor a
	ld [wBattleWeather], a ; WEATHER_NONE (bits 6-7 were cleared above)
	ld a, b
	ld hl, WeatherEndTexts
	call WeatherPrintText
	and a
	ret

; a = a weather: the animation of its move, on the player's side and in the colours of its type (the animation palette is
; read from the last move of hWhoseTurn's side). When animations are off the engine plays none. Clobbers all.
WeatherPlayAnimation:
	ld c, a
	dec c
	ldh a, [hWhoseTurn]
	push af
	xor a
	ldh [hWhoseTurn], a
	ld a, [wPlayerMoveType]
	push af
	ld b, 0
	ld hl, WeatherMoveTypes
	add hl, bc
	ld a, [hl]
	ld [wPlayerMoveType], a
	ld a, c
	add RAIN_DANCE
	ld [wAnimationID], a
	xor a
	ld [wAnimationType], a
	callfar PlayBattleAnimationGotID
	pop af
	ld [wPlayerMoveType], a
	pop af
	ldh [hWhoseTurn], a
	ret

WeatherMoveTypes:
	db WATER, FIRE, ROCK, ICE
	ASSERT WEATHER_RAIN == 1 && WEATHER_SUN == 2 && WEATHER_SAND == 3 && WEATHER_SNOW == 4
	ASSERT RAIN_DANCE + 1 == SUNNY_DAY && SUNNY_DAY + 1 == SANDSTORM && SANDSTORM + 1 == SNOWSCAPE

; a = a side: its Pokemon takes the weather's effects of this tick (hWhoseTurn is set to it). Not a Pokemon that is out of HP,
; nor one that came in after the start of the turn. Clobbers all.
WeatherTickSide:
	ldh [hWhoseTurn], a
	call AbilitySideAlive
	ret z
	ld a, [wBattleGXFlags3]
	ld b, a
	ldh a, [hWhoseTurn]
	and a
	jr nz, .enemy
	bit BIT_BATTLE3_PLAYER_ARRIVED, b
	jr .arrived
.enemy
	bit BIT_BATTLE3_ENEMY_ARRIVED, b
.arrived
	ret nz
	call GetEffectiveWeather
	ret z
	ld c, a ; c = the weather
	ldh a, [hWhoseTurn]
	call AbilityOfSide
	ld b, a ; b = its ability
	ld a, c
	cp WEATHER_SAND
	jr z, .sand
	cp WEATHER_RAIN
	jr z, .rain
	cp WEATHER_SUN
	jr z, .sun
; snow: CORPS GEL
	ld a, b
	cp ABILITY_ICE_BODY
	ret nz
	jr .healSixteenth
.rain
	ld a, b
	cp ABILITY_RAIN_DISH
	jr z, .healSixteenth
	cp ABILITY_DRY_SKIN
	jr z, .healEighth
	cp ABILITY_HYDRATION
	ret nz
; HYDRATATION: the status is cured
	ldh a, [hWhoseTurn]
	ld hl, wBattleMonStatus
	and a
	jr z, .gotStatus
	ld hl, wEnemyMonStatus
.gotStatus
	ld a, [hl]
	and a
	ret z
	ld a, ABILITY_HYDRATION
	call AbilityAnnounce
	ldh a, [hWhoseTurn]
	ld d, a
	call AbilityCureStatus
	ld hl, AbilityShedSkinText
	jp PrintText
.sun
	ld a, b
	cp ABILITY_SOLAR_POWER
	jr z, .loss
	cp ABILITY_DRY_SKIN
	ret nz
.loss
	ld a, b
	call AbilityAnnounce
	ld hl, WeatherHurtText
	call PrintText
	ld a, 3 ; 1/8
	call HeldMaxHPShifted
	jp HeldHurt
.healSixteenth
	ld a, 4
	jr .heal
.healEighth
	ld a, 3
.heal
	push af
	call WeatherCanHeal
	jr nc, .noHeal
	ld a, b
	call AbilityAnnounce
	pop af
	call HeldMaxHPShifted
	call HeldHeal
	ret nc
	ld hl, AbilityHealedText
	jp PrintText
.noHeal
	pop af
	ret
.sand
	ld hl, WeatherSandProof
.proof
	ld a, [hli]
	and a
	jr z, .types
	cp b
	ret z
	jr .proof
.types
	ld b, ROCK
	ldh a, [hWhoseTurn]
	call AbilityHasType
	ret c
	ld b, GROUND
	ldh a, [hWhoseTurn]
	call AbilityHasType
	ret c
	ld b, STEEL
	ldh a, [hWhoseTurn]
	call AbilityHasType
	ret c
; a Pokemon underground (CREUSER) is out of reach; one in the air (VOL) is not
	ldh a, [hWhoseTurn]
	and a
	ld hl, wPlayerBattleStatus1
	ld a, [wPlayerMoveNum] ; move-lo ok (compared with DIG, above the new moves)
	jr z, .gotMove
	ld hl, wEnemyBattleStatus1
	ld a, [wEnemyMoveNum] ; move-lo ok (a weather move's id minus RAIN_DANCE: a new move has the WEATHER effect only in Lot 13)
.gotMove
	bit INVULNERABLE, [hl]
	jr z, .hurt
	cp DIG
	ret z
.hurt
	ld hl, WeatherSandHitsText
	call PrintText
	ld a, 4 ; 1/16
	call HeldMaxHPShifted
	jp HeldHurt

; The abilities that stop the sand damage: VOILE SABLE, BAIGNE SABLE, FORCE SABLE, ENVELOCAPE, GARDE MAGIK.
WeatherSandProof:
	db ABILITY_SAND_VEIL, ABILITY_SAND_RUSH, ABILITY_SAND_FORCE, ABILITY_OVERCOAT, ABILITY_MAGIC_GUARD, 0

; Carry if hWhoseTurn's Pokemon has HP left and is not at full HP. Keeps bc. Clobbers a, de, hl.
WeatherCanHeal:
	call HeldLoadHP
	ld a, [wHPBarOldHP]
	ld hl, wHPBarOldHP + 1
	or [hl]
	jr z, .no
	ld a, [wHPBarMaxHP]
	ld hl, wHPBarOldHP
	cp [hl]
	jr nz, .yes
	ld a, [wHPBarMaxHP + 1]
	ld hl, wHPBarOldHP + 1
	cp [hl]
	jr nz, .yes
.no
	and a
	ret
.yes
	scf
	ret

; ---------------------------------------------------------------- what a weather does to a move

; HOOK_WEATHER_CHARGE: carry = SOLARBEAM in the sun skips its charge turn (both rule sets). The text comes with the damage
; (WeatherDamage), after "X utilise SOLARBEAM!". Keeps all but the flags.
WeatherCharge::
	push af
	push hl
	call GetEffectiveWeather
	cp WEATHER_SUN
	jr nz, .no
	call AbilityMoveId
	cp SOLARBEAM
	jr nz, .no
	ld hl, wBattleWeather
	set BIT_WEATHER_SOLAR_FAST, [hl]
	pop hl
	pop af
	scf
	ret
.no
	pop hl
	pop af
	and a
	ret

; HOOK_WEATHER_DAMAGE: wDamage after STAB and the type chart (hWhoseTurn = the attacker, wMoveType = the move's type), before the
; abilities and the items. Rain: Water x1.5, Fire x0.5; sun: the other way round; SOLARBEAM x0.5 in the rain, the sand and the
; snow; FORCE SABLE x1.3 for Rock, Ground and Steel moves in the sand (MODERN). Keeps all.
WeatherDamage::
	push af
	push bc
	push de
	push hl
	call WeatherDamage_
	pop hl
	pop de
	pop bc
	pop af
	ret

WeatherDamage_:
	ld a, [wDamage]
	ld hl, wDamage + 1
	or [hl]
	ret z
	call GetEffectiveWeather
	ret z
	ld d, a ; d = the weather (HeldMulDamage keeps de)
	ld a, [wMoveType]
	ld e, a ; e = the move's type
	call AbilityMoveId
	cp SOLARBEAM
	jr nz, .types
	ld a, d
	cp WEATHER_SUN
	jr z, .solarSun
	ld a, 1
	ld c, 2
	call HeldMulDamage
	jr .types
.solarSun
	ld hl, wBattleWeather
	bit BIT_WEATHER_SOLAR_FAST, [hl]
	jr z, .types
	res BIT_WEATHER_SOLAR_FAST, [hl]
	ld hl, WeatherSolarBeamText
	push de
	call PrintText
	pop de
.types
	ld a, d
	cp WEATHER_RAIN
	jr z, .rain
	cp WEATHER_SUN
	jr z, .sun
	cp WEATHER_SAND
	ret nz
; the sand: FORCE SABLE
	call AbilityOfTurn
	cp ABILITY_SAND_FORCE
	ret nz
	ld a, e
	cp ROCK
	jr z, .force
	cp GROUND
	jr z, .force
	cp STEEL
	ret nz
.force
	ld a, 13
	ld c, 10
	jp HeldMulDamage
.rain
	ld a, e
	cp WATER
	jr z, .more
	cp FIRE
	ret nz
	jr .less
.sun
	ld a, e
	cp FIRE
	jr z, .more
	cp WATER
	ret nz
.less
	ld a, 1
	ld c, 2
	jp HeldMulDamage
.more
	ld a, 3
	ld c, 2
	jp HeldMulDamage

; HOOK_WEATHER_ACCURACY, after the items' and abilities' accuracy: b = the accuracy the move rolls against (hWhoseTurn = the
; user). Carry = the move never misses: THUNDER in the rain, BLIZZARD in the snow (the roll is skipped, after the Fly / Dig
; test). THUNDER in the sun is x5/7 (50 % instead of 70 % before the stages). The target's VOILE SABLE in the sand and RIDEAU NEIGE in the snow make it x0.8
; (MODERN). Keeps all but b.
WeatherAccuracy::
	push de
	push hl
	push bc
	ld e, b ; e = the accuracy
	call GetEffectiveWeather
	jr z, .out
	ld d, a ; d = the weather
	call AbilityMoveId
	cp THUNDER
	jr z, .thunder
	cp BLIZZARD
	jr nz, .veil
	ld a, d
	cp WEATHER_SNOW
	jr z, .never
	jr .veil
.thunder
	ld a, d
	cp WEATHER_RAIN
	jr z, .never
	cp WEATHER_SUN
	jr nz, .veil
	ld bc, 5 << 8 | 7 ; the base accuracy is 50 instead of 70: the stages already scaled it, so x5/7
	call WeatherScaleE
.veil
	call AbilityOfFoe
	ld b, WEATHER_SAND
	cp ABILITY_SAND_VEIL
	jr z, .veilWeather
	ld b, WEATHER_SNOW
	cp ABILITY_SNOW_CLOAK
	jr nz, .out
.veilWeather
	ld a, d
	cp b
	jr nz, .out
	ld bc, 4 << 8 | 5
	call WeatherScaleE
.out
	pop bc
	ld b, e
	pop hl
	pop de
	and a
	ret
.never
	pop bc
	pop hl
	pop de
	scf
	ret

; e = e x b / c (at least 1). Keeps d.
WeatherScaleE:
	xor a
	ldh [hMultiplicand], a
	ldh [hMultiplicand + 1], a
	ld a, e
	ldh [hMultiplicand + 2], a
	ld a, b
	ldh [hMultiplier], a
	call Multiply
	ld a, c
	ldh [hDivisor], a
	ld b, 4
	call Divide
	ldh a, [hQuotient + 3]
	and a
	jr nz, .store
	inc a
.store
	ld e, a
	ret

; HOOK_WEATHER_STATS, GetDamageVarsFor*Attack just before the stats are scaled: hl = the attacker's offensive stat (an address),
; bc = the defender's stat, hWhoseTurn = the attacker. In the sand a Rock type's special defence x1.5 (the Special under GEN 1
; rules); in the snow an Ice type's Defense x1.5; the attacker's FORCE SOLEIL gives its special attack x1.5 in the sun (the stat
; is copied into hProduct + 2 and hl points to the copy). Returns hl and bc. Keeps de.
WeatherStats::
	call GetEffectiveWeather
	ret z
	push de
	push hl
	push bc
	call HeldMoveIsSpecial ; carry = a special move (clobbers a, bc, de, hl)
	ld a, 0
	rla
	ld d, a ; d = 1 for a special move
	call GetEffectiveWeather
	ld e, a ; e = the weather
	pop bc
	pop hl
	cp WEATHER_SAND
	jr z, .sand
	cp WEATHER_SNOW
	jr z, .snow
	cp WEATHER_SUN
	jr nz, .done
; the sun: FORCE SOLEIL
	ld a, d
	and a
	jr z, .done
	push hl
	call AbilityOfTurn
	pop hl
	cp ABILITY_SOLAR_POWER
	jr nz, .done
	ld a, [hli]
	ld l, [hl]
	ld h, a
	call WeatherHL15
	ld a, h
	ldh [hProduct + 2], a
	ld a, l
	ldh [hProduct + 3], a
	ld hl, hProduct + 2
	jr .done
.sand
	ld a, d
	and a
	jr z, .done
	ld a, ROCK
	jr .defender
.snow
	ld a, d
	and a
	jr nz, .done
	ld a, ICE
.defender
	push hl
	push bc
	ld b, a
	ldh a, [hWhoseTurn]
	xor 1
	call AbilityHasType
	pop bc
	pop hl
	jr nc, .done
	push hl
	ld h, b
	ld l, c
	call WeatherHL15
	ld b, h
	ld c, l
	pop hl
.done
	pop de
	ret

; hl = hl * 3 / 2, at most 1023 (the scaling of the damage formula takes 10 bits). Keeps bc. Clobbers a.
WeatherHL15:
	push bc
	ld b, h
	ld c, l
	srl b
	rr c
	add hl, bc
	pop bc
	ld a, h
	cp 4
	ret c
	ld hl, 1023
	ret

; HOOK_WEATHER_FREEZE: carry = no freezing in the sun (both rule sets), nor of a holder of ARMUMAGMA (MODERN rules only: AbilityOfFoe is 0
; otherwise). Keeps all but a.
WeatherFreeze::
	call WeatherSunActive
	ret c
	push hl ; Lot 13c: ARMUMAGMA: the defender (the foe of hWhoseTurn, BRISE MOULE applied) cannot be frozen
	call AbilityOfFoe
	pop hl
	cp ABILITY_MAGMA_ARMOR
	scf
	ret z
	and a
	ret

; ---------------------------------------------------------------- FEUILLE GARDE (MODERN, the sun)

; b = an effect, d = the target's ability. Carry if FEUILLE GARDE stops it: the sun and a sleep, poison, burn or paralysis effect.
; Keeps bc, de. Clobbers a, hl.
WeatherLeafGuardStops:
	ld a, d
	cp ABILITY_LEAF_GUARD
	jr nz, .no
	call WeatherSunActive
	ret nc
	ld hl, .effects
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
.effects
	db SLEEP_EFFECT, POISON_EFFECT, POISON_SIDE_EFFECT1, POISON_SIDE_EFFECT2
	db BURN_SIDE_EFFECT1, BURN_SIDE_EFFECT2
	db PARALYZE_EFFECT, PARALYZE_SIDE_EFFECT1, PARALYZE_SIDE_EFFECT2
	db -1

; ---------------------------------------------------------------- the trainer AI

; HOOK_WEATHER_AI, layer 4 of the trainer AI (trainer_ai.asm): a = the adjustment of the move in wEnemyMove* (+ discourages,
; - encourages), added to the layer's own. A weather move is useless while its weather is on (even under a CIEL GRIS: the
; cast would fail); in the rain a Fire move and in the sun a Water move are discouraged by 1; SOLARBEAM in the sun, THUNDER
; in the rain and BLIZZARD in the snow are encouraged by 1. Keeps bc, de, hl.
WeatherAI::
	push bc
	push de
	push hl
	call WeatherAI_
	pop hl
	pop de
	pop bc
	ret

WeatherAI_:
	ld a, [wEnemyMoveEffect]
	cp WEATHER_EFFECT
	jr nz, .damaging
	ld a, [wEnemyMoveNum] ; move-lo ok (a weather move's id minus RAIN_DANCE: a new move has the WEATHER effect only in Lot 13)
	sub RAIN_DANCE - 1
	ld b, a
	ld a, [wBattleWeather]
	and WEATHER_TYPE_MASK
	cp b
	jr z, .useless
.none
	xor a
	ret
.useless
	ld a, WEATHER_AI_USELESS
	ret
.damaging
	ld a, [wEnemyMovePower]
	and a
	jr z, .none
	call GetEffectiveWeather
	jr z, .none
	ld b, a
	ld_move_for_cp wEnemyMoveNum, wEnemyMoveNumHi ; GX 11.5: THUNDER, BLIZZARD... are Kanto moves
	ld c, a
	ld a, [wEnemyMoveType]
	ld d, a
	ld a, b
	cp WEATHER_RAIN
	jr z, .rain
	cp WEATHER_SUN
	jr z, .sun
	cp WEATHER_SNOW
	jr nz, .none
	ld a, c
	cp BLIZZARD ; move-lo ok (c is 0 for a move of 256 and above (ld_move_for_cp))
	jr z, .good
	jr .none
.rain
	ld a, c
	cp THUNDER
	jr z, .good
	ld a, d
	cp FIRE
	jr z, .bad
	jr .none
.sun
	ld a, c
	cp SOLARBEAM
	jr z, .good
	ld a, d
	cp WATER
	jr nz, .none
.bad
	ld a, 1
	ret
.good
	ld a, -1
	ret

INCLUDE "data/text/text_gx_weather.asm"
