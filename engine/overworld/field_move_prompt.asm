; Modern-style field moves: pressing A in front of a cuttable tree, water, or a
; boulder offers to use CUT / SURF / STRENGTH with the first party mon that knows
; it, instead of going through START > POKéMON. See docs/overworld-movement.md.
; Batch 3: a mon that can learn an HM the player owns can use it without knowing
; it (FindPartyMonForFieldMove, GetHMFieldMovesWithoutTeaching).

; Called by the overworld loop when A is pressed and there is no sprite, sign or
; hidden event in front of the player.
FieldMoveOnA::
	callfar IsFollowerInFront ; GX: talking to the follower Pokémon
	jr nc, .notFollower
	call EnableAutoTextBoxDrawing
	tx_pre_jump FollowerTalkScript
.notFollower
	predef GetTileAndCoordsInFrontOfPlayer
	callfar JohtoFieldMoveOnA ; GX 12.2b: region 1, the surfer faces a waterfall or a whirlpool (engine/overworld/johto_field.asm)
	ret c
	ld a, [wCurRegion] ; GX Lot 14w: region 1's field moves (headbutt; the others come with Lot 15)
	dec a
	jr nz, .kantoMoves
	farjp JohtoWildFieldMoveOnA
.kantoMoves
	call IsCutTreeInFront
	jr nc, .notTree
	ld d, CUT ; move-lo ok (a Kanto field move: StructKnowsMove9 asks for a high bit of 0)
	call FindPartyMonForFieldMove
	jr nc, .treeInfo
	ld_field_badges ; GX 12.5: Crystal's badges in region 1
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
	ld_kanto_map ; region: Kanto id (SEAFOAM_ISLANDS_B4F)
	cp SEAFOAM_ISLANDS_B4F ; strong current: let the menu explain it
	ret z
	callfar IsNextTileShoreOrWater
	ret c
	ld d, SURF ; move-lo ok (the same)
	call FindPartyMonForFieldMove
	ret nc
	ld_field_badges ; GX 12.5: Crystal's badges in region 1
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
	ld hl, wPartyMon1Moves ; move-lo ok (StructKnowsMove9)
.monLoop
	ld a, c
	call IsPartyMonEgg ; GX: an egg never uses a field move
	push hl
	jr z, .eggMoves
	push de
	ld e, d ; GX 11.5: the field move is below 256: it is known with a high bit of 0 only
	ld d, 0
	call StructKnowsMove9
	pop de
	jr c, .found
.eggMoves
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
	push bc
	call GetPartyMonSpecies16 ; GX 11.4: the species word (an egg: EGG)
	pop bc
	call SetCurPartySpecies
	ld a, c
	ld hl, wPartyMonNicks
	call GetPartyMonName
	scf
	ret

; d: field move
; Returns carry if a party mon can use it: the first one that knows it, else the
; first one that can learn it if the player has its HM. Sets wWhichPokemon,
; wCurPartySpecies and wNameBuffer (its nickname) like FindPartyMonWithMove.
FindPartyMonForFieldMove::
	push de
	call FindPartyMonWithMove
	pop de
	ret c
	call FieldMoveHM
	ret nc
	ld a, d
	ld [wMoveNum], a
	xor a
	ld [wMoveNumHi], a
	ld a, [wPartyCount]
	ld c, a
	xor a
.monLoop
	ld [wWhichPokemon], a
	push bc
	call CanUseFieldMoveWithHM
	pop bc
	jr c, .found
	ld a, [wWhichPokemon]
	inc a
	cp c
	jr c, .monLoop
	and a
	ret
.found
	ld a, [wWhichPokemon]
	ld hl, wPartyMonNicks
	call GetPartyMonName
	scf
	ret

; Party menu (GetMonFieldMoves): wBuffer = the HM moves party mon [wWhichPokemon]
; can use without knowing them, 0-terminated.
GetHMFieldMovesWithoutTeaching::
	ld a, [wCurPartySpecies]
	push af
	ld a, [wCurPartySpeciesHi]
	push af
	ld de, wBuffer
	ld hl, FieldMoveHMs
.loop
	ld a, [hli]
	cp -1
	jr z, .done
	ld [wMoveNum], a
	xor a
	ld [wMoveNumHi], a
	inc hl
	push hl
	push de
	call KnowsMoveNum
	jr c, .next ; listed with the moves it knows
	ld a, [wMoveNum]
	ld d, a
	call FieldMoveHM
	jr nc, .next
	call CanUseFieldMoveWithHM
	jr nc, .next
	pop de
	ld a, [wMoveNum] ; move-lo ok (wMoveNumHi is 0: a Kanto field move)
	ld [de], a
	inc de
	push de
.next
	pop de
	pop hl
	jr .loop
.done
	xor a
	ld [de], a
	pop af
	ld [wCurPartySpeciesHi], a
	pop af
	ld [wCurPartySpecies], a
	ret

; d: move -> carry if it is an HM move and the bag has that HM
FieldMoveHM:
	ld hl, FieldMoveHMs
.find
	ld a, [hli]
	cp -1
	jr z, .no
	cp d
	ld a, [hli]
	jr nz, .find
	push de
	ld [wMachineNum], a ; GX (Lot 15d): the table names the HM by its machine number
	ld b, ITEM_MACHINE
	predef GetQuantityOfItemInBag
	pop de
	ld a, b
	and a
	ret z
	scf
	ret
.no
	and a
	ret

; carry if party mon [wWhichPokemon] can learn move [wMoveNum] (sets
; wCurPartySpecies; CanLearnTM loads the mon's header)
CanUseFieldMoveWithHM:
	ld a, [wWhichPokemon]
	call GetPartyMonSpecies16 ; GX 11.4: the species word of the member
	ld a, e
	cp EGG ; GX: an egg cannot use a field move
	jr nz, .notEgg
	and a ; no carry
	ret
.notEgg
	call SetCurPartySpecies
	ld a, [wCurSpecies]
	push af
	predef CanLearnTM ; c = 0 if it can't
	pop af
	ld [wCurSpecies], a
	ld a, c
	and a
	ret z
	scf
	ret

; carry if party mon [wWhichPokemon] knows move [wMoveNum]
KnowsMoveNum:
	ld a, [wWhichPokemon]
	ld hl, wPartyMon1Moves
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld a, [wMoveNum]
	ld e, a
	ld a, [wMoveNumHi]
	ld d, a
	jp StructKnowsMove9 ; GX 11.5: carry if the struct knows the move (low byte and high bit)

; HM moves usable without teaching them, and their machine number
FieldMoveHMs:
	db CUT,      CUT_TMNUM
	db FLY,      FLY_TMNUM
	db SURF,     SURF_TMNUM
	db STRENGTH, STRENGTH_TMNUM
	db FLASH,    FLASH_TMNUM
	db -1

CutTreeInfoText::
	text_far _CutTreeInfoText
	text_end

; A in front of the follower Pokémon: its cry and a word (engine/overworld/follower.asm)
FollowerTalkScript::
	text_asm
	xor a
	call GetPartyMonSpecies16 ; GX 11.4 g: the lead's species word
	ld a, d
	ld [wCurSpeciesHi], a
	ld a, e
	call PlayCry
	callfar GetLeadHappinessTier ; e = 0-5, as the happiness rater's tiers
	ld d, 0
	ld hl, FollowerTalkTexts
	add hl, de
	add hl, de
	ld a, [hli]
	ld h, [hl]
	ld l, a
	call PrintText
	jp TextScriptEnd

FollowerTalkTexts:
	dw FollowerTalkTier0Text, FollowerTalkTier1Text, FollowerTalkTier2Text
	dw FollowerTalkTier3Text, FollowerTalkTier4Text, FollowerTalkTier5Text

FollowerTalkTier0Text:
	text_far _FollowerTalkTier0Text
	text_end

FollowerTalkTier1Text:
	text_far _FollowerTalkTier1Text
	text_end

FollowerTalkTier2Text:
	text_far _FollowerTalkTier2Text
	text_end

FollowerTalkTier3Text:
	text_far _FollowerTalkTier3Text
	text_end

FollowerTalkTier4Text:
	text_far _FollowerTalkTier4Text
	text_end

FollowerTalkTier5Text:
	text_far _FollowerTalkTier5Text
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
	ld_field_badges ; GX 12.5: Crystal's badges in region 1
	bit BIT_BOULDERBADGE, a
	ret z
	ld d, FLASH
	call FindPartyMonForFieldMove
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
	ld d, STRENGTH ; move-lo ok (the same)
	call FindPartyMonForFieldMove
	jr nc, .info
	ld_field_badges ; GX 12.5: Crystal's badges in region 1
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
