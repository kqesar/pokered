; Battle texts of the held items (Batch 9, B9.5, docs/held-items.md). They are printed by engine/battle/held_items.asm
; (HeldPrint: the item name in wNameBuffer, "<USER>" = the holder) from the same section, so they are plain texts.
; Crystal FR wording (pokecrystal-mobile-fra data/text/battle.asm) where it exists: RecoveredUsingText (RESTES, the
; berries, BAIE MIRACLE), HungOnText; ORBE VIE and VIVE GRIFFE as the plan says. "<USER>" is up to 17 tiles for an
; enemy ("RHINOFEROS ennemi"): it never ends a row with a colon, a row before a wait has 17 tiles (check_text.py).

HeldRecoveredText: ; RESTES, BAIE, BAIE DOREE
	text "<USER>"
	line "récupère avec"
	cont "@"
	text_ram wNameBuffer
	text "!"
	prompt

HeldHungOnText: ; BANDEAU
	text "<USER>"
	line "protégé par"
	cont "@"
	text_ram wNameBuffer
	text "!"
	prompt

HeldLifeOrbText:
	text "<USER>"
	line "perd un peu"
	cont "de PV!"
	prompt

HeldShellBellText: ; "GRELOT COQUE de / <USER> / rend des PV!"
	text_ram wNameBuffer
	text " de"
	line "<USER>"
	cont "rend des PV!"
	prompt

HeldQuickClawText: ; the plan's text
	text "<USER>"
	line "est rapide grâce"
	cont "à @"
	text_ram wNameBuffer
	text "!"
	prompt
