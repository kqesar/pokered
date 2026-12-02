; Natures and EVs (Batch 7, step B7.3, docs/natures.md): the nature of a new Pokémon, the EV gain
; of a battle and of a vitamin, and the save version 4 migration. One bank: the routines call each
; other (and CeilSqrt16, which returns in a) without a bank switch; the other banks reach the
; entry points with callfar, which clobbers a, b, c, hl and flags (it keeps de), so the entry
; points take their values in de / wram and give theirs in wram, de or the flags.

; ceil(sqrt(x)) of a 16-bit number, by successive approximation (8 rounds, one Multiply each).
; hl: x
; Returns a = ceil(sqrt(x)): 0 for 0, 255 for every x above 255 * 255 = 65025 (the caller caps
; the result at 252 anyway: the stat exp to EV conversion of Batch 7).
; Keeps bc, de and hl. Clobbers hMultiplicand, hMultiplier and hProduct.
CeilSqrt16::
	push bc
	push de
	push hl
	ld d, h
	ld e, l
	ld a, h
	or l
	jr z, .done ; 0: a = 0
	ld b, 0 ; the largest r found so far with r * r < x
	ld c, %10000000 ; the bit tried now
.loop
	ld a, b
	or c ; t = r | bit
	ldh [hMultiplicand + 2], a
	ldh [hMultiplier], a
	xor a
	ldh [hMultiplicand], a
	ldh [hMultiplicand + 1], a
	call Multiply ; t * t
	ldh a, [hProduct + 3]
	sub e
	ldh a, [hProduct + 2]
	sbc d ; carry if t * t < x
	jr nc, .skip
	ld a, b
	or c
	ld b, a
.skip
	srl c
	jr nz, .loop
	ld a, b
	inc a ; ceil(sqrt(x)) = r + 1 (r = 255 stays 255)
	jr nz, .done
	dec a
.done
	pop hl
	pop de
	pop bc
	ret

; ---------------------------------------------------------------- hashes and draws

; x ^= x << 7; x ^= x >> 9; x ^= x << 8 (16-bit, a bijection). In and out: hl. Clobbers de, a.
Xorshift16:
	ld d, h
	ld e, l
REPT 7
	add hl, hl
ENDR
	ld a, h
	xor d
	ld h, a
	ld a, l
	xor e
	ld l, a ; x ^= x << 7
	ld a, h
	srl a ; (x >> 9) is h >> 1 in the low byte
	xor l
	ld l, a ; x ^= x >> 9
	ld a, h
	xor l
	ld h, a ; x ^= x << 8: the low byte joins the high one
	ret

; a = hl mod 25 (256 = 6 mod 25: no division). Keeps bc, de, hl.
Mod25:
	push bc
	ld a, h
	call .reduce ; h mod 25
	ld b, a
	add a
	add b
	add a ; 6 * (h mod 25), 144 at most
	ld b, a
	ld a, l
	call .reduce
	add b ; 168 at most
	call .reduce
	pop bc
	ret
.reduce
	cp 25
	ret c
	sub 25
	jr .reduce

; a = a nature drawn uniformly (0-24): a byte at or above 250 is drawn again, since a plain
; "mod 25" of a byte favours the natures 0-5. Keeps bc, de, hl.
RandomNature:
	call Random
	cp 250
	jr nc, RandomNature
	jr Mod25.reduce ; a < 250: 0-24 after the subtractions (the same loop as Mod25)

; a = the nature that the Pokémon at hl (a box struct) gets when an old save is converted, and when
; a Red / Blue / Yellow Pokémon is received over the cable: Xorshift16 of its DVs XOR its OT ID
; with the bytes swapped, mod 25. Both never change in a Pokémon's life. Keeps bc, de, hl.
DerivedNature::
	push hl
	push de
	push bc
	push hl
	ld de, MON_DVS
	add hl, de
	ld a, [hli]
	ld b, a ; b = DVs high byte (Attack, Defense)
	ld c, [hl] ; c = low byte (Speed, Special)
	pop hl
	ld de, MON_OTID
	add hl, de
	ld a, [hli] ; OT ID high byte
	xor c
	ld e, a ; the low byte of the hash input: DVs low byte XOR OT ID high byte
	ld a, [hl] ; OT ID low byte
	xor b
	ld h, a
	ld l, e
	call Xorshift16
	call Mod25
	pop bc
	pop de
	pop hl
	ret

; a = the nature of the trainer Pokémon being added by _AddPartyMon (its slot is hNewPartyLength - 1); keeps de:
; Xorshift16 of ((class << 8) | trainer no) XOR ((species << 8) | slot * 37), mod 25. The same team
; has the same natures at every rematch; no state is stored.
TrainerNatureHash:
	push de ; (Xorshift16 clobbers it, and the caller writes the nature at de)
	ldh a, [hNewPartyLength]
	ld b, a
	xor a
.slotTimes37
	dec b
	jr z, .gotSlot
	add 37
	jr .slotTimes37
.gotSlot ; a = slot * 37
	ld hl, wTrainerNo
	xor [hl]
	ld l, a
	ld a, [wCurOpponent]
	sub OPP_ID_OFFSET ; the trainer class
	ld h, a
	ld a, [wCurPartySpecies]
	xor h
	ld h, a
	call Xorshift16
	call Mod25
	pop de
	ret

; The hand-picked nature of the trainer Pokémon being added (data/trainers/boss_natures.asm): the record
; of the opponent's class and trainer number, entry (hNewPartyLength - 1), the party slot. Keeps de.
; Returns carry set and a = the nature when the party is in the table; carry clear otherwise.
FindBossNature:
	ld a, [wCurOpponent]
	sub OPP_ID_OFFSET
	ld b, a ; the trainer class
	ld a, [wTrainerNo]
	ld c, a
	ld hl, BossNatures
.loop
	ld a, [hl]
	and a
	ret z ; the end of the table: no carry
	cp b
	jr nz, .next
	inc hl
	ld a, [hld]
	cp c
	jr z, .found
.next
	ld a, BOSS_NATURE_RECORD_SIZE
	add l
	ld l, a
	jr nc, .loop
	inc h
	jr .loop
.found
	ldh a, [hNewPartyLength]
	dec a ; the slot
	add 2 ; after the class and the trainer number
	add l
	ld l, a
	jr nc, .read
	inc h
.read
	ld a, [hl]
	scf
	ret

; ---------------------------------------------------------------- the nature of a new Pokémon

; _AddPartyMon: de = the nature byte of the new struct. Writes the nature (with the v4 marker) and the
; 3 reserved bytes after it; de is kept. The nature is
; - a trainer's Pokémon (wMonDataLocation low nibble set): the hand-picked nature of a boss (BossNatures),
;   else the hash of the trainer and the slot;
; - a caught Pokémon (wIsInBattle): the one it was fought with, wEnemyMonNature;
; - any other (gift, starter, trade, egg, fossil): drawn at random.
WriteNewMonNature::
	ld a, [wMonDataLocation]
	and %1111
	jr nz, .trainer
	ld a, [wIsInBattle]
	and a
	jr nz, WriteEnemyMonNature
	call RandomNature
	jr WriteNatureByte
.trainer
	call FindBossNature
	jr c, WriteNatureByte
	call TrainerNatureHash
	jr WriteNatureByte

; SendNewMonToBox: de = the nature byte of the new box struct; writes wEnemyMonNature (a caught or
; a gift Pokémon) and the 3 reserved bytes. de is kept.
WriteEnemyMonNature::
	ld a, [wEnemyMonNature]
	; fallthrough

; a = a nature (0-24), or a nature byte: written with the marker. A value that is not a nature
; (wEnemyMonNature sits in a union that a gift outside a battle shares with overworld data) becomes
; nature 0 rather than a byte the v4 test could not recognise.
WriteNatureByte:
	and NATURE_MASK
	cp NUM_NATURES
	jr c, .valid
	xor a
.valid
	or 1 << BIT_NATURE_V4
	ld [de], a
	push de
	xor a
	inc de
	ld [de], a
	inc de
	ld [de], a
	inc de
	ld [de], a
	pop de
	ret

; LoadEnemyMonData, the enemy mon is not transformed: wEnemyMonDVs and wEnemyMonNature.
; - trainer: the fixed trainer DVs and the nature stored in its party data (written by _AddPartyMon);
; - wild: the DVs of RollWildMonDVs (alpha, Shiny Charm) and a random nature. A gift outside a battle
;   (_GivePokemon, party full) takes this path too.
PickEnemyMonDVsAndNature::
	ld a, [wIsInBattle]
	cp TRAINER_BATTLE
	jr nz, .wild
	ld a, ATKDEFDV_TRAINER
	ld [wEnemyMonDVs], a
	ld a, SPDSPCDV_TRAINER
	ld [wEnemyMonDVs + 1], a
	ld a, [wWhichPokemon]
	ld hl, wEnemyMon1Nature
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	ld a, [hl]
	ld [wEnemyMonNature], a
	ret
.wild
	callfar RollWildMonDVs
	call RandomNature
	or 1 << BIT_NATURE_V4
	ld [wEnemyMonNature], a
	ret

; ---------------------------------------------------------------- EVs

; hl = the 6 EVs of a Pokémon. c = the points left before the 510 total: 510 - the sum of the EVs,
; at most 255, 0 for a Pokémon at or above 510 (a converted old save can hold 1 512). Keeps hl, de.
; Clobbers a, b.
EVRoom:
	push hl
	ld bc, 0
	ld a, NUM_EVS
.sum
	push af
	ld a, [hli]
	add c
	ld c, a
	jr nc, .next
	inc b
.next
	pop af
	dec a
	jr nz, .sum
	pop hl
	ld a, LOW(MAX_TOTAL_EVS)
	sub c
	ld c, a
	ld a, HIGH(MAX_TOTAL_EVS)
	sbc b
	jr c, .none ; above 510
	ret z ; room in c (the sum was 255 or more)
	ld c, 255 ; (the sum was below 255: at least 255 left)
	ret
.none
	ld c, 0
	ret

; de = one EV, a = the points wanted, c = the room left in the 510 total. Adds
; min(wanted, 252 - EV, room), returns it in a, and takes it off c. Keeps de. Clobbers b.
AddEV:
	cp c
	jr c, .wantedFits
	ld a, c ; (the room is the limit)
.wantedFits
	ld b, a
	ld a, [de]
	cp MAX_EV
	jr c, .below
	xor a ; the stat is full (an old save above 252 never reaches here)
	ret
.below
	cpl
	inc a
	add MAX_EV ; 252 - EV: 1-252
	cp b
	jr c, .gain ; less than wanted: the stat is the limit
	ld a, b
.gain
	ld b, a
	ld a, [de]
	add b
	ld [de], a
	ld a, c
	sub b
	ld c, a ; the room left
	ld a, b
	ret

; GainExperience: the defeated Pokémon (wEnemyMonSpecies2: the species before a Transform) gives its
; EV yield to the party mon whose EVs start at de (struct + MON_EVS). Full yield for every Pokémon
; that gains experience, the EXP. SHARE recipients included (GainExperience runs once more for
; them); in the order HP, Atk, Def, Spe, SpA, SpD, capped at 252 per stat and 510 in total.
; The EXP. ALL item (the MULTI EXP. option off) runs GainExperience twice, the second time for the whole
; party: a mon that fought (wExpAllFighters, saved by GiveExpForEnemyMon) already got the yield in the first
; pass, so it gets nothing in the second (wBoostExpByExpAll is set only there): every mon gets it once.
; Returns de = struct + MON_DVS - 1, where the rest of GainExperience expects it.
GainEVs::
	push de
	ld a, [wBoostExpByExpAll]
	and a
	jr z, .gain
	ld a, [wWhichPokemon]
	ld c, a
	ld a, [wExpAllFighters]
	inc c
.findFlag
	rrca
	dec c
	jr nz, .findFlag
	jr c, .done ; it fought: the first pass gave the yield
.gain
	ld h, d
	ld l, e
	call EVRoom
	ld a, c
	and a
	jr z, .done ; at 510 or more
	push bc
	push de
	ld a, [wPokedexNum]
	push af
	ld a, [wEnemyMonSpecies2]
	ld [wPokedexNum], a
	predef IndexToPokedex
	ld a, [wPokedexNum]
	dec a
	ld l, a
	ld h, 0
	add hl, hl
	ld bc, EVYields
	add hl, bc
	ld a, [hli]
	ld b, a
	ld a, [hl]
	ld l, a
	ld h, b ; hl = the yields: 2 bits per stat from bit 15 (HP) to bit 4 (Sp. Def), then 0000
	pop af
	ld [wPokedexNum], a
	pop de
	pop bc
.statLoop
	ld a, h
	or l
	jr z, .done ; no yield left (the 4 spare bits are 0)
	ld a, h
	rlca
	rlca
	and %11 ; the yield of this stat
	add hl, hl
	add hl, hl
	call AddEV
	inc de
	jr .statLoop
.done
	pop de
	ld hl, (MON_DVS - 1) - MON_EVS
	add hl, de
	ld d, h
	ld e, l
	ret

; ItemUseVitamin: de = the party struct (callfar overwrites hl, and clobbers a, b, c). The stat is wCurItem's:
; HP_UP, PROTEIN, IRON, CARBOS, CALCIUM = 0-4 (HP, Atk, Def, Spe, SpA), ZINC = 5 (SpD).
; Adds VITAMIN_EVS (10) to it, within 252 for the stat and 510 in total. Returns nz if
; something was added, z if the vitamin does nothing (flags only: callfar clobbers a).
AddVitaminEVs::
	ld hl, MON_EVS
	add hl, de
	call EVRoom
	ld a, [wCurItem]
	sub HP_UP
	cp ZINC - HP_UP
	jr nz, .gotStat
	ld a, NUM_EVS - 1
.gotStat
	add l
	ld l, a
	jr nc, .noCarry
	inc h
.noCarry
	ld d, h
	ld e, l
	ld a, VITAMIN_EVS
	call AddEV
	and a
	ret

; ---------------------------------------------------------------- mints

; ItemUseVitamin, a mint (docs/natures.md, Mints): de = the party struct (callfar overwrites hl, and clobbers a, b, c).
; Sets the nature to the one of wCurItem, keeping the marker and the two bits of the nature byte nothing uses
; (bits 5-6), and copies its name to wStringBuffer for the message. Returns nz when it is done, z (nothing
; written) for a Pokémon that has this nature already: the mint is then not used up. The stats are calculated
; again by the caller. An egg never gets here: the party menu refuses every item on it (egg.asm).
ApplyMint::
	ld a, [wCurItem]
	sub FIRST_MINT
	ld c, a
	ld b, 0
	ld hl, MintNatures
	add hl, bc
	ld c, [hl] ; c = the nature
	ld hl, MON_NATURE
	add hl, de
	ld a, [hl]
	and NATURE_MASK
	cp c
	ret z
	xor [hl] ; the bits above the nature
	or c
	or 1 << BIT_NATURE_V4 ; (a party struct has it already)
	ld [hl], a
	ld l, c
	ld h, 0
	ASSERT NATURE_NAME_LENGTH == 8
	add hl, hl
	add hl, hl
	add hl, hl
	ld de, NatureNames
	add hl, de
	ld de, wStringBuffer
	ld bc, NATURE_NAME_LENGTH
	ld a, BANK(NatureNames)
	call FarCopyData
	or 1 ; nz
	ret

; the nature of each mint, in the order of the items (FIRST_MINT)
MintNatures:
	table_width 1, MintNatures
	db LONELY
	db BRAVE
	db ADAMANT
	db NAUGHTY
	db BOLD
	db RELAXED
	db IMPISH
	db LAX
	db TIMID
	db HASTY
	db SERIOUS
	db JOLLY
	db NAIVE
	db MODEST
	db MILD
	db QUIET
	db RASH
	db CALM
	db GENTLE
	db SASSY
	db CAREFUL
	assert_table_length NUM_MINTS

; ---------------------------------------------------------------- save version 4 migration

; hl = a box struct: nz and carry if it is already a v4 one: its nature byte is $80-$98 (marker + a
; nature) and its 3 reserved bytes are 0. A v3 struct passes only with a Speed stat exp of 32 768-38 912
; (a multiple of 256) and a Special stat exp of 0: out of reach in play (every battle gives Special
; stat exp, vitamins stop at 25 600). Used by the migration only: a v4 save is never tested.
; Carry = v4. Keeps hl, de, bc.
IsV4BoxMon:
	push hl
	push de
	ld de, MON_NATURE
	add hl, de
	ld a, [hli]
	sub 1 << BIT_NATURE_V4
	cp NUM_NATURES
	jr nc, .no ; (the carry is clear)
	ld a, [hli]
	or [hl]
	inc hl
	or [hl]
	jr nz, .no ; bytes 24-26 are not 0
	scf
.no
	pop de
	pop hl
	ret

; hl = a box struct of save version 3 (or 4: skipped). Stat exp -> EVs and a nature, in place:
;   EV = min(252, ceil(sqrt(stat exp))) for HP, Atk, Def, Spe and Sp. Atk; Sp. Def = the Special's
;   (both stats used it), then the nature byte (with its marker), then 3 zeros.
; The new bytes overlap the old ones (EV i is byte 17 + i, the stat exp i bytes 17 + 2 i and 18 + 2 i), so
; a struct cut in the middle of the conversion is neither v3 nor v4. That is why every value is computed
; first (the slow part: 5 square roots) and kept on the stack, and the struct is written in one burst of
; about 100 cycles (25 microseconds): the EVs, the 3 reserved zeros, then the nature byte, which makes it a
; v4 struct (it passes IsV4BoxMon only with the zeros in place), last. A reset inside
; that burst, in a PC box converted in SRAM, still leaves a struct with wrong EVs: documented in
; docs/natures.md, "The migration save and a power cut". A stat above 510 EVs in total is kept.
; Keeps every register.
ConvertBoxMon:
	push af
	push bc
	push de
	push hl
	call IsV4BoxMon
	jr c, .done
	call DerivedNature ; the DVs and the OT ID stay as they are
	or 1 << BIT_NATURE_V4
	push af ; the nature byte
	ld bc, MON_EVS
	add hl, bc
	ld b, h
	ld c, l ; bc = where the stat exp is read
	ld e, 5
.statLoop
	ld a, [bc]
	ld h, a
	inc bc
	ld a, [bc]
	ld l, a
	inc bc
	call CeilSqrt16 ; (keeps bc and de)
	cp MAX_EV + 1
	jr c, .capped
	ld a, MAX_EV
.capped
	push af ; the EV of the stat
	dec e
	jr nz, .statLoop
; bc = struct + MON_DVS (the 10 bytes are read): write from the Sp. Def EV down, Sp. Atk EV (the last computed) first
	ld hl, MON_SPDEF_EV - MON_DVS
	add hl, bc
	pop af
	ld [hld], a ; Sp. Def EV = Sp. Atk EV
	ld [hld], a ; Sp. Atk EV
	pop af
	ld [hld], a ; Speed EV
	pop af
	ld [hld], a ; Defense EV
	pop af
	ld [hld], a ; Attack EV
	pop af
	ld [hld], a ; HP EV
	ld bc, MON_GX_RESERVED + 2 - MON_HP_EV + 1
	add hl, bc ; the last reserved byte
	xor a
	ld [hld], a
	ld [hld], a
	ld [hld], a ; the 3 reserved bytes
	pop af
	ld [hl], a ; the nature byte: the struct is v4 from here, this is the commit
.done
	pop hl
	pop de
	pop bc
	pop af
	ret

; hl = the first of b structs of de bytes each: ConvertBoxMon on each. Keeps nothing.
ConvertMons:
	ld a, b
	and a
	ret z
.loop
	call ConvertBoxMon
	add hl, de
	dec b
	jr nz, .loop
	ret

; hl = a box (wBoxDataStart layout), in WRAM or SRAM: its mons are converted. A count above 20 (a
; damaged box) is left alone.
ConvertBox:
	ld a, [hl]
	cp MONS_PER_BOX + 1
	ret nc
	ld b, a
	ld de, wBoxMons - wBoxDataStart
	add hl, de
	ld de, BOXMON_STRUCT_LENGTH
	jr ConvertMons

; a = an SRAM bank of 6 boxes: all converted, then the checksums of the boxes written again.
ConvertSRAMBoxBank:
	ld [rRAMB], a
	ld hl, sBox1 ; sBox7 in the other bank
	ld c, NUM_BOXES / 2
.boxLoop
	push bc
	push hl
	call ConvertBox
	pop hl
	ld de, sBox2 - sBox1
	add hl, de
	pop bc
	dec c
	jr nz, .boxLoop
	callfar RecalcBoxChecksums
	ret

; The party (wPartyCount checked by the caller: at most 6, 0 is fine) after ConvertMons: the Attack, Defense,
; Speed and Special stored in each struct are computed again from its EVs, DVs and nature, since the nature
; moves them by 10 % at most (the stat exp bonus is the same: ConvertBoxMon). HP and max HP are not
; written (the nature never touches HP, the EV keeps its bonus), so a fainted Pokémon and an egg stay at 0 HP
; and a hurt one keeps its HP. Idempotent: the result depends on the struct only. Clobbers everything,
; wCurEnemyLevel and the mon header (the title screen has no use of them).
RecalcPartyStats:
	ld a, [wPartyCount]
	ld b, a
	ld hl, wPartyMons
.monLoop
	ld a, b
	and a
	ret z
	push bc
	push hl
	ld a, [hl] ; MON_SPECIES
	ld [wCurSpecies], a
	ld bc, MON_LEVEL
	add hl, bc
	ld a, [hl]
	ld [wCurEnemyLevel], a
	call GetMonHeader ; (keeps hl)
	pop hl
	push hl
	ld bc, MON_MAXHP + 2 ; the Attack
	add hl, bc
	ld d, h
	ld e, l
	pop hl
	push hl
	ld bc, MON_EVS - 1
	add hl, bc
	ld b, TRUE
	ld c, STAT_ATTACK
.statLoop
	call CalcStat ; keeps bc, de, hl
	ldh a, [hMultiplicand + 1]
	ld [de], a
	inc de
	ldh a, [hMultiplicand + 2]
	ld [de], a
	inc de
	inc c
	ld a, c
	cp STAT_SPECIAL + 1
	jr nz, .statLoop
	pop hl
	ld bc, PARTYMON_STRUCT_LENGTH
	add hl, bc
	pop bc
	dec b
	jr .monLoop

; UpgradeGXSave, a save of version 3 or older: every Pokémon of the file that is not a v4 one becomes one.
; The PC boxes are converted IN SRAM, right now, while the version byte only reaches the file with the
; next save (FinishMigration): the v4 test of ConvertBoxMon makes the step repeatable after a reset in
; between. The WRAM copies (party, current box, Day Care slot 1) are saved by FinishMigration; the
; Day Care slot 2 of the extension block is converted in its play copy by ConvertDayCare2Play.
; The party stats are recomputed with the derived natures (RecalcPartyStats); the PC and Day Care Pokémon
; have none stored.
MigrateToV4::
	ld a, [wCurrentBoxNum]
	bit BIT_HAS_CHANGED_BOXES, a
	jr z, .noPCBoxes ; the SRAM boxes were never written
	ld a, RAMG_SRAM_ENABLE
	ld [rRAMG], a
	ld a, BANK("Save Data")
	ld [rRAMB], a
	callfar SealMainChecksum ; before the first box is touched: from here on an old build refuses the file
	ld a, BANK("Saved Boxes 1")
	call ConvertSRAMBoxBank
	ld a, BANK("Saved Boxes 2")
	call ConvertSRAMBoxBank
	xor a ; RAMG_SRAM_DISABLE
	ld [rRAMG], a
.noPCBoxes
	ld a, [wPartyCount]
	cp PARTY_LENGTH + 1
	jr nc, .partyDone
	ld b, a
	ld hl, wPartyMons
	ld de, PARTYMON_STRUCT_LENGTH
	call ConvertMons
	call RecalcPartyStats ; the natures change the stored stats
.partyDone
	ld hl, wBoxDataStart
	call ConvertBox
	ld a, [wDayCareInUse]
	and a
	ret z
	ld hl, wDayCareMon
	jp ConvertBoxMon

; After LoadGXExtData, a version 3 file: the second Day Care slot, in the play copy (the saved copy
; stays as it was until FinishMigration writes the block: converting it in place would leave a
; block whose checksum is wrong for a moment, and a power cut there empties the slot).
ConvertDayCare2Play::
	callfar SelectGXExtSRAM
	ld a, [sGXDayCare2InUse]
	and a
	jr z, .done
	ld hl, sGXDayCare2Mon
	call ConvertBoxMon
.done
	xor a ; RAMG_SRAM_DISABLE
	ld [rRAMG], a
	ret
