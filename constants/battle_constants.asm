DEF MAX_LEVEL EQU 100

; maximum moves known per mon
DEF NUM_MOVES EQU 4

; significant stat values
DEF BASE_STAT_LEVEL EQU 7
DEF MAX_STAT_LEVEL EQU 13

; VitaminStats indexes (see data/battle/stat_names.asm)
	const_def 1
	const STAT_HEALTH
	const STAT_ATTACK
	const STAT_DEFENSE
	const STAT_SPEED
	const STAT_SPECIAL
DEF NUM_STATS EQU const_value - 1

; StatModTextStrings indexes (see data/battle/stat_mod_names.asm)
	const_def
	const MOD_ATTACK
	const MOD_DEFENSE
	const MOD_SPEED
	const MOD_SPECIAL
	const MOD_ACCURACY
	const MOD_EVASION
	const MOD_SP_DEF ; only used when the special split is active
	const_skip
DEF NUM_STAT_MODS EQU const_value

; Moves struct fields (see data/moves/moves.asm)
rsreset
DEF MOVE_ANIM   rb
DEF MOVE_EFFECT rb
DEF MOVE_POWER  rb
DEF MOVE_TYPE   rb
DEF MOVE_ACC    rb
DEF MOVE_PP     rb
DEF MOVE_LENGTH EQU _RS

; battle classes (wIsInBattle values)
	const_def 1
	const WILD_BATTLE
	const TRAINER_BATTLE
DEF LOST_BATTLE EQU $FF

; battle type constants (wBattleType values)
	const_def
	const BATTLE_TYPE_NORMAL  ; 0
	const BATTLE_TYPE_OLD_MAN ; 1
	const BATTLE_TYPE_SAFARI  ; 2

; damage limits before type effectiveness
DEF MIN_NEUTRAL_DAMAGE EQU 2
DEF MAX_NEUTRAL_DAMAGE EQU 999

; fixed damage constants
DEF SONICBOOM_DAMAGE   EQU 20
DEF DRAGON_RAGE_DAMAGE EQU 40

; type effectiveness factors, scaled by 10
DEF SUPER_EFFECTIVE    EQU 20
DEF MORE_EFFECTIVE     EQU 15
DEF EFFECTIVE          EQU 10
DEF NOT_VERY_EFFECTIVE EQU 05
DEF NO_EFFECT          EQU 00

; non-volatile statuses
DEF SLP_MASK EQU %111 ; 0-7 turns
	const_def 3
	const PSN ; 3
	const BRN ; 4
	const FRZ ; 5
	const PAR ; 6

DEF MAX_STAT_VALUE EQU 999

; trainer dvs
DEF ATKDEFDV_TRAINER EQU $98
DEF SPDSPCDV_TRAINER EQU $88

; wDamageMultipliers
DEF BIT_STAB_DAMAGE EQU 7
DEF EFFECTIVENESS_MASK EQU %01111111

; wPlayerBattleStatus1 or wEnemyBattleStatus1 bit flags
	const_def
	const STORING_ENERGY           ; 0 ; Bide
	const THRASHING_ABOUT          ; 1 ; Thrash, Petal Dance
	const ATTACKING_MULTIPLE_TIMES ; 2 ; e.g. Double Kick, Fury Attack
	const FLINCHED                 ; 3
	const CHARGING_UP              ; 4 ; e.g. Solar Beam, Fly
	const USING_TRAPPING_MOVE      ; 5 ; e.g. Wrap
	const INVULNERABLE             ; 6 ; charging up Fly/Dig
	const CONFUSED                 ; 7

; wPlayerBattleStatus2 or wEnemyBattleStatus2 bit flags
	const_def
	const USING_X_ACCURACY    ; 0
	const PROTECTED_BY_MIST   ; 1
	const GETTING_PUMPED      ; 2 ; Focus Energy
	const INFATUATED          ; 3 ; B9.14: ATTRACTION, JOLI SOURIRE (docs/abilities.md "Attract")
	const HAS_SUBSTITUTE_UP   ; 4
	const NEEDS_TO_RECHARGE   ; 5 ; Hyper Beam
	const USING_RAGE          ; 6
	const SEEDED              ; 7 ; Leech Seed

; wPlayerBattleStatus3 or wEnemyBattleStatus3 bit flags
	const_def
	const BADLY_POISONED      ; 0 ; Toxic
	const HAS_LIGHT_SCREEN_UP ; 1
	const HAS_REFLECT_UP      ; 2
	const TRANSFORMED         ; 3

; wBattleGXFlags (battle-scope, cleared by InitBattleVariables; the plan's layout, docs/batch9-plan.md "WRAM").
; B9.5 owns bit 4; B9.8 the others (TORCHE, DELESTAGE, side effect suppressed).
DEF BIT_BATTLE_AMULET_COIN EQU 4 ; a Pokémon holding PIECE RUNE was sent out: the prize money doubles
DEF BIT_BATTLE_FLASH_FIRE_PLAYER EQU 0 ; B9.8: TORCHE took a Fire move: the side's Fire moves x1.5 until it leaves the field
DEF BIT_BATTLE_FLASH_FIRE_ENEMY  EQU 1
DEF BIT_BATTLE_ABILITY_TEXT      EQU 6 ; B9.8: an ability said why the move failed: PrintMoveFailureText stays silent
DEF BIT_BATTLE_ENEMY_ENTRY       EQU 7 ; B9.8: the enemy's entry ability waits for the player's Pokémon to be out (battle start, shift style)
DEF BIT_BATTLE_PLAYER_ENTRY      EQU 5 ; B9.8: the player's entry ability waits for the next foe (double KO)
DEF BIT_BATTLE_UNBURDEN_PLAYER   EQU 2 ; B9.10: DELESTAGE, the side's item was used up (cleared when a Pokémon of the side is sent out)
DEF BIT_BATTLE_UNBURDEN_ENEMY    EQU 3
; wBattleGXFlags2: bits 0-3 the berry each side ate, for RECOLTE (0 none, then HELD_BERRY_*)
DEF BATTLE_BERRY_SHIFT_ENEMY EQU 2
DEF BIT_BATTLE2_MOVED_PLAYER EQU 4 ; B9.10: the side has loaded a move this turn (ANALYSTE); cleared at the turn start
DEF BIT_BATTLE2_MOVED_ENEMY  EQU 5
DEF BIT_BATTLE2_CRIT_TAKEN   EQU 6 ; B9.10: COLERIQUE's holder took a critical hit with this move (the text of the hit resets wCriticalHitOrOHKO)
; wBattleGXFlags3 bits 0-1 (B9.13; a byte of its own, B9.10 owns the free bits of wBattleGXFlags2): the side's Pokémon came in after the start of this turn (a replacement after a faint):
; it takes no part in this turn's weather tick, and a weather ability it sets lasts one tick more (the games send it out
; after the end of the turn). Set by the load hooks while the tick is pending, cleared at the start of each turn.
DEF BIT_BATTLE3_PLAYER_ARRIVED EQU 0
DEF BIT_BATTLE3_ENEMY_ARRIVED  EQU 1

; wBattleWeather (B9.13, docs/weather.md): bits 0-2 the weather, bits 3-5 the turns left, bit 6 the tick is pending
; (set when a turn's moves are chosen, cleared by the tick), bit 7 SOLARBEAM skipped its charge turn this move
; (set in the damage step, read in the same move, cleared by the next tick at the latest).
	const_def
	const WEATHER_NONE
	const WEATHER_RAIN
	const WEATHER_SUN
	const WEATHER_SAND
	const WEATHER_SNOW
DEF NUM_WEATHERS EQU const_value - 1
DEF WEATHER_TYPE_MASK     EQU %00000111
DEF WEATHER_TURNS_SHIFT   EQU 3
DEF WEATHER_TURNS_MASK    EQU %00111000
DEF WEATHER_TURN          EQU 1 << WEATHER_TURNS_SHIFT
DEF WEATHER_DURATION      EQU 5 ; the turns a weather lasts, set by a move or by an ability
DEF BIT_WEATHER_TICK_PENDING EQU 6
DEF BIT_WEATHER_SOLAR_FAST   EQU 7
; wBattleGXFlags4 (B9.14, cleared at battle start with the other two)
DEF BIT_BATTLE_BOUNCING   EQU 0 ; MIROIR MAGIK is running a bounced move (it is never bounced twice)
DEF BIT_BATTLE_GAS_PLAYER EQU 1 ; the side announced its GAZ INHIBIT. (when it goes, the foe's entry ability works again)
DEF BIT_BATTLE_GAS_ENEMY  EQU 2
; Lot 13c (stage V), RUMINANT: the berry each side ate comes back at the end of the NEXT turn. "ate" is set when the berry goes (AbilityRecordBerry),
; the start of the next turn turns it into "armed" (AbilityTurnStartV), and the holder's end of turn eats it again (AbilityCudChew).
DEF BIT_BATTLE_CUD_ATE_PLAYER   EQU 3
DEF BIT_BATTLE_CUD_ARMED_PLAYER EQU 4
DEF BIT_BATTLE_CUD_ATE_ENEMY    EQU 5
DEF BIT_BATTLE_CUD_ARMED_ENEMY  EQU 6

; Lot 13c: the battle state of the new moves' effects, MOVE_STATE_SIZE bytes for each side (wPlayerMoveState, wEnemyMoveState: ram/wram.asm,
; transient: cleared at the start of every battle by InitBattleVariables, and the part that belongs to a Pokemon (everything but the side's
; Safeguard / Spikes and the Future Sight it cast) when it leaves the field).
DEF MOVE_STATE_SIZE EQU 14
rsreset
DEF MS_FLAGS        rb ; bits MSF_*
DEF MS_PROTECT      rb ; consecutive successful PROTECT / DETECT / ENDURE (the chance halves each time)
DEF MS_PERISH       rb ; PERISH SONG count (0 = not under it; 3, 2, 1, then the Pokemon faints)
DEF MS_ENCORE       rb ; ENCORE turns left
DEF MS_ENCORE_MOVE  rb ; the encored move, low byte
DEF MS_ENCORE_HI    rb ; its high bit
DEF MS_ROLLOUT      rb ; ROLLOUT: hits already dealt in this run (0 = not rolling)
DEF MS_FURY         rb ; FURY CUTTER: consecutive hits so far
DEF MS_SAFEGUARD    rb ; RUNE PROTECT turns left (the side's)
DEF MS_SPIKES       rb ; layers of PICOTS on this side's field (the Pokemon that comes in here is hurt)
DEF MS_FUTURE       rb ; PRESCIENCE: turns left before the hit this side's Pokemon cast (0 = none)
DEF MS_FUTURE_DMG   rb 2 ; ... and its damage (big endian)
DEF MS_MISC         rb ; bits MSM_*
	ASSERT _RS == MOVE_STATE_SIZE
DEF MSF_PROTECTED    EQU 0 ; PROTECT / DETECT this turn
DEF MSF_ENDURING     EQU 1 ; TENACITE this turn
DEF MSF_DESTINY_BOND EQU 2 ; PRLVT DESTIN until the Pokemon's next move
DEF MSF_FORESEEN     EQU 3 ; CLAIRVOYANCE was cast on this Pokemon (its Ghost type is hit by Normal / Fighting, the target's evasion is ignored)
DEF MSF_NIGHTMARE    EQU 4 ; CAUCHEMAR: loses 1/4 of its HP each turn while asleep
DEF MSF_CURSED       EQU 5 ; MALEDICTION (Ghost): loses 1/4 of its HP each turn
DEF MSF_TRAPPED      EQU 6 ; REGARD NOIR / TOILE: cannot switch
DEF MSF_LOCKED_ON    EQU 7 ; this Pokemon's next move cannot miss (LIRE-ESPRIT / VERROUILLAGE)
DEF MSM_SWITCHED_IN  EQU 0 ; came in this turn (POURSUITE)
DEF MSM_MULTI        EQU 1 ; a multi-hit move of the new set is running (TRIPLE PIED / BASTON)
DEF MSM_ACTED     EQU 2 ; the Pokemon has moved this turn (PROTECT fails when the foe moved first)
DEF MSM_FURY_HIT  EQU 3 ; the last FURY CUTTER hit (the power keeps doubling while it is the Pokemon's previous move)
DEF MSM_WENT EQU 5 ; the Pokemon's turn is over this turn, whether it moved or not (PROTECT fails when the foe went first)
DEF MSM_ROLLOUT_ARMED EQU 4 ; the last ROLLOUT hit forced the next turn
