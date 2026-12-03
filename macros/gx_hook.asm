; GX hooks (Batch 9, docs/hooks.md)

DEF GX_HOOK_RST EQU $30 ; the vector of home/header.asm "rst30"

; A hook site, 2 bytes in any bank: runs the routine of hook id \1 (constants/gx_hook_constants.asm)
; with a, f, bc, de and hl as they are here, and comes back with the caller's ROM bank mapped and
; the hook's a, f, bc, de and hl. Never use it where hLoadedROMBank is not the mapped bank.
MACRO gxhook
	rst GX_HOOK_RST
	db \1
	; link-time check, 0 bytes: the id has a hook_target entry (a missing or misplaced line fails the build)
	ASSERT GXHookEntry_\1 == GXHookTable + 3 * (\1), "gxhook \1: no hook_target line at its id"
ENDM

; One entry of GXHookTable (engine/gx/hooks.asm): \1 = the hook id, \2 = its routine. The entries
; are in id order; the ids skipped between two entries point to GXHookNone. The label
; GXHookEntry_<id> marks the entry for the link-time assert of gxhook.
MACRO hook_target
	ASSERT 3 * (\1) >= @ - GXHookTable, "hook_target \1: the table is in id order"
	REPT (3 * (\1) - (@ - GXHookTable)) / 3
		db BANK(GXHookNone)
		dw GXHookNone
	ENDR
GXHookEntry_\1::
	db BANK(\2)
	dw \2
ENDM
