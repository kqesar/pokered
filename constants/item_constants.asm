; item ids
; indexes for:
; - ItemNames (see data/items/names.asm)
; - ItemPrices (see data/items/prices.asm)
; - TechnicalMachinePrices (see data/items/tm_prices.asm)
; - KeyItemFlags (see data/items/key_items.asm)
; - ItemUsePtrTable (see engine/items/item_effects.asm)
	const_def
	const NO_ITEM       ; $00
	const MASTER_BALL   ; $01
	const ULTRA_BALL    ; $02
	const GREAT_BALL    ; $03
	const POKE_BALL     ; $04
	const TOWN_MAP      ; $05
	const BICYCLE       ; $06
	const SURFBOARD     ; $07
	const SAFARI_BALL   ; $08
	const POKEDEX       ; $09
	const MOON_STONE    ; $0A
	const ANTIDOTE      ; $0B
	const BURN_HEAL     ; $0C
	const ICE_HEAL      ; $0D
	const AWAKENING     ; $0E
	const PARLYZ_HEAL   ; $0F
	const FULL_RESTORE  ; $10
	const MAX_POTION    ; $11
	const HYPER_POTION  ; $12
	const SUPER_POTION  ; $13
	const POTION        ; $14
; badges use item IDs (see scripts/CeruleanBadgeHouse.asm)
	const BOULDERBADGE  ; $15
DEF SAFARI_BAIT EQU BOULDERBADGE ; overload
	const CASCADEBADGE  ; $16
DEF SAFARI_ROCK EQU CASCADEBADGE ; overload
	const THUNDERBADGE  ; $17
	const RAINBOWBADGE  ; $18
	const SOULBADGE     ; $19
	const MARSHBADGE    ; $1A
	const VOLCANOBADGE  ; $1B
	const EARTHBADGE    ; $1C
	const ESCAPE_ROPE   ; $1D
	const REPEL         ; $1E
	const OLD_AMBER     ; $1F
	const FIRE_STONE    ; $20
	const THUNDER_STONE ; $21
	const WATER_STONE   ; $22
	const HP_UP         ; $23
	const PROTEIN       ; $24
	const IRON          ; $25
	const CARBOS        ; $26
	const CALCIUM       ; $27
	const RARE_CANDY    ; $28
	const DOME_FOSSIL   ; $29
	const HELIX_FOSSIL  ; $2A
	const SECRET_KEY    ; $2B
	const CABLE_LINK    ; $2C
	const BIKE_VOUCHER  ; $2D
	const X_ACCURACY    ; $2E
	const LEAF_STONE    ; $2F
	const CARD_KEY      ; $30
	const NUGGET        ; $31
	const ITEM_32       ; $32 ; unused
	const POKE_DOLL     ; $33
	const FULL_HEAL     ; $34
	const REVIVE        ; $35
	const MAX_REVIVE    ; $36
	const GUARD_SPEC    ; $37
	const SUPER_REPEL   ; $38
	const MAX_REPEL     ; $39
	const DIRE_HIT      ; $3A
	const COIN          ; $3B
	const FRESH_WATER   ; $3C
	const SODA_POP      ; $3D
	const LEMONADE      ; $3E
	const S_S_TICKET    ; $3F
	const GOLD_TEETH    ; $40
	const X_ATTACK      ; $41
	const X_DEFEND      ; $42
	const X_SPEED       ; $43
	const X_SPECIAL     ; $44
	const COIN_CASE     ; $45
	const OAKS_PARCEL   ; $46
	const ITEMFINDER    ; $47
	const SILPH_SCOPE   ; $48
	const POKE_FLUTE    ; $49
	const LIFT_KEY      ; $4A
	const EXP_ALL       ; $4B
	const OLD_ROD       ; $4C
	const GOOD_ROD      ; $4D
	const SUPER_ROD     ; $4E
	const PP_UP         ; $4F
	const ETHER         ; $50
	const MAX_ETHER     ; $51
	const ELIXER        ; $52
	const MAX_ELIXER    ; $53
	const METAL_COAT    ; $54
	const SUN_STONE     ; $55
	const ICE_STONE     ; $56
	const SHINY_STONE   ; $57
	const OVAL_STONE    ; $58
	const KINGS_ROCK    ; $59
	const DRAGON_SCALE  ; $5A
	const UP_GRADE      ; $5B
	const DUBIOUS_DISC  ; $5C
	const PROTECTOR     ; $5D
	const ELECTIRIZER   ; $5E
	const MAGMARIZER    ; $5F
	const SHINY_CHARM   ; $60 ; GX: more shiny wild Pokémon (Game Designer, Diploma)
	const TM_CASE       ; $61 ; GX: holds the TMs and HMs (engine/items/tm_case.asm)
	const KEY_STONE     ; $62 ; GX: Mega Evolution (docs/mega-evolution.md)
	const VENUSAURITE   ; $63
	const CHARIZITE_X   ; $64
	const CHARIZITE_Y   ; $65
	const BLASTOISITE   ; $66
	const BEEDRILLITE   ; $67
	const PIDGEOTITE    ; $68
	const ALAKAZITE     ; $69
	const SLOWBRONITE   ; $6A
	const GENGARITE     ; $6B
	const KANGASKHITE   ; $6C
	const PINSIRITE     ; $6D
	const GYARADOSITE   ; $6E
	const AERODACTITE   ; $6F
	const MEWTWONITE_X  ; $70
	const MEWTWONITE_Y  ; $71
	const STEELIXITE    ; $72
	const SCIZORITE     ; $73
	const TYRANITARITE  ; $74
	const AGGRONITE     ; $75
	const SALAMENCITE   ; $76
	const ZINC          ; $77 ; GX: vitamin for the Special Defense EVs (docs/batch7-natures-plan.md)
	const EVERSTONE     ; $78 ; GX: the nature of the Day Care parent that holds it passes to the egg (not a key item since B9.3)
	const MINT_LONELY  ; $79 ; GX: mints, one per nature that changes a stat plus SERIOUS: they set the nature (docs/natures.md, Mints)
	const MINT_BRAVE   ; $7A
	const MINT_ADAMANT ; $7B
	const MINT_NAUGHTY ; $7C
	const MINT_BOLD    ; $7D
	const MINT_RELAXED ; $7E
	const MINT_IMPISH  ; $7F
	const MINT_LAX     ; $80
	const MINT_TIMID   ; $81
	const MINT_HASTY   ; $82
	const MINT_SERIOUS ; $83
	const MINT_JOLLY   ; $84
	const MINT_NAIVE   ; $85
	const MINT_MODEST  ; $86
	const MINT_MILD    ; $87
	const MINT_QUIET   ; $88
	const MINT_RASH    ; $89
	const MINT_CALM    ; $8A
	const MINT_GENTLE  ; $8B
	const MINT_SASSY   ; $8C
	const MINT_CAREFUL ; $8D
	const LEFTOVERS     ; $8E ; GX (Batch 9, docs/batch9-plan.md "Held items"): the 20 new held items, named and priced by B9.3
	const BERRY         ; $8F ; usable from the bag like a POTION: +10 HP
	const GOLD_BERRY    ; $90 ; from the bag: +30 HP
	const MIRACLEBERRY  ; $91 ; from the bag: as a FULL_HEAL
	const FOCUS_BAND    ; $92
	const QUICK_CLAW    ; $93
	const SCOPE_LENS    ; $94
	const BRIGHTPOWDER  ; $95
	const EXPERT_BELT   ; $96
	const LIFE_ORB      ; $97
	const SHELL_BELL    ; $98
	const LIGHT_BALL    ; $99
	const LUCKY_PUNCH   ; $9A
	const STICK         ; $9B
	const THICK_CLUB    ; $9C
	const METAL_POWDER  ; $9D
	const LUCKY_EGG     ; $9E
	const AMULET_COIN   ; $9F
	const SMOKE_BALL    ; $A0
	const SOOTHE_BELL   ; $A1
	const DUSK_STONE    ; $A2 ; Lot 13a: the evolution items of the Johto relatives (HONCHKROW, MISMAGIUS, WEAVILE, GLISCOR, URSALUNA)
	const PEAT_BLOCK    ; $A3
	const RAZOR_CLAW    ; $A4
	const RAZOR_FANG    ; $A5
	const SQUIRTBOTTLE  ; $A6 ; Lot 14b: two of Crystal's key items the Goldenrod-Olivine story needs real (the converter's placeholder was POTION)
	const SECRETPOTION  ; $A7 ; the Cianwood pharmacy's medicine for the Lighthouse's sick Ampharos
	const CLEAR_BELL    ; $A8 ; Lot 14i: the real Johto items the Lot 14 maps use (the converter's placeholder was POTION); docs/johto-items.md
	const PASS          ; $A9 ; the Magnet Train pass (key item)
	const RED_APRICORN  ; $AA ; the seven Apricorns of Kurt (trees, ground, gifts): no effect, Kurt's makes balls of them
	const BLU_APRICORN  ; $AB
	const YLW_APRICORN  ; $AC
	const GRN_APRICORN  ; $AD
	const WHT_APRICORN  ; $AE
	const BLK_APRICORN  ; $AF
	const PNK_APRICORN  ; $B0
	const LURE_BALL     ; $B1 ; the only Apricorn ball a Lot 14 map gives (Kurt's thanks); x3 modern catch rate on Water-type targets
	const PSNCUREBERRY  ; $B2 ; held berries of Crystal: cure one status when it strikes (HeldCureBerries)
	const PRZCUREBERRY  ; $B3
	const BURNT_BERRY   ; $B4 ; cures freeze
	const ICE_BERRY     ; $B5 ; cures burn
	const MINT_BERRY    ; $B6 ; cures sleep
	const BITTER_BERRY  ; $B7 ; cures confusion
	const MOOMOO_MILK   ; $B8 ; drink: +100 HP from the bag
	const CHARCOAL      ; $B9 ; type-boost held items of Crystal: +10% damage of a move of the type (HeldTypeBoosts)
	const HARD_STONE    ; $BA
	const MAGNET        ; $BB
	const MIRACLE_SEED  ; $BC
	const MYSTIC_WATER  ; $BD
	const POISON_BARB   ; $BE
	const SHARP_BEAK    ; $BF
	const SOFT_SAND     ; $C0
	const PINK_BOW      ; $C1
	const STAR_PIECE    ; $C2 ; treasures to sell
	const STARDUST      ; $C3
	const BLACKBELT_I  ; $C4 ; Lot 15d: the 13 items of Crystal the maps named and GX had no id for (docs/johto-items.md): the type boosters of the Fighting, Dark, Dragon, Ice and Ghost types, a second range of HeldTypeBoostTypes
	const BLACKGLASSES ; $C5
	const DRAGON_FANG  ; $C6
	const NEVERMELTICE ; $C7
	const SPELL_TAG    ; $C8
	const BASEMENT_KEY ; $C9
	const BLUE_CARD    ; $CA
	const RAINBOW_WING ; $CB
	const SILVER_WING  ; $CC
	const RED_SCALE    ; $CD
	const SLOWPOKETAIL ; $CE
	const TINYMUSHROOM ; $CF
	const RAGECANDYBAR ; $D0
DEF FIRST_TYPE_BOOST_2 EQU BLACKBELT_I ; Lot 15d: the five that come after the treasures
DEF LAST_TYPE_BOOST_2 EQU SPELL_TAG
DEF FIRST_STATUS_BERRY EQU PSNCUREBERRY ; Lot 14i
DEF LAST_STATUS_BERRY EQU BITTER_BERRY
DEF FIRST_TYPE_BOOST EQU CHARCOAL
DEF LAST_TYPE_BOOST EQU PINK_BOW
DEF FIRST_APRICORN EQU RED_APRICORN
DEF LAST_APRICORN EQU PNK_APRICORN
DEF FIRST_MINT EQU MINT_LONELY
DEF LAST_MINT EQU MINT_CAREFUL
DEF NUM_MINTS EQU LAST_MINT - FIRST_MINT + 1
DEF FIRST_GX_HELD_ITEM EQU LEFTOVERS ; the 20 items of Batch 9 (which items can be held at all is B9.6's rule)
DEF LAST_GX_HELD_ITEM EQU SOOTHE_BELL
DEF MAX_ITEM_LIST_LENGTH EQU 26 ; wItemList (a shop's stock, a menu list): the count, 24 items and the $ff end (the 21 mints and the 3 post-League items of Celadon 5F; the Gym statue text it shares its bytes with takes 28)
DEF FIRST_MEGA_STONE EQU VENUSAURITE
DEF LAST_MEGA_STONE EQU SALAMENCITE
DEF NUM_ITEMS EQU const_value - 1

; I1 (11.5, docs/save-v6-plan.md): the elevator floors are NOT items any more. FLOOR_* is an index (1-14) into FloorNames
; (data/items/names.asm), listed by the elevator menu (list type ELEVATORLISTMENU, names from GetFloorName); they were the item ids
; $A2-$AF, which are free for Johto's items now (the ids below HM01 that no item has: NUM_ITEMS + 1 to HM01 - 1). Lot 13a took
; $A2-$A5 (DUSK_STONE, PEAT_BLOCK, RAZOR_CLAW, RAZOR_FANG), Lot 14b $A6-$A7 (SQUIRTBOTTLE, SECRETPOTION), Lot 14i $A8-$C3 (the last 28: ids $A8-$C3, none left; docs/johto-items.md).
	const_def 1
	const FLOOR_B2F
	const FLOOR_B1F
	const FLOOR_1F
	const FLOOR_2F
	const FLOOR_3F
	const FLOOR_4F
	const FLOOR_5F
	const FLOOR_6F
	const FLOOR_7F
	const FLOOR_8F
	const FLOOR_9F
	const FLOOR_10F
	const FLOOR_11F
	const FLOOR_B4F
DEF NUM_FLOORS EQU const_value - 1
	ASSERT NUM_ITEMS < ITEM_MACHINE, "the items run into the machine marker"

; Machines (TMs and HMs) are NOT items since Lot 15d (docs/tm-case.md, docs/johto-items.md): owning one is a bit of the TM case
; (wTMCaseFlags then wTMCaseFlags2), they never sit in a bag, a PC box, a mart list or a hand. A machine is named by its NUMBER
; (1-NUM_MACHINES), and wherever an item id travels it travels as the pair (ITEM_MACHINE, number): GiveItem takes b = ITEM_MACHINE
; and the number in c, every other routine reads the number from wMachineNum. TM_* / HM_* are MACHINE_BASE + the number, a value
; that does not fit a byte on purpose: a site that still uses one as an item id fails to assemble. The macros of data sites
; (object_event, itemball, giveitem, script_mart...) split it.
;
; Machine numbers (also the bit of the TM case and, up to NUM_TM_HM, of BASE_TMHM and wMonHLearnset: bit = number - 1):
;    1-50 TM01-TM50 (Kanto, the Gen 1 set)    51-55 HM01-HM05    56-88 TM51-TM83 (Crystal's TMs that GX lacked)    89-90 HM06-HM07
; so that every saved bit and every compatibility bit of Lot 15c-and-before keeps its meaning. The display number is what the
; player reads (CT01-CT83, CS01-CS07: GetMachineName).
DEF ITEM_MACHINE EQU $FD
DEF MACHINE_BASE EQU $100
DEF NUM_TMS EQU 50 ; the Kanto TMs
DEF NUM_HMS EQU 5 ; the Kanto HMs
DEF NUM_TM_HM EQU NUM_TMS + NUM_HMS ; the machines of BASE_TMHM and wMonHLearnset
DEF NUM_TMS_2 EQU 33 ; TM51-TM83: Crystal's TMs (their moves have no Kanto TM)
DEF NUM_HMS_2 EQU 2 ; HM06-HM07 (Whirlpool, Waterfall)
DEF NUM_MACHINES EQU NUM_TM_HM + NUM_TMS_2 + NUM_HMS_2
DEF FIRST_NEW_MACHINE EQU NUM_TM_HM + 1 ; 56
DEF TM_CASE_BYTES_1 EQU 7 ; wTMCaseFlags: bits 0-55 (machines 1-56)
DEF TM_CASE_BYTES_2 EQU 5 ; wTMCaseFlags2: bits 56-95 (machines 57-90 and 6 spare)
ASSERT TM_CASE_BYTES_1 * 8 >= NUM_TM_HM + 1 && (TM_CASE_BYTES_1 + TM_CASE_BYTES_2) * 8 >= NUM_MACHINES, "the TM case holds every machine"
DEF LEGACY_HM01 EQU $C4 ; the item ids of the machines before Lot 15d (a file of version 6 and older, MigrateMachinesToBits only)
DEF LEGACY_TM01 EQU $C9

DEF __tm__ = 0
DEF __hm__ = 0

MACRO add_machine ; \1 TM or HM, \2 the move, \3 the display number, \4 the machine number
	DEF __disp__ = \3
	DEF \1_\2 EQU MACHINE_BASE + (\4)
	DEF \2_TMNUM EQU (\4)
	DEF \1{02d:__disp__}_MOVE EQU \2
ENDM

MACRO add_tm ; TM01-TM50
	DEF __tm__ += 1
	add_machine TM, \1, __tm__, __tm__
ENDM

MACRO add_hm ; HM01-HM05
	DEF __hm__ += 1
	add_machine HM, \1, __hm__, NUM_TMS + __hm__
ENDM

MACRO add_tm2 ; TM51-TM83: machine number = display number + 5 (the five HMs sit between)
	DEF __tm__ += 1
	add_machine TM, \1, __tm__, __tm__ + NUM_HMS
ENDM

MACRO add_hm2 ; HM06-HM07
	DEF __hm__ += 1
	add_machine HM, \1, __hm__, NUM_TM_HM + NUM_TMS_2 + __hm__ - NUM_HMS
ENDM

	add_tm MEGA_PUNCH
	add_tm RAZOR_WIND
	add_tm SWORDS_DANCE
	add_tm WHIRLWIND
	add_tm MEGA_KICK
	add_tm TOXIC
	add_tm HORN_DRILL
	add_tm BODY_SLAM
	add_tm TAKE_DOWN
	add_tm DOUBLE_EDGE
	add_tm BUBBLEBEAM
	add_tm WATER_GUN
	add_tm ICE_BEAM
	add_tm BLIZZARD
	add_tm HYPER_BEAM
	add_tm PAY_DAY
	add_tm SUBMISSION
	add_tm COUNTER
	add_tm SEISMIC_TOSS
	add_tm RAGE
	add_tm MEGA_DRAIN
	add_tm SOLARBEAM
	add_tm DRAGON_RAGE
	add_tm THUNDERBOLT
	add_tm THUNDER
	add_tm EARTHQUAKE
	add_tm FISSURE
	add_tm DIG
	add_tm PSYCHIC_M
	add_tm TELEPORT
	add_tm MIMIC
	add_tm DOUBLE_TEAM
	add_tm REFLECT
	add_tm BIDE
	add_tm METRONOME
	add_tm SELFDESTRUCT
	add_tm EGG_BOMB
	add_tm FIRE_BLAST
	add_tm SWIFT
	add_tm SKULL_BASH
	add_tm SOFTBOILED
	add_tm DREAM_EATER
	add_tm SKY_ATTACK
	add_tm REST
	add_tm THUNDER_WAVE
	add_tm PSYWAVE
	add_tm EXPLOSION
	add_tm ROCK_SLIDE
	add_tm TRI_ATTACK
	add_tm SUBSTITUTE
ASSERT __tm__ == NUM_TMS, "NUM_TMS ({d:NUM_TMS}) does not match the number of add_tm definitions"

	add_hm CUT
	add_hm FLY
	add_hm SURF
	add_hm STRENGTH
	add_hm FLASH
ASSERT __hm__ == NUM_HMS

; Crystal's TMs whose move has no Kanto TM, in the order of Crystal's own numbers (its TM01 is GX's TM51...)
	add_tm2 DYNAMICPUNCH
	add_tm2 HEADBUTT
	add_tm2 ROLLOUT
	add_tm2 ROAR
	add_tm2 ROCK_SMASH
	add_tm2 HIDDEN_POWER
	add_tm2 SUNNY_DAY
	add_tm2 SWEET_SCENT
	add_tm2 SNORE
	add_tm2 ICY_WIND
	add_tm2 PROTECT
	add_tm2 RAIN_DANCE
	add_tm2 ENDURE
	add_tm2 FRUSTRATION
	add_tm2 IRON_TAIL
	add_tm2 DRAGONBREATH
	add_tm2 RETURN
	add_tm2 SHADOW_BALL
	add_tm2 MUD_SLAP
	add_tm2 ICE_PUNCH
	add_tm2 SWAGGER
	add_tm2 SLEEP_TALK
	add_tm2 SLUDGE_BOMB
	add_tm2 SANDSTORM
	add_tm2 DEFENSE_CURL
	add_tm2 THUNDERPUNCH
	add_tm2 DETECT
	add_tm2 ATTRACT
	add_tm2 THIEF
	add_tm2 STEEL_WING
	add_tm2 FIRE_PUNCH
	add_tm2 FURY_CUTTER
	add_tm2 NIGHTMARE
ASSERT __tm__ == NUM_TMS + NUM_TMS_2

	add_hm2 WHIRLPOOL ; Crystal's HM06
	add_hm2 WATERFALL ; Crystal's HM07
ASSERT __hm__ == NUM_HMS + NUM_HMS_2

; 50 + 5 Kanto machines = 55 flags per Pokémon (7 bytes, one bit left over); the 35 new ones have their own table (TMCompat)
DEF UNUSED_TMNUM EQU NUM_TM_HM + 1

DEF MAX_HIDDEN_ITEMS EQU 112
DEF MAX_HIDDEN_COINS EQU 16
