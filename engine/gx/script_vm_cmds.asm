; The script VM, Lot 12.3 (docs/script-vm.md "Lot 12.3"): the commands added to the 10.5c set that are about the script's own
; data: std scripts, scenes, variables, engine flags, items, money, coins, the time, text buffers. Included in the VM's
; section (engine/gx/script_vm.asm), after its table: plain calls, no bank switch. Same handler contract as the core:
; entered with the position just after the opcode, carry clear to go on, carry set to stop the slice.

; ---------------------------------------------------------------------------------------------- SRAM and the Johto block

; The Johto block of the save (save-v6-plan.md, offset 0 = format byte, 1-56 scene bytes, 57 Fly points, 85 daily flags) is
; 11.6's: its play copy is at GXJOHTO_PLAY in SRAM bank 1. Reads and writes open SRAM for the access and close it again
; (nothing in the overworld keeps it open).

; a = the byte at hl; hl in $a000-$bfff is the Johto block's SRAM bank 1, anything else is WRAM/ROM. Keeps bc, de, hl.
GXReadByte:
	push af
	ld a, h
	cp GXSRAM_START
	jr c, .plain
	cp GXSRAM_END
	jr nc, .plain
	pop af
	ld a, RAMG_SRAM_ENABLE
	ld [rRAMG], a
	ld a, 1
	ld [rRAMB], a
	ld a, [hl]
	push af
	xor a ; RAMG_SRAM_DISABLE
	ld [rRAMG], a
	pop af
	ret
.plain
	pop af
	ld a, [hl]
	ret

; [hl] = a (the same rule). Keeps bc, de, hl.
GXWriteByte:
	push af
	ld a, h
	cp GXSRAM_START
	jr c, .plain
	cp GXSRAM_END
	jr nc, .plain
	ld a, RAMG_SRAM_ENABLE
	ld [rRAMG], a
	ld a, 1
	ld [rRAMB], a
	pop af
	ld [hl], a
	push af
	xor a
	ld [rRAMG], a
	pop af
	ret
.plain
	pop af
	ld [hl], a
	ret

; a = an offset in the Johto block -> a = its byte (play copy)
GXJohtoRead:
	push hl
	ld l, a
	ld h, HIGH(GXJOHTO_PLAY)
	ld a, l
	add LOW(GXJOHTO_PLAY)
	ld l, a
	jr nc, .nc
	inc h
.nc
	call GXReadByte
	pop hl
	ret

; b = an offset in the Johto block, a = the value
GXJohtoWrite:
	push hl
	push af
	ld a, b
	ld l, a
	ld h, HIGH(GXJOHTO_PLAY)
	add LOW(GXJOHTO_PLAY)
	ld l, a
	jr nc, .nc
	inc h
.nc
	pop af
	call GXWriteByte
	pop hl
	ret

; ---------------------------------------------------------------------------------------------- std scripts

; jumpstd id: the script of the std table (engine/gx/std_scripts.asm), in its own bank
GXSJumpStd:
	call GXStdLookup
	jp GXScriptJumpFar

GXSCallStd:
	call GXStdLookup
	push af
	push de
	call GXScriptPush
	pop de
	pop hl ; h = the bank (the carry of the push is kept)
	ret c
	ld a, h
	ld [wGXScriptBank], a
	jp GXScriptSetPos

; reads the id; de = the address, a = the bank of the std script. An id past the table ends the script.
GXStdLookup:
	call GXScriptByte
	cp NUM_STD_SCRIPTS
	jp nc, .bad
	ld c, a
	add a
	add c
	ld c, a
	ld b, 0
	ld hl, GXStdScripts
	add hl, bc
	ld e, [hl]
	inc hl
	ld d, [hl]
	inc hl
	ld a, [hl]
	ret
.bad
	pop hl ; the handler's return address: the script stops here
	jp GXSEnd.stop

; a = bank, de = address: jump there without pushing a frame
GXScriptJumpFar:
	ld [wGXScriptBank], a
	jp GXScriptSetPos

; ---------------------------------------------------------------------------------------------- end of a callback, sdefer

; sdefer: the script runs when this one ends (Crystal: once the frame's events are done)
GXSSDefer:
	call GXScriptWord
	ld a, [wGXScriptBank]
	ld [wGXScriptDefer], a
	ld a, e
	ld [wGXScriptDefer + 1], a
	ld a, d
	ld [wGXScriptDefer + 2], a
	and a
	ret

; the outermost `end`: run the deferred script, if there is one (carry clear: the loop goes on with it; carry set: none)
GXScriptRunDeferred:
	ld a, [wGXScriptDefer]
	and a
	jr nz, .run
	scf
	ret
.run
	ld [wGXScriptBank], a
	ld a, [wGXScriptDefer + 1]
	ld [wGXScriptPos], a
	ld a, [wGXScriptDefer + 2]
	ld [wGXScriptPos + 1], a
	xor a
	ld [wGXScriptDefer], a
	ld [wGXScriptDepth], a
	ret ; (xor a left the carry clear)

; ---------------------------------------------------------------------------------------------- scenes

; The scene byte of the current map is cached in wGXScriptScene (set at every map setup, from the Johto block);
; wGXScriptSlot is its slot + 1, 0 for a map with no scene byte. setscene writes both.
GXSSetScene:
	call GXScriptByte
	ld [wGXScriptScene], a
	ld c, a
	ld a, [wGXScriptSlot]
	and a
	jr z, .done
	ld b, a ; the offset: 1 + slot, which is the slot + 1 that wGXScriptSlot holds
	ld a, c
	call GXJohtoWrite
	call GXSceneScriptUpdate
.done
	and a
	ret

; setmapscene slot, scene
GXSSetMapScene:
	call GXScriptByte
	ld b, a
	call GXScriptByte
	ld c, a
	ld a, b
	cp -1
	jr z, .done ; a map with no scene byte
	inc a ; the offset
	ld b, a
	ld hl, wGXScriptSlot
	cp [hl]
	jr nz, .store
	ld a, c
	ld [wGXScriptScene], a ; the current map: the cache too
	ld a, c
	call GXJohtoWrite
	call GXSceneScriptUpdate
	jr .done
.store
	ld a, c
	call GXJohtoWrite
.done
	and a
	ret

GXSCheckMapScene:
	call GXScriptByte
	cp -1
	jp z, GXScriptSetVar ; no scene byte: Crystal's $ff
	inc a
	call GXJohtoRead
	jp GXScriptSetVar

; ---------------------------------------------------------------------------------------------- random, memory, variables

GXSRandom: ; var = 0..n-1, uniform: the draws at or above the largest multiple of n are made again
	call GXScriptByte
	ld b, a
	and a
	jp z, GXScriptSetVar ; Crystal: random 0 leaves the var 0
	xor a
	sub b ; 256 - n
.mod
	cp b
	jr c, .got
	sub b
	jr .mod
.got ; a = 256 mod n
	ld c, a
	xor a
	sub c ; the limit of a fair draw (0 stands for 256)
	ld d, a
.draw
	call Random
	ld e, a
	ld a, d
	and a
	ld a, e
	jr z, .reduce
	cp d
	jr nc, .draw
.reduce
	cp b
	jr c, .done
	sub b
	jr .reduce
.done
	jp GXScriptSetVar

GXSReadMem:
	call GXScriptWord
	ld h, d
	ld l, e
	call GXReadByte
	jp GXScriptSetVar

GXSWriteMem:
	call GXScriptWord
	ld h, d
	ld l, e
	ld a, [wGXScriptVar]
	call GXWriteByte
	and a
	ret

GXSLoadMem:
	call GXScriptWord
	call GXScriptByte
	ld h, d
	ld l, e
	call GXWriteByte
	and a
	ret

; writevar: only VAR_BATTLETYPE does anything (the can-lose bit); the others are Crystal's phone and mobile variables
GXSWriteVar:
	call GXScriptByte
	cp VAR_BATTLETYPE
	jr nz, .done
	ld a, [wGXScriptVar]
	ld hl, wGXScriptFlags2
	res GXS2_CANLOSE, [hl]
	bit 0, a
	jr z, .done
	set GXS2_CANLOSE, [hl]
.done
	and a
	ret

; HOOK_GX_CANLOSE, OverworldLoop after any battle, in place of `callfar AnyPartyAlive` (Lot 16a, docs/johto-league.md): d = AnyPartyAlive's, but
; a battle started by a script as can-lose (loadvar VAR_BATTLETYPE, BATTLETYPE_CANLOSE) leaves d = 1, so a party that fainted is not a blackout:
; the script goes on with the result in its var (1 = lost). The flag is spent by the battle, won or lost: it never reaches the next one.
GXCanLoseHook:
	ld hl, wGXScriptFlags2
	bit GXS2_CANLOSE, [hl]
	res GXS2_CANLOSE, [hl]
	jr nz, .canLose
	farcall AnyPartyAlive
	ret
.canLose
	ld d, 1
	ret

; ---------------------------------------------------------------------------------------------- engine flags

; Reads a flag id. Out: hl = the byte, c = the mask, b = 0 a real flag, 1 parked (reads clear), 2 always set. An id past
; the table is parked.
GXEngineFlagLocate:
	call GXScriptWord
	ld a, d
	and a
	jr nz, .parked
	ld a, e
	cp NUM_ENGINE_FLAGS
	jr nc, .parked
	ld c, a
	ld b, 0
	ld l, a
	ld h, b
	add hl, hl
	add hl, bc ; 3 bytes an entry: past 255 for the later flags
	ld bc, JohtoEngineFlags
	add hl, bc
	ld a, [hli]
	ld e, a
	ld a, [hli]
	ld d, a
	ld c, [hl]
	ld h, d
	ld l, e
	ld a, h
	and a
	jr nz, .real
	ld a, l
	cp ENGINE_FLAG_SET + 1
	jr nc, .real
	ld b, 1 ; ENGINE_FLAG_PARKED
	and a
	ret z
	inc b ; ENGINE_FLAG_SET
	ret
.parked
	ld b, 1
	ret
.real
	ld b, 0
	ret

GXSCheckFlag:
	call GXEngineFlagLocate
	ld a, b
	dec a
	jr z, .clear
	dec a
	jr z, .set
	call GXReadByte
	and c
	jr z, .clear
.set
	ld a, 1
	jp GXScriptSetVar
.clear
	xor a
	jp GXScriptSetVar

GXSSetFlag:
	call GXEngineFlagLocate
	ld a, b
	and a
	jr nz, .done
	call GXReadByte
	or c
	call GXWriteByte
.done
	and a
	ret

GXSClearFlag:
	call GXEngineFlagLocate
	ld a, b
	and a
	jr nz, .done
	ld a, c
	cpl
	ld c, a
	call GXReadByte
	and c
	call GXWriteByte
.done
	and a
	ret

; ---------------------------------------------------------------------------------------------- time

; checktime mask: the var is 1 when the period (morning 1, day 2, night 4) is in the mask
GXSCheckTime:
	call GXScriptByte
	ld b, a
	ld a, [wTimeOfDay]
	inc a
	ld c, a
	xor a
	scf
.shift
	rla
	dec c
	jr nz, .shift ; a = 1 << period
	and b
	jr z, .no
	ld a, 1
	jp GXScriptSetVar
.no
	xor a
	jp GXScriptSetVar

; ---------------------------------------------------------------------------------------------- items

GXSTakeItem: ; item, quantity: the var is 1 when they were taken (the bag had them)
	call GXScriptByte
	ld [wCurItem], a
	ld b, a
	call GXScriptByte
	ld [wItemQuantity], a
	ld c, a
; the bag must hold the quantity: count the item's slot
	ld hl, wBagItems
	ld d, 0
.find
	ld a, [hli]
	cp -1
	jr z, .none
	cp b
	jr z, .found
	inc hl
	inc d
	jr .find
.found
	ld a, [hl]
	cp c
	jr c, .none ; fewer than asked
	ld a, d
	ld [wWhichPokemon], a
	ld hl, wNumBagItems
	call RemoveItemFromInventory
	ld a, 1
	jp GXScriptSetVar
.none
	xor a
	jp GXScriptSetVar

; ---------------------------------------------------------------------------------------------- money and coins

; the account byte: YOUR_MONEY is the wallet, anything else (Mom's money) does not exist. Then 3 bytes of BCD to hMoney.
GXScriptReadMoney:
	call GXScriptByte
	ld b, a
	ld hl, hMoney
	call GXScriptByte
	ld [hli], a
	call GXScriptByte
	ld [hli], a
	call GXScriptByte
	ld [hl], a
	ld a, b ; YOUR_MONEY: z
	and a
	ret

GXSGiveMoney:
	call GXScriptReadMoney
	jr nz, .done
	ld de, wPlayerMoney + 2
	ld hl, hMoney + 2
	ld c, 3
	predef AddBCDPredef ; (AddBCD itself is in another bank)
.done
	and a
	ret

GXSTakeMoney:
	call GXScriptReadMoney
	jr nz, .done
	ld de, wPlayerMoney + 2
	ld hl, hMoney + 2
	ld c, 3
	predef SubBCDPredef ; below zero it leaves 0
.done
	and a
	ret

GXSCheckMoney: ; 0 = more than the amount, 1 = exactly, 2 = less
	call GXScriptReadMoney
	ld de, wPlayerMoney
	jr z, .compare
	ld de, GXNoMoney ; Mom's money: nothing
.compare
	ld hl, hMoney
	ld c, 3
	call StringCmp
	jr z, .exact
	jr c, .less
	xor a
	jp GXScriptSetVar
.exact
	ld a, 1
	jp GXScriptSetVar
.less
	ld a, 2
	jp GXScriptSetVar

GXNoMoney:
	db 0, 0, 0

; coins: 2 bytes of BCD
GXScriptReadCoins:
	ld hl, hCoins
	call GXScriptByte
	ld [hli], a
	call GXScriptByte
	ld [hl], a
	ret

GXSGiveCoins:
	call GXScriptReadCoins
	ld de, wPlayerCoins + 1
	ld hl, hCoins + 1
	ld c, 2
	predef AddBCDPredef ; (AddBCD itself is in another bank)
	and a
	ret

GXSTakeCoins:
	call GXScriptReadCoins
	ld de, wPlayerCoins + 1
	ld hl, hCoins + 1
	ld c, 2
	predef SubBCDPredef
	and a
	ret

GXSCheckCoins:
	call GXScriptReadCoins
	ld de, wPlayerCoins
	ld hl, hCoins
	ld c, 2
	call StringCmp
	jr z, .exact
	jr c, .less
	xor a
	jp GXScriptSetVar
.exact
	ld a, 1
	jp GXScriptSetVar
.less
	ld a, 2
	jp GXScriptSetVar

; ---------------------------------------------------------------------------------------------- text buffers

; a = a buffer number (Crystal's STRING_BUFFER_1..5, 0..4) -> de = its address. GX has two free buffers: wStringBuffer for
; the even numbers, wBuffer + 1 (29 bytes) for the odd ones (texts name them wStringBuffer1..5 through constants/gx_script_constants.asm)
GXScriptBufferAddress:
	ld de, wStringBuffer
	bit 0, a
	ret z
	ld de, wBuffer + 1 ; not wBuffer: FarCopyData keeps its bank in byte 0, and `disappear` runs one between an item ball's name and its text
	ret

; getnum buf: the var as decimal digits, no leading zeros
GXSGetNum:
	call GXScriptByte
	call GXScriptBufferAddress
	ld a, [wGXScriptVar]
	ld b, 0 ; hundreds, then tens
	ld c, 100
	call .digit
	ld c, 10
	call .digit
	add '0'
	ld [de], a
	inc de
	ld a, '@'
	ld [de], a
	and a
	ret
.digit ; a / c: the digit is written unless it is a leading zero (b says whether a digit was written already)
	ld h, 0
.sub
	cp c
	jr c, .out
	sub c
	inc h
	jr .sub
.out
	push af
	ld a, h
	or b
	jr z, .skip
	ld b, 1
	ld a, h
	add '0'
	ld [de], a
	inc de
.skip
	pop af
	ret

; copies the name at hl (wNameBuffer, wTrainerName ...) into the buffer a
GXScriptNameToBuffer:
	call GXScriptBufferAddress
	ld bc, ITEM_NAME_LENGTH ; the longest name any caller copies is an item's (13 letters): NAME_LENGTH cut "SUPER POTION" (12.0 review M7)
	call CopyData
	ret

; getmonname buf, species (word: low, high)
GXSGetMonName:
	call GXScriptWord
	ld a, e
	ld [wNamedObjectIndex], a ; species-lo ok (the low byte: the high one is stored next)
	ld a, d
	ld [wNamedObjectIndexHi], a
	call GXScriptByte
	push af
	call GetMonName
	pop af
	ld hl, wNameBuffer
	call GXScriptNameToBuffer
	and a
	ret

GXSGetItemName: ; item, buf (a machine: ITEM_MACHINE, its number, buf: Lot 15d)
	call GXScriptByte
	ld [wNamedObjectIndex], a ; species-lo ok (an item id)
	cp ITEM_MACHINE
	jr nz, .named
	call GXScriptByte
	ld [wMachineNum], a
.named
	call GXScriptByte
	push af
	call GetItemName
	pop af
	ld hl, wNameBuffer
	call GXScriptNameToBuffer
	and a
	ret

GXSGetTrainerName: ; class, number, buf
	call GXScriptByte
	push af
	call GXScriptByte
	call GXScriptByte
	ld b, a
	pop af
	ld [wTrainerClass], a
	push bc
	call GetTrainerName
	pop bc
	ld a, b
	ld hl, wTrainerName
	call GXScriptNameToBuffer
	and a
	ret

; getstring buf, text: the string at the pointer (script bank), up to its '@'
GXSGetString:
	call GXScriptWord
	call GXScriptByte
	push de
	call GXScriptBufferAddress
	pop hl
	ld b, ITEM_NAME_LENGTH - 1 ; 13 letters: NAME_LENGTH - 1 cut "CARTE JOHTO" to "CARTE JOHT" (12.1 review I1)
.copy
	call GXScriptFarRead
	inc hl
	ld [de], a
	inc de
	cp '@'
	jr z, .done
	dec b
	jr nz, .copy
	ld a, '@'
	ld [de], a
.done
	and a
	ret

; itemnotify: after a giveitem (var 1) the text "X put in the bag", else the bag is full
GXSItemNotify:
	ld a, [wGXScriptVar]
	and a
	jr z, GXSPocketIsFull
	ld de, GXPutItemInBagText
	ld a, BANK(GXPutItemInBagText)
	jp GXScriptPrint

GXSPocketIsFull:
	ld de, GXBagIsFullText
	ld a, BANK(GXBagIsFullText)
	jp GXScriptPrint

GXPutItemInBagText:
	text "<PLAYER> met"
	line "@"
	text_ram wStringBuffer
	text_start
	cont "dans le SAC."
	prompt

GXBagIsFullText:
	text "Le SAC est plein."
	prompt

; ---------------------------------------------------------------------------------------------- specials (table in script_vm.asm)

; The nurse's heal point: Kanto's SetLastBlackoutMap, which stores the point with its region since 12.1. Lot 14a: a Johto nurse
; sets a Johto point (wLastMap is the town of the Pokemon Center); until then a Kanto champion's blackout lands in Kanto.
GXSpecialSetBlackoutPoint:
	farjp SetLastBlackoutMap

GXSpecialFadeOutMusic:
	ld a, 4
	ld [wMusicFade], a
	xor a
	ld [wMusicFadeID], a
.wait
	ld a, [wMusicFade]
	and a
	jr nz, .wait
	ret

GXSpecialPlaceMoney:
	ld a, MONEY_BOX
	ld [wTextBoxID], a
	jp DisplayTextBoxID

GXSpecialPlayCurMonCry:
	ld a, [wCurPartySpeciesHi]
	ld [wCurSpeciesHi], a
	ld a, [wCurPartySpecies]
	jp PlayCry
