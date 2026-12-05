; GX Lot 15d (docs/johto-story-d.md): the legendary beasts roam Johto, and the three small specials of the Tin Tower and the Dragon Shrine.
; Debug ROM only, region 1 only. Included in the section "Johto Wild" (main.asm).
;
; Crystal's roaming Pokemon (engine/overworld/wildmons.asm, engine/battle/core.asm BattleEnd_HandleRoamMons, TryEnemyFlee), ported to GX's
; Johto block: its 24 bytes at offset 61 are three roamers of 8 bytes (docs/save-v6-plan.md), so a roamer is saved with the game.
;
;   +0 species (word)  +2 level  +3 map (a region-1 map id, $ff = none)  +4 HP (word, 0 = new stats)  +6 two bytes kept for DVs
;
; Raikou and Entei start on Routes 42 and 37 when the beasts run out of the Burned Tower (`special InitRoamMons`). Every new map the
; player loads moves each roamer to one of the neighbours of its map (Crystal's RoamMaps), one time in 32 to any roam map. On a
; route (not on water) an encounter has a 75/256 chance to be a roamer standing on the player's map: its HP is kept from one battle to
; the next, it runs away on its first turn unless it sleeps, is frozen or is held, and a fainted or caught roamer is gone for good.

DEF JROAM_BASE   EQU GXJOHTO_PLAY + 61 ; the roamers' 24 bytes
DEF JROAM_SIZE   EQU 8
DEF JROAM_SLOTS  EQU 3
DEF JR_SPECIES   EQU 0
DEF JR_LEVEL     EQU 2
DEF JR_MAP       EQU 3
DEF JR_HP        EQU 4
DEF JROAM_LAST   EQU GXJOHTO_PLAY + 250 ; the map the player came from (Crystal's wRoamMons_LastMap)
DEF JROAM_CUR    EQU GXJOHTO_PLAY + 251 ; and the one he stands on
DEF JROAM_N_A    EQU $ff

; db map, number of neighbours, the neighbours: Crystal's data/wild/roammon_maps.asm in GX's map ids
MACRO roam_map
	db \1, _NARG - 1
	REPT _NARG - 1
		shift
		db \1
	ENDR
ENDM

JohtoRoamMaps:
	roam_map ROUTE_29, ROUTE_30, ROUTE_46
	roam_map ROUTE_30, ROUTE_29, ROUTE_31
	roam_map ROUTE_31, ROUTE_30, ROUTE_32, ROUTE_36
	roam_map ROUTE_32, ROUTE_36, ROUTE_31, ROUTE_33
	roam_map ROUTE_33, ROUTE_32, ROUTE_34
	roam_map ROUTE_34, ROUTE_33, ROUTE_35
	roam_map ROUTE_35, ROUTE_34, ROUTE_36
	roam_map ROUTE_36, ROUTE_35, ROUTE_31, ROUTE_32, ROUTE_37
	roam_map ROUTE_37, ROUTE_36, ROUTE_38, ROUTE_42
	roam_map ROUTE_38, ROUTE_37, ROUTE_39, ROUTE_42
	roam_map ROUTE_39, ROUTE_38
	roam_map ROUTE_42, ROUTE_43, ROUTE_44, ROUTE_37, ROUTE_38
	roam_map ROUTE_43, ROUTE_42, ROUTE_44
	roam_map ROUTE_44, ROUTE_42, ROUTE_43, ROUTE_45
	roam_map ROUTE_45, ROUTE_44, ROUTE_46
	roam_map ROUTE_46, ROUTE_45, ROUTE_29
DEF NUM_ROAM_MAPS EQU 16

; ---------------------------------------------------------------------------------------------- the block (SRAM bank 1)

JRoamOpen:
	ld a, RAMG_SRAM_ENABLE
	ld [rRAMG], a
	ld a, 1
	ld [rRAMB], a
	ret

JRoamClose:
	xor a
	ld [rRAMG], a
	ret

; a = a slot (0-2) -> hl = its first byte. Keeps bc, de.
JRoamSlot:
	ld l, a
	add a
	add a
	add a ; 8 bytes a slot, three slots: no carry
	add LOW(JROAM_BASE)
	ld l, a
	ld h, HIGH(JROAM_BASE) ; (the block does not cross a page: asserted below)
	ret

ASSERT HIGH(JROAM_BASE) == HIGH(JROAM_BASE + JROAM_SLOTS * JROAM_SIZE - 1), "the roamers do not cross a page"
ASSERT HIGH(JROAM_LAST) == HIGH(JROAM_CUR), "the two map bytes share a page"

; Crystal's InitRoamMons (`special InitRoamMons`, SPECIAL_INIT_ROAM_MONS): Raikou on Route 42, Entei on Route 37, level 40, new stats.
JohtoInitRoamMons::
	call JRoamOpen
	ld hl, JROAM_BASE
	ld b, JROAM_SLOTS * JROAM_SIZE
	xor a
.clear
	ld [hli], a
	dec b
	jr nz, .clear
	ld hl, JROAM_BASE
	ld a, LOW(RAIKOU)
	ld [hli], a
	ld a, HIGH(RAIKOU)
	ld [hli], a
	ld a, 40
	ld [hli], a
	ld a, ROUTE_42
	ld [hl], a
	ld hl, JROAM_BASE + JROAM_SIZE
	ld a, LOW(ENTEI)
	ld [hli], a
	ld a, HIGH(ENTEI)
	ld [hli], a
	ld a, 40
	ld [hli], a
	ld a, ROUTE_37
	ld [hl], a
	ld hl, JROAM_BASE + 2 * JROAM_SIZE + JR_MAP
	ld [hl], JROAM_N_A
	ld a, ROUTE_42 ; (Crystal's wRoamMons_Cur / Last start at 0: here a map no roamer is near)
	ld hl, JROAM_CUR
	ld [hl], a
	ld hl, JROAM_LAST
	ld [hl], a
	jp JRoamClose

; ---------------------------------------------------------------------------------------------- the move (UpdateRoamMons)

; Called by GXMapLoadedHook (farcall) for a new map of region 1: every roamer takes a step on the roam maps.
JohtoUpdateRoamMons::
	call JRoamOpen
	xor a
.slot
	push af
	call JRoamSlot
	ld a, [hli]
	ld b, a
	ld a, [hli]
	or b
	jr z, .next ; no roamer here
	inc hl
	ld a, [hl] ; its map
	cp JROAM_N_A
	jr z, .next
	ld b, a
	push hl
	call JRoamNextMap
	pop hl
	ld [hl], b
.next
	pop af
	inc a
	cp JROAM_SLOTS
	jr nz, .slot
; Crystal's _BackUpMapIndices
	ld a, [JROAM_CUR]
	ld [JROAM_LAST], a
	ld a, [wCurMap] ; region: aware (region 1: the caller tested it)
	ld [JROAM_CUR], a
	jp JRoamClose

; b = a roamer's map -> b = the map it goes to (Crystal's UpdateRoamMons .Update). A map the table has not stays where it is.
JRoamNextMap:
	call JRoamEntry
	ret c
	inc hl ; the number of neighbours
	ld d, h
	ld e, l
.loop
	ld h, d
	ld l, e
	call Random
	and %00011111
	jr z, JRoamJump ; 1 / 32: a map anywhere
	and %11
	cp [hl]
	jr nc, .loop ; no such neighbour
	inc hl
	ld c, a
	ld b, 0
	add hl, bc
	ld a, [JROAM_LAST]
	cp [hl]
	jr z, .loop ; not back where the player has been
	ld b, [hl]
	ret

; b = any roam map but the one the player stands on (Crystal's JumpRoamMon)
JRoamJump:
.again
	call Random
	and NUM_ROAM_MAPS - 1
	ld c, a
	ld hl, JohtoRoamMaps
	inc c
.walk
	dec c
	jr z, .got
	inc hl
	ld a, [hli] ; the number of neighbours: the next entry is that many bytes on
	add l
	ld l, a
	jr nc, .walk
	inc h
	jr .walk
.got
	ld a, [wCurMap] ; region: aware, region 1 only (the callers are)
	cp [hl]
	jr z, .again
	ld b, [hl]
	ret

; b = a map -> hl = its entry of JohtoRoamMaps, carry when it has none
JRoamEntry:
	ld hl, JohtoRoamMaps
	ld c, NUM_ROAM_MAPS
.next
	ld a, [hl]
	cp b
	ret z
	inc hl
	ld a, [hli] ; the number of neighbours
	add l
	ld l, a
	jr nc, .nc
	inc h
.nc
	dec c
	jr nz, .next
	scf
	ret

; ---------------------------------------------------------------------------------------------- the encounter

; Crystal's CheckEncounterRoamMon, called by TryDoWildEncounter on a land cell once the encounter is decided: carry = a roamer stands on
; this map and is the one drawn (25/64 of the time a beast is drawn, then a third of it each); its species, its level and the opponent
; words are staged where the wild table would have left them. Clobbers a, bc, de, hl.
JohtoRoamEncounter::
	call Random
	cp 100
	jr nc, .none
	and %11
	jr z, .none
	dec a ; 0 or 1 (and 2, the third slot, which is empty)
	ld b, a
	call JRoamOpen
	ld a, b
	call JRoamSlot
	ld a, [hli]
	ld e, a
	ld a, [hli]
	ld d, a
	or e
	jr z, .none1
	ld a, [hli]
	ld c, a ; the level
	ld a, [hl] ; the map
	ld hl, wCurMap ; region: aware, region 1 only
	cp [hl]
	jr nz, .none1
	call JRoamClose
	ld a, c
	ld [wCurEnemyLevel], a
	ld a, e
	ld [wCurPartySpecies], a
	ld [wEnemyMonSpecies2], a
	ld a, d
	ld [wCurPartySpeciesHi], a
	ld [wEnemyMonSpecies2Hi], a
	scf
	ret
.none1
	call JRoamClose
.none
	and a
	ret

; HOOK_J_ROAM (LoadEnemyMonData, the capture, EndOfBattle, ExecuteEnemyMove), a = the event; keeps bc, de, hl. A wild battle of region 1 against
; a species that roams on this map (the roamer is found by its species and its map):
;   0  the enemy's stats are built: its HP is the kept one (never above the maximum)
;   1  the ball closed: the roamer is gone
;   2  the battle ends: a fainted roamer is gone, one that is not goes on with the HP it has, and the roamers move
;   3  the enemy's turn: Crystal's TryEnemyFlee (AlwaysFleeMons: Raikou, Entei): it runs away unless it sleeps, is frozen or is held;
;      carry = it ran (the site ends the turn: wEscapedFromBattle is set and the screen shows it)
JohtoRoamHook::
	push bc
	push de
	push hl
	ld c, a
	ld a, [wCurRegion]
	dec a
	jp nz, .quit
	ld a, [wIsInBattle]
	dec a
	jp nz, .quit
	call JRoamOpen
	call JRoamFindEnemy
	jp c, .out
	ld a, c
	and a
	jr z, .load
	dec a
	jr z, .caught
	dec a
	jr z, .end
; 3: the flee
	call JRoamClose
	ld a, [wEnemyMonStatus]
	and SLP_MASK | (1 << FRZ)
	jr nz, .quit
	ld a, [wEnemyMoveState + MS_FLAGS]
	bit MSF_TRAPPED, a
	jr nz, .quit
	ld a, [wPlayerBattleStatus1]
	bit USING_TRAPPING_MOVE, a
	jr nz, .quit
	ld hl, JRoamFledText
	call PrintText
	ld a, SFX_RUN
	call PlaySoundWaitForCurrent
	xor a
	ldh [hWhoseTurn], a
	callfar AnimationSlideEnemyMonOff
	ld a, 1
	ld [wEscapedFromBattle], a
	pop hl
	pop de
	pop bc
	scf
	ret
.load
	ld de, JR_HP
	add hl, de
	ld a, [hli]
	ld d, a
	ld e, [hl]
	or e
	jr z, .out ; new stats: the HP the stats gave
	ld a, [wEnemyMonMaxHP]
	ld b, a
	ld a, [wEnemyMonMaxHP + 1]
	ld c, a
	ld a, d
	cp b
	jr c, .useKept
	jr nz, .out ; more than the maximum: the maximum it already has
	ld a, e
	cp c
	jr nc, .out
.useKept
	ld a, d
	ld [wEnemyMonHP], a
	ld a, e
	ld [wEnemyMonHP + 1], a
	jr .out
.caught
	call JRoamClearSlot
	jr .out
.end
	ld a, [wEnemyMonHP]
	ld b, a
	ld a, [wEnemyMonHP + 1]
	or b
	jr nz, .keep
	call JRoamClearSlot ; fainted: gone for good
	jr .out
.keep
	ld de, JR_HP
	add hl, de
	ld a, b
	ld [hli], a
	ld a, [wEnemyMonHP + 1]
	ld [hl], a
	call JohtoUpdateRoamMons
.out
	call JRoamClose
.quit
	pop hl
	pop de
	pop bc
	and a
	ret

; hl = a slot: the roamer is gone (Crystal: HP 0, no map, no species)
JRoamClearSlot:
	xor a
	ld [hli], a
	ld [hli], a
	inc hl ; the level stays
	ld a, JROAM_N_A
	ld [hli], a
	xor a
	ld [hli], a
	ld [hl], a
	ret

; carry = no roamer of the enemy's species stands on the player's map (SRAM is open); else hl = its slot
JRoamFindEnemy:
	xor a
.loop
	push af
	call JRoamSlot
	ld a, [wEnemyMonSpecies]
	cp [hl]
	jr nz, .no
	inc hl
	ld a, [wEnemyMonSpeciesHi]
	cp [hl]
	jr nz, .no
	inc hl
	inc hl
	ld a, [wCurMap] ; region: aware, region 1 only
	cp [hl]
	jr nz, .no
	dec hl
	dec hl
	dec hl
	pop af
	and a
	ret
.no
	pop af
	inc a
	cp JROAM_SLOTS
	jr nz, .loop
	scf
	ret

JRoamFledText:
	text_far _WildRanText
	text_end

; ---------------------------------------------------------------------------------------------- the specials

; Crystal's MonCheck (SPECIAL_MON_CHECK): wGXScriptVar = 1 when the player owns the species of the last setspecies. Crystal looks for a
; Pokemon with the player's own ID and name in the party and the boxes; the Pokedex's owned flag says the same for a roamer caught on the way.
JohtoMonCheck::
	ld a, [wGXScriptVar]
	ld e, a
	ld a, [wCurPartySpeciesHi]
	ld d, a
	call JRoamOwned
	ld a, 0
	jr z, .set
	inc a
.set
	ld [wGXScriptVar], a
	and a
	ret

; Crystal's BeastsCheck (SPECIAL_BEASTS_CHECK): wGXScriptVar = 1 when Raikou, Entei and Suicune are all owned
JohtoBeastsCheck::
	ld hl, .beasts
	ld c, 3
.next
	ld a, [hli]
	ld e, a
	ld a, [hli]
	ld d, a
	push hl
	push bc
	call JRoamOwned
	pop bc
	pop hl
	jr z, .no
	dec c
	jr nz, .next
	ld a, 1
	jr .set
.no
	xor a
.set
	ld [wGXScriptVar], a
	and a
	ret
.beasts
	dw RAIKOU, ENTEI, SUICUNE

; de = a species word -> z = not owned (the Pokedex's owned flag). Clobbers a, b, c, hl.
JRoamOwned:
	ld a, e
	ld [wCurPartySpecies], a
	ld a, d
	ld [wCurPartySpeciesHi], a
	call CurPartyToPokedexNum
	predef IndexToPokedex
	ld hl, wPokedexOwned
	ld b, FLAG_TEST
	call DexFlagActionNum
	xor a
	ld [wPokedexNumHi], a
	ld a, c
	and a
	ret

; Crystal's GiveDratini (SPECIAL_GIVE_DRATINI): wGXScriptVar 0 = the gift moveset with EXTREMESPEED, 1 = the normal one of a level 15 Dratini,
; written to the last Dratini of the party (the one `givepoke` has just added). Scratch: five bytes of the NPC list's unused tail.
DEF JR_SCRATCH EQUS "wNPCMovementDirections + 120" ; +0 the moves' address (word), +2 the table (word), +4 the set

JohtoGiveDratini::
	ld a, [wGXScriptVar]
	cp 2
	ret nc
	ld [JR_SCRATCH + 4], a
	ld a, [wPartyCount]
	and a
	ret z
	ld c, a
	ld hl, wPartyMon1
	ld de, PARTYMON_STRUCT_LENGTH
.last ; hl = the last member
	dec a
	jr z, .find
	add hl, de
	jr .last
.find ; from the last backwards
	ld a, [hl]
	cp DRATINI ; species-lo ok (Kanto: the high byte is tested next)
	jr nz, .previous
	push hl
	ld de, MON_SPECIES_HI
	add hl, de
	ld a, [hl]
	pop hl
	and a
	jr z, .got
.previous
	ld a, l
	sub PARTYMON_STRUCT_LENGTH
	ld l, a
	jr nc, .nb
	dec h
.nb
	dec c
	jr nz, .find
	ret
.got
	ld de, MON_MOVES ; move-lo ok (the slots are written through SetStructMove9: both halves)
	add hl, de
	ld a, l
	ld [JR_SCRATCH], a
	ld a, h
	ld [JR_SCRATCH + 1], a
	ld hl, JRoamDratiniMoves
	ld a, [JR_SCRATCH + 4]
	and a
	jr z, .table
	ld de, 2 * NUM_MOVES
	add hl, de
.table
	ld a, l
	ld [JR_SCRATCH + 2], a
	ld a, h
	ld [JR_SCRATCH + 3], a
	ld c, 0
.slot
	ld a, [JR_SCRATCH + 2]
	ld l, a
	ld a, [JR_SCRATCH + 3]
	ld h, a
	ld a, [hli]
	ld e, a
	ld a, [hli]
	ld d, a ; de = the move
	ld a, l
	ld [JR_SCRATCH + 2], a
	ld a, h
	ld [JR_SCRATCH + 3], a
	ld a, [JR_SCRATCH]
	ld l, a
	ld a, [JR_SCRATCH + 1]
	ld h, a
	call SetStructMove9 ; keeps hl, bc, de
	push hl
	push bc
	ld a, d
	ld [wMoveArgHi], a
	ld a, e
	call MoveRowPointer
	ld de, wMoveData
	ld a, BANK(Moves)
	call FarCopyData
	pop bc
	pop hl
	ld a, [wMoveData + MOVE_PP] ; move-lo ok (the PP of the row MoveRowPointer found)
	push hl
	ld de, MON_PP - MON_MOVES ; move-lo ok (an offset)
	add hl, de
	ld e, c
	ld d, 0
	add hl, de
	ld [hl], a
	pop hl
	inc c
	ld a, c
	cp NUM_MOVES
	jr nz, .slot
	ret

JRoamDratiniMoves:
	dw WRAP, THUNDER_WAVE, TWISTER, EXTREMESPEED ; the gift: a Dratini does not learn EXTREMESPEED
	dw WRAP, LEER, THUNDER_WAVE, TWISTER ; the normal moveset of a level 15 Dratini

; ---------------------------------------------------------------------------------------------- Strength (std script StrengthBoulderScript)

; Crystal's AskStrengthScript (engine/events/overworld.asm), the std script of every boulder object of the converted maps. The texts are the
; official French ones. Pushing is pokered's (TryPushingBoulder, BIT_STRENGTH_ACTIVE, reset at every map entry); a boulder on a hole is the
; stone table's (GXStoneCheck).
JohtoStrengthScript::
	callasm JohtoStrengthCheck
	ifequal 2, .active
	ifequal 1, .cannot
	opentext
	writetext JStrengthAskText
	yesorno
	iftrue .use
	closetext
	end
.use
	callasm JohtoStrengthUse
	writetext JStrengthUsedText
	special SPECIAL_PLAY_CUR_MON_CRY
	pause 3
	writetext JStrengthMoveText
	closetext
	end
.cannot
	jumptext JStrengthMayText
.active
	jumptext JStrengthActiveText

; wGXScriptVar = 2 when Strength is on already, 1 when no Pokemon of the party can use it or the Plain Badge is missing, 0 when it may be asked
JohtoStrengthCheck:
	ld a, [wStatusFlags1]
	bit BIT_STRENGTH_ACTIVE, a
	ld a, 2
	jr nz, .set
	ld d, STRENGTH ; move-lo ok (de is the move word)
	callfar FindPartyMonForFieldMove ; wWhichPokemon, wCurPartySpecies, the nickname in wNameBuffer
	ld a, 1
	jr nc, .set
	ld_field_badges
	bit BIT_RAINBOWBADGE, a ; the Strength badge of the region (Plain in Johto)
	ld a, 1
	jr z, .set
	xor a
.set
	ld [wGXScriptVar], a
	and a
	ret

JohtoStrengthUse:
	ld hl, wStatusFlags1
	set BIT_STRENGTH_ACTIVE, [hl]
	ret

JStrengthAskText:
	text "Un #MON peut"
	line "déplacer ça."

	para "Voulez-vous utili-"
	line "ser FORCE?"
	done

JStrengthUsedText:
	text_ram wNameBuffer
	text_start
	line "lance FORCE!"
	done

JStrengthMoveText:
	text_ram wNameBuffer
	text " peut"
	line "déplacer les"
	cont "rochers."
	prompt

JStrengthMayText:
	text "Un #MON peut"
	line "déplacer ceci."
	done

JStrengthActiveText:
	text "Les rochers peu-"
	line "vent être mainte-"
	cont "nant déplacés!"
	done

; ---------------------------------------------------------------------------------------------- warp carpets

; HOOK_J_CARPET, the end of IsPlayerFacingEdgeOfMap, which ExtraWarpCheck asks (engine/overworld/player_state.asm; Lot 15d): carry = a warp may fire for
; the player. 10.5b made it "facing the edge of the map", which is where a house's mat is; Crystal's WARP_CARPET_* classes also stand in the
; middle of a map (the south door of Ice Path 1F is a carpet with rock beyond it) and fire when the player walks the way the carpet points.
JohtoCarpetWarp::
	ret c ; the edge of the map
	push bc
	push hl
	ld a, [wCurRegion]
	dec a
	jr nz, .no ; Kanto: only the edge of the map
	call JWFeetClass
	ASSERT BANK(JWFeetClass) == BANK(JohtoCarpetWarp), "JohtoCarpetWarp calls JWFeetClass with a plain call: the same section"
	ld b, a
	ld a, [wSpritePlayerStateData1FacingDirection]
	ld c, a
	ld hl, .carpets
.next
	ld a, [hli]
	cp $ff
	jr z, .no
	cp b
	ld a, [hli]
	jr nz, .next
	cp c
	jr nz, .next
	pop hl
	pop bc
	scf
	ret
.no
	pop hl
	pop bc
	and a
	ret
.carpets ; the class and the way it points
	db COLL_WARP_CARPET_DOWN, SPRITE_FACING_DOWN
	db COLL_WARP_CARPET_UP, SPRITE_FACING_UP
	db COLL_WARP_CARPET_LEFT, SPRITE_FACING_LEFT
	db COLL_WARP_CARPET_RIGHT, SPRITE_FACING_RIGHT
	db $ff
