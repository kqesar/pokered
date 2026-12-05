; move ids
; indexes for:
; - Moves (see data/moves/moves.asm)
; - MoveNames (see data/moves/names.asm)
; - AttackAnimationPointers (see data/moves/animations.asm)
; - MoveSoundTable (see data/moves/sfx.asm)
	const_def
	const NO_MOVE      ; 00
	const POUND        ; 01
	const KARATE_CHOP  ; 02
	const DOUBLESLAP   ; 03
	const COMET_PUNCH  ; 04
	const MEGA_PUNCH   ; 05
	const PAY_DAY      ; 06
	const FIRE_PUNCH   ; 07
	const ICE_PUNCH    ; 08
	const THUNDERPUNCH ; 09
	const SCRATCH      ; 0a
	const VICEGRIP     ; 0b
	const GUILLOTINE   ; 0c
	const RAZOR_WIND   ; 0d
	const SWORDS_DANCE ; 0e
	const CUT          ; 0f
	const GUST         ; 10
	const WING_ATTACK  ; 11
	const WHIRLWIND    ; 12
	const FLY          ; 13
	const BIND         ; 14
	const SLAM         ; 15
	const VINE_WHIP    ; 16
	const STOMP        ; 17
	const DOUBLE_KICK  ; 18
	const MEGA_KICK    ; 19
	const JUMP_KICK    ; 1a
	const ROLLING_KICK ; 1b
	const SAND_ATTACK  ; 1c
	const HEADBUTT     ; 1d
	const HORN_ATTACK  ; 1e
	const FURY_ATTACK  ; 1f
	const HORN_DRILL   ; 20
	const TACKLE       ; 21
	const BODY_SLAM    ; 22
	const WRAP         ; 23
	const TAKE_DOWN    ; 24
	const THRASH       ; 25
	const DOUBLE_EDGE  ; 26
	const TAIL_WHIP    ; 27
	const POISON_STING ; 28
	const TWINEEDLE    ; 29
	const PIN_MISSILE  ; 2a
	const LEER         ; 2b
	const BITE         ; 2c
	const GROWL        ; 2d
	const ROAR         ; 2e
	const SING         ; 2f
	const SUPERSONIC   ; 30
	const SONICBOOM    ; 31
	const DISABLE      ; 32
	const ACID         ; 33
	const EMBER        ; 34
	const FLAMETHROWER ; 35
	const MIST         ; 36
	const WATER_GUN    ; 37
	const HYDRO_PUMP   ; 38
	const SURF         ; 39
	const ICE_BEAM     ; 3a
	const BLIZZARD     ; 3b
	const PSYBEAM      ; 3c
	const BUBBLEBEAM   ; 3d
	const AURORA_BEAM  ; 3e
	const HYPER_BEAM   ; 3f
	const PECK         ; 40
	const DRILL_PECK   ; 41
	const SUBMISSION   ; 42
	const LOW_KICK     ; 43
	const COUNTER      ; 44
	const SEISMIC_TOSS ; 45
	const STRENGTH     ; 46
	const ABSORB       ; 47
	const MEGA_DRAIN   ; 48
	const LEECH_SEED   ; 49
	const GROWTH       ; 4a
	const RAZOR_LEAF   ; 4b
	const SOLARBEAM    ; 4c
	const POISONPOWDER ; 4d
	const STUN_SPORE   ; 4e
	const SLEEP_POWDER ; 4f
	const PETAL_DANCE  ; 50
	const STRING_SHOT  ; 51
	const DRAGON_RAGE  ; 52
	const FIRE_SPIN    ; 53
	const THUNDERSHOCK ; 54
	const THUNDERBOLT  ; 55
	const THUNDER_WAVE ; 56
	const THUNDER      ; 57
	const ROCK_THROW   ; 58
	const EARTHQUAKE   ; 59
	const FISSURE      ; 5a
	const DIG          ; 5b
	const TOXIC        ; 5c
	const CONFUSION    ; 5d
	const PSYCHIC_M    ; 5e
	const HYPNOSIS     ; 5f
	const MEDITATE     ; 60
	const AGILITY      ; 61
	const QUICK_ATTACK ; 62
	const RAGE         ; 63
	const TELEPORT     ; 64
	const NIGHT_SHADE  ; 65
	const MIMIC        ; 66
	const SCREECH      ; 67
	const DOUBLE_TEAM  ; 68
	const RECOVER      ; 69
	const HARDEN       ; 6a
	const MINIMIZE     ; 6b
	const SMOKESCREEN  ; 6c
	const CONFUSE_RAY  ; 6d
	const WITHDRAW     ; 6e
	const DEFENSE_CURL ; 6f
	const BARRIER      ; 70
	const LIGHT_SCREEN ; 71
	const HAZE         ; 72
	const REFLECT      ; 73
	const FOCUS_ENERGY ; 74
	const BIDE         ; 75
	const METRONOME    ; 76
	const MIRROR_MOVE  ; 77
	const SELFDESTRUCT ; 78
	const EGG_BOMB     ; 79
	const LICK         ; 7a
	const SMOG         ; 7b
	const SLUDGE       ; 7c
	const BONE_CLUB    ; 7d
	const FIRE_BLAST   ; 7e
	const WATERFALL    ; 7f
	const CLAMP        ; 80
	const SWIFT        ; 81
	const SKULL_BASH   ; 82
	const SPIKE_CANNON ; 83
	const CONSTRICT    ; 84
	const AMNESIA      ; 85
	const KINESIS      ; 86
	const SOFTBOILED   ; 87
	const HI_JUMP_KICK ; 88
	const GLARE        ; 89
	const DREAM_EATER  ; 8a
	const POISON_GAS   ; 8b
	const BARRAGE      ; 8c
	const LEECH_LIFE   ; 8d
	const LOVELY_KISS  ; 8e
	const SKY_ATTACK   ; 8f
	const TRANSFORM    ; 90
	const BUBBLE       ; 91
	const DIZZY_PUNCH  ; 92
	const SPORE        ; 93
	const FLASH        ; 94
	const PSYWAVE      ; 95
	const SPLASH       ; 96
	const ACID_ARMOR   ; 97
	const CRABHAMMER   ; 98
	const EXPLOSION    ; 99
	const FURY_SWIPES  ; 9a
	const BONEMERANG   ; 9b
	const REST         ; 9c
	const ROCK_SLIDE   ; 9d
	const HYPER_FANG   ; 9e
	const SHARPEN      ; 9f
	const CONVERSION   ; a0
	const TRI_ATTACK   ; a1
	const SUPER_FANG   ; a2
	const SLASH        ; a3
	const SUBSTITUTE   ; a4
	const STRUGGLE     ; a5
	const CRUNCH       ; a6
	const DARK_PULSE   ; a7
	const NIGHT_SLASH  ; a8
	const FEINT_ATTACK ; a9
	const IRON_TAIL    ; aa
	const METAL_CLAW   ; ab
	const IRON_HEAD    ; ac
	const FLASH_CANNON ; ad
	const METEOR_MASH  ; ae
	const MOONBLAST    ; af
	const DAZZLING_GLEAM ; b0
	const PLAY_ROUGH   ; b1
	const DRAINING_KISS ; b2
	const CHARM        ; b3
	const SWEET_KISS   ; b4
	const FAIRY_WIND   ; b5
	const DRAGON_CLAW  ; b6
	const OUTRAGE      ; b7
	const DRAGON_PULSE ; b8
	const DRAGONBREATH ; b9
	const SHADOW_BALL  ; ba
	const SHADOW_CLAW  ; bb
	const X_SCISSOR    ; bc
	const ZEN_HEADBUTT ; bd
	const RETURN       ; be
	const FRUSTRATION  ; bf
	const HIDDEN_POWER ; c0
	const RAIN_DANCE   ; c1
	const SUNNY_DAY    ; c2
	const SANDSTORM    ; c3
	const SNOWSCAPE    ; c4
	const ATTRACT      ; c5
DEF NUM_ATTACKS EQU const_value - 1

; Move Tutor (engine/events/move_tutor.asm): every move after STRUGGLE, in two lists that share the tables (one row
; per move from FIRST_TUTOR_MOVE). List 1 is CRUNCH..HIDDEN_POWER (27, the most wBuffer holds); list 2 is the
; weather moves and ATTRACTION (B9.12), taught by another NPC of Mr. Psychic's house.
DEF FIRST_TUTOR_MOVE EQU CRUNCH
DEF FIRST_TUTOR_MOVE_2 EQU RAIN_DANCE
DEF NUM_TUTOR_MOVES EQU FIRST_TUTOR_MOVE_2 - FIRST_TUTOR_MOVE ; list 1
DEF NUM_TUTOR_MOVES_2 EQU NUM_ATTACKS - FIRST_TUTOR_MOVE_2 + 1
DEF NUM_TUTOR_ROWS EQU NUM_ATTACKS - FIRST_TUTOR_MOVE + 1 ; rows of TutorMovePrices and TutorCompatibility

DEF CANNOT_MOVE EQU $ff

; The Move Reminder lists moves through the list menu, whose entries are bytes: a move of 256 and above is listed as the entry
; REMIND_NEW_FIRST + k, and wMoveRemap[k] is its low byte (RemindEntryToMove, in home/moves16.asm, turns an entry back into a move).
; No animation id or move id is in $F0-$FD, and a species learns well under 14 of the new moves.
DEF REMIND_NEW_FIRST EQU $f0
DEF REMIND_NEW_MAX EQU $fe - REMIND_NEW_FIRST

; 9-bit moves (11.5, docs/moves16.md): the 70 new moves are $101-$146 (the high bit of a move is bit 4+slot of struct byte
; MON_BALL). Deviation from the frozen plan, which had $100-$145: a move whose low byte is $00 would read as an empty slot
; (`and a` on the low byte ends every move list), so $100 is never a move, as $0100 is never a species.
DEF FIRST_NEW_MOVE EQU $101
DEF LAST_NEW_MOVE EQU $146
; Lot 13a: the names of the 70 new moves (docs/save-v6-plan.md "The 70 new moves", Crystal's order): SKETCH = FIRST_NEW_MOVE ... BEAT_UP = LAST_NEW_MOVE.
; The Johto learnsets name them (learn_move_hi). Only the constants: the release has no row for them (NUM_NEW_MOVES 0, the Johto species are
; unreachable there) and the debug ROM answers each with its ESSAI clone row, until the rows and effects are written.
DEF SKETCH EQU FIRST_NEW_MOVE + 0
DEF TRIPLE_KICK EQU FIRST_NEW_MOVE + 1
DEF THIEF EQU FIRST_NEW_MOVE + 2
DEF SPIDER_WEB EQU FIRST_NEW_MOVE + 3
DEF MIND_READER EQU FIRST_NEW_MOVE + 4
DEF NIGHTMARE EQU FIRST_NEW_MOVE + 5
DEF FLAME_WHEEL EQU FIRST_NEW_MOVE + 6
DEF SNORE EQU FIRST_NEW_MOVE + 7
DEF CURSE EQU FIRST_NEW_MOVE + 8
DEF FLAIL EQU FIRST_NEW_MOVE + 9
DEF CONVERSION2 EQU FIRST_NEW_MOVE + 10
DEF AEROBLAST EQU FIRST_NEW_MOVE + 11
DEF COTTON_SPORE EQU FIRST_NEW_MOVE + 12
DEF REVERSAL EQU FIRST_NEW_MOVE + 13
DEF SPITE EQU FIRST_NEW_MOVE + 14
DEF POWDER_SNOW EQU FIRST_NEW_MOVE + 15
DEF PROTECT EQU FIRST_NEW_MOVE + 16
DEF MACH_PUNCH EQU FIRST_NEW_MOVE + 17
DEF SCARY_FACE EQU FIRST_NEW_MOVE + 18
DEF BELLY_DRUM EQU FIRST_NEW_MOVE + 19
DEF SLUDGE_BOMB EQU FIRST_NEW_MOVE + 20
DEF MUD_SLAP EQU FIRST_NEW_MOVE + 21
DEF OCTAZOOKA EQU FIRST_NEW_MOVE + 22
DEF SPIKES EQU FIRST_NEW_MOVE + 23
DEF ZAP_CANNON EQU FIRST_NEW_MOVE + 24
DEF FORESIGHT EQU FIRST_NEW_MOVE + 25
DEF DESTINY_BOND EQU FIRST_NEW_MOVE + 26
DEF PERISH_SONG EQU FIRST_NEW_MOVE + 27
DEF ICY_WIND EQU FIRST_NEW_MOVE + 28
DEF DETECT EQU FIRST_NEW_MOVE + 29
DEF BONE_RUSH EQU FIRST_NEW_MOVE + 30
DEF LOCK_ON EQU FIRST_NEW_MOVE + 31
DEF GIGA_DRAIN EQU FIRST_NEW_MOVE + 32
DEF ENDURE EQU FIRST_NEW_MOVE + 33
DEF ROLLOUT EQU FIRST_NEW_MOVE + 34
DEF FALSE_SWIPE EQU FIRST_NEW_MOVE + 35
DEF SWAGGER EQU FIRST_NEW_MOVE + 36
DEF MILK_DRINK EQU FIRST_NEW_MOVE + 37
DEF SPARK EQU FIRST_NEW_MOVE + 38
DEF FURY_CUTTER EQU FIRST_NEW_MOVE + 39
DEF STEEL_WING EQU FIRST_NEW_MOVE + 40
DEF MEAN_LOOK EQU FIRST_NEW_MOVE + 41
DEF SLEEP_TALK EQU FIRST_NEW_MOVE + 42
DEF HEAL_BELL EQU FIRST_NEW_MOVE + 43
DEF PRESENT EQU FIRST_NEW_MOVE + 44
DEF SAFEGUARD EQU FIRST_NEW_MOVE + 45
DEF PAIN_SPLIT EQU FIRST_NEW_MOVE + 46
DEF SACRED_FIRE EQU FIRST_NEW_MOVE + 47
DEF MAGNITUDE EQU FIRST_NEW_MOVE + 48
DEF DYNAMICPUNCH EQU FIRST_NEW_MOVE + 49
DEF MEGAHORN EQU FIRST_NEW_MOVE + 50
DEF BATON_PASS EQU FIRST_NEW_MOVE + 51
DEF ENCORE EQU FIRST_NEW_MOVE + 52
DEF PURSUIT EQU FIRST_NEW_MOVE + 53
DEF RAPID_SPIN EQU FIRST_NEW_MOVE + 54
DEF SWEET_SCENT EQU FIRST_NEW_MOVE + 55
DEF VITAL_THROW EQU FIRST_NEW_MOVE + 56
DEF MORNING_SUN EQU FIRST_NEW_MOVE + 57
DEF SYNTHESIS EQU FIRST_NEW_MOVE + 58
DEF MOONLIGHT EQU FIRST_NEW_MOVE + 59
DEF CROSS_CHOP EQU FIRST_NEW_MOVE + 60
DEF TWISTER EQU FIRST_NEW_MOVE + 61
DEF MIRROR_COAT EQU FIRST_NEW_MOVE + 62
DEF PSYCH_UP EQU FIRST_NEW_MOVE + 63
DEF EXTREMESPEED EQU FIRST_NEW_MOVE + 64
DEF ANCIENTPOWER EQU FIRST_NEW_MOVE + 65
DEF FUTURE_SIGHT EQU FIRST_NEW_MOVE + 66
DEF ROCK_SMASH EQU FIRST_NEW_MOVE + 67
DEF WHIRLPOOL EQU FIRST_NEW_MOVE + 68
DEF BEAT_UP EQU FIRST_NEW_MOVE + 69
ASSERT BEAT_UP == LAST_NEW_MOVE, "the 70 new moves are FIRST_NEW_MOVE to LAST_NEW_MOVE"
DEF LAST_NEW_MOVE_LOW EQU LOW(LAST_NEW_MOVE) ; a Kanto id above this can never be the low byte of a new move: `cp STRUGGLE` is safe
DEF NUM_NEW_MOVES EQU LAST_NEW_MOVE - FIRST_NEW_MOVE + 1 ; the 70 moves of Lot 13c (data/moves/new_moves.asm)
; the three moves the learnset of TEST_MON_1 teaches at levels 98-100 (data/pokemon/evos_moves_test.asm), debug ROM: moves of 256 and above for the learnset readers' tests
DEF TEST_MOVE_1 EQU SKETCH
DEF TEST_MOVE_2 EQU TRIPLE_KICK
DEF TEST_MOVE_3 EQU THIEF

	; Moves do double duty as animation identifiers.

	const SHOWPIC_ANIM
	const STATUS_AFFECTED_ANIM
	const ANIM_A8
	const ENEMY_HUD_SHAKE_ANIM
	const TRADE_BALL_DROP_ANIM
	const TRADE_BALL_SHAKE_ANIM
	const TRADE_BALL_TILT_ANIM
	const TRADE_BALL_POOF_ANIM
	const XSTATITEM_ANIM ; use X Attack/Defense/Speed/Special
	const XSTATITEM_DUPLICATE_ANIM
	const SHRINKING_SQUARE_ANIM
	const ANIM_B1
	const ANIM_B2
	const ANIM_B3
	const ANIM_B4
	const ANIM_B5
	const ANIM_B6
	const ANIM_B7
	const ANIM_B8
	const ANIM_B9
	const BURN_PSN_ANIM ; Plays when a monster is burned or poisoned
	const ANIM_BB
	const SLP_PLAYER_ANIM
	const SLP_ANIM ; sleeping monster
	const CONF_PLAYER_ANIM
	const CONF_ANIM ; confused monster
	const SLIDE_DOWN_ANIM
	const TOSS_ANIM ; toss Poké Ball
	const SHAKE_ANIM ; shaking Poké Ball when catching monster
	const POOF_ANIM ; puff of smoke
	const BLOCKBALL_ANIM ; trainer knocks away Poké Ball
	const GREATTOSS_ANIM ; toss Great Ball
	const ULTRATOSS_ANIM ; toss Ultra Ball or Master Ball
	const SHAKE_SCREEN_ANIM
	const HIDEPIC_ANIM ; monster disappears
	const ROCK_ANIM ; throw rock
	const BAIT_ANIM ; throw bait

DEF NUM_ATTACK_ANIMS EQU const_value - 1
