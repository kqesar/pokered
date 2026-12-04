; Boss lookups (Batch 9, B9.1, docs/hooks.md), through the rst $30 hook.
; Lot 11.2: the hand-picked natures and items are fields of the trainer party record (data/trainers/parties.asm,
; docs/trainers.md): ReadTrainer puts the record of the Pokémon being added in wTrainerMonNature / wTrainerMonItem
; before it calls AddPartyMon, and these routines read them. The old BossNatures / BossItems tables are gone.

; HOOK_FIND_BOSS_NATURE, from WriteNewMonNature. The hand-picked nature of the trainer Pokémon being added.
; Returns carry set and a = the nature byte (its ability slot in bits 5-6) when the party record has one;
; carry clear otherwise (TrainerNatureHash applies). Keeps bc, de and hl.
FindBossNature::
	ld a, [wTrainerMonNature]
	add a ; bit 7 (BIT_NATURE_STAGED) to the carry
	ret nc ; none: the hash applies
	srl a ; a = the nature byte without the flag
	scf
	ret
