; Battle texts of the stage V abilities (Lot 13c, docs/abilities.md "Stage V"), printed by engine/battle/abilities_v.asm from the same section.
; "<USER>" is the side of hWhoseTurn (the routines make the holder speak, as AbilityPrintFor does); at most 17 tiles a row.

AbilityPoisonHealText: ; SOIN POISON
	text "<USER>"
	line "est soigné par"
	cont "le poison!"
	prompt

AbilityPickpocketText: ; PICKPOCKET (<USER> = the holder; wNameBuffer = the item it took)
	text "<USER>"
	line "dérobe"
	cont "@"
	text_ram wNameBuffer
	text "!"
	prompt
