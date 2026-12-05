; Breeding (Batch 6, see docs/breeding.md): gender thresholds and egg groups, as in pokecrystal.

; BaseGender: a mon is female if (Attack DV << 4 | Speed DV) <= the threshold
DEF GENDER_F0      EQU   0 percent
DEF GENDER_F12_5   EQU  12 percent + 1
DEF GENDER_F25     EQU  25 percent
DEF GENDER_F50     EQU  50 percent
DEF GENDER_F75     EQU  75 percent
DEF GENDER_F100    EQU 100 percent - 1
DEF GENDER_UNKNOWN EQU -1 ; genderless

; BaseEggGroups: the ids are PokeAPI's too
	const_def 1
	const EGG_MONSTER       ; 1
	const EGG_WATER_1       ; 2 (Amphibian)
	const EGG_BUG           ; 3
	const EGG_FLYING        ; 4
	const EGG_GROUND        ; 5 (Field)
	const EGG_FAIRY         ; 6
	const EGG_PLANT         ; 7 (Grass)
	const EGG_HUMANSHAPE    ; 8 (Human-Like)
	const EGG_WATER_3       ; 9 (Invertebrate)
	const EGG_MINERAL       ; 10
	const EGG_INDETERMINATE ; 11 (Amorphous)
	const EGG_WATER_2       ; 12 (Fish)
	const EGG_DITTO         ; 13
	const EGG_DRAGON        ; 14
	const EGG_NONE          ; 15 (Undiscovered)
DEF NUM_EGG_GROUPS EQU const_value - 1

; Breeding engine (B6.6, engine/pokemon/breeding.asm), Crystal's rules
DEF EGG_LEVEL EQU 5 ; level of a new egg

; Hatching (B6.7, engine/pokemon/hatch.asm)
DEF EGG_CYCLE_STEP EQU $80 ; wHappinessStepCount at which the egg cycle counters go down (every 256 steps)
DEF EGG_HATCH_HAPPINESS EQU 120 ; the happiness of a hatchling (Crystal's $78)

; compatibility of two Day Care mons (Crystal's wBreedingCompatibility): 0 they cannot breed,
; 255 inbred (same Defense DV and Special DV low 3 bits: no egg), else the base value below,
; lowered by BREED_SAME_TRAINER when the same trainer made both
DEF BREED_INBRED       EQU 255
DEF BREED_SAME_SPECIES EQU 254
DEF BREED_OTHER_SPECIES EQU 128
DEF BREED_SAME_TRAINER EQU 77
; chance per draw (out of 256) by compatibility: 254 -> 80, 177 -> 40, 128 -> 30, 51 -> 10
DEF BREED_STEPS_MIN EQU 150 ; the first draw comes after 150-255 steps, the next ones after 0-255

; Scratch copy of the two Day Care parents while the breeding code runs (wEnemyMon: nothing
; reads it outside a battle). One parent is BM_SIZE bytes: species (word, 11.4 b), DVs, trainer ID, the four low bytes of the moves and their high bits (13c).
DEF BM_SPECIES EQU 0
DEF BM_SPECIES_HI EQU BM_SPECIES + 1 ; the high byte of the species: BM_SPECIES and BM_SPECIES_HI are one word
DEF BM_DVS EQU BM_SPECIES_HI + 1 ; 2 bytes
DEF BM_ID EQU BM_DVS + 2 ; 4 (2 bytes)
DEF BM_MOVES EQU BM_ID + 2 ; 6 (4 bytes: the low bytes)
DEF BM_MOVES_HI EQU BM_MOVES + NUM_MOVES ; 10: the high bit of each move, in the layout of byte MON_BALL (bits 4-7, MOVE_HI_MASK), GX 13c
DEF BM_SIZE EQU BM_MOVES_HI + 1
