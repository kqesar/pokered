; Pokédex flags of a 16-bit Pokédex number (GX 11.4 e, docs/species16.md "11.4 (e)"): the code moved to ROMX by P2 (docs/home-budget.md,
; engine/gx/home_dex_flags.asm); each entry point keeps its name here as a 3-byte stub (`rst $30`, the hook id, `ret`) that keeps a, f, bc, de, hl.
; None is called from an interrupt, with a WRAM bank other than 1 mapped, or with a pointer into the caller's ROM bank (hl is a WRAM flag array,
; a screen address or a count; de a number or a count).

DexFlagActionNum::
	gxhook HOOK_HOME_DEX_FLAG_NUM
	ret

DexFlagAction::
	gxhook HOOK_HOME_DEX_FLAG_ACTION
	ret

CountDexFlags::
	gxhook HOOK_HOME_DEX_COUNT
	ret

CountDexOwnedSat::
	gxhook HOOK_HOME_DEX_OWNED_SAT
	ret

PrintDexNum::
	gxhook HOOK_HOME_DEX_PRINT_NUM
	ret

PrintDexCount::
	gxhook HOOK_HOME_DEX_PRINT_COUNT
	ret
