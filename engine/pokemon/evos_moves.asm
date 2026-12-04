; try to evolve the mon in [wWhichPokemon]
TryEvolvingMon:
	ld hl, wCanEvolveFlags
	xor a
	ld [hl], a
	ld a, [wWhichPokemon]
	ld c, a
	ld b, FLAG_SET
	call Evolution_FlagAction

; this is only called after battle
; it is supposed to do level up evolutions, though there is a bug that allows item evolutions to occur
EvolutionAfterBattle:
	ldh a, [hTileAnimations]
	push af
	xor a
	ld [wEvolutionOccurred], a
	dec a
	ld [wWhichPokemon], a
	push hl
	push bc
	push de
	ld hl, wPartyCount
	push hl

Evolution_PartyMonLoop: ; loop over party mons
	ld hl, wWhichPokemon
	inc [hl]
	pop hl
	inc hl
	ld a, [hl]
	cp $ff ; have we reached the end of the party?
	jp z, .done
	ld [wEvoOldSpecies], a ; species-lo ok (the list's low byte; wEvoOldSpeciesHi follows from the struct)
	push hl
	ld a, [wWhichPokemon]
	ld c, a
	ld hl, wCanEvolveFlags
	ld b, FLAG_TEST
	call Evolution_FlagAction
	ld a, c
	and a ; is the mon's bit set?
	jp z, Evolution_PartyMonLoop ; if not, go to the next mon
	ld a, [wWhichPokemon]
	call GetPartyMonSpecies16 ; GX 11.4 (b): de = the species word of the mon (an egg: EGG)
	ld a, d
	ld [wEvoOldSpeciesHi], a ; GX 11.4 (d): a species of 256 and above evolves like any other
	ld hl, EvosMovesPointerTable
	ld bc, 2
	call GetSpeciesTableEntry
	ld a, [hli]
	ld h, [hl]
	ld l, a
	push hl
	ld a, [wCurPartySpecies]
	push af
	ld a, [wCurPartySpeciesHi] ; (GX 11.4: LoadMonData sets both bytes)
	push af
	xor a ; PLAYER_PARTY_DATA
	ld [wMonDataLocation], a
	call LoadMonData
	pop af
	ld [wCurPartySpeciesHi], a
	pop af
	ld [wCurPartySpecies], a
	pop hl

.evoEntryLoop ; loop over evolution entries
	ld a, [hli]
	and a ; have we reached the end of the evolution data?
	jr z, Evolution_PartyMonLoop
	ld b, a ; evolution type
	cp EVOLVE_ITEM
	jr z, .notBlocked
	ld a, [wLoadedMonItem] ; GX (B9.6): a PIERRE STASE blocks every evolution but a stone used from the bag
	cp EVERSTONE
	jp z, .skipEntry
.notBlocked
	ld a, b
	cp EVOLVE_TRADE
	jr z, .checkTradeEvo
; not trade evolution
	ld a, [wLinkState]
	cp LINK_STATE_TRADING
	jp z, .skipEntry ; if trading, only the trade entries count
	ld a, b
	cp EVOLVE_ITEM
	jr z, .checkItemEvo
	ld a, [wForceEvolution]
	and a
	jp nz, .skipEntry ; a stone is used: only the item entries count
	ld a, b
	cp EVOLVE_LEVEL
	jr z, .checkLevel
	cp EVOLVE_HAPPINESS
	jp z, .checkHappinessEvo
	cp EVOLVE_STAT
	jp z, .checkStatEvo
.checkTradeEvo
	ld a, [wLinkState]
	cp LINK_STATE_TRADING
	jp nz, .nextEvoEntry1 ; if not trading, go to the next evolution entry
	ld a, [hli] ; level requirement
	ld b, a
	ld a, [wLoadedMonLevel]
	cp b ; is the mon's level greater than the evolution requirement?
	jp c, Evolution_PartyMonLoop ; if so, go the next mon
	jr .doEvolution
.checkItemEvo
	ld a, [hli]
	; Bug: Wild encounters can cause stone evolutions without
	; having any stones available. This was fixed in Yellow.
	ld b, a ; evolution item
	ld a, [wCurItem] ; same as [wCurPartySpecies]
	cp b ; was the evolution item in this entry used?
	jp nz, .nextEvoEntry1 ; if not, go to the next evolution entry
.checkLevel
	ld a, [hli] ; level requirement
	ld b, a
	ld a, [wLoadedMonLevel]
	cp b ; is the mon's level greater than the evolution requirement?
	jp c, .nextEvoEntry2 ; if so, go the next evolution entry
.doEvolution
	ld [wCurEnemyLevel], a
	ld a, 1
	ld [wEvolutionOccurred], a
	push hl ; the entry's species word (evo_species: low byte, high byte + 1)
	ld a, [hli]
	ld [wEvoNewSpecies], a
	ld a, [hl]
	dec a
	ld [wEvoNewSpeciesHi], a
	ld a, [wWhichPokemon]
	ld hl, wPartyMonNicks
	call GetPartyMonName
	call CopyToStringBuffer
	ld hl, IsEvolvingText
	call PrintText
	ld c, 50
	call DelayFrames
	xor a
	ldh [hAutoBGTransferEnabled], a
	hlcoord 0, 0
	lb bc, 12, 20
	call ClearScreenArea
	ld a, $1
	ldh [hAutoBGTransferEnabled], a
	ld a, $ff
	ld [wUpdateSpritesEnabled], a
	call ClearSprites
	callfar EvolveMon
	jp c, CancelledEvolution
	ld hl, EvolvedText
	call PrintText
	pop hl
	ld a, [hl]
	ld [wCurSpecies], a ; species-lo ok (wEvoNewSpeciesHi is set above)
	ld [wLoadedMonSpecies], a
	ld [wEvoNewSpecies], a
	ld a, [wEvoNewSpeciesHi] ; GX 11.4 (d): the evolved mon's struct is copied back from wLoadedMon: byte 26 too
	ld [wLoadedMon + MON_SPECIES_HI], a
	ld [wNamedObjectIndexHi], a ; (GetName consumes it)
	ld a, MONSTER_NAME
	ld [wNameListType], a
	ld a, BANK(TrainerNames) ; bank is not used for monster names
	ld [wPredefBank], a
	call GetName
	push hl
	ld hl, IntoText
	call PrintText_NoCreatingTextBox
	ld a, SFX_GET_ITEM_2
	call PlaySoundWaitForCurrent
	call WaitForSoundToFinish
	ld c, 40
	call DelayFrames
	call ClearScreen
	call RenameEvolvedMon
	ld a, [wPokedexNum]
	push af
	ld a, [wPokedexNumHi]
	push af
	ld a, [wEvoNewSpeciesHi]
	ld [wPokedexNumHi], a
	ld a, [wCurSpecies] ; species-lo ok (high byte wEvoNewSpeciesHi)
	ld [wPokedexNum], a
	predef IndexToPokedex
	ld a, [wPokedexNum]
	ld e, a
	ld a, [wPokedexNumHi]
	ld d, a
	ld hl, BaseStats
	ld bc, BASE_DATA_SIZE
	call GetTableEntry16
	ld de, wMonHeader
	ld a, BANK(BaseStats)
	call FarCopyData
	ld a, [wCurSpecies] ; species-lo ok (high byte wEvoNewSpeciesHi)
	ld [wMonHIndex], a
	ld a, [wEvoNewSpeciesHi]
	ld [wMonHIndexHi], a
	pop af
	ld [wPokedexNumHi], a
	pop af
	ld [wPokedexNum], a
	ld hl, wLoadedMonHPEV - 1
	ld de, wLoadedMonStats
	ld b, $1
	call CalcStats
	ld a, [wWhichPokemon]
	ld hl, wPartyMon1
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld e, l
	ld d, h
	push hl
	push bc
	ld bc, MON_MAXHP
	add hl, bc
	ld a, [hli]
	ld b, a
	ld c, [hl]
	ld hl, wLoadedMonMaxHP + 1
	ld a, [hld]
	sub c
	ld c, a
	ld a, [hl]
	sbc b
	ld b, a
	ld hl, wLoadedMonHP + 1
	ld a, [hl]
	add c
	ld [hld], a
	ld a, [hl]
	adc b
	ld [hl], a
	dec hl
	pop bc
	call CopyData
	ld a, [wEvoNewSpeciesHi] ; GX 11.4 (d): LearnMoveFromLevelUp and SetPartyMonTypes take the species word
	ld [wPokedexNumHi], a
	ld a, [wCurSpecies] ; species-lo ok (high byte just above)
	ld [wPokedexNum], a
	xor a
	ld [wMonDataLocation], a
	call LearnMoveFromLevelUp ; (hands the word back in wPokedexNum / Hi)
	pop hl
	predef SetPartyMonTypes
	ld a, [wIsInBattle]
	and a
	call z, Evolution_ReloadTilesetTilePatterns
	predef IndexToPokedex ; the number, a word for a number of 256 and above
	ld b, FLAG_SET
	ld hl, wPokedexOwned
	call DexFlagActionNum
	ld hl, wPokedexSeen
	call DexFlagActionNum
	xor a
	ld [wPokedexNumHi], a ; (11.4 e: the number's high byte)
	pop de
	pop hl
	ld a, [wLoadedMonSpecies] ; species-lo ok (the list's low byte; byte 26 was copied back with the struct)
	ld [hl], a
	push hl
	ld l, e
	ld h, d
	jr .nextEvoEntry2

; EVOLVE_STAT (Tyrogue): level, then how Attack compares to Defense
.checkStatEvo
	ld a, [hli] ; level requirement
	ld b, a
	ld a, [wLoadedMonLevel]
	cp b
	jp c, .nextEvoEntry1 ; skip the comparison and the species
	push hl
	ld hl, wLoadedMonDefense + 1
	ld a, [wLoadedMonAttack + 1]
	sub [hl]
	ld c, a
	dec hl
	ld a, [wLoadedMonAttack]
	sbc [hl]
	ld b, ATK_LT_DEF
	jr c, .gotStatComparison
	or c
	ld b, ATK_EQ_DEF
	jr z, .gotStatComparison
	ld b, ATK_GT_DEF
.gotStatComparison
	pop hl
	ld a, [hli] ; required comparison
	cp b
	jp nz, .nextEvoEntry2 ; skip the species
	ld a, [wLoadedMonLevel]
	jp .doEvolution

; skip the rest of an entry of type b (item and stat entries are 5 bytes, the others
; 4): the entries after it still count (Eevee's stones come after Espeon and Umbreon)
.skipEntry
	ld a, b
	cp EVOLVE_ITEM
	jr z, .skipFourByteEntry
	cp EVOLVE_STAT
	jp nz, .nextEvoEntry1
.skipFourByteEntry
	inc hl
	jp .nextEvoEntry1

; EVOLVE_HAPPINESS (Crystal): happiness at the threshold, then the time of day
; (TR_ANYTIME, TR_MORNDAY = not at night, TR_NITE = night only), then the species
.checkHappinessEvo
	ld a, [wLoadedMonHappiness]
	cp HAPPINESS_TO_EVOLVE
	jp c, .nextEvoEntry1 ; skip the time and the species
	ld a, [hli] ; time condition
	ld b, a
	cp TR_ANYTIME
	jr z, .happinessTimeOK
	ld a, [wTimeOfDay]
	cp NITE_F
	ld a, b
	jr z, .happinessAtNight
	cp TR_NITE
	jp z, .nextEvoEntry2 ; needs the night
	jr .happinessTimeOK
.happinessAtNight
	cp TR_MORNDAY
	jp z, .nextEvoEntry2 ; needs the day
.happinessTimeOK
	ld a, [wLoadedMonLevel]
	jp .doEvolution

; hl is one byte (1) or none (2) before the species word of the entry (evo_species: 2 bytes)
.nextEvoEntry1
	inc hl

.nextEvoEntry2
	inc hl
	inc hl
	jp .evoEntryLoop

.done
	pop de
	pop bc
	pop hl
	pop af
	ldh [hTileAnimations], a
	ld a, [wLinkState]
	cp LINK_STATE_TRADING
	ret z
	ld a, [wIsInBattle]
	and a
	ret nz
	ld a, [wEvolutionOccurred]
	and a
	call nz, PlayDefaultMusic
	ret

RenameEvolvedMon:
; Renames the mon to its new, evolved form's standard name unless it had a
; nickname, in which case the nickname is kept.
	ASSERT wCurSpecies == wNameListIndex ; save+restore wCurSpecies while using wNameListIndex
	ld a, [wCurSpecies] ; species-lo ok (saved and restored: it is wNameListIndex)
	push af
	ld a, [wEvoOldSpecies] ; GX 11.4 (d): the old species' name, from the species word of the evolution (it was
	ld [wNameListIndex], a ; [wMonHIndex] until now, but the night screen loads the new species' header last, so
	ld a, [wEvoOldSpeciesHi] ; the nickname was compared with the NEW name and never renamed: a bug since 8.0)
	ld [wNamedObjectIndexHi], a ; (GetName consumes it)
	call GetName
	pop af
	ld [wCurSpecies], a ; species-lo ok (restored)
	ld hl, wNameBuffer
	ld de, wStringBuffer
.compareNamesLoop
	ld a, [de]
	inc de
	cp [hl]
	inc hl
	ret nz
	cp '@'
	jr nz, .compareNamesLoop
	ld a, [wWhichPokemon]
	ld bc, NAME_LENGTH
	ld hl, wPartyMonNicks
	call AddNTimes
	push hl
	ld a, [wEvoNewSpeciesHi] ; the evolved species' name
	ld [wNamedObjectIndexHi], a
	call GetName
	ld hl, wNameBuffer
	pop de
	jp CopyData

CancelledEvolution:
	ld hl, StoppedEvolvingText
	call PrintText
	call ClearScreen
	pop hl
	call Evolution_ReloadTilesetTilePatterns
	jp Evolution_PartyMonLoop

EvolvedText:
	text_far _EvolvedText
	text_end

IntoText:
	text_far _IntoText
	text_end

StoppedEvolvingText:
	text_far _StoppedEvolvingText
	text_end

IsEvolvingText:
	text_far _IsEvolvingText
	text_end

Evolution_ReloadTilesetTilePatterns:
	ld a, [wLinkState]
	cp LINK_STATE_TRADING
	ret z
	jp ReloadTilesetTilePatterns

LearnMoveFromLevelUp:
	push de
	ld a, [wPokedexNum] ; species
	ld [wCurPartySpecies], a
	ld e, a
	ld a, [wPokedexNumHi]
	ld [wCurPartySpeciesHi], a
	ld d, a
	ld hl, EvosMovesPointerTable
	ld bc, 2
	call GetSpeciesTableEntry
	pop de
	ld a, [hli]
	ld h, [hl]
	ld l, a
.skipEvolutionDataLoop ; loop to skip past the evolution data, which comes before the move data
	ld a, [hli]
	and a ; have we reached the end of the evolution data?
	jr nz, .skipEvolutionDataLoop ; if not, jump back up
.learnSetLoop ; loop over the learn set until we reach a move that is learnt at the current level or the end of the list
	ld a, [hli]
	and a ; have we reached the end of the learn set?
	jr z, .done ; if we've reached the end of the learn set, jump
	ld b, a ; level the move is learnt at
	rlca ; GX 11.5: bit 7 of the level byte is the high bit of the move (wMoveNumHi, left as the move to learn)
	and 1
	ld [wMoveNumHi], a
	ld a, b
	and $7f
	ld b, a
	ld a, [wCurEnemyLevel]
	cp b ; is the move learnt at the mon's current level?
	ld a, [hli] ; move ID
	jr nz, .learnSetLoop
	ld d, a ; ID of move to learn
	ld a, [wMonDataLocation]
	and a
	jr nz, .next
; If [wMonDataLocation] is 0 (PLAYER_PARTY_DATA), get the address of the mon's
; current moves in party data. Every call to this function sets
; [wMonDataLocation] to 0 because other data locations are not supported.
; If it is not 0, this function will not work properly.
	ld hl, wPartyMon1Moves
	ld a, [wWhichPokemon]
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
.next
	ld e, d ; GX 11.5: de = the move (d = its high bit); StructKnowsMove9 compares both halves
	ld a, [wMoveNumHi]
	ld d, a
	call StructKnowsMove9 ; check if the move to learn is already known
	jr c, .done ; if already known, jump
	ld a, e
	ld [wMoveNum], a
	ld [wNamedObjectIndex], a ; species-lo ok (a move id)
	ld a, d
	ld [wMoveArgHi], a
	call GetMoveName
	call CopyToStringBuffer
	predef LearnMove
.done
	ld a, [wCurPartySpeciesHi]
	ld [wPokedexNumHi], a
	ld a, [wCurPartySpecies]
	ld [wPokedexNum], a
	ret

; writes the moves a mon has at level [wCurEnemyLevel] to [de]
; move slots are being filled up sequentially and shifted if all slots are full
WriteMonMoves:
	call GetPredefRegisters
	push hl
	push de
	push bc
	push de ; the destination
	ld a, [wCurPartySpecies]
	ld e, a
	ld a, [wCurPartySpeciesHi]
	ld d, a
	ld hl, EvosMovesPointerTable
	ld bc, 2
	call GetSpeciesTableEntry
	pop de
	ld a, [hli]
	ld h, [hl]
	ld l, a
.skipEvoEntriesLoop
	ld a, [hli]
	and a
	jr nz, .skipEvoEntriesLoop
	jr .firstMove
.nextMove
	pop de
.nextMove2
	inc hl
.firstMove
	ld a, [hli]       ; read level of next move in learnset
	and a
	jp z, .done       ; end of list
	ld b, a
; GX 11.5: bit 7 of the level byte is the high bit of the move (a level is at most 100). wMoveArgHi holds it for the rest of this
; routine (no lookup is called from here) and is cleared at .done
	rlca
	and 1
	ld [wMoveArgHi], a
	ld a, b
	and $7f
	ld b, a
	ld a, [wCurEnemyLevel]
	cp b
	jp c, .done       ; mon level < move level (assumption: learnset is sorted by level)
	ld a, [wLearningMovesFromDayCare]
	and a
	jr z, .skipMinLevelCheck
	ld a, [wDayCareStartLevel]
	cp b
	jr nc, .nextMove2 ; min level >= move level

.skipMinLevelCheck

; GX (B9.12): a trainer's party (ReadTrainer and the generated trainers call AddPartyMon with ENEMY_PARTY_DATA while
; wIsInBattle is still 0; a wild mon has wIsInBattle 1, a Pokémon of ours a lower nybble of 0 in wMonDataLocation) keeps the moves it had in 8.0:
; the weather moves and ATTRACTION (RAIN_DANCE and after) are skipped and the previous moves of the learnset stay.
; Wild and static Pokémon follow the new learnsets. docs/batch9-plan.md "B9.12 as built" says how to turn this off.
	ld a, [hl]
	cp RAIN_DANCE
	jr c, .moveAllowed
	ld a, [wMonDataLocation]
	and %1111 ; as _AddPartyMon reads it: a lower nybble of 0 is our party, else the enemy's
	jr z, .moveAllowed
	ld a, [wIsInBattle]
	and a
	jp z, .nextMove2
.moveAllowed

; check if the move is already known
	push de
	ld c, NUM_MOVES
.alreadyKnowsCheckLoop
	ld a, [de]
	inc de
	cp [hl]
	jr nz, .notThisMove
	call .slotHiMatches ; the same low byte is the same move only with the same high bit
	jr z, .nextMove
.notThisMove
	dec c
	jr nz, .alreadyKnowsCheckLoop

; try to find an empty move slot
	pop de
	push de
	ld c, NUM_MOVES
.findEmptySlotLoop
	ld a, [de]
	and a
	jr z, .writeMoveToSlot2
	inc de
	dec c
	jr nz, .findEmptySlotLoop

; no empty move slots found
	pop de
	push de
	push hl
	ld h, d
	ld l, e
	call WriteMonMoves_ShiftMoveData ; shift all moves one up (deleting move 1)
	ld a, [wMovesHi] ; GX 11.5: and their high bits (slot 3 is written next)
	srl a
	and $70
	ld [wMovesHi], a
	ld a, [wLearningMovesFromDayCare]
	and a
	jr z, .writeMoveToSlot

; shift PP as well if learning moves from day care
	push de
	ld bc, MON_PP - (MON_MOVES + 3) ; move-lo ok (a PP offset)
	add hl, bc
	ld d, h
	ld e, l
	call WriteMonMoves_ShiftMoveData ; shift all move PP data one up
	pop de

.writeMoveToSlot
	pop hl
.writeMoveToSlot2
	ld a, [hl]
	ld [de], a
	pop bc ; GX 11.5: the high bit of the slot (de - the destination on the stack) goes to wMovesHi
	push bc
	ld a, e
	sub c
	call MoveHiMask
	ld b, a
	cpl
	ld c, a
	ld a, [wMovesHi]
	and c
	ld c, a
	ld a, [wMoveArgHi]
	and a
	ld a, c
	jr z, .storeSlotHi
	or b
.storeSlotHi
	ld [wMovesHi], a
	ld a, [wLearningMovesFromDayCare]
	and a
	jp z, .nextMove

; write move PP value if learning moves from day care
	push hl
	ld a, [hl]
	ld hl, MON_PP - MON_MOVES
	add hl, de
	push hl
	call MoveRowPointer ; GX 11.5: the learnset move's high bit (wMoveArgHi, consumed here: the next entry sets it again)
	ld de, wBuffer
	ld a, BANK(Moves)
	call FarCopyData
	ld a, [wBuffer + MOVE_PP]
	pop hl
	ld [hl], a
	pop hl
	jp .nextMove

.done
	xor a
	ld [wMoveArgHi], a
	pop bc
	pop de
	pop hl
	ret

; z if the hi bit of slot (NUM_MOVES - c) in wMovesHi equals the learnset move's high bit (wMoveArgHi). Keeps bc.
.slotHiMatches
	push bc
	ld a, NUM_MOVES
	sub c
	call MoveHiMask
	ld b, a
	ld a, [wMovesHi]
	and b
	jr z, .slotBitClear
	ld a, 1
.slotBitClear
	ld b, a
	ld a, [wMoveArgHi]
	cp b
	pop bc
	ret

; shifts all move data one up (freeing 4th move slot)
WriteMonMoves_ShiftMoveData:
	ld c, NUM_MOVES - 1
.loop
	inc de
	ld a, [de]
	ld [hli], a
	dec c
	jr nz, .loop
	ret

Evolution_FlagAction:
	predef_jump FlagActionPredef

INCLUDE "data/pokemon/evos_moves.asm"
