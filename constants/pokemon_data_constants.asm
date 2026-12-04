; base data struct members (see data/pokemon/base_stats/*.asm)
rsreset
DEF BASE_DEX_NO      rb
DEF BASE_STATS       rb NUM_STATS
rsset BASE_STATS
DEF BASE_HP          rb
DEF BASE_ATK         rb
DEF BASE_DEF         rb
DEF BASE_SPD         rb
DEF BASE_SPC         rb
DEF BASE_TYPES       rw
rsset BASE_TYPES
DEF BASE_TYPE_1      rb
DEF BASE_TYPE_2      rb
DEF BASE_CATCH_RATE  rb
DEF BASE_EXP         rb
DEF BASE_PIC_SIZE    rb
DEF BASE_FRONTPIC    rw
DEF BASE_BACKPIC     rw
DEF BASE_MOVES       rb NUM_MOVES
DEF BASE_GROWTH_RATE rb
DEF BASE_TMHM        rb (NUM_TM_HM + 7) / 8
                     rb_skip
DEF BASE_DATA_SIZE EQU _RS

; party_struct members (see macros/ram.asm)
rsreset
DEF MON_SPECIES    rb
DEF MON_HP         rw
DEF MON_BOX_LEVEL  rb
DEF MON_STATUS     rb
DEF MON_TYPE       rw
rsset MON_TYPE
DEF MON_TYPE1      rb
DEF MON_TYPE2      rb
DEF MON_HAPPINESS  rb
DEF MON_MOVES      rb NUM_MOVES
DEF MON_OTID       rw
DEF MON_EXP        rb 3
; Save version 4 (docs/natures.md): the 5 stat exp words became 6 EVs (1 byte each), the nature
; and 3 reserved bytes. The old MON_*_EXP names are gone on purpose: a reader that still
; assumes stat exp does not assemble.
DEF MON_EVS        EQU _RS ; the base pointer CalcStat takes is MON_EVS - 1
DEF MON_HP_EV      rb
DEF MON_ATK_EV     rb
DEF MON_DEF_EV     rb
DEF MON_SPE_EV     rb
DEF MON_SPA_EV     rb
DEF MON_SPDEF_EV   rb
; Save version 5 (Batch 9, docs/save-v5.md): the 3 bytes reserved by v4 got a meaning, and bits 5-6 of the
; nature byte. A v4 file has 0 in all of them, which means "no item, a POKé BALL, the derived ability slot".
DEF MON_NATURE     rb ; NATURE_MASK: the nature, bit BIT_NATURE_V4: always 1, ABILITY_SLOT_MASK: the ability slot
DEF MON_ITEM       rb ; the held item, 0 = none
DEF MON_BALL       rb ; BALL_MASK: the ball it was caught in (BALL_CODE_*); bits 4-7 (MOVE_HI_MASK): the high bit of each move (11.5)
DEF MON_SPECIES_HI rb ; the species high byte (11.4, model H: 0 for every species below 256; v5 kept it 0 for this)
DEF MON_DVS        rw
DEF MON_PP         rb NUM_MOVES
DEF BOXMON_STRUCT_LENGTH EQU _RS ; $21
DEF MON_LEVEL      rb
DEF MON_STATS      rw NUM_STATS
rsset MON_STATS
DEF MON_MAXHP      rw
DEF MON_ATK        rw
DEF MON_DEF        rw
DEF MON_SPD        rw
DEF MON_SPC        rw
DEF PARTYMON_STRUCT_LENGTH EQU _RS ; $2c

DEF PARTY_LENGTH EQU 6

; MON_BALL (save v5, docs/batch9-plan.md D14): bits 0-3, a code that is not the item ID, so that 0 is the POKé
; BALL of every Pokémon older than v5, of a gift and of an in-game trade. 5-15 are kept for the Johto balls.
DEF BALL_MASK EQU %00001111
; 11.5, 9-bit moves: bit MOVE_HI_SHIFT + j of MON_BALL is the high bit of move j (0-3). A v5 file has 0 there. The same layout is
; used by every packed copy (wBattleMonMovesHi, wMovesHi...), so a struct goes in and out with one byte and a mask.
DEF MOVE_HI_SHIFT EQU 4
DEF MOVE_HI_MASK EQU %11110000
	const_def
	const BALL_CODE_POKE   ; 0
	const BALL_CODE_GREAT  ; 1
	const BALL_CODE_ULTRA  ; 2
	const BALL_CODE_MASTER ; 3
	const BALL_CODE_SAFARI ; 4
DEF NUM_BALL_CODES EQU const_value

DEF MONS_PER_BOX EQU 20
DEF NUM_BOXES    EQU 12

DEF HOF_MON           EQU $10
; a recorded Pokémon: species, level, NAME_LENGTH of name, then 3 spare bytes; the first one is the species high byte (11.4)
DEF HOF_MON_SPECIES_HI EQU 13
DEF HOF_TEAM          EQU PARTY_LENGTH * HOF_MON
DEF HOF_TEAM_CAPACITY EQU 50

; mon data locations
; Note that some values are not supported by all functions that use these values.
	const_def
	const PLAYER_PARTY_DATA ; 0
	const ENEMY_PARTY_DATA  ; 1
	const BOX_DATA          ; 2
	const DAYCARE_DATA      ; 3
	const BATTLE_MON_DATA   ; 4

; Evolution types
	const_def 1
	const EVOLVE_LEVEL ; 1
	const EVOLVE_ITEM  ; 2
	const EVOLVE_TRADE ; 3
	const EVOLVE_STAT  ; 4 (Tyrogue: level, ATK_*_DEF, species)
	const EVOLVE_HAPPINESS ; 5 (TR_*, species; happiness >= HAPPINESS_TO_EVOLVE)

; the size of an evolution entry, its species word (evo_species, 2 bytes) included
DEF EVO_LEVEL_SIZE     EQU 4 ; type, level, species
DEF EVO_ITEM_SIZE      EQU 5 ; type, item, minimum level, species
DEF EVO_TRADE_SIZE     EQU 4 ; type, minimum level, species
DEF EVO_STAT_SIZE      EQU 5 ; type, level, ATK_*_DEF, species
DEF EVO_HAPPINESS_SIZE EQU 4 ; type, TR_*, species
DEF MAX_EVO_ENTRY_SIZE EQU EVO_ITEM_SIZE

; EVOLVE_HAPPINESS time conditions, as in pokecrystal (the time of day is wTimeOfDay)
	const_def 1
	const TR_ANYTIME ; 1
	const TR_MORNDAY ; 2 (morning or day, not at night)
	const TR_NITE    ; 3 (night only)

; EVOLVE_STAT comparisons of Attack and Defense
	const_def 1
	const ATK_GT_DEF ; 1
	const ATK_LT_DEF ; 2
	const ATK_EQ_DEF ; 3

; evolution data (see data/pokemon/evos_moves.asm)
DEF NUM_EVOS_IN_BUFFER EQU 3

; wMonHGrowthRate values
; GrowthRateTable indexes (see data/growth_rates.asm)
	const_def
	const GROWTH_MEDIUM_FAST
	const GROWTH_SLIGHTLY_FAST
	const GROWTH_SLIGHTLY_SLOW
	const GROWTH_MEDIUM_SLOW
	const GROWTH_FAST
	const GROWTH_SLOW
DEF NUM_GROWTH_RATES EQU const_value

; wild data (see data/wild/maps/*.asm)
DEF NUM_WILDMONS EQU 10
DEF WILDDATA_LENGTH EQU 1 + NUM_WILDMONS * 2
; grass (GX): 3 encounter rates (morning, day, night), then 3 tables of NUM_WILDMONS * 2 bytes
DEF GRASSDATA_LENGTH EQU 3 + 3 * NUM_WILDMONS * 2

; PP in box_struct (see macros/ram.asm)
DEF PP_UP_MASK EQU %11000000 ; number of PP Up used
DEF PP_MASK    EQU %00111111 ; currently remaining PP

; happiness (GX, batch 5: Crystal's friendship, see docs/happiness.md)
; ChangeHappiness events (rows of HappinessChanges, Crystal's order minus the
; items and the "level up where it was caught" row Gen 1 cannot have)
	const_def 1
	const HAPPINESS_GAINLEVEL         ; 01
	const HAPPINESS_USEDITEM          ; 02 (vitamins)
	const HAPPINESS_USEDXITEM         ; 03
	const HAPPINESS_GYMBATTLE         ; 04
	const HAPPINESS_LEARNMOVE         ; 05
	const HAPPINESS_FAINTED           ; 06
	const HAPPINESS_POISONFAINT       ; 07
	const HAPPINESS_BEATENBYSTRONGFOE ; 08
	const HAPPINESS_OLDERCUT1         ; 09 (haircut brothers, B5.11)
	const HAPPINESS_OLDERCUT2         ; 0a
	const HAPPINESS_OLDERCUT3         ; 0b
	const HAPPINESS_YOUNGCUT1         ; 0c
	const HAPPINESS_YOUNGCUT2         ; 0d
	const HAPPINESS_YOUNGCUT3         ; 0e
	const HAPPINESS_GROOMING          ; 0f (Daisy, B5.11)
DEF NUM_HAPPINESS_CHANGES EQU const_value - 1

; significant happiness values
DEF BASE_HAPPINESS        EQU 70
DEF HAPPINESS_TO_EVOLVE   EQU 220
DEF HAPPINESS_THRESHOLD_1 EQU 100
DEF HAPPINESS_THRESHOLD_2 EQU 200
