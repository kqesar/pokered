; Returns nz when the modern battle rules apply (Options > BATTLE RULES: MODERN):
; special split, per-move physical/special split and the Gen 3+ status, critical
; hit, accuracy and catch rules (see docs/battle-rules.md). Always Gen 1 in link
; battles, so both Game Boys compute the same results. Only changes a and flags.
ModernRulesActive::
	ld a, [wLinkState]
	cp LINK_STATE_BATTLING
	jr z, .gen1
	ld a, [wOptions2]
	cpl
	and 1 << BIT_GEN1_BATTLE_RULES
	ret
.gen1
	xor a
	ret
