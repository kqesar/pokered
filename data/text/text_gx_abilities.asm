; Battle texts of the abilities (Batch 9, B9.8, docs/abilities.md "In battle"). They are printed by
; engine/battle/abilities.asm from the same section (the ability name is in wNameBuffer, "<USER>" is the side of
; hWhoseTurn, which the routines flip to the holder while they print). Rows are at most 17 tiles before a wait ("<USER>"
; and "<TARGET>" count 17: "RHINOFEROS ennemi"; tools/gx/check_text.py).

AbilityAnnounceText: ; "TALENT de / <USER>!": the one text that names an ability (B9.10 and B9.13 call it too). It has no
	; wait for a button (AbilityAnnounce waits 45 frames): the 18 tiles of "RHINOFEROS ennemi!" fit a row only without the
	; "▼" that a prompt puts on the last tile.
	text_ram wNameBuffer
	text " de"
	line "<USER>!"
	done

AbilityNoEffectText:
	text_far _DoesntAffectMonText
	text_end

AbilityButFailedText:
	text_far _ButItFailedText
	text_end

AbilityHealedText:
	text "<USER>"
	line "récupère des PV!"
	prompt

AbilityFlashFireText: ; TORCHE
	text "<USER>"
	line "renforce ses"
	cont "attaques Feu!"
	prompt

AbilityHeldOnText: ; FERMETE
	text "<USER>"
	line "tient bon!"
	prompt

AbilityTrappedText: ; PIEGE SABLE, MAGNEPIEGE (the Pokémon that would be withdrawn)
	text "<USER>"
	line "est piégé!"
	prompt

AbilityDisabledText: ; CORPS MAUDIT (<TARGET> = the attacker)
	text "<TARGET>"
	line "est entravé!"
	prompt

AbilityOozeText: ; SUINTEMENT (<USER> = the one that loses the HP)
	text "<USER>"
	line "perd des PV!"
	prompt

AbilityAftermathText: ; BOOM FINAL (<USER> = the attacker)
	text "<USER>"
	line "est blessé!"
	prompt

AbilityShedSkinText: ; MUE
	text "<USER>"
	line "perd son statut!"
	prompt

AbilityHarvestText: ; RECOLTE
	text "<USER>"
	line "récolte une"
	cont "baie!"
	prompt

AbilityPressureText: ; PRESSION: the plan's text
	text "<USER>"
	line "exerce une"
	cont "PRESSION!"
	prompt

AbilityUnnerveText: ; TENSION (after the announce; <TARGET> = the foe that cannot eat)
	text "<TARGET>"
	line "ne peut plus"
	cont "manger de baie!"
	prompt

AbilityTraceText: ; CALQUE, after the announce; the copied ability's name is in wNameBuffer
	text "<USER>"
	line "copie"
	cont "@"
	text_ram wNameBuffer
	text "!"
	prompt

; the infliction texts: "<TARGET>" is the victim
AbilityPoisonedText:
	text_far _PoisonedText
	text_end

AbilityBurnedText:
	text_far _BurnedText
	text_end

AbilityParalyzedText:
	text_far _ParalyzedMayNotAttackText
	text_end

AbilitySleepText:
	text_far _FellAsleepText
	text_end

; the stat texts: "<USER> / gagne FOR!" or "<TARGET> / perd FOR!" (the name is in wStringBuffer)
AbilityRoseText:
	text_far _MonsStatsRoseText
	text_far _RoseText
	text_end

AbilityGreatlyRoseText:
	text_far _MonsStatsRoseText
	text_pause
	text_far _GreatlyRoseText
	text_far _RoseText
	text_end

AbilityFellText:
	text_far _MonsStatsFellText
	text_far _FellText
	text_end

AbilityGreatlyFellText:
	text_far _MonsStatsFellText
	text_pause
	text_far _GreatlyFellText
	text_far _FellText
	text_end
