; Breeding (Batch 6, B6.6), Crystal's rules. See docs/breeding.md "Breeding engine".
;
; The two Day Care slots are slot 1 (wDayCareMon, WRAM) and slot 2 (sGXDayCare2Mon, the SRAM play
; copy). The breeding state lives in the GX extension block: sGXBreedFlags (egg ready, draw running),
; sGXStepsToEgg (steps before the next draw) and sGXCompatibility (cached, the two mons cannot
; change while both are in the slots). The egg is not stored: CreateEgg builds it when the old man
; hands it over, from the two mons still in their slots.
;
; Included in the section "Breeding Data": the tables (egg groups, species, cycles, egg moves) are read
; directly. Entry points are called with farcall from other banks.

; Scratch copy of the two parents while this code runs: wEnemyMon, which nothing reads outside a
; battle, and which no routine here leaves a frame in the middle of.
DEF wBreedMon1 EQUS "wEnemyMon"
DEF wBreedMon2 EQUS "wEnemyMon + BM_SIZE"
; 0: mon 1 is the "mother or the non-Ditto" (it is female, or mon 2 is a Ditto), 1: mon 2 is
DEF wBreedMother EQUS "wEnemyMon + 2 * BM_SIZE"
; whether the egg's species was owned / seen before _AddPartyMon marked it
DEF wBreedDexOwned EQUS "wEnemyMon + 2 * BM_SIZE + 1"
DEF wBreedDexSeen EQUS "wEnemyMon + 2 * BM_SIZE + 2"
; the moves the father can pass on, and the other parent's (the mother's, or the Ditto's): each a copy of a parent's
; BM_MOVES block (the four low bytes, then their high bits)
DEF wBreedHeritable EQUS "wEnemyMon + 2 * BM_SIZE + 3"
DEF wBreedOther EQUS "wEnemyMon + 2 * BM_SIZE + 3 + NUM_MOVES + 1"
DEF BREED_SCRATCH_SIZE EQU 2 * BM_SIZE + 3 + 2 * (NUM_MOVES + 1)
	ASSERT BREED_SCRATCH_SIZE <= wEnemyMonBaseExp + 1 - wEnemyMon, "breeding scratch does not fit wEnemyMon" ; battle_struct (29 B) and, since the species is a word (11.4 b), the battle's base stats and catch rate that follow it (nothing reads them outside a battle)

; ---------------------------------------------------------------- SRAM

; The play copy is in SRAM: every access enables it and selects its bank (the RTC latch
; leaves rRAMB on a clock register), then disables it again (rtc.asm).
EnableBreedSRAM:
	ld a, RAMG_SRAM_ENABLE
	ld [rRAMG], a
	ld a, BANK(sGXBreedFlags)
	ld [rRAMB], a
	ret

DisableBreedSRAM:
	xor a ; RAMG_SRAM_DISABLE
	ld [rRAMG], a
	ret

; ---------------------------------------------------------------- tables

; a = species index, [wCurSpeciesHi] = its high byte (consumed) -> de = its Pokédex number, carry if it is not a species (an egg,
; 0, a gap...). Keeps bc and hl.
BreedDexNum:
	ld e, a
	call TakeSpeciesHi
	call SpeciesToDex ; carry = a species with a number
	ccf
	ret

; hl = a table in Pokédex order, bc = the size of a row, a = species ([wCurSpeciesHi] consumed) -> hl = its row, carry if a is
; not a species (hl is then the table). Keeps bc and de.
BreedTableEntry:
	push de
	push hl
	call BreedDexNum
	pop hl
	jr c, .done
	call GetTableEntry16
	and a ; no carry
.done
	pop de
	ret

; hl = a table of bytes in Pokédex order, a = species ([wCurSpeciesHi] consumed) -> a = its entry, carry if a is not a
; species. Keeps bc, de and hl.
BreedTableByte:
	push hl
	push bc
	ld bc, 1
	call BreedTableEntry
	jr c, .done
	ld a, [hl]
	and a ; no carry
.done
	pop bc
	pop hl
	ret

; a = species -> a = BaseEggGroups entry (Undiscovered twice for what is not a species). Keeps
; bc, de and hl.
GetEggGroups:
	push hl
	ld hl, BaseEggGroups
	call BreedTableByte
	jr nc, .done
	ld a, EGG_NONE * $11
.done
	pop hl
	ret

; ---------------------------------------------------------------- parents

; Copies the two Day Care mons to the scratch (SRAM enabled, bank 1 selected).
LoadBreedParents:
	ld hl, wDayCareMon
	ld de, wBreedMon1
	call CopyBreedParent
	ld hl, sGXDayCare2Mon
	ld de, wBreedMon2
	; fall through

; hl = a box struct -> de = its BM_SIZE bytes
CopyBreedParent:
	ld a, [hl] ; MON_SPECIES
	ld [de], a
	inc de
	push hl
	ld bc, MON_SPECIES_HI
	add hl, bc
	ld a, [hl] ; the species' high byte (BM_SPECIES_HI)
	ld [de], a
	inc de
	pop hl
	push hl
	ld bc, MON_DVS
	add hl, bc
	ld a, [hli]
	ld [de], a
	inc de
	ld a, [hl]
	ld [de], a
	inc de
	pop hl
	push hl
	ld bc, MON_OTID
	add hl, bc
	ld a, [hli]
	ld [de], a
	inc de
	ld a, [hl]
	ld [de], a
	inc de
	pop hl
	ld bc, MON_MOVES
	add hl, bc
	push hl ; GX 13c: the four low bytes, then the four high bits (byte MON_BALL & MOVE_HI_MASK): a move of 256 and above is passed on too
	ld bc, MON_BALL - MON_MOVES
	add hl, bc
	ld a, [hl]
	and MOVE_HI_MASK
	ld b, a
	pop hl
	ld c, NUM_MOVES
.copyMove
	ld a, [hli]
	ld [de], a
	inc de
	dec c
	jr nz, .copyMove
	ld a, b
	ld [de], a ; BM_MOVES_HI
	ret

; hl = a parent (wBreedMon1 or wBreedMon2) -> a = its species' low byte and [wCurSpeciesHi] = its high byte: the arguments of
; GetGender, GetEggGroups, BreedTableEntry... (which consume it). Keeps bc, de, hl.
BreedSpeciesArg:
	ASSERT BM_SPECIES_HI == BM_SPECIES + 1
	push hl
	inc hl
	ld a, [hl]
	ld [wCurSpeciesHi], a
	pop hl
	ld a, [hl]
	ret

; hl = a parent -> z if its species is DITTO (the high byte is 0 too). Clobbers a, hl.
BreedIsDitto:
	ld a, [hli]
	cp DITTO
	ret nz
	ld a, [hl]
	and a
	ret

; ---------------------------------------------------------------- compatibility

; Crystal's CheckBreedmonCompatibility on the scratch parents -> a = the compatibility (see
; breeding_constants.asm): 0 when they cannot breed, BREED_INBRED when their DVs are too alike.
CheckBreedmonCompatibility::
	call .CheckBreedingGroupCompatibility
	ld c, 0
	jp nc, .done
	ld hl, wBreedMon1
	call BreedSpeciesArg
	ld hl, wBreedMon1 + BM_DVS
	call GetGender
	jr c, .genderless
	ld b, 1
	jr nz, .breedmon2
	inc b
.breedmon2
	push bc
	ld hl, wBreedMon2
	call BreedSpeciesArg
	ld hl, wBreedMon2 + BM_DVS
	call GetGender
	pop bc
	jr c, .genderless
	ld a, 1
	jr nz, .compare_gender
	inc a
.compare_gender
	cp b
	jr nz, .compute
.genderless
	; the same gender, or one of them has none: only with a Ditto
	ld c, 0
	ld hl, wBreedMon1
	call BreedIsDitto
	jr z, .ditto1
	ld hl, wBreedMon2
	call BreedIsDitto
	jr nz, .done
	jr .compute
.ditto1
	ld hl, wBreedMon2
	call BreedIsDitto
	jr z, .done ; two Dittos
.compute
	call .CheckDVs
	ld c, BREED_INBRED
	jp z, .done
	ld a, [wBreedMon1 + BM_SPECIES] ; the two species words
	ld b, a
	ld a, [wBreedMon2 + BM_SPECIES]
	cp b
	ld c, BREED_OTHER_SPECIES
	jr nz, .compare_ids
	ld a, [wBreedMon1 + BM_SPECIES_HI]
	ld b, a
	ld a, [wBreedMon2 + BM_SPECIES_HI]
	cp b
	ld c, BREED_SAME_SPECIES
	jr z, .compare_ids
	ld c, BREED_OTHER_SPECIES
.compare_ids
	; the same trainer made both: slower
	ld a, [wBreedMon1 + BM_ID]
	ld b, a
	ld a, [wBreedMon2 + BM_ID]
	cp b
	jr nz, .done
	ld a, [wBreedMon1 + BM_ID + 1]
	ld b, a
	ld a, [wBreedMon2 + BM_ID + 1]
	cp b
	jr nz, .done
	ld a, c
	sub BREED_SAME_TRAINER
	ld c, a
.done
	ld a, c
	ret

; z if the Defense DVs match and so do the lower 3 bits of the Special DVs: avoid breeding
.CheckDVs
	ld a, [wBreedMon1 + BM_DVS]
	and %1111
	ld b, a
	ld a, [wBreedMon2 + BM_DVS]
	and %1111
	cp b
	ret nz
	ld a, [wBreedMon1 + BM_DVS + 1]
	and %111
	ld b, a
	ld a, [wBreedMon2 + BM_DVS + 1]
	and %111
	cp b
	ret

; carry if the egg groups of the two parents allow it: neither is Undiscovered, and a Ditto
; fits anything else, otherwise they share a group
.CheckBreedingGroupCompatibility
	ld hl, wBreedMon2
	call BreedSpeciesArg
	call GetEggGroups
	cp EGG_NONE * $11
	jr z, .Incompatible
	ld hl, wBreedMon1
	call BreedSpeciesArg
	call GetEggGroups
	cp EGG_NONE * $11
	jr z, .Incompatible
	ld hl, wBreedMon2
	call BreedIsDitto
	jr z, .Compatible
	ld hl, wBreedMon2
	call BreedSpeciesArg
	call GetEggGroups
	push af
	and $0f
	ld b, a
	pop af
	and $f0
	swap a
	ld c, a
	ld hl, wBreedMon1
	call BreedIsDitto
	jr z, .Compatible
	ld hl, wBreedMon1
	call BreedSpeciesArg
	call GetEggGroups
	push af
	and $0f
	ld d, a
	pop af
	and $f0
	swap a
	ld e, a
	ld a, d
	cp b
	jr z, .Compatible
	cp c
	jr z, .Compatible
	ld a, e
	cp b
	jr z, .Compatible
	cp c
	jr z, .Compatible
.Incompatible
	and a
	ret
.Compatible
	scf
	ret

; wBreedMother: Crystal's wBreedMotherOrNonDitto
SetBreedMother:
	ld hl, wBreedMon1
	call BreedIsDitto
	ld a, 1
	jr z, .store
	ld hl, wBreedMon2
	call BreedIsDitto
	ld a, 0
	jr z, .store
	ld hl, wBreedMon1
	call BreedSpeciesArg
	ld hl, wBreedMon1 + BM_DVS
	call GetGender
	ld a, 0
	jr z, .store ; mon 1 is female
	inc a
.store
	ld [wBreedMother], a
	ret

; ---------------------------------------------------------------- the state

; Called when a keeper's script ends (both slots back in place): a new pair that can breed
; starts the draw (Crystal's DayCare_InitBreeding), a slot that was emptied stops it. Nothing
; changes while an egg waits or the draw runs, so it can be called after any conversation.
BreedingUpdate::
	call EnableBreedSRAM
	ld a, [sGXDayCare2InUse]
	ld b, a
	ld a, [wDayCareInUse]
	and b
	jr z, .notBoth
	ld a, [sGXBreedFlags]
	and (1 << BIT_BREED_EGG_READY) | (1 << BIT_BREED_COMPATIBLE)
	jr nz, .done
	call LoadBreedParents
	call CheckBreedmonCompatibility
	ld [sGXCompatibility], a
	and a
	jr z, .done
	inc a ; BREED_INBRED: no egg
	jr z, .done
	ld hl, sGXBreedFlags
	set BIT_BREED_COMPATIBLE, [hl]
.draw
	call Random
	cp BREED_STEPS_MIN
	jr c, .draw
	ld [sGXStepsToEgg], a
	jr .done
.notBoth
	ld hl, sGXBreedFlags
	res BIT_BREED_COMPATIBLE, [hl]
	res BIT_BREED_EGG_READY, [hl]
.done
	jp DisableBreedSRAM

; The draw, once the steps to the egg are over (DayCareStep): new steps, then the chance
; of an egg by compatibility. Called with farcall.
BreedEggDraw::
	call EnableBreedSRAM
	call Random
	ld [sGXStepsToEgg], a
	ld a, [sGXCompatibility]
	cp 230
	ld b, 31 percent + 1
	jr nc, .okay
	ld a, [sGXCompatibility]
	cp 170
	ld b, 16 percent
	jr nc, .okay
	ld a, [sGXCompatibility]
	cp 110
	ld b, 12 percent
	jr nc, .okay
	ld b, 4 percent
.okay
	call Random
	cp b
	jr nc, .done
	ld hl, sGXBreedFlags
	res BIT_BREED_COMPATIBLE, [hl]
	set BIT_BREED_EGG_READY, [hl]
.done
	jp DisableBreedSRAM

; carry if the old man has an egg waiting: the keepers refuse to give a mon back meanwhile
; (the egg is built from the two mons in their slots). Called with callfar.
BreedEggWaiting::
	call EnableBreedSRAM
	ld a, [sGXBreedFlags]
	ld b, a
	call DisableBreedSRAM
	bit BIT_BREED_EGG_READY, b
	ret z ; no carry (the xor above)
	scf
	ret

; ---------------------------------------------------------------- the PIERRE STASE (B9.6)

; Since save v5 a Pokémon holds its PIERRE STASE (byte 24, MON_ITEM), at the Day Care as anywhere: the keepers ask nothing
; (B7.7's question and its bits in sGXBreedFlags are gone, docs/held-items-ui.md). CreateEgg reads the two slots:
; the parent that holds one passes its nature, one of the two at random when both do. A v4 file's Day Care stone was
; moved into the Pokémon's byte by MigrateToV5 (save_v5.asm), so its egg is the same.

; CreateEgg: the egg takes the nature of the parent that holds a PIERRE STASE (a Ditto too), one of the two at random
; when both do. The parents on the scratch are 29-byte copies without a nature or an item: both are read from the slot
; itself (WRAM for slot 1, the SRAM play copy for slot 2). A byte that is not a v4 nature (marker set, 0-24) is
; ignored: the egg keeps the random nature that _AddPartyMon gave it. Only the nature is passed on: the egg keeps its own
; ability slot (bits 5-6). Must run after _AddPartyMon and before CalcStats. Clobbers a, b, c, d, hl.
InheritEggNature:
	call EnableBreedSRAM
	ld a, [sGXDayCare2Mon + MON_ITEM]
	ld b, a
	ld a, [sGXDayCare2Mon + MON_NATURE]
	ld c, a
	call DisableBreedSRAM
	ld a, [wDayCareMon + MON_NATURE]
	ld d, a
	ld a, [wDayCareMon + MON_ITEM]
	cp EVERSTONE
	jr nz, .onlySlot2
	ld a, b
	cp EVERSTONE
	jr nz, .slot1 ; slot 1 holds one, slot 2 does not
	call Random ; both hold one: 50 / 50
	rra
	jr c, .slot2
.slot1
	ld a, d
	jr .holder
.onlySlot2
	ld a, b
	cp EVERSTONE
	ret nz ; nobody holds one: the egg keeps its random nature
.slot2
	ld a, c
.holder
	bit BIT_NATURE_V4, a
	ret z
	and NATURE_MASK ; (as NatureEffectOnStat: bits 5-6 are not looked at, and not passed on)
	cp NUM_NATURES
	ret nc
	set BIT_NATURE_V4, a
	ld d, a
	call NewEggStruct
	ld bc, MON_NATURE
	add hl, bc
	ld a, [hl]
	and ABILITY_SLOT_MASK ; save v5: the egg keeps the ability slot InitMonGXBytes gave it (B9.10 decides it)
	or d
	ld [hl], a
	ret

; CreateEgg, after InheritEggNature: the egg holds nothing and takes the ball of the parent that gives the species
; (the mother, or the partner of a Ditto), a MASTER BALL becoming a POKé BALL (Gen 7). The ball is read from the slot, as
; the nature is. Clobbers a, b, c, d, hl.
; The clamp and the MASTER rule live in GetEggBall (B9.7, HOOK_EGG_BALL), shared with B9.10.
InheritEggBall:
	ld a, [wBreedMother]
	and a
	ld a, [wDayCareMon + MON_BALL]
	jr z, .gotBall
	call EnableBreedSRAM
	ld a, [sGXDayCare2Mon + MON_BALL]
	ld b, a
	call DisableBreedSRAM
	ld a, b
.gotBall
	gxhook HOOK_EGG_BALL ; GetEggBall: the ball code, a MASTER BALL or an unknown code giving BALL_CODE_POKE
	ld d, a
	call NewEggStruct
	ld bc, MON_ITEM
	add hl, bc
	xor a
	ld [hli], a ; MON_ITEM
	ld [hl], d  ; MON_BALL
	ret
	ASSERT MON_BALL == MON_ITEM + 1

; CreateEgg, after InheritEggBall: the egg's ability slot (bits 5-6 of its nature byte) follows the parent that gives the species
; (the mother, or the partner of a Ditto, as the ball does): GetEggAbilitySlot decides (B9.10, docs/breeding.md). A parent
; with no slot (a Pokémon of a v4 file) has the derived one, as GetMonAbility derives it: the parity of both DVs and both ID
; bytes. The parent is read from its slot, as the nature is. Clobbers a, b, c, d, hl.
InheritEggAbility:
	ld a, [wBreedMother]
	and a
	ld hl, wBreedMon1 + BM_DVS
	ld a, [wDayCareMon + MON_NATURE]
	jr z, .gotParent
	ld hl, wBreedMon2 + BM_DVS
	call EnableBreedSRAM
	ld a, [sGXDayCare2Mon + MON_NATURE]
	ld b, a
	call DisableBreedSRAM
	ld a, b
.gotParent
	and ABILITY_SLOT_MASK
	jr nz, .known
	ld a, [hli] ; DV1 xor DV2 xor ID high xor ID low
	xor [hl]
	inc hl
	xor [hl]
	inc hl
	xor [hl]
	and 1
	inc a ; slot 1 or 2
	swap a
	add a ; in place, bits 5-6
.known
	ld c, a
	ld a, [wCurPartySpeciesHi] ; (AbilityRow takes the high byte from wCurSpeciesHi, and consumes it)
	ld [wCurSpeciesHi], a
	ld a, [wCurPartySpecies]
	ld b, a
	ld a, c
	gxhook HOOK_EGG_ABILITY ; GetEggAbilitySlot: a = the egg's slot
	ld d, a
	call NewEggStruct
	ld bc, MON_NATURE
	add hl, bc
	ld a, [hl]
	and ~ABILITY_SLOT_MASK
	or d
	ld [hl], a
	ret

; ---------------------------------------------------------------- the egg

; The address of the party mon just added in hl; clobbers a and bc.
NewEggStruct:
	ld hl, wPartyMons
	ld a, [wPartyCount]
	dec a
	ld bc, PARTYMON_STRUCT_LENGTH
	jp AddNTimes

; Pokédex flag action b (FLAG_TEST / FLAG_RESET) on the egg species' bit of the array hl
; (wPokedexOwned / wPokedexSeen), the result in c.
BreedDexFlag:
	ld a, [wCurPartySpeciesHi]
	ld [wCurSpeciesHi], a
	ld a, [wCurPartySpecies]
	call BreedDexNum
	jp DexFlagAction ; (11.4 e: de = the number, 16 bits)

; Creates the egg in the party from the two parents in the Day Care (the party must have room).
; Crystal builds it when the pair is deposited; this builds it when it is handed over, from the
; same mons and the same rules, so the odds are the same. Carry if the party is full (nothing is
; done). Called with farcall.
CreateEgg::
	ld a, [wPartyCount]
	cp PARTY_LENGTH
	ccf
	ret c
	call EnableBreedSRAM
	call LoadBreedParents
	call DisableBreedSRAM
	call SetBreedMother
	; the egg's species: the lowest stage of the mother's line (a Ditto's partner is the mother)
	ld a, [wBreedMother]
	and a
	ld hl, wBreedMon1
	jr z, .gotMother
	ld hl, wBreedMon2
.gotMother
	call BreedSpeciesArg ; GX 11.4: the mother's species word, d = its low byte, e = its high byte
	ld d, a
	ld a, [wCurSpeciesHi]
	ld e, a
	ld a, d
	ld hl, EggSpecies
	ld bc, 2 ; GX 11.4: the egg species is a word
	call BreedTableEntry ; (consumes wCurSpeciesHi, keeps bc and de)
	ld a, d
	ld b, e ; a species that has no egg species: itself
	jr c, .gotEggSpecies
	ld a, [hli]
	ld c, a
	ld b, [hl]
	or b
	ld a, c
	jr nz, .gotEggSpecies
	ld a, d
	ld b, e
.gotEggSpecies ; a = the egg species' low byte, b = its high byte
	; Nidoran (F) can give birth to either gender of Nidoran
	cp NIDORAN_F
	jr nz, .setSpecies
	inc b
	dec b
	jr nz, .setSpecies ; (a new species whose low byte is NIDORAN_F)
	call Random
	cp 50 percent + 1
	ld a, NIDORAN_F
	jr c, .setSpecies
	ld a, NIDORAN_M
.setSpecies
	ld [wCurPartySpecies], a
	ld a, b
	ld [wCurPartySpeciesHi], a
	; _AddPartyMon marks the species seen and owned: an egg is neither
	ld hl, wPokedexOwned
	ld b, FLAG_TEST
	call BreedDexFlag
	ld a, c
	ld [wBreedDexOwned], a
	ld hl, wPokedexSeen
	ld b, FLAG_TEST
	call BreedDexFlag
	ld a, c
	ld [wBreedDexSeen], a
	ld a, EGG_LEVEL
	ld [wCurEnemyLevel], a
	ld a, $40 ; the player's party, without the nickname question
	ld [wMonDataLocation], a
	call AddPartyMon
	xor a
	ld [wMonDataLocation], a
	ld a, [wBreedDexOwned]
	and a
	jr nz, .ownedKept
	ld hl, wPokedexOwned
	ld b, FLAG_RESET
	call BreedDexFlag
.ownedKept
	ld a, [wBreedDexSeen]
	and a
	jr nz, .seenKept
	ld hl, wPokedexSeen
	ld b, FLAG_RESET
	call BreedDexFlag
.seenKept
	call InheritEggDVs
	call InheritEggNature
	call InheritEggBall
	call InheritEggAbility
	call InitEggMoves
	; PP of the moves
	call NewEggStruct
	ld bc, MON_PP - 1
	add hl, bc
	ld d, h
	ld e, l
	call NewEggMovesPtr
	predef LoadMovePPs
MakePartyMonEgg:: ; the party mon just added becomes an egg: 0 HP, the hatch counter, the stats, the name, EGG in the species list (CreateEgg, GiveEggMon)
	; 0 HP, the hatch counter (cycles of the species) in the happiness byte
	call NewEggStruct
	ld bc, MON_HP
	add hl, bc
	xor a
	ld [hli], a
	ld [hl], a
	ld a, [wCurPartySpeciesHi]
	ld [wCurSpeciesHi], a
	ld a, [wCurPartySpecies]
	ld hl, BaseEggCycles
	call BreedTableByte
	ld e, a ; (NewEggStruct clobbers bc)
	call NewEggStruct
	ld bc, MON_HAPPINESS
	add hl, bc
	ld [hl], e
	; the stats follow the inherited DVs (a hatched egg recalculates them again)
	ld a, [wCurPartySpeciesHi]
	ld [wCurSpeciesHi], a
	ld a, [wCurPartySpecies]
	ld [wCurSpecies], a
	call GetMonHeader
	call NewEggStruct
	push hl
	ld bc, MON_MAXHP
	add hl, bc
	ld d, h
	ld e, l
	pop hl
	ld bc, MON_EVS - 1
	add hl, bc
	ld b, TRUE ; the egg's EVs (0) and nature, both written by AddPartyMon: not wEnemyMonNature
	call CalcStats
	; the name and the species list say EGG
	ld a, [wPartyCount]
	dec a
	ld hl, wPartyMonNicks
	call SkipFixedLengthTextEntries
	ld d, h
	ld e, l
	ld hl, EggNickname
	ld bc, EggNicknameEnd - EggNickname
	call CopyData
	ld a, [wPartyCount]
	ld c, a
	ld b, 0
	ld hl, wPartySpecies - 1 ; species-lo ok (writes EGG in the list)
	add hl, bc
	ld [hl], EGG
	and a ; no carry
	ret

EggNickname:
	db "OEUF@"
EggNicknameEnd:

; Lot 14v, the script command `giveegg` (Crystal's Script_giveegg: an egg of a given species, as Violet's Pokémon Center hands out Togepi's):
; wCurPartySpecies/Hi = the species. Carry set when the party is full (nothing is done). The egg is at EGG_LEVEL, a random nature,
; DVs and ability, the moves its species has at that level; like CreateEgg's it is neither seen nor owned. Called with farcall.
GiveEggMon::
	ld a, [wPartyCount]
	cp PARTY_LENGTH
	ccf
	ret c
	ld hl, wPokedexOwned
	ld b, FLAG_TEST
	call BreedDexFlag
	ld a, c
	ld [wBreedDexOwned], a
	ld hl, wPokedexSeen
	ld b, FLAG_TEST
	call BreedDexFlag
	ld a, c
	ld [wBreedDexSeen], a
	ld a, EGG_LEVEL
	ld [wCurEnemyLevel], a
	ld a, $40 ; the player's party, without the nickname question (CreateEgg's)
	ld [wMonDataLocation], a
	call AddPartyMon
	xor a
	ld [wMonDataLocation], a
	ld a, [wBreedDexOwned]
	and a
	jr nz, .ownedKept
	ld hl, wPokedexOwned
	ld b, FLAG_RESET
	call BreedDexFlag
.ownedKept
	ld a, [wBreedDexSeen]
	and a
	jr nz, .seenKept
	ld hl, wPokedexSeen
	ld b, FLAG_RESET
	call BreedDexFlag
.seenKept
	jp MakePartyMonEgg

; hl = the moves of the new party mon; clobbers a and bc
NewEggMovesPtr:
	call NewEggStruct
	ld bc, MON_MOVES ; move-lo ok (a pointer: the callers read both halves, StructKnowsMove9 / SetStructMove9)
	add hl, bc
	ret

; Gen 2: the egg takes the Defense DV and the lower 3 bits of the Special DV of the parent of the
; opposite gender (a male egg from the mother, a female one from the father), or of the Ditto;
; the other DVs stay random. A genderless egg inherits nothing, unless a Ditto is involved.
; That makes a shiny parent's egg shiny about 1 time in 64: Defense 10 and Special 010 are
; passed on, the other bits of the shiny rule are left to chance (1/16 x 1/2 x 8/16).
InheritEggDVs:
	call NewEggStruct
	ld bc, MON_DVS
	add hl, bc
	push hl
	ld hl, wBreedMon1
	call BreedIsDitto
	pop hl
	ld de, wBreedMon1 + BM_DVS
	jr z, .gotDVs
	push hl
	ld hl, wBreedMon2
	call BreedIsDitto
	pop hl
	ld de, wBreedMon2 + BM_DVS
	jr z, .gotDVs
	ld a, [wCurPartySpeciesHi]
	ld [wCurSpeciesHi], a
	ld a, [wCurPartySpecies]
	call GetGender
	ret c ; genderless
	ld de, wBreedMon1 + BM_DVS
	jr z, .female
	ld a, [wBreedMother]
	and a
	jr z, .gotDVs ; mon 1 is the mother
	ld de, wBreedMon2 + BM_DVS
	jr .gotDVs
.female
	ld a, [wBreedMother]
	and a
	jr nz, .gotDVs ; mon 2 is the mother: the father is mon 1
	ld de, wBreedMon2 + BM_DVS
.gotDVs
	ld a, [de]
	inc de
	and $0f
	ld b, a
	ld a, [hl]
	and $f0
	add b
	ld [hli], a
	ld a, [de]
	and %111
	ld b, a
	ld a, [hl]
	and $f8
	add b
	ld [hl], a
	ret

; ---------------------------------------------------------------- egg moves

; The egg knows what a Pokémon of its species knows at EGG_LEVEL (_AddPartyMon). Then Crystal's
; rules (InitEggMoves): each move of the father (a Ditto's partner, or the Ditto when the
; partner is female) that the egg does not know is passed on if
; - it is an egg move of the egg's species, or
; - the mother also knows it and the egg's species learns it by level, or
; - it is a TM or an HM that the egg's species can learn.
; A move is 9 bits (GX 13c): the father's list is a BM_MOVES block (the low bytes and their high bits), a move travels in de
; (d = the high bit, e = the low byte), and an egg move of 256 and above is written `egg_move_hi` (0, low byte) in its list.
InitEggMoves:
	call SetBreedMoveLists
	ld c, 0 ; the father's slot
.loop
	ld hl, wBreedHeritable
	ld a, [wBreedHeritable + NUM_MOVES]
	ld b, a
	call GetMove9Bits ; de = the move (keeps hl, bc)
	ld a, e
	and a
	ret z ; no more moves
	push bc
	call .try
	pop bc
	inc c
	ld a, c
	cp NUM_MOVES
	jr nz, .loop
	ret

.try ; de = a move of the father
	call NewEggMovesPtr
	call StructKnowsMove9 ; (keeps bc, de, hl)
	ret c ; the egg knows it
	call GetEggMove
	ret nc
	; LoadEggMove: the first free slot, or the last one after the others moved up
	call NewEggMovesPtr
	ld b, NUM_MOVES
.free
	ld a, [hli]
	and a
	jr z, .put
	dec b
	jr nz, .free
	call NewEggMovesPtr
	inc hl
	ld a, [hld]
	ld [hli], a
	inc hl
	ld a, [hld]
	ld [hli], a
	inc hl
	ld a, [hld]
	ld [hli], a
	call NewEggStruct ; the high bits move up with the moves (slot 3 gets 0, SetStructMove9 below sets it)
	ld bc, MON_BALL
	add hl, bc
	ld a, [hl]
	ld b, a
	srl a
	and MOVE_HI_MASK & $70
	ld c, a
	ld a, b
	and BALL_MASK
	or c
	ld [hl], a
	call NewEggMovesPtr
	ld c, NUM_MOVES - 1
	jp SetStructMove9 ; the move, both halves, in the last slot
.put
	ld a, NUM_MOVES
	sub b ; the free slot
	push af
	call NewEggMovesPtr ; (clobbers a, bc)
	pop af
	ld c, a
	jp SetStructMove9

; de = a move of the father (d = the high bit, e = the low byte), carry if the egg inherits it. Keeps de.
GetEggMove:
	ld a, [wCurPartySpeciesHi]
	ld [wCurSpeciesHi], a
	ld a, [wCurPartySpecies]
	ld hl, EggMovePointers
	ld bc, 2
	call BreedTableEntry
	ld a, [hli]
	ld h, [hl]
	ld l, a
.eggMoves
	ld a, [hli]
	cp -1
	jr z, .notEggMove
	ld b, 0
	and a
	jr nz, .gotLow
	inc b ; a 0 before the byte: the move has a high bit
	ld a, [hli]
.gotLow
	cp e
	jr nz, .eggMoves
	ld a, b
	cp d
	jr nz, .eggMoves
	scf
	ret
.notEggMove
	; the mother knows it too, and the egg's species learns it by level
	ld hl, wBreedOther
	call BreedListKnows
	jr nc, .tmhm
	push de ; the move
	ld a, [wCurPartySpecies]
	ld e, a
	ld a, [wCurPartySpeciesHi]
	ld d, a
	ld hl, EvosMovesPointerTable
	ld bc, 2
	call GetSpeciesTableEntry
	pop de
	ld a, BANK(EvosMovesPointerTable)
	call GetFarByte
	ld c, a
	inc hl
	ld a, BANK(EvosMovesPointerTable)
	call GetFarByte
	ld h, a
	ld l, c
.skipEvolutions
	ld a, BANK(EvosMovesPointerTable)
	call GetFarByte
	inc hl
	and a
	jr nz, .skipEvolutions
.learnset ; (level, move) pairs
	ld a, BANK(EvosMovesPointerTable)
	call GetFarByte
	and a
	jr z, .tmhm
	inc hl
	ld c, a ; the level byte: bit 7 is the high bit of the move (GX 11.5)
	ld a, BANK(EvosMovesPointerTable)
	call GetFarByte
	inc hl
	cp e
	jr nz, .learnset
	ld a, c
	rlca ; bit 0 = the high bit of the learnset's move
	and 1
	cp d
	jr nz, .learnset
	scf
	ret
.tmhm
	ld a, d
	and a
	ret nz ; a move of 256 and above is no machine move (the machines are Kanto's 55 moves)
	ld hl, TechnicalMachines
	ld b, NUM_TM_HM
.machines
	ld a, BANK(TechnicalMachines)
	call GetFarByte
	inc hl
	cp e
	jr z, .isMachine
	dec b
	jr nz, .machines
	and a ; no carry
	ret
.isMachine
	ld a, e
	ld [wMoveNum], a
	xor a
	ld [wMoveNumHi], a
	push de
	predef CanLearnTM ; the egg species (wCurPartySpecies): c = 1 if it can
	pop de
	ld a, c
	and a ; no carry
	ret z
	scf
	ret

; hl = a BM_MOVES block (four low bytes, then their high bits in the layout of MON_BALL), de = a move -> carry if the block holds it
; (the low byte and the high bit, as StructKnowsMove9 does for a struct). Keeps bc, de, hl.
BreedListKnows:
	push bc
	push hl
	ld bc, NUM_MOVES
	add hl, bc
	ld a, [hl]
	swap a ; the four high bits in bits 0-3
	ld b, a
	pop hl
	push hl
	ld c, NUM_MOVES
.loop
	ld a, [hli]
	cp e
	jr nz, .next
	ld a, b
	and 1
	cp d
	jr z, .known
.next
	srl b
	dec c
	jr nz, .loop
	and a
	jr .done
.known
	scf
.done
	pop hl
	pop bc
	ret

; Fills wBreedHeritable with the father's moves and wBreedOther with the other parent's
; (Crystal's GetHeritableMoves and GetBreedmonMovePointer).
SetBreedMoveLists:
	ld hl, wBreedMon1
	call BreedIsDitto
	jr z, .ditto1
	ld hl, wBreedMon2
	call BreedIsDitto
	jr z, .ditto2
	ld a, [wBreedMother]
	and a
	ld hl, wBreedMon1 + BM_MOVES ; mon 2 is the mother: the father is mon 1
	ld de, wBreedMon2 + BM_MOVES
	jr nz, .copy
	ld hl, wBreedMon2 + BM_MOVES
	ld de, wBreedMon1 + BM_MOVES
	jr .copy
.ditto1
	; the partner (mon 2) passes its moves on, unless it is female: then the Ditto's
	ld hl, wBreedMon2
	call BreedSpeciesArg
	ld hl, wBreedMon2 + BM_DVS
	call GetGender
	ld hl, wBreedMon2 + BM_MOVES
	ld de, wBreedMon1 + BM_MOVES
	jr c, .copy
	jr nz, .copy
	ld hl, wBreedMon1 + BM_MOVES
	jr .copy
.ditto2
	ld hl, wBreedMon1
	call BreedSpeciesArg
	ld hl, wBreedMon1 + BM_DVS
	call GetGender
	ld hl, wBreedMon1 + BM_MOVES
	ld de, wBreedMon2 + BM_MOVES
	jr c, .copy
	jr nz, .copy
	ld hl, wBreedMon2 + BM_MOVES
.copy
	push de
	ld de, wBreedHeritable
	ld bc, NUM_MOVES + 1 ; the low bytes and the high bits
	call CopyData
	pop hl
	ld de, wBreedOther
	ld bc, NUM_MOVES + 1
	jp CopyData

; ---------------------------------------------------------------- the old man (Route 5)

; His script: the egg if there is one, else a remark on how the two Day Care mons get along.
; Called with farcall from Route5.
DaycareOldMan::
	call EnableBreedSRAM
	ld a, [sGXBreedFlags]
	ld b, a
	call DisableBreedSRAM
	bit BIT_BREED_EVERSTONE_GIVEN, b
	call z, GiveEverstone ; (B7.7: his first conversation, then once and for all; the script goes on after it)
	call BreedingUpdate ; (idempotent: a pair kept before the draw existed, or a block that lost its flags, starts it now)
	call EnableBreedSRAM
	ld a, [sGXBreedFlags]
	ld b, a
	ld a, [sGXDayCare2InUse]
	ld c, a
	ld a, [sGXCompatibility]
	ld d, a
	call DisableBreedSRAM
	ld a, [wDayCareInUse]
	and c
	jr z, .noPair
	bit BIT_BREED_EGG_READY, b
	jr nz, .egg
	; no egg yet: how do the two mons get along?
	ld a, d
	ld hl, OldManBrimmingText
	cp BREED_INBRED
	jr z, .print
	ld hl, OldManNoInterestText
	and a
	jr z, .print
	ld hl, OldManCareText
	cp 230
	jr nc, .print
	ld hl, OldManFriendlyText
	cp 70
	jr nc, .print
	ld hl, OldManInterestText
	jr .print
.noPair
	ld hl, OldManNoPairText
.print
	jp PrintText
.egg
	ld hl, OldManEggText
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	ld hl, OldManKeepEggText
	jr nz, .print
	ld a, [wPartyCount]
	cp PARTY_LENGTH
	ld hl, OldManNoRoomText
	jr nc, .print
	call CreateEgg
	call EnableBreedSRAM
	ld hl, sGXBreedFlags
	res BIT_BREED_EGG_READY, [hl]
	call DisableBreedSRAM
	call BreedingUpdate ; the pair can start another egg
	ld hl, OldManReceivedEggText
	call PrintText
	ld a, SFX_GET_EGG
	call PlaySoundWaitForCurrent
	ld c, 120 ; Crystal waits as long as the jingle
	call DelayFrames
	ld hl, OldManTakeCareText
	jr .print

; The old man gives the PIERRE STASE the first time he is talked to (B7.7). A full bag: he offers it
; again the next time. Either way his script goes on (the egg, BreedingUpdate): a full bag never hides an egg.
GiveEverstone:
	ld hl, OldManEverstoneText
	call PrintText
	lb bc, EVERSTONE, 1
	call GiveItem
	ld hl, OldManEverstoneNoRoomText
	jr nc, .print
	call EnableBreedSRAM
	ld hl, sGXBreedFlags
	set BIT_BREED_EVERSTONE_GIVEN, [hl]
	call DisableBreedSRAM
	ld hl, OldManEverstoneReceivedText
	call PrintText
	ld hl, OldManEverstoneUseText
.print
	jp PrintText ; (tail call: returns to DaycareOldMan)

OldManEverstoneText:
	text "Tu t'occupes bien"
	line "de tes #MON!"
	para "Tiens, un petit"
	line "cadeau pour toi."
	prompt

OldManEverstoneReceivedText:
	text "<PLAYER> reçoit:"
	line "PIERRE STASE!@"
	sound_get_key_item
	text_promptbutton
	text_end

OldManEverstoneUseText:
	text "Fais-la tenir à"
	line "un #MON: il"
	cont "n'évoluera plus."
	para "A la PENSION,"
	line "l'OEUF aura sa"
	cont "NATURE!"
	prompt

OldManEverstoneNoRoomText:
	text "Tu es trop"
	line "chargé."
	prompt

OldManNoPairText:
	text "Ma femme et moi"
	line "gardons des"
	cont "#MON. Si deux"
	cont "s'entendent bien,"
	cont "un OEUF peut"
	cont "apparaître!"
	done

OldManBrimmingText:
	text "Tes deux #MON"
	line "débordent"
	cont "d'énergie, mais"
	cont "rien de plus."
	para "Pas d'OEUF pour"
	line "le moment."
	done

OldManNoInterestText:
	text "Tes deux #MON"
	line "ne s'intéressent"
	cont "pas l'un"
	cont "à l'autre."
	para "Pas d'OEUF pour"
	line "le moment."
	done

OldManCareText:
	text "Tes deux #MON"
	line "semblent très"
	cont "bien s'entendre!"
	para "Pas d'OEUF pour"
	line "le moment."
	done

OldManFriendlyText:
	text "Tes deux #MON"
	line "sont plutôt"
	cont "amicaux entre"
	cont "eux."
	para "Pas d'OEUF pour"
	line "le moment."
	done

OldManInterestText:
	text "Tes deux #MON"
	line "se regardent avec"
	cont "un peu d'intérêt."
	para "Pas d'OEUF pour"
	line "le moment."
	done

OldManEggText:
	text "Ah, te voilà!"
	line "Tes #MON ont"
	cont "eu un OEUF!"
	para "On ne sait pas"
	line "comment, mais il"
	cont "était à la"
	cont "pension."
	para "Veux-tu le"
	line "prendre?"
	done

OldManReceivedEggText:
	text "<PLAYER> reçoit"
	line "un OEUF!@"
	text_end

OldManTakeCareText:
	text "Prends-en bien"
	line "soin!"
	done

OldManKeepEggText:
	text "Bon, je le garde."
	line "Reviens quand tu"
	cont "voudras!"
	done

OldManNoRoomText:
	text "Tu n'as plus de"
	line "place dans ton"
	cont "équipe. Reviens"
	cont "plus tard."
	done
