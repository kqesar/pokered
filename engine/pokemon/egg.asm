; Eggs (Batch 6, B6.4). See docs/breeding.md#eggs.
;
; An egg is a party / box mon whose entry in the species list (wPartySpecies,
; wBoxSpecies) is EGG; as in Gen 2 its struct keeps the real species, its HP is 0 (so
; it counts as fainted for the battle code and the healing routines skip it) and the
; hatch counter, in cycles, is in the happiness byte.

; ---------------------------------------------------------------- party menu

; HandlePartyMenuInput (home), A pressed on slot [wCurrentMenuItem]: sets what the callers
; read (wWhichPokemon, wCurPartySpecies, wBattleMonSpecies2) and, for an egg picked in a
; menu that does something to a mon (items, TMs, stones, Move Tutor, Day Care...), says
; why not and returns carry: the menu is drawn again. The START menu, the battle menu
; (SWITCH is refused later, by HasMonFainted) and the swap let an egg through.
; Called with callfar: only the flags come back.
PartyMenuChosen::
	ld a, [wCurrentMenuItem]
	ld [wWhichPokemon], a
	call GetPartyMonSpecies16 ; GX 11.4: the species word of the member (an egg: EGG)
	call SetCurPartySpecies
	ld a, d
	ld [wBattleMonSpecies2Hi], a
	ld a, e
	ld [wBattleMonSpecies2], a
	cp EGG
	jr z, .egg
.accepted
	and a ; no carry
	ret
.egg
	ld hl, EggNotForItemsText
	ld a, [wPartyMenuTypeOrMessageID]
	cp USE_ITEM_PARTY_MENU
	jr z, .refuse
	cp TMHM_PARTY_MENU
	jr z, .refuse
	cp EVO_STONE_PARTY_MENU
	jr z, .refuse
	ld hl, EggNotForThatText
	cp TUTOR_PARTY_MENU
	jr z, .refuse
	cp NOEGG_PARTY_MENU
	jr z, .refuse
	cp DAYCARE_PARTY_MENU
	jr nz, .accepted
.refuse
	call PrintText
	scf
	ret

; HasMonFainted (battle core), the mon [wWhichPokemon] has no HP: "no will to fight",
; or "an egg cannot fight". Called with callfar.
PrintNoWillText::
	ld a, [wWhichPokemon]
	call IsPartyMonEgg
	ld hl, EggCantFightText
	jr z, .print
	ld hl, NoWillText
.print
	jp PrintText

NoWillText:
	text_far _NoWillText
	text_end

EggNotForItemsText:
	text "Cela ne s'utilise"
	line "pas sur un OEUF."
	prompt

EggNotForThatText:
	text "Un OEUF ne peut"
	line "pas faire cela."
	prompt

EggCantFightText:
	text "Un OEUF ne peut"
	line "pas se battre!"
	prompt

; ---------------------------------------------------------------- lists

; The PC and the Day Care keep the egg in the list as EGG and the struct as it is. When
; a mon comes back to the party (BOX_TO_PARTY), _MoveMon needs nothing special: LoadMonData
; reads the box list (still EGG, RemovePokemon runs after MoveMon), and the level and the
; stats come from the struct (CalcLevelFromExperience loads the header of the struct's
; species). CalcStats does not touch the current HP, so the egg stays at the 0 HP the box
; copied from the struct.

; e = the level of the first party mon that is not an egg and has HP (Crystal's
; CheckRepelEffect: a fainted lead does not count either), 0 if there is none. Called with
; callfar (only d and e come back). The Repel check of TryDoWildEncounter compares the
; wild level with it.
GetRepelLevel::
	ld a, [wPartyCount]
	and a
	ld e, a
	ret z
	ld c, a
	ld hl, wPartySpecies ; species-lo ok (EGG test of the list)
	ld de, wPartyMon1HP
.loop
	ld a, [hli]
	cp EGG
	jr z, .next
	ld a, [de]
	ld b, a
	inc de
	ld a, [de]
	dec de
	or b
	jr nz, .found
.next
	push hl
	ld hl, PARTYMON_STRUCT_LENGTH
	add hl, de
	ld d, h
	ld e, l
	pop hl
	dec c
	jr nz, .loop
	ld e, 0
	ret
.found
	ld hl, MON_LEVEL - MON_HP
	add hl, de
	ld e, [hl]
	ret

; The level of an entry of the PC lists (Bill's PC deposit / withdraw / release / change
; box), no level for an egg (the party menu prints none either). It was in the Home bank
; (list_menu.asm), which has no room for the egg test. de = the first tile of the entry's
; row, [wWhichPokemon] = its row (4 for the first). Called with callfar (only de comes back).
PrintMonListLevel::
	ld h, d
	ld l, e
	ld a, [wNamedObjectIndex]
	push af
	push hl
	ld hl, wPartyCount
	ld a, [wListPointer]
	cp l ; is it a list of party pokemon or box pokemon?
	ld a, PLAYER_PARTY_DATA
	jr z, .next
	ld a, BOX_DATA
.next
	ld [wMonDataLocation], a
	ld hl, wWhichPokemon
	ld a, [hl]
	ld b, a
	ld a, $04
	sub b
	ld b, a
	ld a, [wListScrollOffset]
	add b
	ld [hl], a
	call LoadMonData
	ld a, [wMonDataLocation]
	and a ; is it a list of party pokemon or box pokemon?
	jr z, .skipCopyingLevel
; copy level
	ld a, [wLoadedMonBoxLevel]
	ld [wLoadedMonLevel], a
.skipCopyingLevel
	pop hl
	ld bc, SCREEN_WIDTH + 8 ; 1 row down and 8 columns right
	add hl, bc
	ld a, [wCurPartySpecies] ; (LoadMonData: the list's entry) ; species-lo ok (EGG test: the list's entry)
	cp EGG
	jr z, .noLevel
	call PrintLevel
.noLevel
	pop af
	ld [wNamedObjectIndex], a
	ret

; e = the number of party mons that are not eggs. Called with callfar (only d and e
; come back).
CountPartyNonEggs::
	ld a, [wPartyCount]
	ld c, a
	ld e, 0
	ld hl, wPartySpecies ; species-lo ok (EGG test of the list)
.loop
	ld a, [hli]
	cp EGG
	jr z, .next
	inc e
.next
	dec c
	jr nz, .loop
	ret

; carry if the party holds an egg. Called with callfar.
PartyHasEgg::
	ld a, [wPartyCount]
	ld c, a
	ld hl, wPartySpecies ; species-lo ok (EGG test of the list)
.loop
	ld a, [hli]
	cp EGG
	jr z, .yes
	dec c
	jr nz, .loop
	and a
	ret
.yes
	scf
	ret

; PC deposit: the mon chosen in the list [wWhichPokemon] / [wCurPartySpecies] must not
; be the last one that is not an egg. Prints the refusal, carry. Called with callfar.
CheckDepositKeepsAMon::
	ld a, [wCurPartySpecies] ; species-lo ok (EGG test)
	cp EGG
	jr z, .ok ; (an egg only leaves the party if another mon stays: checked before)
	ld a, [wPartyCount]
	ld c, a
	ld e, 0
	ld hl, wPartySpecies ; species-lo ok (EGG test of the list)
.loop
	ld a, [hli]
	cp EGG
	jr z, .next
	inc e
.next
	dec c
	jr nz, .loop
	ld a, e
	cp 2
	jr nc, .ok
	ld hl, EggCantDepositLastText
	call PrintText
	scf
	ret
.ok
	and a
	ret

EggCantDepositLastText:
	text "Tu ne peux pas"
	line "déposer le seul"
	cont "#MON qui peut"
	cont "combattre!"
	prompt

; ---------------------------------------------------------------- picture

; The egg picture is not a species picture (no header): drawn into the 7x7 tile box at
; hl, as LoadFlippedFrontSpriteByMonIndex does for a species.
DrawEggPic:
	push hl
	ld a, LOW(EggPic)
	ld [wSpriteInputPtr], a
	ld a, HIGH(EggPic)
	ld [wSpriteInputPtr + 1], a
	ld a, 1
	ld [wSpriteFlipped], a ; the status screen shows the picture the other way round
	ld a, BANK(EggPic)
	call UncompressSpriteData
	ld a, $66 ; 6x6 tiles
	ld c, a
	ld de, vFrontPic
	call LoadUncompressedSpriteData
	xor a
	ld [wSpriteFlipped], a
	pop hl
; the 7x7 tile box, filled with the tile ids of the picture, column by column from the
; right one (CopyUncompressedPicToHL, flipped, which is in another bank)
	ld de, 6
	add hl, de
	ld de, SCREEN_WIDTH
	xor a
	lb bc, 7, 7
.column
	push bc
	push hl
.row
	ld [hl], a
	add hl, de
	inc a
	dec c
	jr nz, .row
	pop hl
	dec hl
	pop bc
	dec b
	jr nz, .column
	ret

; ---------------------------------------------------------------- status screen

; Instead of StatusScreen and StatusScreen2 (they return at once for an egg): the egg,
; its ID and trainer, and a note that depends on the hatch counter (cycles left, in the
; happiness byte; Crystal's thresholds).
; Entered with farjp from StatusScreen, after LoadMonData.
EggStatusScreen::
	call GBPalWhiteOutWithDelay3
	call ClearScreen
	call UpdateSprites
	ldh a, [hTileAnimations]
	push af
	xor a
	ldh [hTileAnimations], a
	hlcoord 9, 1
	ld de, EggNameText
	call PlaceString
	hlcoord 9, 3
	ld de, EggIDOTText
	call PlaceString
	hlcoord 12, 4
	ld de, wLoadedMonOTID
	lb bc, LEADING_ZEROES | 2, 5
	call PrintNumber
	ld hl, wPartyMonOT
	ld a, [wMonDataLocation]
	cp BOX_DATA
	jr nz, .gotOT
	ld hl, wBoxMonOT
.gotOT
	ld a, [wWhichPokemon]
	call SkipFixedLengthTextEntries
	ld d, h
	ld e, l
	hlcoord 12, 6
	call PlaceString
	hlcoord 0, 8
	lb bc, 8, 18
	call TextBoxBorder
	ld de, EggNoteLongText
	ld a, [wLoadedMonHappiness] ; cycles left
	cp 41
	jr nc, .note
	ld de, EggNoteWaitText
	cp 11
	jr nc, .note
	ld de, EggNoteMovingText
	cp 6
	jr nc, .note
	ld de, EggNoteSoonText
.note
	hlcoord 1, 10
	call PlaceString
	hlcoord 1, 0
	call DrawEggPic
	xor a ; the palette: the egg's, the rest of the screen the green HP bar's
	ld [wStatusScreenHPBarColor], a
	ld b, SET_PAL_STATUS_SCREEN
	call RunPaletteCommand
	call Delay3
	call GBPalNormal
.release ; the A that opened the screen may still be held
	call JoypadLowSensitivity
	ldh a, [hJoyHeld]
	and PAD_A | PAD_B
	jr nz, .release
.wait
	call JoypadLowSensitivity
	ldh a, [hJoy5]
	and PAD_A | PAD_B
	jr z, .wait
	pop af
	ldh [hTileAnimations], a
	call GBPalWhiteOut
	jp ClearScreen

EggNameText:
	db "OEUF@"

EggIDOTText:
	db   "№<ID>/"
	next "DO/@"

EggNoteLongText:
	db   "Cet OEUF va"
	next "sûrement mettre"
	next "du temps à"
	next "éclore.@"

EggNoteWaitText:
	db   "Qu'y a-t-il à"
	next "l'intérieur?"
	next "Il faut attendre"
	next "encore un peu.@"

EggNoteMovingText:
	db   "Il se déplace"
	next "à l'intérieur."
	next "Il est sur le"
	next "point d'éclore!@"

EggNoteSoonText:
	db   "Cela fait du bruit"
	next "à l'intérieur."
	next "Il va bientôt"
	next "éclore!@"

; ---------------------------------------------------------------- Hall of Fame

; The Hall of Fame skips the eggs, so the records are numbered without them.
; e = [wHoFPartyMonIndex] minus the eggs before it. Called with callfar.
EggHoFRecordIndex::
	ld a, [wHoFPartyMonIndex]
	ld c, a
	ld e, a
	ld hl, wPartySpecies ; species-lo ok (EGG test of the list)
	inc c
.loop
	dec c
	ret z
	ld a, [hli]
	cp EGG
	jr nz, .loop
	dec e
	jr .loop

; e = the party mons that are not eggs. Called with callfar.
EggHoFRecordCount::
	call CountPartyNonEggs
	ret

; ---------------------------------------------------------------- happiness

; e = the happiness of the first party mon that is not an egg, d = its party index, carry
; if there is none (the rater of the Fan Club, which skips eggs as Crystal's does). Called
; with callfar. Needs wPartyCount >= 1 (0 would loop 256 times).
GetFirstNonEggHappiness::
	ld a, [wPartyCount]
	ld c, a
	ld b, 0
	ld hl, wPartySpecies ; species-lo ok (EGG test of the list)
.loop
	ld a, [hli]
	cp EGG
	jr nz, .found
	inc b
	dec c
	jr nz, .loop
	scf
	ret
.found
	ld a, b
	ld d, b
	ld hl, wPartyMon1Happiness
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld e, [hl]
	and a
	ret
