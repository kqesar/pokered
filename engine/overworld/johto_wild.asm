; Johto's wild Pokémon, fishing, headbutt trees and Rock Smash rocks (Lot 14w, docs/johto-wild-engine.md). Region 1 only, debug ROM.
;
; Everything here is reached through a region test at a Kanto site, so Kanto's code path (and bytes) stay as they were: the sites are
; `GetMapWildData` and `IsNextTileShoreOrWater` and the three rods (bank 3), `TryDoWildEncounter` (bank 4), `FieldMoveOnA`, and the
; party menu's field moves. Every routine here is meant for `callfar` / `farjp`: a callfar gives back flags, de and hl (the Bankswitch
; return clobbers a, b and c), so results travel in those.
;
; The data (data/wild/johto_wild.asm) is in the bank of NothingWildMons ("Wild Data"): ReadWildByte reads every map's rows from there.

DEF JW_GRASS_ENCOUNTER_RANGE EQU 10

; Crystal's tree scores (engine/events/treemons.asm)
DEF JW_TREE_BAD  EQU 0
DEF JW_TREE_GOOD EQU 1
DEF JW_TREE_RARE EQU 2

MACRO jw_far_byte ; a = the byte at hl in the bank of the Johto wild data (keeps bc, de, hl)
	ld a, BANK(Region1WildDataPointers)
	call GetFarByte
ENDM

; ---------------------------------------------------------------------------------------------- tile classes

; a = a tile number (wTileMap holds them without the bank bit) -> a = its Crystal COLL_* class in this Johto tileset (0 = floor).
; The same lookup as JohtoT1TileClass (bank $2d), which answers through `a` and so cannot be reached by a far call.
; Keeps bc's high byte, clobbers b, c, d, e, hl.
JWTileClass:
	ld c, a
	ld a, [wCurMapTileset]
	sub FIRST_JOHTO_TILESET
	jr c, .none
	add a
	ld e, a
	ld d, 0
	ld hl, JohtoT1Bands
	add hl, de
	ld a, BANK(JohtoT1Bands)
	call GetFarByte
	ld e, a
	inc hl
	ld a, BANK(JohtoT1Bands)
	call GetFarByte
	ld h, a
	ld l, e
	ld d, 0 ; the class of the band so far
.next
	ld a, BANK(JohtoT1Bands)
	call GetFarByte
	inc hl
	cp $ff
	jr z, .found
	ld b, a ; the first tile number of the band
	ld a, c
	cp b
	jr c, .found
	ld a, BANK(JohtoT1Bands)
	call GetFarByte
	inc hl
	ld d, a
	jr .next
.found
	ld a, d
	ret
.none
	xor a
	ret

; a = a class -> carry if Crystal's collision permission table calls it water (WATER_TILE: the water, the current, the waterfalls,
; the whirlpools; classes $c0-$cf too). Keeps bc, de, hl.
JWClassIsWater:
	cp $c0
	jr c, .low
	cp $d0
	ret ; $c0-$cf: carry (the compare borrows); above: no carry
.low
	cp $40
	jr c, .map
	and a
	ret
.map
	push bc
	push hl
	ld c, a
	srl a
	srl a
	srl a
	ld hl, .water
	add l
	ld l, a
	jr nc, .noCarry
	inc h
.noCarry
	ld a, c
	and 7
	ld b, a
	inc b
	ld a, [hl]
.shift
	rrca
	dec b
	jr nz, .shift
	pop hl
	pop bc
	ret ; the carry is the bit
.water ; bit n of byte k = class k * 8 + n ($20-$22, $24-$26, $28-$2a, $2c-$2e, $30-$3f)
	db $00, $00, $00, $00, $77, $77, $ff, $ff

; the tile under the player's feet: the bottom-left tile of the player's cell (the probe tile the renumbering of docs/t1-renderer.md
; classes). a = its class.
JWFeetClass:
	lda_coord 8, 9
	jr JWTileClass

; ---------------------------------------------------------------------------------------------- the wild data of a map

; hl = the wild data of the current map: Region1WildDataPointers[wCurMap] (R1NothingWildMons for the two debug maps, which have
; no row). Called by GetMapWildData (bank 3).
JohtoMapWildData::
	ld a, [wCurMap] ; region: aware, region 1 only (the id indexes Region1WildDataPointers)
	cp GXJ_TEST_A
	jr nc, .none
	ld l, a
	ld h, 0
	add hl, hl
	ld de, Region1WildDataPointers
	add hl, de
	jw_far_byte
	ld e, a
	inc hl
	jw_far_byte
	ld h, a
	ld l, e
	ret
.none
	ld hl, R1NothingWildMons
	ret

; ---------------------------------------------------------------------------------------------- the encounter test

; Crystal's CanEncounterWildMon + GetMapEncounterRate (CheckGrassCollision, CheckIceTile). Called by TryDoWildEncounter.
; carry = no encounter here; else e = the rate to beat (the water rate on a water tile, the grass rate of the period otherwise).
JohtoWildRate::
	call JWFeetClass
	ld b, a
	cp COLL_ICE
	jr z, .no
	cp COLL_ICE_2B
	jr z, .no
	call GetR1Environment
	cp R1_ENV_CAVE
	jr z, .allowed
	cp R1_ENV_DUNGEON
	jr z, .allowed
	ld hl, .grassClasses
.search
	ld a, [hli]
	cp $ff
	jr z, .no
	cp b
	jr nz, .search
.allowed
	ld a, b
	call JWClassIsWater
	ld a, [wGrassRate]
	jr nc, .gotRate
	ld a, [wWaterRate]
.gotRate
	ld e, a
	and a ; no carry
	ret
.no
	scf
	ret
.grassClasses ; Crystal's CheckGrassCollision
	db COLL_CUT_08, COLL_TALL_GRASS, COLL_LONG_GRASS, COLL_CUT_28, COLL_WATER, $48, $49, $4a, $4b, $4c, $ff

; carry = the player stands on water (Crystal's CheckOnWater). Called by TryDoWildEncounter to pick the table.
JohtoOnWater::
	call JWFeetClass
	jp JWClassIsWater

; Crystal's ChooseWildEncounter: a mon met on the water gets +0..+4 levels (35, 30, 20, 10, 5 %). wCurEnemyLevel is set.
JohtoWaterLevelBuff::
	call JWFeetClass
	call JWClassIsWater
	ret nc
	ld hl, wCurEnemyLevel
	call Random
	cp 35 percent
	ret c
	inc [hl]
	cp 65 percent
	ret c
	inc [hl]
	cp 85 percent
	ret c
	inc [hl]
	cp 95 percent
	ret c
	inc [hl]
	ret

; ---------------------------------------------------------------------------------------------- fishing

; carry = the tile in front of the player is not water (IsNextTileShoreOrWater, region 1: Crystal's permission WATER_TILE)
JohtoNextTileWater::
	ld a, [wTileInFrontOfPlayer]
	call JWTileClass
	call JWClassIsWater
	ccf
	ret

; Crystal's Fish (engine/events/fish.asm). d = the rod (0 old, 1 good, 2 super: de, because a far call clobbers a) -> l = 0 no bite,
; 1 a bite, 2 nothing on this map; on a bite d = the level byte (bit 7 = the species' high byte), e = the species' low byte.
JohtoFish::
	ld b, d
	ld c, 2
	call GetR1MapAttr ; Region1MapAttributes +2: the roof nybble and the fishing group
	and $0f
	jr z, .nothing
	dec a
	ld e, a
	add a
	add a
	add a
	sub e ; a group is 7 bytes
	ld e, a
	ld d, 0
	ld hl, Region1FishGroups
	add hl, de
	jw_far_byte
	ld c, a ; the chance of a bite
	inc hl
	call Random
	cp c
	jr nc, .noBite
	ld a, b ; the rod's table: dw old, good, super
	add a
	ld e, a
	ld d, 0
	add hl, de
	jw_far_byte
	ld e, a
	inc hl
	jw_far_byte
	ld h, a
	ld l, e
	call Random
	ld b, a
.row
	jw_far_byte ; the row's chance: the first row whose chance is not below the roll
	cp b
	jr nc, .got
	inc hl
	inc hl
	inc hl
	jr .row
.got
	inc hl
	jw_far_byte
	ld d, a ; the level byte ($ff: a time group)
	inc hl
	jw_far_byte
	ld e, a
	ld a, d
	cp $ff
	jr nz, .bite
	ld l, e ; time group: the day row (morning, day) or the night row of Region1TimeFishGroups
	ld h, 0
	add hl, hl
	add hl, hl
	ld de, Region1TimeFishGroups
	add hl, de
	ld a, [wTimeOfDay]
	cp 2
	jr c, .timeRow
	inc hl
	inc hl
.timeRow
	jw_far_byte
	ld e, a
	inc hl
	jw_far_byte
	ld d, a
.bite
	ld l, 1
	ret
.noBite
	ld l, 0
	ret
.nothing
	ld l, 2
	ret

; ---------------------------------------------------------------------------------------------- headbutt trees and rocks

; a = random number below the argument (Crystal's RandomRange, for 1 <= n <= 128): rejection sampling on the 256 values.
JWRandomRange:
	ld c, a
	xor a
	sub c ; 256 - n
.mod ; a = (256 - n) % n = 256 % n, by repeated subtraction
	cp c
	jr c, .gotMod
	sub c
	jr .mod
.gotMod
	ld b, a ; 256 % n
	xor a
	sub b
	ld b, a ; the limit 256 - 256 % n: values from it up are rejected (0 means 256: no limit)
.again
	call Random
	ld d, a
	ld a, b
	and a
	jr z, .inRange
	ld a, d
	cp b
	jr nc, .again
.inRange
	ld a, d
.reduce
	cp c
	ret c
	sub c
	jr .reduce

; hl = the table of a tree set (Region1TreeMons[a]). Keeps nothing but hl.
JWTreeSet:
	add a
	ld e, a
	ld d, 0
	ld hl, Region1TreeMons
	add hl, de
	jw_far_byte
	ld e, a
	inc hl
	jw_far_byte
	ld h, a
	ld l, e
	ret

; Crystal's SelectTreeMon: hl = a table of `percent, level byte, species`: one row at random by its percent. Sets wCurOpponent,
; wCurOpponentHi and wCurEnemyLevel; carry = a Pokémon was chosen.
JWSelectTreeMon:
	ld a, 100
	call JWRandomRange
	ld b, a
.loop
	jw_far_byte
	cp $ff
	jr z, .none
	ld c, a
	ld a, b
	sub c
	jr c, .pick
	ld b, a
	inc hl
	inc hl
	inc hl
	jr .loop
.pick
	inc hl
	jw_far_byte ; level | high byte << 7
	ld b, a
	and $7f
	ld [wCurEnemyLevel], a
	ld a, b
	rlca
	and 1
	ld [wCurOpponentHi], a
	inc hl
	jw_far_byte
	ld [wCurOpponent], a ; species-lo ok (the high byte is above)
	scf
	ret
.none
	and a
	ret

; hl = the table at hl past its terminator
JWSkipTable:
	jw_far_byte
	inc hl
	cp $ff
	ret z
	inc hl
	inc hl
	jr JWSkipTable

; a = Crystal's tree score of the tree in front of the player (engine/events/treemons.asm, GetTreeScore): the coordinates of the
; faced cell (+4, Crystal's offset) give ((x * y + x + y) / 5) mod 10, the trainer ID gives ID mod 10; their difference says it.
JWTreeScore:
	ld a, [wYCoord]
	ld d, a
	ld a, [wXCoord]
	ld e, a
	ld a, [wSpritePlayerStateData1FacingDirection]
	and a ; SPRITE_FACING_DOWN
	jr nz, .notDown
	inc d
	jr .have
.notDown
	cp SPRITE_FACING_UP
	jr nz, .notUp
	dec d
	jr .have
.notUp
	cp SPRITE_FACING_LEFT
	jr nz, .right
	dec e
	jr .have
.right
	inc e
.have
	ld a, 4
	add d
	ld d, a ; y + 4
	ld a, 4
	add e
	ld e, a ; x + 4
; hl = x * y + x + y
	ld hl, 0
	ld c, d
	ld b, 0
	ld a, e
	and a
	jr z, .noMul
.mul
	add hl, bc
	dec a
	jr nz, .mul
.noMul
	add hl, bc ; + y
	ld c, e
	add hl, bc ; + x
; (hl / 5) mod 10 = (hl mod 50) / 5
.mod50high
	ld a, h
	cp 50
	jr c, .mod50
	sub 50
	ld h, a
	jr .mod50high
.mod50
	ld a, l
	sub 50
	ld c, a
	ld a, h
	sbc 0
	jr c, .mod50done
	ld h, a
	ld l, c
	jr .mod50
.mod50done ; l = hl mod 50 (h is 0)
	ld a, l
	ld b, 0
.div5
	cp 5
	jr c, .coord
	sub 5
	inc b
	jr .div5
.coord
	ld c, b ; the coordinate score
; the trainer ID mod 10: (h mod 10) * 6 + (l mod 10), mod 10 again (256 = 6 mod 10)
	ld a, [wPlayerID]
	call JWMod10
	ld b, a
	add a
	add b
	add a ; * 6
	ld b, a
	ld a, [wPlayerID + 1]
	call JWMod10
	add b
	call JWMod10 ; the ID score
	ld b, a
	ld a, c
	sub b
	jr z, .rare
	jr nc, .diff
	add 10
.diff
	cp 5
	jr c, .good
	ld a, JW_TREE_BAD
	ret
.good
	ld a, JW_TREE_GOOD
	ret
.rare
	ld a, JW_TREE_RARE
	ret

; a mod 10
JWMod10:
	cp 10
	ret c
	sub 10
	jr JWMod10

; the tree set (low nybble) and the rock set (high nybble) of the current map -> a (0 for a map the table has not)
JWMapTreeByte:
	ld a, [wCurMap] ; region: aware, region 1 only (the id indexes Region1TreeMonMap)
	cp GXJ_TEST_A
	jr c, .have
	xor a
	ret
.have
	ld e, a
	ld d, 0
	ld hl, Region1TreeMonMap
	add hl, de
	jw_far_byte
	ret

; Crystal's TreeMonEncounter (the headbutt): wGXScriptVar = 1 when a battle is set up (wCurOpponent, wCurOpponentHi, wCurEnemyLevel).
JohtoTreeMonEncounter::
	xor a
	ld [wGXScriptVar], a
	call JWMapTreeByte
	and $0f
	ret z ; no tree set on this map
	call JWTreeSet
	push hl
	call JWTreeScore
	pop hl
	and a ; JW_TREE_BAD
	jr z, .bad
	cp JW_TREE_GOOD
	jr z, .good
; rare: 80 %, the second table
	ld a, 10
	push hl
	call JWRandomRange
	pop hl
	cp 8
	ret nc
	call JWSkipTable
	jr .select
.bad ; 10 %
	ld a, 10
	push hl
	call JWRandomRange
	pop hl
	and a
	ret nz
	jr .select
.good ; 50 %
	ld a, 10
	push hl
	call JWRandomRange
	pop hl
	cp 5
	ret nc
.select
	call JWSelectTreeMon
	ret nc
	ld a, 1
	ld [wGXScriptVar], a
	ret

; Crystal's RockMonEncounter (Rock Smash): the map's rock set, 40 % of an encounter.
JohtoRockMonEncounter::
	xor a
	ld [wGXScriptVar], a
	call JWMapTreeByte
	swap a
	and $0f
	ret z
	call JWTreeSet
	push hl
	ld a, 10
	call JWRandomRange
	pop hl
	cp 4
	ret nc
	call JWSelectTreeMon
	ret nc
	ld a, 1
	ld [wGXScriptVar], a
	ret

; ---------------------------------------------------------------------------------------------- the field moves

; The gating hook of Lot 12.5: carry = the player may not use the field move now (the badge, Crystal's engine flags). Headbutt and
; Rock Smash need no badge in Crystal, so it lets everything through; 12.5 (and a Johto badge test for Cut, Surf ...) edits this.
JWFieldMoveAllowed:
	and a
	ret

; de = a move (d = its high bit) -> carry if a Pokémon of the party that is not an egg knows it: wWhichPokemon is its slot and
; wNameBuffer its nickname (the text of the script says it). Keeps de.
JWFindPartyMon:
	ld a, [wPartyCount]
	and a
	ret z
	ld b, a
	ld c, 0
	ld hl, wPartyMon1Moves ; move-lo ok (the moves go through StructKnowsMove9 (the high bits are read there))
.loop
	ld a, c
	call IsPartyMonEgg
	push hl
	jr z, .next
	call StructKnowsMove9
	jr c, .found
.next
	pop hl
	push bc
	ld bc, PARTYMON_STRUCT_LENGTH
	add hl, bc
	pop bc
	inc c
	dec b
	jr nz, .loop
	and a
	ret
.found
	pop hl
	ld a, c
	ld [wWhichPokemon], a
	ld hl, wPartyMonNicks
	call GetPartyMonName
	scf
	ret

; carry = the tile in front of the player is a headbutt tree and a Pokémon of the party knows HEADBUTT (the script is then run).
; wTileInFrontOfPlayer is the one the A press computed (FieldMoveOnA), or the one computed before the START menu opened: the menu's own
; boxes are in the tile map by now, so it is not read again here.
JWCanHeadbutt:
	ld a, [wTileInFrontOfPlayer]
	call JWTileClass
	cp COLL_HEADBUTT_TREE ; move-lo ok (a collision class)
	jr z, .tree
	cp COLL_HEADBUTT_TREE_1D ; move-lo ok (a collision class)
	jr z, .tree
	and a
	ret
.tree
	call JWFieldMoveAllowed
	jr c, .refused
	ld de, HEADBUTT ; move-lo ok (de is the move word: d = 0)
	jp JWFindPartyMon
.refused
	and a
	ret

; Called by FieldMoveOnA in region 1 (the A press with no object, sign or follower in front): tree in front, a Pokémon that knows
; HEADBUTT -> "Un POKéMON peut être dans l'arbre. Voulez-vous donner un COUP D'BOULE?". Crystal's order is cut, whirlpool, waterfall,
; headbutt, surf: the movement fork adds its checks above the headbutt one.
JohtoWildFieldMoveOnA::
	call JWCanHeadbutt
	ret nc
	ld de, JWHeadbuttAskScript
	farjp GXRunJohtoScript

; The party menu (HEADBUTT / ROCK SMASH entries of FieldMoveDisplayData): carry = the target is there and the move may be used.
JohtoMenuHeadbutt::
	call JWCanHeadbutt
	ret

JohtoMenuRockSmash::
	call IsSpriteOrSignInFrontOfPlayer
	ldh a, [hTextID]
	and a ; the object found (1-15)
	ret z
	swap a
	add SPRITESTATEDATA2_0B ; Crystal's movement kind of the object
	ld l, a
	ld h, HIGH(wSpriteStateData2)
	ld a, [hl]
	cp SPRITEMOVEDATA_SMASHABLE_ROCK
	jr z, .rock
	and a
	ret
.rock
	call JWFieldMoveAllowed
	jr c, .refused
	ld de, ROCK_SMASH ; move-lo ok (de is the move word)
	jp JWFindPartyMon
.refused
	and a
	ret

; the script var is 1 when the party knows HEADBUTT (the nickname is in wNameBuffer)
JWHasHeadbutt:
	xor a
	ld [wGXScriptVar], a
	call JWFieldMoveAllowed
	ret c
	ld de, HEADBUTT ; move-lo ok (de is the move word: d = 0)
	call JWFindPartyMon
	ret nc
	ld a, 1
	ld [wGXScriptVar], a
	ret

; the script var is 1 when the party knows ROCK SMASH (the nickname is in wNameBuffer)
JWHasRockSmash:
	xor a
	ld [wGXScriptVar], a
	call JWFieldMoveAllowed
	ret c
	ld de, ROCK_SMASH ; move-lo ok (de is the move word)
	call JWFindPartyMon
	ret nc
	ld a, 1
	ld [wGXScriptVar], a
	ret

; the party menu's ROCK SMASH: the object in front is the one the script smashes
JWTalkedToFacing:
	call IsSpriteOrSignInFrontOfPlayer
	ldh a, [hTextID]
	ld [wGXScriptTalked], a
	ret

; ---------------------------------------------------------------------------------------------- the scripts

; headbutt: Crystal's AskHeadbuttScript / HeadbuttScript (the tree shakes as the screen does: Crystal's own animation is a sprite
; animation system GX has not got). The nickname is looked up again after the question: the text boxes may have used wNameBuffer.
JWHeadbuttAskScript:
	opentext
	writetext JWAskHeadbuttText
	yesorno
	iftrue JWHeadbuttScript
	closetext
	end

JWHeadbuttMenuScript: ; from the party menu, after the screen is back
	opentext
JWHeadbuttScript:
	callasm JWHasHeadbutt
	writetext JWUseHeadbuttText
	closetext
	playsound SFX_SANDSTORM
	earthquake 16
	callasm JohtoTreeMonEncounter
	iffalse .noBattle
	startbattle
	reloadmapafterbattle
	end
.noBattle
	opentext
	writetext JWHeadbuttNothingText
	waitbutton
	closetext
	end

; Rock Smash: Crystal's SmashRockScript (the std script of every rock object) and RockSmashScript. The rock is the object talked to
; (the party menu's entry says which with JWTalkedToFacing).
JWSmashRockScript:
	callasm JWHasRockSmash
	iffalse .no
	opentext
	writetext JWAskRockSmashText
	yesorno
	iftrue JWRockSmashScript
	closetext
	end
.no
	jumptext JWMaySmashText

JWRockSmashMenuScript:
	callasm JWTalkedToFacing
	opentext
JWRockSmashScript:
	callasm JWHasRockSmash
	writetext JWUseRockSmashText
	closetext
	playsound SFX_STRENGTH
	earthquake 21
	disappear LAST_TALKED
	callasm JohtoRockMonEncounter
	iffalse .done
	startbattle
	reloadmapafterbattle
.done
	end

JWUseHeadbuttText:
	text_ram wNameBuffer
	text_start
	line "donne un COUP"
	cont "D'BOULE!"
	prompt

JWHeadbuttNothingText:
	text "Non. Rien..."
	done

JWAskHeadbuttText:
	text "Un #MON peut"
	line "être dans cet"
	cont "arbre."

	para "Voulez-vous donner"
	line "un COUP D'BOULE?"
	done

JWUseRockSmashText:
	text_ram wNameBuffer
	text_start
	line "lance ECLATE-ROC!"
	prompt

JWMaySmashText:
	text "Un #MON peut"
	line "le briser."
	done

JWAskRockSmashText:
	text "Ce rocher a l'air"
	line "cassable."

	para "Voulez-vous utili-"
	line "ser ECLATE-ROC?"
	done
