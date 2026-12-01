; Natures and EVs (Batch 7, see docs/batch7-natures-plan.md).

; The 25 natures, in the order of the Gen 3+ games (personality mod 25).
; Raised stat = nature / 5, lowered stat = nature mod 5, in the NATURE_STAT_* order below;
; the same stat twice means a neutral nature (data/pokemon/natures.asm).
	const_def
	const HARDY      ; 0
	const LONELY     ; 1
	const BRAVE      ; 2
	const ADAMANT    ; 3
	const NAUGHTY    ; 4
	const BOLD       ; 5
	const DOCILE     ; 6
	const RELAXED    ; 7
	const IMPISH     ; 8
	const LAX        ; 9
	const TIMID      ; 10
	const HASTY      ; 11
	const SERIOUS    ; 12
	const JOLLY      ; 13
	const NAIVE      ; 14
	const MODEST     ; 15
	const MILD       ; 16
	const QUIET      ; 17
	const BASHFUL    ; 18
	const RASH       ; 19
	const CALM       ; 20
	const GENTLE     ; 21
	const SASSY      ; 22
	const CAREFUL    ; 23
	const QUIRKY     ; 24
DEF NUM_NATURES EQU const_value

; the stats a nature changes (the nibbles of NatureStatEffects); HP is never affected
	const_def
	const NATURE_STAT_ATTACK  ; 0
	const NATURE_STAT_DEFENSE ; 1
	const NATURE_STAT_SPEED   ; 2
	const NATURE_STAT_SP_ATK  ; 3 (the Special stat in the GEN 1 rules)
	const NATURE_STAT_SP_DEF  ; 4
DEF NUM_NATURE_STATS EQU const_value

DEF NATURE_NAME_LENGTH EQU 8 ; NatureNames: the name padded with "@" (the longest has 7 letters)

; the nature byte of a Pokémon (MON_NATURE, save version 4)
DEF NATURE_MASK   EQU %00011111 ; bits 0-4: the nature, 0-24
DEF BIT_NATURE_V4 EQU 7         ; always 1: tells a converted struct from an old one

; EVs: 6 stats (HP, Atk, Def, Spe, Sp. Atk, Sp. Def), 1 byte each
DEF NUM_EVS        EQU 6
DEF MAX_EV         EQU 252  ; per stat
DEF MAX_TOTAL_EVS  EQU 510  ; per Pokémon
DEF VITAMIN_EVS    EQU 10   ; given by a vitamin

; CalcStat's stat number for the Special Defense (the stats 1-5 are STAT_HEALTH .. STAT_SPECIAL)
DEF STAT_SP_DEF EQU NUM_STATS + 1

; GiveExpForEnemyMon, the EXP. ALL item (the MULTI EXP. option off): the party mons that fought
; (wExpAllFighters, ram/wram.asm) are kept for the second GainExperience pass (the whole party, the fighters again
; with half of the experience). GainEVs gives the EV yield once: it skips a mon of this mask while
; wBoostExpByExpAll is set. The EXP. SHARE option stores its fighters there too.

; Status screen, page 1 (B7.5, docs/natures.md): the label of the stat a nature raises is red, the
; one it lowers blue, as in Sword / Shield. Two BG palettes of the status screen, copies of the
; HP bar palette (1, the box background of every COLOR PALETTE style) with the text colour
; (colour 3) replaced.
DEF BG_PAL_NATURE_UP   EQU 5
DEF BG_PAL_NATURE_DOWN EQU 6
DEF NATURE_UP_COLOR   EQU (3 << 10) | (3 << 5) | 26 ; RGB 26,3,3
DEF NATURE_DOWN_COLOR EQU (27 << 10) | (9 << 5) | 3 ; RGB 3,9,27
