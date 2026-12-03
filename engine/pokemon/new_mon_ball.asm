; The ball of a new Pokémon (Batch 9, step B9.7, docs/save-v5.md "New Pokémon", docs/status-page3.md).
; Called by InitMonGXBytes: b = the species, c = the origin (NEW_MON_*), de = the nature byte of the new struct.
; When it runs, InitMonGXBytes has already written byte 26. It is not called for NEW_MON_LINK: the cable ball is kept
; (B9.9, FinishLinkParty).
; Returns a = the ball code (BALL_CODE_*): the ball ItemUseBall threw for a Pokémon caught in a wild battle, in the
; party or in a box (a full party sends it to the box, with the same ball); BALL_CODE_POKE for every other origin (gift,
; starter, fossil, in-game trade, trainer, boss). NEW_MON_CAUGHT
; is also the origin of a gift sent to a box (SendNewMonToBox): outside a wild battle (wIsInBattle != 1) it is no
; capture, so the ball a failed throw left in wCaptureBall (a run, a KO, a ghost) is ignored. wCaptureBall is used up
; by every NEW_MON_CAUGHT either way. An egg takes
; its parent's ball through GetEggBall, called by the Day Care code (B9.6, B9.10). Keeps bc and de.
GetNewMonBall:
	ld a, c
	cp NEW_MON_CAUGHT
	jr nz, .poke
	push hl
	push bc
	ld hl, wCaptureBall
	ld c, [hl] ; the ball item ItemUseBall threw
	ld [hl], 0 ; used: a later new Pokémon is not a capture of it
	ld a, [wIsInBattle]
	dec a
	jr nz, .none ; 1 = a wild battle (the Safari too): a capture; 0 = a gift sent to the box
	ld hl, BallCodeItems + NUM_BALL_CODES - 1
	ld b, NUM_BALL_CODES
.find
	ld a, [hld]
	cp c
	jr z, .found
	dec b
	jr nz, .find ; an item that is no ball: b = 0, a POKé BALL
.found
	ld a, b
	and a
	jr z, .done
	dec a ; b counted the entries left, from the last: the index is b - 1
.done
	pop bc
	pop hl
	ret
.none
	xor a ; BALL_CODE_POKE
	jr .done
.poke
	xor a ; BALL_CODE_POKE
	ret

; The item of each ball code, in code order: the status screen shows the name of this item, and GetNewMonBall finds
; the code of the ball ItemUseBall threw. Reached from other banks by GetFarByte.
BallCodeItems::
	ASSERT BALL_CODE_POKE == 0 && BALL_CODE_GREAT == 1 && BALL_CODE_ULTRA == 2 && BALL_CODE_MASTER == 3 && BALL_CODE_SAFARI == 4
	db POKE_BALL, GREAT_BALL, ULTRA_BALL, MASTER_BALL, SAFARI_BALL
	ASSERT @ - BallCodeItems == NUM_BALL_CODES

; HOOK_EGG_BALL: the ball of an egg. a = byte 25 of the parent that gives the species (the female, or the one that
; is not a DITTO), as it is in its struct. Returns a = the egg's ball code: the parent's, except MASTER BALL (gen 7
; rule) and any code this game has no ball for (5-15 are the Johto codes of Batch 11, and a byte of another version
; may hold anything), which become BALL_CODE_POKE. Keeps every other register, like any hook, and carry is not
; defined. The caller writes the result into byte 25 of the egg after AddPartyMon / the box copy has run (InitMonGXBytes
; wrote 0 there). Called by InheritEggBall (CreateEgg, B9.6), and by B9.10.
GetEggBall:
	and BALL_MASK
	cp BALL_CODE_MASTER
	jr z, .poke
	cp NUM_BALL_CODES
	ret c
.poke
	xor a ; BALL_CODE_POKE
	ret
