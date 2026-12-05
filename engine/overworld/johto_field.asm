; GX 12.2b (docs/johto-field-moves.md): what Crystal's collision classes do on a Johto (T1) map beyond walking: ice, pits, the
; waterfall, the whirlpool, and the party-menu entries of the two field moves that go with them. Debug ROM only until Lot 14
; (the sites in home/ and in the menus are under IF DEF(_DEBUG), like the other region-1 hooks).
;
; The classes come from JohtoT1ClassOfE (engine/overworld/johto_t1.asm): the renumbered tile -> Crystal's COLL_* value.
; Bankswitch clobbers a, b and c, so a farcall takes its input in e and brings the answer back in e.
;
; Hooks (constants/gx_hook_constants.asm): HOOK_J_FIELD_TICK (OverworldLoop, right after JoypadOverworld) puts a direction on the
; pad while the player slides on ice or climbs a waterfall, the way Crystal's `.CheckForced` and `Script_UsedWaterfall` keep him
; going; HOOK_J_SURF_COLL (CollisionCheckOnWater) answers "may the surfer enter the tile ahead" from the class instead of
; pokered's tile numbers. A pit has no hook of its own: RegionGatewayHook (region.asm) calls JohtoPitFall at the top of
; WarpFound2.

DEF BIT_CLIMBING EQU 0 ; the Waterfall was used: keep pressing up
DEF BIT_ON_FALL EQU 1 ; the player has entered the waterfall since (the climb ends when he stands off it again)

SECTION "Johto Field", ROMX

; ------------------------------------------------------------------------------------------------ the gate (12.5)

; HM gating hook. e = a JFM_* id -> e = 0 when the badge of the move is held and its HM (Lot 16: HM07 / HM06) is in the TM case,
; 1 = the badge is missing (the menu says a new BADGE is required), 2 = the machine is missing. The badge byte is 12.5's GetFieldBadges: Crystal's badge per field move, translated into the bits the Kanto
; checks read (Waterfall = BIT_FIELD_WATERFALL, Whirlpool = BIT_FIELD_WHIRLPOOL). Headbutt and Rock Smash need no badge in
; Crystal. GetFieldBadges keeps e; the hook as a whole keeps nothing (farcall).
JohtoFieldMoveGate::
	ld a, e
	ld e, 0
	cp JFM_HEADBUTT
	ret nc ; Headbutt, Rock Smash: no badge, no machine
	and a ; JFM_WATERFALL?
	jr nz, .whirlpool
	call GetFieldBadges
	bit BIT_FIELD_WATERFALL, a
	jr z, .noBadge
	ld a, WATERFALL_TMNUM
	jr .machine
.whirlpool
	call GetFieldBadges
	bit BIT_FIELD_WHIRLPOOL, a
	jr z, .noBadge
	ld a, WHIRLPOOL_TMNUM
.machine ; Crystal's rule: the badge and the HM (HM07 / HM06 of the TM case)
	ld [wMachineNum], a
	callfar TMCaseHasMachine ; e = 1 if owned
	ld a, e
	dec a
	ld e, 0
	ret z
	ld e, 2
	ret
.noBadge
	ld e, 1
	ret

; ------------------------------------------------------------------------------------------------ small helpers

; a = PLAYER_DIR_* -> b = the pad bit of that direction (0 if none)
JohtoDirToPad:
	ld b, PAD_RIGHT
	bit PLAYER_DIR_BIT_RIGHT, a
	ret nz
	ld b, PAD_LEFT
	bit PLAYER_DIR_BIT_LEFT, a
	ret nz
	ld b, PAD_DOWN
	bit PLAYER_DIR_BIT_DOWN, a
	ret nz
	ld b, PAD_UP
	bit PLAYER_DIR_BIT_UP, a
	ret nz
	ld b, 0
	ret

; z = a is a waterfall class (CheckWaterfallTile of Crystal: COLL_WATERFALL and COLL_CURRENT_DOWN)
JohtoIsWaterfallClass:
	cp COLL_WATERFALL
	ret z
	cp COLL_CURRENT_DOWN
	ret

; z = a is a whirlpool class (CheckWhirlpoolTile)
JohtoIsWhirlpoolClass:
	cp COLL_WHIRLPOOL
	ret z
	cp COLL_WHIRLPOOL_2C
	ret

; e = a probe tile -> e = its class (farcall into the T1 bank)
JohtoClassOf:
	farcall JohtoT1ClassOfE
	ret

; a = 0 and z if the tile in front of the player (wTileInFrontOfPlayer, set by the caller) can be walked on, else nz
; (the walkable numbers are the suffix list wTilesetCollisionPtr points to). Keeps nothing but b.
JohtoFrontIsPassable:
	ld a, [wTileInFrontOfPlayer]
	ld c, a
	ld hl, wTilesetCollisionPtr
	ld a, [hli]
	ld h, [hl]
	ld l, a
.scan
	ld a, [hli]
	cp $ff
	jr z, .no
	cp c
	jr nz, .scan
	xor a
	ret
.no
	ld a, 1
	and a
	ret

; ------------------------------------------------------------------------------------------------ HOOK_J_FIELD_TICK

; Called every iteration of OverworldLoop that reads the joypad (the player stands between two steps), after the pad was read.
; Crystal: standing on ice forces the input to the direction of the last step (`CheckStandingOnIce`), and the Waterfall script
; steps up until the player's own tile is no longer a waterfall. Region 1 only. Clobbers all.
JohtoFieldTick:
	ld a, [wCurRegion]
	dec a
	ret nz
	ld a, [wStatusFlags5]
	bit BIT_SCRIPTED_MOVEMENT_STATE, a
	ret nz
	ld a, [wJoyIgnore]
	and a
	ret nz
	ld a, [wJohtoFieldFlags]
	and a
	jr nz, .climbing
; ---- ice: only the two tilesets that have ice cells pay for the class lookup (the 60 fps walk has no frame to spare)
	ld a, [wCurMapTileset]
	cp TILESET_R1_ICE_PATH
	jr z, .iceTileset
	cp TILESET_R1_ELITE_FOUR_ROOM ; Mahogany's gym
	ret nz
.iceTileset
	ld a, [wWalkBikeSurfState]
	cp 2 ; surfing: no ice under the board
	ret z
	ld a, [wPlayerMovingDirection] ; 0 once a loop iteration saw no direction: a standing player does not slide
	and a
	ret z
	lda_coord 8, 9 ; the probe tile of the cell the player is on
	ld e, a
	call JohtoClassOf
	ld a, e
	cp COLL_ICE
	jr z, .slide
	cp COLL_ICE_2B
	ret nz
.slide
	ld a, [wPlayerMovingDirection]
	ld b, a
	ld a, [wSpritePlayerStateData1CollisionData] ; a sprite in the way
	and b
	ret nz
	predef GetTileAndCoordsInFrontOfPlayer
	call JohtoFrontIsPassable
	jr z, .slideOn
	ld a, [wTileInFrontOfPlayer] ; Lot 16: a hop cell is LAND in Crystal (HOOK_J_HOP): the slide goes on onto it
	ld e, a
	call JohtoClassOf
	ld a, e
	sub COLL_HOP_RIGHT
	ret c ; a wall: the slide ends and the loop sees no direction
	cp COLL_HOP_UP_LEFT - COLL_HOP_RIGHT + 1
	ret nc
.slideOn
	ld a, [wPlayerMovingDirection]
	call JohtoDirToPad
	jr .force
; ---- the waterfall climb
.climbing
	ld a, [wWalkBikeSurfState]
	cp 2
	jr nz, .endClimb
	ld a, [wSpritePlayerStateData1CollisionData]
	and PLAYER_DIR_UP
	jr nz, .endClimb
	lda_coord 8, 9
	ld e, a
	call JohtoClassOf
	ld a, e
	call JohtoIsWaterfallClass
	jr nz, .offFall
	ld hl, wJohtoFieldFlags
	set BIT_ON_FALL, [hl]
	jr .ahead
.offFall
	ld a, [wJohtoFieldFlags]
	bit BIT_ON_FALL, a
	jr nz, .endClimb ; he entered the fall and stands on water again: the top
.ahead
	predef GetTileAndCoordsInFrontOfPlayer
	ld a, [wTileInFrontOfPlayer]
	ld e, a
	call JohtoClassOf
	ld a, e
	cp COLL_WATER
	jr z, .up
	cp COLL_WATER_21
	jr z, .up
	call JohtoIsWaterfallClass
	jr nz, .endClimb ; a wall above the water: nothing to climb into
.up
	ld b, PAD_UP
.force
	ldh a, [hJoyHeld]
	and ~PAD_CTRL_PAD
	or b
	ldh [hJoyHeld], a
	ret
.endClimb
	xor a
	ld [wJohtoFieldFlags], a
	ld [wJohtoTickNeeded], a ; (a waterfall map has no ice)
	ret

; ------------------------------------------------------------------------------------------------ HOOK_J_SURF_COLL

; CollisionCheckOnWater, after the sprite and tile-pair tests, wTileInFrontOfPlayer set. Out: a = 0 Kanto's rules go on (not
; region 1), 1 keep surfing, 2 collision, 3 stop surfing (the land ahead is walkable). Crystal's CheckSurfPerms: water
; ahead, or the waterfall while climbing; a whirlpool or any other class blocks; land ends the surf.
JohtoSurfCollision:
	ld a, [wCurRegion]
	dec a
	jr nz, .kanto
	ld a, [wCurMapTileset]
	cp FIRST_JOHTO_TILESET
	jr c, .kanto
	ld a, [wTileInFrontOfPlayer]
	ld e, a
	call JohtoClassOf
	ld a, e
	cp COLL_WATER
	jr z, .keep
	cp COLL_WATER_21
	jr z, .keep
	call JohtoIsWaterfallClass
	jr nz, .notFall
	ld a, [wJohtoFieldFlags]
	and a
	jr nz, .keep ; climbing
	jr .collision
.notFall
	call JohtoFrontIsPassable
	jr nz, .collision
	ld a, 3
	ret
.keep
	ld a, 1
	ret
.collision
	ld a, 2
	ret
.kanto
	xor a
	ret

; ------------------------------------------------------------------------------------------------ pits

; RegionGatewayHook, top of WarpFound2 (every warp): the player stands on the warp tile he stepped on. A pit (COLL_PIT,
; COLL_PIT_68) is a fall: EnterMap plays pokered's "dungeon warp" arrival (the player drops in spinning) instead of the door's
; fade, which stands for Crystal's skyfall. Any warp also ends the player's momentum (Crystal clears wPlayerTurningDirection when
; a map is set up): arriving on ice, he does not slide on in the direction of the step that took him through the door.
; Keeps nothing (farcall).
JohtoPitFall::
	ld a, [wCurRegion]
	dec a
	ret nz
	xor a
	ld [wPlayerMovingDirection], a
	ld a, [wCurMapTileset]
	cp FIRST_JOHTO_TILESET
	ret c
	lda_coord 8, 9
	ld e, a
	call JohtoClassOf
	ld a, e
	cp COLL_PIT
	jr z, .fall
	cp COLL_PIT_68
	ret nz
.fall
	ld hl, wStatusFlags6
	set BIT_DUNGEON_WARP, [hl]
	ret

; ------------------------------------------------------------------------------------------------ the A press

; FieldMoveOnA (region 1, before Kanto's tests; tile in front in wTileInFrontOfPlayer). The surfer faces a waterfall (up only)
; or a whirlpool: offer the move if a party Pokemon knows it, else say what it is. Out: carry = handled. Clobbers all.
JohtoFieldMoveOnA::
	ld a, [wCurRegion]
	dec a
	jr nz, .no
	ld a, [wCurMapTileset]
	cp FIRST_JOHTO_TILESET
	jr c, .no
	ld a, [wWalkBikeSurfState]
	cp 2
	jr nz, .no
	ld a, [wTileInFrontOfPlayer]
	ld e, a
	call JohtoClassOf
	ld a, e
	call JohtoIsWhirlpoolClass
	jr z, .whirlpool
	call JohtoIsWaterfallClass
	jr nz, .no
	ld a, [wSpritePlayerStateData1FacingDirection]
	cp SPRITE_FACING_UP
	jr nz, .no
	ld a, JTXT_WATERFALL
	jr .talk
.whirlpool
	ld a, JTXT_WHIRLPOOL
.talk
	call JohtoDisplayText
	scf
	ret
.no
	and a
	ret

; a = a JTXT_* id: the text script of that id runs like a text predef (the script is in this bank, which stays mapped)
JohtoDisplayText:
	ldh [hTextID], a
	call EnableAutoTextBoxDrawing
	ld hl, JohtoFieldTextPointers - 2 * (JTXT_WATERFALL - 1) ; DisplayTextID reads entry id - 1
	call SetMapTextPointer
	ld hl, wTextPredefFlag
	set BIT_TEXT_PREDEF, [hl]
	call DisplayTextID
	jp RestoreMapTextPointer

; the ids stay above 15 (a Johto map has at most 15 objects): DisplayTextID reads a smaller hTextID as a sprite number (the pointer table starts at id JTXT_WATERFALL)
DEF JTXT_WATERFALL EQU 16
DEF JTXT_WHIRLPOOL EQU 17


; de = a move word -> carry = a party Pokemon (not an egg) knows it, wWhichPokemon and wNameBuffer (its nickname) set like
; FindPartyMonWithMove. Clobbers all but de.
JohtoFindMonWithMove:
	ld a, [wPartyCount]
	and a
	ret z
	ld b, a
	ld c, 0
	ld hl, wPartyMon1Moves ; move-lo ok (StructKnowsMove9 reads the struct: low bytes and the high bits)
.loop
	ld a, c
	call IsPartyMonEgg ; preserves bc, de, hl
	jr z, .next
	call StructKnowsMove9 ; keeps bc, de, hl
	jr c, .found
.next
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
	ld a, c
	ld [wWhichPokemon], a
	ld hl, wPartyMonNicks
	call GetPartyMonName
	scf
	ret

JohtoWaterfallPrompt:
	text_asm
	ld a, [wSpritePlayerStateData1FacingDirection]
	cp SPRITE_FACING_UP
	jr nz, .huge
	ld de, WATERFALL ; move-lo ok (a 16-bit load: the move word, high byte 0)
	call JohtoFindMonWithMove
	jr nc, .huge
	ld e, JFM_WATERFALL
	call JohtoFieldMoveGate
	ld a, e
	and a
	jr nz, .huge
	ld hl, JohtoAskWaterfallText
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .done
	call JohtoUsedWaterfall
	ld a, 1
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a ; the move's own text was the last one: no arrow to wait for
	jr .done
.huge
	ld hl, JohtoHugeWaterfallText
	call PrintText
.done
	jp TextScriptEnd

JohtoWhirlpoolPrompt:
	text_asm
	ld de, WHIRLPOOL ; move-lo ok (a 16-bit load: the move word)
	call JohtoFindMonWithMove
	jr nc, .mighty
	ld e, JFM_WHIRLPOOL
	call JohtoFieldMoveGate
	ld a, e
	and a
	jr nz, .mighty
	ld hl, JohtoAskWhirlpoolText
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .done
	call JohtoUsedWhirlpool
	ld a, 1
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a ; the move's own text was the last one: no arrow to wait for
	jr .done
.mighty
	ld hl, JohtoMayPassWhirlpoolText
	call PrintText
.done
	jp TextScriptEnd

JohtoAskWaterfallText:
	text_far _JohtoAskWaterfallText
	text_end

JohtoHugeWaterfallText:
	text_far _JohtoHugeWaterfallText
	text_end

JohtoAskWhirlpoolText:
	text_far _JohtoAskWhirlpoolText
	text_end

JohtoMayPassWhirlpoolText:
	text_far _JohtoMayPassWhirlpoolText
	text_end

JohtoUsedWaterfallText:
	text_far _JohtoUsedWaterfallText
	text_end

JohtoUsedWhirlpoolText:
	text_far _JohtoUsedWhirlpoolText
	text_end

JohtoCantUseHereText:
	text_far _JohtoCantUseHereText
	text_end

; ------------------------------------------------------------------------------------------------ the two moves

; The common start of the two (what UsedCut does): the screen back to the map, "<mon> used <move>" in the box. In: hl = the text.
; wWhichPokemon = the user. Leaves the map drawn with the sprites on.
JohtoMoveIntro:
	push hl
	ld a, [wWhichPokemon]
	ld hl, wPartyMonNicks
	call GetPartyMonName
	ld hl, wStatusFlags5
	set BIT_NO_TEXT_DELAY, [hl]
	call GBPalWhiteOutWithDelay3
	call ClearSprites
	call RestoreScreenTilesAndReloadTilePatterns
	ld a, SCREEN_HEIGHT_PX
	ldh [hWY], a
	call Delay3
	call LoadGBPal
	call LoadCurrentMapView
	call SaveScreenTilesToBuffer2
	call Delay3
	xor a
	ldh [hWY], a
	pop hl
	call PrintText
	call LoadScreenTilesFromBuffer2
	ld hl, wStatusFlags5
	res BIT_NO_TEXT_DELAY, [hl]
	ret

; Used from the party menu (StartMenu_Pokemon, wWhichPokemon = the user) and from JohtoWaterfallPrompt. The surfer faces the
; waterfall (wTileInFrontOfPlayer was set when the menu or the prompt opened). Out: wActionResultOrTookBattleTurn = 1 if used.
; After it the overworld loop keeps pressing up (JohtoFieldTick) until the player is over the fall.
JohtoUsedWaterfall::
	xor a
	ld [wActionResultOrTookBattleTurn], a
	ld a, [wWalkBikeSurfState]
	cp 2
	jr nz, .cant
	ld a, [wSpritePlayerStateData1FacingDirection]
	cp SPRITE_FACING_UP
	jr nz, .cant
	ld a, [wTileInFrontOfPlayer]
	ld e, a
	call JohtoClassOf
	ld a, e
	call JohtoIsWaterfallClass
	jr nz, .cant
	ld a, 1
	ld [wActionResultOrTookBattleTurn], a
	ld hl, JohtoUsedWaterfallText
	call JohtoMoveIntro
	ld a, SFX_BATTLE_25 ; the move's own sound
	call PlaySound
	ld a, $90
	ldh [hWY], a
	call UpdateSprites
	ld a, 1 << BIT_CLIMBING
	ld [wJohtoFieldFlags], a
	ld [wJohtoTickNeeded], a
	ret
.cant
	ld hl, JohtoCantUseHereText
	jp PrintText

; Crystal's WhirlpoolBlockPointers: (tileset, facing block, replacement block). Only the Johto tileset has whirlpools it can clear.
JohtoWhirlpoolBlocks:
	db TILESET_R1_JOHTO, $07, $36
	db $ff

JohtoUsedWhirlpool::
	xor a
	ld [wActionResultOrTookBattleTurn], a
	ld a, [wWalkBikeSurfState]
	cp 2
	jr nz, .cant
	ld a, [wTileInFrontOfPlayer]
	ld e, a
	call JohtoClassOf
	ld a, e
	call JohtoIsWhirlpoolClass
	jr nz, .cant
	call JohtoFindWhirlpoolBlock ; hl = the block in front, carry = it is a block that can go
	jr nc, .cant
	push bc ; b = the replacement block
	push hl
	ld a, 1
	ld [wActionResultOrTookBattleTurn], a
	ld hl, JohtoUsedWhirlpoolText
	call JohtoMoveIntro
	pop hl
	pop bc
	ld [hl], b ; the replacement block: the whirlpool is water
	ld a, $ff
	ld [wUpdateSpritesEnabled], a
	farcall RedrawMapView
	ld a, SFX_BATTLE_25
	call PlaySound
	ld a, 1
	ld [wUpdateSpritesEnabled], a
	ld a, $90
	ldh [hWY], a
	call UpdateSprites
	farjp RedrawMapView
.cant
	ld hl, JohtoCantUseHereText
	jp PrintText

; hl = the address in wOverworldMap of the block in front of the player (ReplaceTreeTileBlock's rule), b = the block that
; replaces it when JohtoWhirlpoolBlocks lists (current tileset, that block): carry. Else no carry.
JohtoFindWhirlpoolBlock:
	ld a, [wCurMapWidth]
	add 6
	ld c, a
	ld b, 0
	ld d, 0
	ld hl, wCurrentTileBlockMapViewPointer
	ld a, [hli]
	ld h, [hl]
	ld l, a
	add hl, bc
	ld a, [wSpritePlayerStateData1FacingDirection]
	and a
	jr z, .down
	cp SPRITE_FACING_UP
	jr z, .up
	cp SPRITE_FACING_LEFT
	jr z, .left
	ld a, [wXBlockCoord] ; right
	and a
	jr z, .center
	jr .rightOfCenter
.down
	ld a, [wYBlockCoord]
	and a
	jr z, .center
	jr .belowCenter
.up
	ld a, [wYBlockCoord]
	and a
	jr z, .aboveCenter
	jr .center
.left
	ld a, [wXBlockCoord]
	and a
	jr z, .leftOfCenter
	jr .center
.belowCenter
	add hl, bc
.center
	add hl, bc
.aboveCenter
	ld e, 2
	add hl, de
	jr .got
.leftOfCenter
	ld e, 1
	add hl, bc
	add hl, de
	jr .got
.rightOfCenter
	ld e, 3
	add hl, bc
	add hl, de
.got
	ld a, [hl]
	ld c, a ; the block in front
	ld a, [wCurMapTileset]
	ld b, a
	ld de, JohtoWhirlpoolBlocks
.row
	ld a, [de]
	cp $ff
	jr z, .none
	inc de
	cp b
	jr nz, .skip2
	ld a, [de]
	cp c
	jr nz, .skip2
	inc de
	ld a, [de]
	ld b, a
	scf
	ret
.skip2
	inc de
	inc de
	jr .row
.none
	and a
	ret

INCLUDE "data/text/johto_field_moves.asm"

; The pointer table of the two text scripts, in ROM0: in region 1 DisplayTextID takes any text whose table is at $4000 or above for an
; object's (engine/gx/script_vm_bridge.asm, GXTalkRegion1), and PrintPredefTextID's table is in ROM0 for that reason.
SECTION "Johto Field Texts", ROM0
JohtoFieldTextPointers:
	dw JohtoWaterfallPrompt
	dw JohtoWhirlpoolPrompt
	ASSERT JohtoFieldTextPointers >= 2 * (JTXT_WATERFALL - 1), "JohtoFieldTextPointers: the table minus its first id would wrap"
