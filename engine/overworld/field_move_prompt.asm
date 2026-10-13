; Modern-style field moves: pressing A in front of a cuttable tree, water, or a
; boulder offers to use CUT / SURF / STRENGTH with the first party mon that knows
; it, instead of going through START > POKéMON. See docs/overworld-movement.md.

; Called by the overworld loop when A is pressed and there is no sprite, sign or
; hidden event in front of the player.
FieldMoveOnA::
	predef GetTileAndCoordsInFrontOfPlayer
	call IsCutTreeInFront
	jr nc, .notTree
	ld d, CUT
	call FindPartyMonWithMove
	jr nc, .treeInfo
	ld a, [wObtainedBadges]
	bit BIT_CASCADEBADGE, a
	jr z, .treeInfo
	call EnableAutoTextBoxDrawing
	tx_pre_jump CutTreePromptScript
.treeInfo
	call EnableAutoTextBoxDrawing
	tx_pre_jump CutTreeInfoText

.notTree
	ld a, [wWalkBikeSurfState]
	cp 2 ; already surfing?
	ret z
	ld a, [wStatusFlags6]
	bit BIT_ALWAYS_ON_BIKE, a
	ret nz
	ld a, [wCurMap]
	cp SEAFOAM_ISLANDS_B4F ; strong current: let the menu explain it
	ret z
	callfar IsNextTileShoreOrWater
	ret c
	ld d, SURF
	call FindPartyMonWithMove
	ret nc
	ld a, [wObtainedBadges]
	bit BIT_SOULBADGE, a
	ret z
	call EnableAutoTextBoxDrawing
	tx_pre_jump SurfPromptScript

; Returns carry if the tile in front of the player is a tree that CUT can remove
; (the same tiles as UsedCut, tall grass excluded).
IsCutTreeInFront:
	ld a, [wCurMapTileset]
	and a ; OVERWORLD
	jr z, .overworld
	cp GYM
	jr nz, .no
	ld a, [wTileInFrontOfPlayer]
	cp $50 ; gym cut tree
	jr .check
.overworld
	ld a, [wTileInFrontOfPlayer]
	cp $3d ; cut tree
.check
	jr nz, .no
	scf
	ret
.no
	and a
	ret

; d: move
; Returns carry if a party mon knows the move, with wWhichPokemon,
; wCurPartySpecies and wNameBuffer (its nickname) set.
FindPartyMonWithMove::
	ld a, [wPartyCount]
	and a
	ret z
	ld e, a
	ld c, 0
	ld hl, wPartyMon1Moves
.monLoop
	push hl
	ld b, NUM_MOVES
.moveLoop
	ld a, [hli]
	cp d
	jr z, .found
	dec b
	jr nz, .moveLoop
	pop hl
	push bc
	ld bc, PARTYMON_STRUCT_LENGTH
	add hl, bc
	pop bc
	inc c
	dec e
	jr nz, .monLoop
	and a
	ret
.found
	pop hl
	ld a, c
	ld [wWhichPokemon], a
	ld hl, wPartySpecies
	ld b, 0
	add hl, bc
	ld a, [hl]
	ld [wCurPartySpecies], a
	ld a, c
	ld hl, wPartyMonNicks
	call GetPartyMonName
	scf
	ret

CutTreeInfoText::
	text_far _CutTreeInfoText
	text_end

CutTreePromptScript::
	text_asm
	ld hl, CutTreePromptText
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .done
	predef UsedCut
.done
	jp TextScriptEnd

CutTreePromptText:
	text_far _CutTreePromptText
	text_end

SurfPromptScript::
	text_asm
	ld hl, SurfPromptText
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .done
	ld a, SURFBOARD
	ld [wCurItem], a
	ld [wPseudoItemID], a
	call UseItem
.done
	jp TextScriptEnd

SurfPromptText:
	text_far _SurfPromptText
	text_end

; Dark cave map scripts: offer FLASH once per map entry.
FlashPromptIfDark::
	ld hl, wCurrentMapScriptFlags
	bit BIT_CUR_MAP_FLASH_OFFERED, [hl]
	ret nz
	ld a, [wMapPalOffset]
	and a
	ret z ; already lit
	set BIT_CUR_MAP_FLASH_OFFERED, [hl]
	ld a, [wObtainedBadges]
	bit BIT_BOULDERBADGE, a
	ret z
	ld d, FLASH
	call FindPartyMonWithMove
	ret nc
	call EnableAutoTextBoxDrawing
	tx_pre_jump FlashPromptScript

FlashPromptScript::
	text_asm
	ld hl, FlashPromptText
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .done
	xor a
	ld [wMapPalOffset], a ; the overworld loop reloads the palettes (LoadGBPal)
	ld hl, FlashUsedText
	call PrintText
.done
	jp TextScriptEnd

FlashPromptText:
	text_far _FlashPromptText
	text_end

FlashUsedText:
	text_far _FlashLightsAreaText
	text_end

; BoulderText (talking to a boulder): offer STRENGTH if it isn't active yet.
BoulderStrengthPrompt::
	ld a, [wStatusFlags1]
	bit BIT_STRENGTH_ACTIVE, a
	jr nz, .info
	ld d, STRENGTH
	call FindPartyMonWithMove
	jr nc, .info
	ld a, [wObtainedBadges]
	bit BIT_RAINBOWBADGE, a
	jr z, .info
	ld hl, StrengthPromptText
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	ret nz
	predef_jump PrintStrengthText
.info
	ld hl, BoulderInfoText
	jp PrintText

StrengthPromptText:
	text_far _StrengthPromptText
	text_end

BoulderInfoText:
	text_far _BoulderText
	text_end
