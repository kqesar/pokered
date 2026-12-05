; try to initiate a wild pokemon encounter
; returns success in Z
TryDoWildEncounter:
	ld a, [wNPCMovementScriptPointerTableNum]
	and a
	ret nz
	ld a, [wMovementFlags]
	and a ; is player exiting a door, jumping over a ledge, or fishing?
	ret nz
	callfar IsPlayerStandingOnDoorTileOrWarpTile
	jr nc, .notStandingOnDoorOrWarpTile
.CantEncounter
	ld a, $1
	and a
	ret
.notStandingOnDoorOrWarpTile
	callfar IsPlayerJustOutsideMap
	jr z, .CantEncounter
	ld a, [wRepelRemainingSteps]
	and a
	jr z, .next
	dec a
	jp z, .lastRepelStep
	ld [wRepelRemainingSteps], a
.next
	ld a, [wCurRegion] ; GX Lot 14w: region 1 asks the class of the tile under the player (the code is at the end of the routine)
	dec a
	jp z, .region1Rate
; determine if wild pokemon can appear in the half-block we're standing in
; is the bottom right tile (9,9) of the half-block we're standing in a grass/water tile?
	hlcoord 9, 9
	ld c, [hl]
	ld a, [wGrassTile]
	cp c
	ld a, [wGrassRate]
	jr z, .CanEncounter
	ld a, $14 ; in all tilesets with a water tile, this is its id
	cp c
	ld a, [wWaterRate]
	jr z, .CanEncounter
; even if not in grass/water, standing anywhere we can encounter pokemon
; so long as the map is "indoor" and has wild pokemon defined.
; ...as long as it's not Viridian Forest or Safari Zone.
; (GX 12.1's region-1 test of the map's environment moved to JohtoWildRate: region 1 never gets here)
	ld a, [wCurMap] ; region: aware, the Kanto branch of the region test above
	cp FIRST_INDOOR_MAP ; is this an indoor map?
	jr c, .CantEncounter2
.indoorMap
	ld a, [wCurMapTileset]
	cp FOREST ; Viridian Forest/Safari Zone
	jr z, .CantEncounter2
	ld a, [wGrassRate]
.CanEncounter
; compare encounter chance with a random number to determine if there will be an encounter
	ld b, a
	ldh a, [hRandomAdd]
	cp b
	jr nc, .CantEncounter2
	ldh a, [hRandomSub]
	ld b, a
	ld hl, WildMonEncounterSlotChances
.determineEncounterSlot
	ld a, [hli]
	cp b
	jr nc, .gotEncounterSlot
	inc hl
	jr .determineEncounterSlot
.gotEncounterSlot
; determine which wild pokemon (grass or water) can appear in the half-block we're standing in
	ld c, [hl]
	ld a, [wCurRegion] ; GX Lot 14w: region 1 asks the class of the tile for the water table
	dec a
	jp z, .region1Table
	ld hl, wGrassMons
	ld de, wGrassMonsHi ; (GX 11.4 f: the high byte of each slot)
	lda_coord 8, 9
	cp $14 ; is the bottom left tile (8,9) of the half-block we're standing in a water tile?
	jr nz, .gotWildEncounterType ; else, it's treated as a grass tile by default
	ld hl, wWaterMons
	ld de, wWaterMonsHi
; since the bottom right tile of a "left shore" half-block is $14 but the bottom left tile is not,
; "left shore" half-blocks (such as the one in the east coast of Cinnabar) load grass encounters.
.gotWildEncounterType
	ld b, 0
	add hl, bc
	ld a, [hli]
	ld [wCurEnemyLevel], a
	ld a, [hl]
	push af ; the low byte of the species
	srl c ; the slot (c was its row offset, 2 bytes a row; b is 0)
	ld h, d
	ld l, e
	add hl, bc
	ld a, [hl] ; its high byte
	ld [wCurPartySpeciesHi], a
	ld [wEnemyMonSpecies2Hi], a
	pop af
	ld [wCurPartySpecies], a
	ld [wEnemyMonSpecies2], a
	ld a, [wCurRegion] ; GX Lot 14w: Crystal's +0..+4 levels for a mon met on the water
	dec a
	jp z, .region1Level
.levelDone
	ld a, [wRepelRemainingSteps]
	and a
	jr z, .willEncounter
	callfar GetRepelLevel ; GX: the first party mon that is not an egg and has HP (e = its level)
	ld b, e
	ld a, [wCurEnemyLevel]
	cp b
	jr c, .CantEncounter2 ; repel prevents encounters if the leading party mon's level is higher than the wild mon
	jr .willEncounter
.lastRepelStep
	ld [wRepelRemainingSteps], a
	ld a, TEXT_REPEL_WORE_OFF
	ldh [hTextID], a
	call EnableAutoTextBoxDrawing
	call DisplayTextID
.CantEncounter2
	xor a
	ld [wEnemyMonSpecies2Hi], a ; GX 11.4: no battle follows (Repel): the species word is not kept (docs/species16.md)
	inc a
	and a
	ret
.willEncounter
	xor a
	ret

.region1Rate
; GX 14s: the draw is compared with a rate no greater than the larger of the two (grass, water): when it is not below that, no class
; of the tile can give an encounter, and the class lookup (about 1,000 T-cycles on the heaviest frame of a 60 fps walk) is skipped
	ld a, [wGrassRate]
	ld b, a
	ld a, [wWaterRate]
	cp b
	jr nc, .rateMax
	ld a, b
.rateMax
	ld b, a
	ldh a, [hRandomAdd]
	cp b
	jp nc, .CantEncounter2
	callfar JohtoWildRate ; carry = none here, else e = the rate
	jp c, .CantEncounter2
	ld a, e
	jp .CanEncounter
.region1Table
	push bc
	callfar JohtoOnWater
	pop bc
	jr c, .region1Water
	push bc
	callfar JohtoRoamEncounter ; GX Lot 15d: carry = Raikou or Entei, roaming on this map, is the wild Pokemon (staged: species, level)
	pop bc
	jp c, .levelDone
	ld hl, wGrassMons
	ld de, wGrassMonsHi
	jp .gotWildEncounterType
.region1Water
	ld hl, wWaterMons
	ld de, wWaterMonsHi
	jp .gotWildEncounterType
.region1Level
	callfar JohtoWaterLevelBuff
	jp .levelDone

INCLUDE "data/wild/probabilities.asm"
