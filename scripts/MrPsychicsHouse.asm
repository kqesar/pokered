MrPsychicsHouse_Script:
	jp EnableAutoTextBoxDrawing

MrPsychicsHouse_TextPointers:
	def_text_pointers
	dw_const MrPsychicsHouseMrPsychicText, TEXT_MRPSYCHICSHOUSE_MR_PSYCHIC
	dw_const MrPsychicsHouseMoveTutorText, TEXT_MRPSYCHICSHOUSE_MOVE_TUTOR
	dw_const MrPsychicsHouseMoveReminderText, TEXT_MRPSYCHICSHOUSE_MOVE_REMINDER
	dw_const MrPsychicsHouseMoveDeleterText, TEXT_MRPSYCHICSHOUSE_MOVE_DELETER
	dw_const MrPsychicsHouseMoveTutor2Text, TEXT_MRPSYCHICSHOUSE_MOVE_TUTOR_2

MrPsychicsHouseMoveTutorText:
	text_asm
	farcall MoveTutor
	jp TextScriptEnd

; B9.12: the second tutor teaches the weather moves and ATTRACTION (list 2 of MoveTutor2)
MrPsychicsHouseMoveTutor2Text:
	text_asm
	farcall MoveTutor2
	jp TextScriptEnd

MrPsychicsHouseMoveReminderText:
	text_asm
	farcall MoveReminder
	jp TextScriptEnd

MrPsychicsHouseMoveDeleterText:
	text_asm
	farcall MoveDeleter
	jp TextScriptEnd

MrPsychicsHouseMrPsychicText:
	text_asm
	CheckEvent EVENT_GOT_TM29
	jr nz, .got_item
	ld hl, .YouWantedThisText
	call PrintText
	lb bc, ITEM_MACHINE, PSYCHIC_M_TMNUM
	call GiveItem
	jr nc, .bag_full
	ld hl, .ReceivedTM29Text
	call PrintText
	SetEvent EVENT_GOT_TM29
	jr .done
.bag_full
	ld hl, .TM29NoRoomText
	call PrintText
	jr .done
.got_item
	ld hl, .TM29ExplanationText
	call PrintText
.done
	jp TextScriptEnd

.YouWantedThisText:
	text_far _MrPsychicsHouseMrPsychicYouWantedThisText
	text_end

.ReceivedTM29Text:
	text_far _MrPsychicsHouseMrPsychicReceivedTM29Text
	sound_get_item_1
	text_end

.TM29ExplanationText:
	text_far _MrPsychicsHouseMrPsychicTM29ExplanationText
	text_end

.TM29NoRoomText:
	text_far _MrPsychicsHouseMrPsychicTM29NoRoomText
	text_end
