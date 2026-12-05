SECTION "NULL", ROM0
NULL::

INCLUDE "home/header.asm"


SECTION "High Home", ROM0

INCLUDE "home/lcd.asm"
INCLUDE "home/clear_sprites.asm"
INCLUDE "home/copy.asm"


SECTION "ColorizationHome", ROM0

InitializeColor:
	cp $11
	jr nz, .IsNotGBC
; GX (docs/ezflash-goomba.md): Goomba Color starts with C = $13 and DE = $00D8, a real CGB with C = 0 and DE = $FF56.
; jpfar (Bankswitch) clobbers b and c, so C is checked here and a C other than $13 spoils D for InitGbcMode's check.
	ld a, c
	cp $13
	jr z, .maybeGoomba
	ld d, $ff
.maybeGoomba
	call _InitGbcMode
	jp _Start

.IsNotGBC
	jpfar RunDmgError


; Indirect function callers for color code

_InitGbcMode:
	jpfar InitGbcMode


; Called once for each sprite. This needs to preserve variables, so it can't use
; BankSwitch.
_ColorOverworldSprite::
	ldh [hColorHackTmp], a ; Need to preserve value of 'a'

	ldh a, [hLoadedROMBank]
	push af

	ld a, BANK(ColorOverworldSprite)
	call SetRomBank

	ldh a, [hColorHackTmp]
	call ColorOverworldSprite

	ldh [hColorHackTmp], a
	pop af
	call SetRomBank
	ldh a, [hColorHackTmp]
	ret


; Soft reset code (clears memory then goes to normal code)
SoftReset::
	CALL_INDIRECT ClearGbcMemory
	jp SoftReset_orig


SECTION "Home", ROM0

INCLUDE "home/start.asm"
INCLUDE "home/joypad.asm"

INCLUDE "home/overworld.asm"
INCLUDE "home/pokemon.asm"
INCLUDE "home/species16.asm"
INCLUDE "home/print_bcd.asm"
INCLUDE "home/pics.asm"

INCLUDE "data/tilesets/collision_tile_ids.asm"

INCLUDE "home/copy2.asm"
INCLUDE "home/text.asm"
INCLUDE "home/vcopy.asm"
INCLUDE "home/init.asm"
INCLUDE "home/vblank.asm"
INCLUDE "home/fade.asm"
INCLUDE "home/serial.asm"
INCLUDE "home/timer.asm"
INCLUDE "home/audio.asm"
INCLUDE "home/update_sprites.asm"

INCLUDE "data/items/marts.asm"

INCLUDE "home/overworld_text.asm"
INCLUDE "home/uncompress.asm"
INCLUDE "home/reset_player_sprite.asm"
;INCLUDE "home/fade_audio.asm"
INCLUDE "home/text_script.asm"
INCLUDE "home/start_menu.asm"
INCLUDE "home/count_set_bits.asm"
INCLUDE "home/inventory.asm"
INCLUDE "home/list_menu.asm"
INCLUDE "home/names.asm"
INCLUDE "home/reload_tiles.asm"
INCLUDE "home/item.asm"
INCLUDE "home/textbox.asm"
INCLUDE "home/npc_movement.asm"
INCLUDE "home/trainers.asm"
INCLUDE "home/map_objects.asm"
INCLUDE "home/trainers2.asm"
INCLUDE "home/money.asm"
INCLUDE "home/bankswitch.asm"
INCLUDE "home/battle_rules.asm"
INCLUDE "home/game_settings.asm"
INCLUDE "home/yes_no.asm"
INCLUDE "home/pathfinding.asm"
INCLUDE "home/load_font.asm"
INCLUDE "home/tilemap.asm"
INCLUDE "home/delay.asm"
INCLUDE "home/names2.asm"
INCLUDE "home/item_price.asm"
INCLUDE "home/copy_string.asm"
INCLUDE "home/joypad2.asm"
INCLUDE "home/math.asm"
INCLUDE "home/print_text.asm"
INCLUDE "home/move_mon.asm"
INCLUDE "home/array.asm"
INCLUDE "home/compare.asm"
INCLUDE "home/oam.asm"
INCLUDE "home/window.asm"
INCLUDE "home/print_num.asm"
INCLUDE "home/array2.asm"
INCLUDE "home/palettes.asm"
INCLUDE "home/reload_sprites.asm"
INCLUDE "home/give.asm"
INCLUDE "home/random.asm"
INCLUDE "home/predef.asm"
INCLUDE "home/hidden_events.asm"
INCLUDE "home/predef_text.asm"


; Note: this saves rWBK before calling an interrupt. It would also make sense to save
; rVBK. However, doing that would break the code that fixes the ss anne's palettes on
; departure. Instead, just be careful not to set the vram bank to 1 while interrupts are
; enabled...? (Or better yet do the ss anne fix properly...)
InterruptWrapper:
	push af
	push bc
	push de
	ldh a, [rWBK]
	ld b, a

	ldh a, [hLoadedROMBank]
	ld c, a

	; Change ROM bank if an interrupt occurred in the middle of DelayFrameHook
	ldh a, [hDelayFrameHookBank]
	and a
	jr z, .notInDelayFrame
	; Change rom bank
	dec a
	call SetRomBank
.notInDelayFrame

	xor a
	ldh [rWBK], a
	ld de, .ret
	push de
	jp hl
.ret
	ld a, b
	ldh [rWBK], a
	ld a, c
	call SetRomBank
	pop de
	pop bc
	pop af
	pop hl
	reti

; Whenever DelayFrame is called, update the sprites.
; This is done here instead of at vblank to prevent sprite wobbliness when scrolling.
; In some situations, DelayFrame is not called every frame, and this could be problematic.
; But I think when sprites are being animated or moved around, it is always called.
DelayFrameHook:
	; The flag DelayFrame waits on is set FIRST (as pokered does before its halt): set at the end, it lost a VBlank that
	; arrived while PrepareOAMData ran (the handler cleared a flag that was not yet set, and DelayFrame then slept a whole
	; extra frame: a 60 fps lag frame whenever the loop's work ended within one hook's length of the VBlank).
	ld a, 1
	ldh [hVBlankOccurred], a
	push bc
	push de
	push hl

	ldh a, [rWBK]
	ld b, a
	xor a
	ldh [rWBK], a
	push bc ; Save wram bank

	; Save the current rom bank to a variable. This is important because the game does
	; not expect the "DelayFrame" function to change the rom bank. If an interrupt
	; occurs in the middle of this hook, the interrupt wrapper will know to restore
	; the rom bank.
	; An alternative solution would be to use "di/ei", but that was the cause of
	; graphical corruption in the pokemart when getting oak's parcel.
	ldh a, [hLoadedROMBank]
	inc a
	ldh [hDelayFrameHookBank], a

	; Calling "PrepareOAMData" here instead of at vblank to prevent sprite wobbliness
	CALL_INDIRECT PrepareOAMData
	jr z, .spritesDrawn

	CALL_INDIRECT ColorNonOverworldSprites
.spritesDrawn

	; Clear hDelayFrameHookBank. (No need to reload the bank; that's done
	; automatically by CALL_INDIRECT.)
	xor a
	ldh [hDelayFrameHookBank], a

	pop af
	ldh [rWBK], a ; Restore wram bank

	pop hl
	pop de
	pop bc
	ret


; GX: outside the Home section (full); rgblink puts it in a ROM0 gap
SECTION "Overworld FPS", ROM0

INCLUDE "home/overworld_fps.asm"


; GX: follower Pokémon icon copy (outside the full Home section)
SECTION "Follower ROM0", ROM0

INCLUDE "home/follower.asm"


; GX: egg test (B6.4)
SECTION "Egg ROM0", ROM0

INCLUDE "home/egg.asm"


; GX 11.4 e: the Pokédex flags of a 16-bit number (outside the full Home section)
SECTION "Dex Flags ROM0", ROM0

INCLUDE "home/dex_flags.asm"


; GX: the hook dispatcher of rst $30 (B9.1, docs/hooks.md)
SECTION "GX Hook Dispatch", ROM0

INCLUDE "home/gx_hook.asm"


; GX 10.5b: the passable-tile lists of region 1's tilesets, from the converter: the engine reads them with plain loads, so they
; sit in ROM0 (the class tables of the same files stay out). Debug ROM only (docs/regions.md).
SECTION "Region 1 ROM0", ROM0

DEF NO_COLL_CLASS EQU 1
INCLUDE "gfx/tilesets/johto/johto_newbark_coll.asm"
INCLUDE "gfx/tilesets/johto/lab_elm_coll.asm"
INCLUDE "gfx/tilesets/johto/house_players_1f_coll.asm"
INCLUDE "gfx/tilesets/johto/room_players_2f_coll.asm"
PURGE NO_COLL_CLASS

; GX 12.2b / 14s: the field-move tick of OverworldLoop (HOOK_J_FIELD_TICK, engine/overworld/johto_field.asm) runs only on a map that needs it:
; one with ice, or while the Waterfall climb is on (wJohtoTickNeeded, set at every map load and by the climb). A hook call costs
; about 1,000 T-cycles and the 60 fps walk of a Johto route has no frame to spare for it; this test costs about 50. Keeps nothing.
JohtoFieldTickSite::
	ld a, [wJohtoTickNeeded]
	and a
	ret z
	gxhook HOOK_J_FIELD_TICK
	ret

; GX 14s: copy c bytes (1-255) from a:hl (ROM) to de in VRAM bank b (0 or 1), screen on or off: each byte is written when the PPU
; leaves VRAM open (HBlank, VBlank), as FarCopyToVRAMBank1 does for the follower (home/follower.asm). Interrupts are off meanwhile,
; except for one instruction every 16 bytes (the interrupt wrapper does not save rVBK). Out: hl, de past the copied bytes. Keeps b. Used by the Johto sprite loader.
Region1VRAMCopy::
	ldh [hROMBankTemp], a
	ldh a, [hLoadedROMBank]
	push af
	ldh a, [hROMBankTemp]
	call SetRomBank
	di
	ld a, b
	ldh [rVBK], a
.loop
	ldh a, [rSTAT]
	and STAT_BUSY ; OAM scan or drawing
	jr nz, .loop
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr z, .done
	ld a, c
	and $0f
	jr nz, .loop
	; every 16 bytes a pending interrupt gets in (a VBlank must not wait for a whole 192-byte copy and run in the visible frame:
	; its OAM DMA and animated tiles need VRAM open); the wrapper does not save rVBK, so bank 0 for the moment
	xor a
	ldh [rVBK], a
	ei
	nop
	di
	ld a, b
	ldh [rVBK], a
	jr .loop
.done
	xor a
	ldh [rVBK], a
	ei
	pop af
	jp SetRomBank


; 11.5: the 9-bit move helpers (the "Home" window below $1665 is full: this section floats in the free tail of ROM0)
SECTION "Moves16 ROM0", ROM0

INCLUDE "home/moves16.asm"


; Lot 15d: the machine names and the HM test (the "Home" window below $1665 is full too: floating, like the 9-bit move helpers)
SECTION "Machines ROM0", ROM0

GetMachineName::
	gxhook HOOK_HOME_MACHINE_NAME
	ret

; sets carry if the machine is an HM, clears carry if it is a TM
; Input: a = machine number (1-NUM_MACHINES)
IsMachineHM::
	cp NUM_TMS + 1
	jr c, .notHM ; TM01-TM50
	cp NUM_TM_HM + 1
	ret c ; HM01-HM05 (carry)
	cp NUM_TM_HM + NUM_TMS_2 + 1
	jr c, .notHM ; TM51-TM83
	scf ; HM06-HM07
	ret
.notHM
	and a
	ret

; the machine of a list entry: wCurItem = the entry, a machine number -> the typed form (ITEM_MACHINE, wMachineNum)
ListEntryToMachine:
	ld a, [wCurItem]
	ld [wMachineNum], a
	ld a, ITEM_MACHINE
	ld [wCurItem], a
	ret

; GiveItem of a machine: c = its number -> wMachineNum, the quantity is 1
GiveMachineArg:
	ld a, c
	ld [wMachineNum], a
	ld c, 1
	ret

; LoadMapHeader, a machine ball: hl = the object data after the marker, bc = the sprite's offset in wMapSpriteExtraData -> its number
; is byte 1 of the entry (byte 0 is ITEM_MACHINE), hl moves past it
LoadMachineBallNumber:
	ld a, [hli]
	push hl
	ld hl, wMapSpriteExtraData + 1
	add hl, bc
	ld [hl], a
	pop hl
	ret
