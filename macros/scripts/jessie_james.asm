; Building blocks of the four Jessie, James and Meowth scenes (B10.3, docs/jessie-james.md). pret/pokeyellow wrote each
; scene out in full (about 300 lines of asm per map); these macros keep the same steps and leave each map script
; to say what is specific to it: where they stand, how they walk, which texts they say.

; Show / hide one of the three objects (\1 = a TOGGLE_* constant).
MACRO jj_show
	ld a, \1
	ld [wToggleableObjectIndex], a
	predef ShowObject
ENDM

MACRO jj_hide
	ld a, \1
	ld [wToggleableObjectIndex], a
	predef HideObject
ENDM

; The follower goes onto the player's cell when a scene starts: the pair walk to the cell "in front of" the player, which
; can be the one the follower stands on (it follows one cell behind) and then an actor would be drawn on it.
MACRO jj_snap_follower
	farcall FollowerSnapToPlayer
ENDM

; The scripted joypad lock of the scene: buttons and pad (the text boxes still read A / B), or all of it.
MACRO jj_lock_text
	ld a, PAD_SELECT | PAD_START | PAD_CTRL_PAD
	ld [wJoyIgnore], a
ENDM

MACRO jj_lock_all
	ld a, PAD_BUTTONS | PAD_CTRL_PAD
	ld [wJoyIgnore], a
ENDM

; Walk object \1 (an object constant) along the movement list \2.
MACRO jj_move
	ld a, \1
	ldh [hSpriteIndex], a
	ld de, \2
	call MoveSprite
ENDM

; Wait for the scripted walk to end (returns to the script loop until it has).
MACRO jj_wait_move
	ld a, [wStatusFlags5]
	bit BIT_SCRIPTED_NPC_MOVEMENT, a
	ret nz
ENDM

; Stand object \1 still, looking \2 (SPRITE_FACING_*), as pokeyellow does after a scripted walk.
MACRO jj_face
	ld a, $2
	ld [wSpriteStateData1 + \1 * SPRITESTATEDATA1_LENGTH + SPRITESTATEDATA1_MOVEMENTSTATUS], a
	ld a, \2
	ld [wSpriteStateData1 + \1 * SPRITESTATEDATA1_LENGTH + SPRITESTATEDATA1_FACINGDIRECTION], a
ENDM

; The trainer fight of the scene: party number \1 of JESSIE_JAMES, \2 = the text they say when beaten.
MACRO jj_start_battle
	ld hl, wStatusFlags3
	set BIT_TALKED_TO_TRAINER, [hl]
	set BIT_PRINT_END_BATTLE_TEXT, [hl]
	ld hl, \2
	ld de, \2
	call SaveEndBattleTextPointers
	ld a, OPP_JESSIE_JAMES
	ld [wCurOpponent], a
	ld a, \1
	ld [wTrainerNo], a
	xor a
	ldh [hJoyHeld], a
	ld [wJoyIgnore], a
ENDM

; The encounter's music (the song that was in the ROM with no id) over whatever played.
MACRO jj_music
	ld a, SFX_STOP_ALL_MUSIC
	call PlaySound
	ld a, MUSIC_MEET_JESSIE_JAMES
	call PlayMusic
ENDM

; The text of the first line: after it the player turns to the "!" bubble, as in pokeyellow. \1 = PLAYER_DIR_*.
MACRO jj_surprise_text_end
	ld c, 10
	call DelayFrames
	ld a, \1
	ld [wPlayerMovingDirection], a
	xor a ; the player's sprite
	ld [wEmotionBubbleSpriteIndex], a
	ld a, EXCLAMATION_BUBBLE
	ld [wWhichEmotionBubble], a
	predef EmotionBubble
	ld c, 20
	call DelayFrames
ENDM
