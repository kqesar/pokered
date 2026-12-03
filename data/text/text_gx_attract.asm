; Battle texts of ATTRACTION and of the last abilities (Batch 9, B9.14, docs/abilities.md "Attract and infatuation").
; Printed by engine/battle/attract.asm and abilities_iv.asm. "<USER>" is the side of hWhoseTurn, which the routines flip
; to the Pokémon that speaks while they print; a row is at most 17 tiles (tools/gx/check_text.py).

AttractFailedText:
	text_far _ButItFailedText
	text_end

AttractedText: ; ATTRACTION, JOLI SOURIRE (<USER> = the Pokémon that falls in love)
	text "<USER>"
	line "est amoureux!"
	prompt

AttractInLoveText: ; each turn (<USER> = the Pokémon in love, <TARGET> = the one it loves)
	text "<USER>"
	line "ne pense qu'à"
	cont "<TARGET>"
	prompt

AttractImmobileText:
	text "L'amour de"
	line "<USER>"
	cont "le paralyse!"
	prompt

AttractObliviousText: ; BENET (<USER> = the Pokémon that stays unmoved)
	text "<USER>"
	line "reste insensible"
	cont "grâce à BENET!"
	prompt

AbilityBounceText: ; MIROIR MAGIK, after the announce; the move's name is in wNameBuffer
	text "<USER>"
	line "renvoie"
	cont "@"
	text_ram wNameBuffer
	text "!"
	prompt

AbilityGasText: ; GAZ INHIBIT., after the announce
	text "Un gaz inhibiteur"
	line "envahit le"
	cont "terrain!"
	prompt

AbilityFriskText: ; FOUILLE, after the announce; the item's name is in wNameBuffer (<TARGET> = the holder)
	text "<TARGET>"
	line "tient"
	cont "@"
	text_ram wNameBuffer
	text "!"
	prompt

AbilityForewarnText: ; PREDICTION, after the announce; the move's name is in wNameBuffer
	text "Il détecte"
	line "@"
	text_ram wNameBuffer
	text "!"
	prompt

AbilityShudderText: ; ANTICIPATION, after the announce
	text "<USER>"
	line "frissonne!"
	prompt
