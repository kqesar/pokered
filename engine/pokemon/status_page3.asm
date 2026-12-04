; Page 3 "INFOS" of the status screen (Batch 9, step B9.7, docs/status-page3.md): the held item, the ball the
; Pokémon was caught in, its ability with the description. It comes after page 2 (A), B leaves as before.
; The routine shares the "Abilities" section, so PlaceString reads the ability names and descriptions with plain
; pointers; the item names are fetched by GetItemName, which switches banks itself.
;
; Layout (20 x 18 tiles, the picture of page 1 at the top left, rows 0-6; row 0 right: the gender and the shiny star
; of pages 1 and 2):
;   row 1       the name                       col 9
;   rows 3-4    BALL/ and the ball's name      col 9. Stacked, not inline like OBJET: the column right of the picture
;               has 11 tiles (cols 9-19), "BALL/SAFARI BALL" needs 16
;   row 7       OBJET/ at col 1, the item at col 7 (13 tiles at most: ends on col 19), the free row under the picture
;   row 9       TALENT/ or TALENT CACHE/ (hidden ability)
;   rows 10-17  a box: the ability name (row 11), under the GEN 1 rules "(Actif en MODERNE)" (row 12: abilities are
;               off), row 13 always empty (it separates the header from the text), the 3 lines (rows 14-16)

; HOOK_STATUS_PAGE3: replaces the WaitForTextScrollButtonPress that ends page 2 (StatusScreen2). Everything is in
; registers as at the site and nothing is returned. A (and no B) shows page 3, A or B leaves it, and
; StatusScreen2 then fades out as it always did.
StatusScreenPage3Hook::
	call WaitForTextScrollButtonPress
	ldh a, [hJoy5]
	and PAD_B
	ret nz ; B (A and B together too) leaves
	call GBPalWhiteOut
	xor a
	ldh [hAutoBGTransferEnabled], a
	call ClearScreen
	call StatusPage3Name
	callfar StatusScreenMarks ; the gender and the shiny star, as on pages 1 and 2
	call StatusPage3Ball
	call StatusPage3Item
	call StatusPage3Ability
	ld a, 1
	ldh [hAutoBGTransferEnabled], a
	call Delay3
	hlcoord 1, 0
	call LoadFlippedFrontSpriteByMonIndex ; the picture, as page 1 draws it
	call GBPalNormal
.release ; the A that opened the page may still be held
	call JoypadLowSensitivity
	ldh a, [hJoyHeld]
	and PAD_A | PAD_B
	jr nz, .release
.wait
	call JoypadLowSensitivity
	ldh a, [hJoy5]
	and PAD_A | PAD_B
	jr z, .wait
	ret

StatusPage3Name:
	ld a, [wMonHIndexHi] ; GX 11.4: the species word
	ld [wNamedObjectIndexHi], a
	ld a, [wMonHIndex]
	ld [wNamedObjectIndex], a
	call GetMonName
	hlcoord 9, 1
	jp PlaceString

; The ball: a code of 5 or more (the Johto codes, or a byte that no version of the game wrote) shows as a POKé BALL,
; and so does 0, the code of every Pokémon older than save v5, of a gift and of an in-game trade.
StatusPage3Ball:
	hlcoord 9, 3
	ld de, StatusPage3BallText
	call PlaceString
	ld a, [wLoadedMonBall]
	and BALL_MASK
	cp NUM_BALL_CODES
	jr c, .known
	xor a ; BALL_CODE_POKE
.known
	ld hl, BallCodeItems
	ld e, a
	ld d, 0
	add hl, de
	ld a, BANK(BallCodeItems)
	call GetFarByte
	ld [wNamedObjectIndex], a
	call GetItemName
	hlcoord 9, 4
	jp PlaceString

; The held item: 0, an item the game does not have (a byte of another version: past NUM_ITEMS, the floors and
; the machines are not items to hold) and an egg's nothing show as "---", like the French Crystal status screen.
StatusPage3Item:
	hlcoord 1, 7
	ld de, StatusPage3ItemText
	call PlaceString
	ld a, [wLoadedMonItem]
	and a
	jr z, .none
	cp NUM_ITEMS + 1
	jr nc, .none
	ld [wNamedObjectIndex], a
	call GetItemName
	jr .print
.none
	ld de, StatusPage3NoneText
.print
	hlcoord 7, 7
	jp PlaceString

; The ability box. GetMonAbility derives the ability of a Pokémon of a save v4 or older. Abilities 0 and past
; NUM_ABILITIES (a struct without species, a byte of no version) show "---" in a plain TALENT/ box, with no note.
StatusPage3Ability:
	ld hl, wLoadedMon
	call GetMonAbility
	ld c, a ; c = the ability, ABILITY_NONE for a struct without species
	ld de, StatusPage3AbilityText
	and a
	jr z, .label ; not the hidden one: c = 0 would equal the 0 of a species without hidden ability
	ld a, [wLoadedMonNature]
	and ABILITY_SLOT_MASK
	cp ABILITY_SLOT_HIDDEN
	jr nz, .label
	ld a, [wLoadedMon + MON_SPECIES_HI] ; (11.4: AbilityRow takes the high byte from wCurSpeciesHi)
	ld [wCurSpeciesHi], a
	ld a, [wLoadedMonSpecies]
	ld b, a
	push bc
	call AbilityRow
	pop bc
	inc hl
	inc hl
	ld a, [hl] ; the species' hidden ability
	cp c
	jr nz, .label ; the slot fell back to ability 1 (stage II not built, or no hidden ability)
	ld de, StatusPage3HiddenText
.label
	hlcoord 1, 9
	push bc
	call PlaceString
	pop bc
	hlcoord 0, 10
	push bc
	lb bc, 6, 18
	call TextBoxBorder
	pop bc
	ld a, c
	and a
	jr z, .noAbility
	cp NUM_ABILITIES + 1
	jr c, .valid
.noAbility
	ld de, StatusPage3NoneText
	hlcoord 1, 11
	jp PlaceString
.valid
	dec a
	push af ; ability - 1
	ld c, a
	ld hl, AbilityNames
	ld de, ABILITY_NAME_LENGTH
	call .addTimes
	ld d, h
	ld e, l
	hlcoord 1, 11
	call PlaceString
	pop af
	ld c, a ; PlaceString clobbers c
	ld hl, AbilityDescriptions
	ld de, ABILITY_DESC_LENGTH
	call .addTimes
	ld d, h
	ld e, l
	hlcoord 1, 14
	ld b, ABILITY_DESC_LINES
.line
	push bc
	push de
	push hl
	call PlaceString
	pop hl
	ld bc, SCREEN_WIDTH
	add hl, bc
	pop de
	ld a, ABILITY_DESC_LINE_LENGTH
	add e
	ld e, a
	jr nc, .sameHigh
	inc d
.sameHigh
	pop bc
	dec b
	jr nz, .line
.gen1Line
	ld a, [wOptions2]
	bit BIT_GEN1_BATTLE_RULES, a
	ret z
	ld de, StatusPage3Gen1Text
	hlcoord 1, 12
	jp PlaceString

; hl += de * c
.addTimes
	ld a, c
.addLoop
	and a
	ret z
	add hl, de
	dec a
	jr .addLoop

StatusPage3BallText:
	db "BALL/@"

StatusPage3ItemText:
	db "OBJET/@"

StatusPage3NoneText:
	db "---@"

StatusPage3AbilityText:
	db "TALENT/@"

StatusPage3HiddenText:
	db "TALENT CACHE/@"

StatusPage3Gen1Text:
	db "(Actif en MODERNE)@"
