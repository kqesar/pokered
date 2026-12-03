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
DEF FIRST_MINT EQU MINT_LONELY
DEF LAST_MINT EQU MINT_CAREFUL
DEF NUM_MINTS EQU LAST_MINT - FIRST_MINT + 1
DEF FIRST_GX_HELD_ITEM EQU LEFTOVERS ; the 20 items of Batch 9 (which items can be held at all is B9.6's rule)
DEF LAST_GX_HELD_ITEM EQU SOOTHE_BELL
DEF MAX_ITEM_LIST_LENGTH EQU 26 ; wItemList (a shop's stock, a menu list): the count, 24 items and the $ff end (the 21 mints and the 3 post-League items of Celadon 5F; the Gym statue text it shares its bytes with takes 28)
DEF FIRST_MEGA_STONE EQU VENUSAURITE
DEF LAST_MEGA_STONE EQU SALAMENCITE
DEF NUM_ITEMS EQU const_value - 1

; elevator floors use item IDs (see scripts/CeladonMartElevator.asm and scripts/SilphCoElevator.asm); never in the bag, so
; they move up when items are added (B8.4: $54 -> $8E, B9.3: $8E -> $A2) without touching a save
	const FLOOR_B2F     ; $A2
	const FLOOR_B1F     ; $A3
	const FLOOR_1F      ; $A4
	const FLOOR_2F      ; $A5
	const FLOOR_3F      ; $A6
	const FLOOR_4F      ; $A7
	const FLOOR_5F      ; $A8
	const FLOOR_6F      ; $A9
	const FLOOR_7F      ; $AA
	const FLOOR_8F      ; $AB
	const FLOOR_9F      ; $AC
	const FLOOR_10F     ; $AD
	const FLOOR_11F     ; $AE
	const FLOOR_B4F     ; $AF
DEF NUM_FLOORS EQU const_value - 1 - NUM_ITEMS
	ASSERT const_value <= $C4, "the floors run into the HMs"

	const_next $C4

; HMs are defined before TMs, so the actual number of TM definitions
; is not yet available. The TM quantity is hard-coded here and must
; match the actual number below.
DEF NUM_TMS EQU 50

DEF __tmhm_value__ = NUM_TMS + 1

MACRO add_tmnum
	DEF \1_TMNUM EQU __tmhm_value__
	DEF __tmhm_value__ += 1
ENDM

MACRO add_hm
; Defines three constants:
; - HM_\1: the item id, starting at $C4
; - \1_TMNUM: the learnable TM/HM flag, starting at 51
; - HM##_MOVE: alias for the move id, equal to the value of \1
	const HM_\1
	DEF HM_VALUE = __tmhm_value__ - NUM_TMS
	DEF HM{02d:HM_VALUE}_MOVE EQU \1
	add_tmnum \1
ENDM

DEF HM01 EQU const_value
	add_hm CUT          ; $C4
	add_hm FLY          ; $C5
	add_hm SURF         ; $C6
	add_hm STRENGTH     ; $C7
	add_hm FLASH        ; $C8
DEF NUM_HMS EQU const_value - HM01

DEF __tmhm_value__ = 1

MACRO add_tm
; Defines three constants:
; - TM_\1: the item id, starting at $C9
; - \1_TMNUM: the learnable TM/HM flag, starting at 1
; - TM##_MOVE: alias for the move id, equal to the value of \1
	const TM_\1
	DEF TM{02d:__tmhm_value__}_MOVE EQU \1
	add_tmnum \1
ENDM

DEF TM01 EQU const_value
	add_tm MEGA_PUNCH   ; $C9
	add_tm RAZOR_WIND   ; $CA
	add_tm SWORDS_DANCE ; $CB
	add_tm WHIRLWIND    ; $CC
	add_tm MEGA_KICK    ; $CD
	add_tm TOXIC        ; $CE
	add_tm HORN_DRILL   ; $CF
	add_tm BODY_SLAM    ; $D0
	add_tm TAKE_DOWN    ; $D1
	add_tm DOUBLE_EDGE  ; $D2
	add_tm BUBBLEBEAM   ; $D3
	add_tm WATER_GUN    ; $D4
	add_tm ICE_BEAM     ; $D5
	add_tm BLIZZARD     ; $D6
	add_tm HYPER_BEAM   ; $D7
	add_tm PAY_DAY      ; $D8
	add_tm SUBMISSION   ; $D9
	add_tm COUNTER      ; $DA
	add_tm SEISMIC_TOSS ; $DB
	add_tm RAGE         ; $DC
	add_tm MEGA_DRAIN   ; $DD
	add_tm SOLARBEAM    ; $DE
	add_tm DRAGON_RAGE  ; $DF
	add_tm THUNDERBOLT  ; $E0
	add_tm THUNDER      ; $E1
	add_tm EARTHQUAKE   ; $E2
	add_tm FISSURE      ; $E3
	add_tm DIG          ; $E4
	add_tm PSYCHIC_M    ; $E5
	add_tm TELEPORT     ; $E6
	add_tm MIMIC        ; $E7
	add_tm DOUBLE_TEAM  ; $E8
	add_tm REFLECT      ; $E9
	add_tm BIDE         ; $EA
	add_tm METRONOME    ; $EB
	add_tm SELFDESTRUCT ; $EC
	add_tm EGG_BOMB     ; $ED
	add_tm FIRE_BLAST   ; $EE
	add_tm SWIFT        ; $EF
	add_tm SKULL_BASH   ; $F0
	add_tm SOFTBOILED   ; $F1
	add_tm DREAM_EATER  ; $F2
	add_tm SKY_ATTACK   ; $F3
	add_tm REST         ; $F4
	add_tm THUNDER_WAVE ; $F5
	add_tm PSYWAVE      ; $F6
	add_tm EXPLOSION    ; $F7
	add_tm ROCK_SLIDE   ; $F8
	add_tm TRI_ATTACK   ; $F9
	add_tm SUBSTITUTE   ; $FA
ASSERT NUM_TMS == const_value - TM01, "NUM_TMS ({d:NUM_TMS}) does not match the number of add_tm definitions"

DEF NUM_TM_HM EQU NUM_TMS + NUM_HMS

; 50 TMs + 5 HMs = 55 learnable TM/HM flags per Pokémon.
; These fit in 7 bytes, with one unused bit left over.
DEF __tmhm_value__ = NUM_TM_HM + 1
DEF UNUSED_TMNUM EQU __tmhm_value__

DEF MAX_HIDDEN_ITEMS EQU 112
DEF MAX_HIDDEN_COINS EQU 16
