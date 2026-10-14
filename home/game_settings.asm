; New Game settings, see docs/difficulty.md.

; Returns nz if HARD mode is on (only changes a and flags). Saves made before the
; setting existed hold $ff: NORMAL.
IsHardMode::
	ld a, [wGameSettings]
	inc a
	ret z
	dec a
	and 1 << BIT_HARD_MODE
	ret
