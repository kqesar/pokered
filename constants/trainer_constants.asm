; Lot 11.2: a trainer is no longer a species id >= 200. wCurOpponent holds a species (wild or static) or this marker;
; the trainer class (1-254, $FF ends the lists) is in wTrainerClass from the moment the battle is requested.
DEF OPPONENT_TRAINER EQU $ff
ASSERT EGG < OPPONENT_TRAINER

MACRO trainer_const
	const \1
ENDM

; trainer class ids
; indexes for:
; - TrainerNames (see data/trainers/names.asm)
; - TrainerNamePointers (see data/trainers/name_pointers.asm)
; - TrainerDataPointers (see data/trainers/parties.asm)
; - TrainerPicAndMoneyPointers (see data/trainers/pic_pointers_money.asm)
; - TrainerAIPointers (see data/trainers/ai_pointers.asm)
; - TrainerClassMoveChoiceModifications (see data/trainers/move_choices.asm)
	const_def
	trainer_const NOBODY         ; $00
	trainer_const YOUNGSTER      ; $01
	trainer_const BUG_CATCHER    ; $02
	trainer_const LASS           ; $03
	trainer_const SAILOR         ; $04
	trainer_const JR_TRAINER_M   ; $05
	trainer_const JR_TRAINER_F   ; $06
	trainer_const POKEMANIAC     ; $07
	trainer_const SUPER_NERD     ; $08
	trainer_const HIKER          ; $09
	trainer_const BIKER          ; $0A
	trainer_const BURGLAR        ; $0B
	trainer_const ENGINEER       ; $0C
	trainer_const UNUSED_JUGGLER ; $0D
	trainer_const FISHER         ; $0E
	trainer_const SWIMMER        ; $0F
	trainer_const CUE_BALL       ; $10
	trainer_const GAMBLER        ; $11
	trainer_const BEAUTY         ; $12
	trainer_const PSYCHIC_TR     ; $13
	trainer_const ROCKER         ; $14
	trainer_const JUGGLER        ; $15
	trainer_const TAMER          ; $16
	trainer_const BIRD_KEEPER    ; $17
	trainer_const BLACKBELT      ; $18
	trainer_const RIVAL1         ; $19
	trainer_const PROF_OAK       ; $1A
	trainer_const CHIEF          ; $1B
	trainer_const SCIENTIST      ; $1C
	trainer_const GIOVANNI       ; $1D
	trainer_const ROCKET         ; $1E
	trainer_const COOLTRAINER_M  ; $1F
	trainer_const COOLTRAINER_F  ; $20
	trainer_const BRUNO          ; $21
	trainer_const BROCK          ; $22
	trainer_const MISTY          ; $23
	trainer_const LT_SURGE       ; $24
	trainer_const ERIKA          ; $25
	trainer_const KOGA           ; $26
	trainer_const BLAINE         ; $27
	trainer_const SABRINA        ; $28
	trainer_const GENTLEMAN      ; $29
	trainer_const RIVAL2         ; $2A
	trainer_const RIVAL3         ; $2B
	trainer_const LORELEI        ; $2C
	trainer_const CHANNELER      ; $2D
	trainer_const AGATHA         ; $2E
	trainer_const LANCE          ; $2F
	trainer_const JESSIE_JAMES   ; $30 (GX, B10.3: the four fights of Jessie, James and Meowth)
	trainer_const YELLOW         ; $31 (GX 11.x: Yellow, the straw-hat healer of the manga, docs/yellow.md)
; GX 14t: the Johto classes, J_* (Crystal's own, tools/gx/crystal_import/r1_classes.py), appended after YELLOW
INCLUDE "constants/johto_trainer_classes.asm"
DEF NUM_TRAINERS EQU const_value - 1
; TrainerPicAndMoneyPointers: a picture of "Trainer Pics" is a plain pointer ($4000-$7fff); the Johto classes' pictures are in two more sections
; (the first has no room for them): "Johto Trainer Pics 1" = pointer | $8000 (bit 7 set), "Johto Trainer Pics 2" = pointer - $4000 (bit 6 clear).
; _LoadTrainerPic (engine/battle/core.asm) reads the bits back.
DEF TRAINER_PIC_JOHTO_1 EQU $8000
DEF TRAINER_PIC_JOHTO_2 EQU $4000

; trainer party format (data/trainers/parties.asm): the flags byte of a party, then one record per Pokémon
; (level, dw species, then the optional fields in this order), then a 0 level.
	const_def
	const BIT_PARTY_ITEM   ; 0: a held item per Pokémon
	const BIT_PARTY_NATURE ; 1: a nature byte per Pokémon (its ability slot in bits 5-6)
	const BIT_PARTY_MOVES  ; 2: 4 moves per Pokémon, 0 = keep the move the level gives
	const BIT_PARTY_LONE   ; 3: a gym leader's lone move: LoneMoves, picked by wLoneAttackNo (the gym script)
	const BIT_PARTY_DVS    ; 4: reserved: 2 DV bytes per Pokémon (not read yet)
	const BIT_PARTY_MOVES_HI ; 5: with PARTY_MOVES: one more byte a Pokémon, bit j = the high bit (move 256 and above) of move j (GX 14t, the Johto parties)
DEF PARTY_ITEM   EQU 1 << BIT_PARTY_ITEM
DEF PARTY_NATURE EQU 1 << BIT_PARTY_NATURE
DEF PARTY_MOVES  EQU 1 << BIT_PARTY_MOVES
DEF PARTY_LONE   EQU 1 << BIT_PARTY_LONE
DEF PARTY_DVS    EQU 1 << BIT_PARTY_DVS
DEF PARTY_MOVES_HI EQU 1 << BIT_PARTY_MOVES_HI
DEF BIT_NATURE_STAGED EQU 7 ; wTrainerMonNature: bit 7 set = the record has a nature (the low bits); 0 = none, the hash applies

; wEngagedTrainerSet of a map object that is a Pokémon (Snorlax-like, the Power Plant), not a trainer: bit 7, the level below it
DEF BIT_OBJECT_MON EQU 7
DEF OBJECT_MON_FLAG EQU 1 << BIT_OBJECT_MON

; trainer numbers whose party is generated, not read from the class's list (GX,
; see engine/battle/generated_trainers.asm)
DEF FIRST_GENERATED_TRAINER_NO EQU $f0
DEF RANDOM_TRAINER_NO EQU $f0
DEF MIRROR_TRAINER_NO EQU $f1
