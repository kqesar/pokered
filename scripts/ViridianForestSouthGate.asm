ViridianForestSouthGate_Script:
	jp EnableAutoTextBoxDrawing

ViridianForestSouthGate_TextPointers:
	def_text_pointers
	dw_const ViridianForestSouthGateGirlText,       TEXT_VIRIDIANFORESTSOUTHGATE_GIRL
	dw_const ViridianForestSouthGateLittleGirlText, TEXT_VIRIDIANFORESTSOUTHGATE_LITTLE_GIRL

ViridianForestSouthGateGirlText:
	text_asm
	ld hl, .Text
	farcall JohtoLeagueRumourDue ; Lot 16a: after the Johto League, where Yellow went (docs/johto-league.md)
	ld a, d
	and a
	ld hl, .JohtoRumourText
	jr nz, .print
	ld hl, .Text
; GX 11.x: after the League, until Yellow has told her secret, the rumour of the boy in the forest (docs/yellow.md)
	CheckEvent EVENT_BEAT_ELITE_FOUR
	jr z, .print
	CheckEvent EVENT_YELLOW_REVEALED
	jr nz, .print
	ld hl, .YellowRumourText
.print
	call PrintText
	jp TextScriptEnd

.Text:
	text_far _ViridianForestSouthGateGirlText
	text_end

.YellowRumourText:
	text_far _YellowRumourGateText
	text_end

.JohtoRumourText:
	text_far _L16aRumourGateText
	text_end

ViridianForestSouthGateLittleGirlText:
	text_far _ViridianForestSouthGateLittleGirlText
	text_end
