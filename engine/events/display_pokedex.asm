_DisplayPokedex::
	ld hl, wStatusFlags5
	set BIT_NO_TEXT_DELAY, [hl]
	ld a, [wPokedexNumHi] ; GX 11.4 e: the species is a word, and the page clears its high byte
	push af
	predef ShowPokedexData
	pop af
	ld [wPokedexNumHi], a
	ld hl, wStatusFlags5
	res BIT_NO_TEXT_DELAY, [hl]
	call ReloadMapData
	ld c, 10
	call DelayFrames
	predef IndexToPokedex
	ld b, FLAG_SET
	ld hl, wPokedexSeen
	call DexFlagActionNum
	xor a
	ld [wPokedexNumHi], a ; (11.4 e: the number's high byte, left by IndexToPokedex)
	ld a, $1
	ld [wDoNotWaitForButtonPressAfterDisplayingText], a
	ret
