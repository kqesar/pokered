; Abilities (Batch 9, step B9.4, docs/abilities.md).
; The ability numbers and the families are generated (tools/gx/gen_abilities.py).
INCLUDE "constants/ability_ids.asm"

; THE switch of the stages. The 144 abilities come in five stages (docs/batch9-abilities-complete.md "Numbering and the
; stage switch"): I = 1-58 (B9.8), II = 59-96 (B9.10: the second, hidden and Mega abilities), III = 97-111 (B9.13: the
; weather abilities), IV = 112-127 (B9.14: the others, AMOUR FILIAL last), V = 128-144 (Lot 13c: the Johto species' abilities). ABILITIES_STAGE is the last stage that is
; built, so "is it built" is one compare against ABILITY_LAST_ACTIVE. A slot whose ability is not built falls back to
; ability 1, and ability 1 is returned even when it is not built: it is then inert until its step (a species whose
; ability 1 is CHLOROPHYLLE, say). A hidden ability is not given to an alpha before stage II, and a Mega whose ability
; is not built keeps its own. B9.10 sets 2, B9.13 sets 3, B9.14 sets 4 (B9.11 asserts 4); save and cable never change.
DEF ABILITIES_STAGE EQU 5 ; Lot 13c (the last stage: the 17 abilities of the Johto species). Merge order B9.10 (2) -> B9.13 (3) -> B9.14 (4) -> 13c (5): the highest wins
DEF ABILITIES_STAGE_II EQU ABILITIES_STAGE >= 2 ; the old switch: kept only so that code written for it still builds

IF ABILITIES_STAGE == 1
DEF ABILITY_LAST_ACTIVE EQU NUM_STAGE_I_ABILITIES
ELIF ABILITIES_STAGE == 2
DEF ABILITY_LAST_ACTIVE EQU LAST_STAGE_II_ABILITY
ELIF ABILITIES_STAGE == 3
DEF ABILITY_LAST_ACTIVE EQU LAST_STAGE_III_ABILITY
ELIF ABILITIES_STAGE == 4
DEF ABILITY_LAST_ACTIVE EQU LAST_STAGE_IV_ABILITY
ELSE
DEF ABILITY_LAST_ACTIVE EQU LAST_STAGE_V_ABILITY ; Lot 13c: the 17 abilities after stage IV have their effects
ENDC

; the slot of a Pokémon: bits 5-6 of its nature byte (MON_NATURE), 0 = derived (a Pokémon of a save v4 or older)
DEF ABILITY_SLOT_SHIFT EQU 5
DEF ABILITY_SLOT_MASK  EQU %01100000
DEF ABILITY_SLOT_1     EQU 1 << ABILITY_SLOT_SHIFT
DEF ABILITY_SLOT_2     EQU 2 << ABILITY_SLOT_SHIFT
DEF ABILITY_SLOT_HIDDEN EQU 3 << ABILITY_SLOT_SHIFT

; GetNewMonAbilitySlot: where the new Pokémon comes from (the rules of docs/batch9-plan.md "Storage and choice of the slot")
	const_def
	const ABILITY_ORIGIN_WILD    ; 0: wild, static encounter, gift: slot 1 or 2 at random
DEF ABILITY_ORIGIN_GIFT EQU ABILITY_ORIGIN_WILD
	const ABILITY_ORIGIN_ALPHA   ; 1: the hidden ability when the species has one (stage II), else as wild
	const ABILITY_ORIGIN_EGG     ; 2: as wild until B9.10 (the parents' abilities)
	const ABILITY_ORIGIN_TRAINER ; 3: the same at each fight (species, trainer number and party slot)
	const ABILITY_ORIGIN_BOSS    ; 4: the slot of the boss_natures byte, as a trainer when it is 0
	const ABILITY_ORIGIN_TRADE   ; 5: in-game trade: slot 1

; InitMonGXBytes (B9.3, docs/save-v5.md "New Pokémon"): where a new Pokémon comes from, which decides its item, ball
; and ability slot. The first ones are GetNewMonAbilitySlot's origins, passed on as they are.
DEF NEW_MON_GIFT    EQU ABILITY_ORIGIN_GIFT    ; gift, starter, fossil (_AddPartyMon outside a battle)
DEF NEW_MON_EGG     EQU ABILITY_ORIGIN_EGG     ; CreateEgg
DEF NEW_MON_TRAINER EQU ABILITY_ORIGIN_TRAINER ; a trainer's party
DEF NEW_MON_BOSS    EQU ABILITY_ORIGIN_BOSS    ; a boss's party (BossNatures has its record)
DEF NEW_MON_TRADE   EQU ABILITY_ORIGIN_TRADE   ; an in-game trade
	const NEW_MON_CAUGHT ; the enemy battle mon (wEnemyMonNature): caught, or a gift sent to a box
	const NEW_MON_LINK   ; received over the cable: the slot it came with (B9.9 fills the item and the ball)

; tables
DEF ABILITY_NAME_LENGTH EQU 14        ; AbilityNames: 13 letters at most, padded with "@"
DEF ABILITY_DESC_LINE_LENGTH EQU 19   ; AbilityDescriptions: a line of 18 tiles at most, padded with "@"
DEF ABILITY_DESC_LINES EQU 3
DEF ABILITY_DESC_LENGTH EQU ABILITY_DESC_LINE_LENGTH * ABILITY_DESC_LINES

; AbilityFlags: bits 0-3 flags, bits 4-7 the family (ABILITY_FAMILY_*)
DEF BIT_ABILITY_BREAKABLE     EQU 0 ; Mold Breaker ignores it
DEF BIT_ABILITY_NO_INTIMIDATE EQU 1 ; Intimidate does nothing to it
DEF BIT_ABILITY_NO_TRACE      EQU 2 ; Trace cannot copy it
DEF BIT_ABILITY_STAGE_II      EQU 3 ; not built by B9.8: every ability numbered 59 or more (stages II to IV)
DEF ABILITY_FAMILY_SHIFT      EQU 4
DEF ABILITY_FAMILY_MASK       EQU %11110000

; MoveFlags: 1 byte per move
DEF MOVEFLAG_CONTACT EQU 1 << 0
DEF MOVEFLAG_SOUND   EQU 1 << 1
DEF MOVEFLAG_PUNCH   EQU 1 << 2
DEF MOVEFLAG_PULSE   EQU 1 << 3
DEF MOVEFLAG_POWDER  EQU 1 << 4
DEF MOVEFLAG_REFLECTABLE EQU 1 << 5 ; MIROIR MAGIK bounces it (B9.14): 28 GX moves and ATTRACTION
