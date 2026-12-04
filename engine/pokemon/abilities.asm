; Abilities of the Pokémon (Batch 9, step B9.4, docs/abilities.md "Slot and species tables"): which ability a
; Pokémon has, and which slot a new Pokémon gets. Nothing here is visible yet: the battle (B9.8, B9.10), the
; status screen (B9.7) and the cable (B9.9) read these routines.
;
; The slot of a Pokémon is bits 5-6 of its nature byte (MON_NATURE): 0 = derived (a Pokémon of a save v4 or
; older), 1 = ability 1, 2 = ability 2, 3 = the hidden ability. MonAbilities holds the 3 abilities of each species.
; Every routine here is in the bank of the tables: the other banks reach them with callfar (or the `rst $30`
; hook of B9.1), which clobbers a, b, c and hl and keeps de.

; hl = the MonAbilities row of species b ([wCurSpeciesHi] = its high byte, consumed): 3 bytes, ability 1, ability 2
; (0 = none), hidden (0 = none).
; Species 0, the egg and any larger value have no ability (the row of the egg, which is all 0). Clobbers a.
; Keeps bc and de.
AbilityRow:
	push de
	push bc
	ld e, b
	call TakeSpeciesHi
	call SpeciesIsReal
	jr c, .valid
	ld de, EGG ; the egg's row
.valid
	ld hl, MonAbilities
	ld bc, 3
	call GetSpeciesTableEntry
	pop bc
	pop de
	ret

; a = the ability of species b in slot c (1, 2 or 3 = hidden; 0 counts as 1), 0 for a species without ability.
; A slot the species does not have (no ability 2, no hidden ability), and a slot whose ability is not built yet
; (above ABILITY_LAST_ACTIVE, see ABILITIES_STAGE), fall back to ability 1. Ability 1 itself is returned even when it
; is not built (a Bellsprout line has CHLOROPHYLLE there): the battle then ignores it until its stage.
; Returns hl = the MonAbilities row of the species. Keeps bc and de.
GetSpeciesAbility::
	call AbilityRow
	ld a, c
	dec a
	cp 3
	jr c, .slotKnown
	xor a ; slot 0: ability 1
.slotKnown
	push hl
	add l
	ld l, a
	jr nc, .read
	inc h
.read
	ld a, [hl]
	pop hl
	and a
	jr z, .ability1 ; the species has no such slot
	cp ABILITY_LAST_ACTIVE + 1
	ret c
.ability1
	ld a, [hl]
	ret

; hl = a box Pokémon struct (a party mon, a Pokémon of the current box, an enemy party mon).
; Returns a = its ability (ABILITY_NONE for a struct without species). Its slot is bits 5-6 of the nature byte;
; slot 0 (a Pokémon of a save v4 or older) is derived: ability 2 when the species has one and bit 0 of
; DV1 xor DV2 xor trainer ID high xor trainer ID low is set, else ability 1. The result never changes in the life
; of the Pokémon: its DVs, its trainer ID and its slot are fixed.
; Clobbers bc. Keeps de and hl.
GetMonAbility::
	push de
	push hl
	ld d, h
	ld e, l ; de = the struct
	ld a, [de] ; MON_SPECIES
	ld b, a
	ld hl, MON_SPECIES_HI ; GX 11.4: the species' high byte, for AbilityRow (consumed)
	add hl, de
	ld a, [hl]
	ld [wCurSpeciesHi], a
	ld hl, MON_NATURE
	add hl, de
	ld a, [hl]
	and ABILITY_SLOT_MASK
	swap a
	srl a ; bits 5-6 -> 0-1
	ld c, a
	jr nz, .slotKnown
	ld hl, MON_DVS
	add hl, de
	ld a, [hli]
	xor [hl] ; DV1 xor DV2
	ld c, a
	ld hl, MON_OTID
	add hl, de
	ld a, [hli]
	xor [hl]
	xor c ; ... xor ID high xor ID low
	and 1
	inc a
	ld c, a ; slot 1 or 2 (GetSpeciesAbility falls back to 1 when there is no ability 2)
.slotKnown
	call GetSpeciesAbility
	pop hl
	pop de
	ret

; The slot of a new Pokémon (docs/batch9-plan.md "Storage and choice of the slot"). It is called by the one routine
; that fills the GX bytes of a new Pokémon (B9.3), which ORs the result into the nature byte.
; b = the species, c = the origin (ABILITY_ORIGIN_*), d = the boss_natures byte (ABILITY_ORIGIN_BOSS only).
; A trainer's Pokémon is decided by the species, wTrainerNo and the party slot being added (hNewPartyLength - 1),
; the same inputs as TrainerNatureHash: the same team has the same abilities at every fight.
; Returns a = ABILITY_SLOT_1, ABILITY_SLOT_2 or ABILITY_SLOT_HIDDEN (bits 5-6 in place, nothing else set).
; Slot 2 is only given to a species that has an ability 2, and the hidden slot to one that has a hidden ability,
; whatever ABILITIES_STAGE says: the stored slot does not depend on the stage, only what it means does.
; Keeps bc, de and hl.
GetNewMonAbilitySlot::
	push bc
	push hl
	call AbilityRow
	ld a, c
	cp ABILITY_ORIGIN_TRADE
	jr z, .slot1
	cp ABILITY_ORIGIN_BOSS
	jr z, .boss
	cp ABILITY_ORIGIN_TRAINER
	jr z, .trainer
IF ABILITIES_STAGE >= 2
	cp ABILITY_ORIGIN_ALPHA
	jr nz, .wild
	ld a, 3
	call .has
	jr z, .wild ; no hidden ability: as a wild Pokémon
	ld a, 3
	jr .done
ENDC
.wild ; wild, static encounter, gift, egg (until B9.10), alpha (until stage II)
	call Random
	and 1
	jr .pick1or2
.boss
	ld a, d
	and ABILITY_SLOT_MASK
	jr z, .trainer ; no slot in the byte: as a regular trainer
	swap a
	srl a ; 1-3
	ld b, a
	call .has
	ld a, b
	jr nz, .done
	jr .slot1 ; a slot the species does not have: ability 1
.trainer
	ldh a, [hNewPartyLength]
	dec a
	ld c, a
	ld a, [wTrainerNo]
	xor c
	xor b
	and 1
.pick1or2 ; a = 0 or 1: slot 1, or slot 2 when the species has one
	inc a
	ld b, a
	call .has
	ld a, b
	jr nz, .done
.slot1
	ld a, 1
.done
	swap a
	add a ; slot << 5
	pop hl
	pop bc
	ret

; a = a slot (1-3): nz if the row at hl has an ability in it. Clobbers a. Keeps hl and bc.
.has
	dec a
	push hl
	add l
	ld l, a
	jr nc, .hasRead
	inc h
.hasRead
	ld a, [hl]
	pop hl
	and a
	ret

; a = a Mega Evolution form (MEGA_*): the ability it has (MegaAbilities), 0 when the form keeps the ability of its
; Pokémon: for a form outside the table, and for an ability that is not built yet (above ABILITY_LAST_ACTIVE, the
; same compare as GetSpeciesAbility's). Clobbers hl.
GetMegaAbility::
	dec a
	cp NUM_MEGA_FORMS
	jr nc, .none
	ld hl, MegaAbilities
	add l
	ld l, a
	jr nc, .read
	inc h
.read
	ld a, [hl]
	cp ABILITY_LAST_ACTIVE + 1
	ret c
.none
	xor a
	ret

; B9.8: e = a side (0: the player's active Pokémon, 1: the enemy's). Stores its ability in the battle cache
; (wPlayerAbility / wEnemyAbility), 0 when abilities are off (GEN 1 rules, link battle). The player's comes from its
; party struct; the enemy's from its species and the slot of wEnemyMonNature (a wild Pokémon and a trainer's alike); a
; Mega form that is on the field has the ability of its form (GetMegaAbility). Keeps de.
CacheBattleAbility::
	call ModernRulesActive
	ld a, 0
	jr z, .store
	ld a, e
	and a
	jr nz, .enemy
	ld a, [wPlayerMonNumber]
	ld hl, wPartyMon1
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	call GetMonAbility
	ld b, a
	ld a, [wPlayerMegaForm]
	and a
	jr z, .playerDone
	ld a, [wPlayerMegaSlot]
	ld c, a
	ld a, [wPlayerMonNumber]
	inc a
	cp c
	jr nz, .playerDone
	ld a, [wPlayerMegaForm]
	call GetMegaAbility
	and a
	jr z, .playerDone
	ld b, a
.playerDone
	ld a, b
	jr .store
.enemy
	ld a, [wEnemyMonNature]
	and ABILITY_SLOT_MASK
	swap a
	srl a
	ld c, a
	ld a, [wEnemyMonSpeciesHi] ; GX 11.4 c: the species word (AbilityRow consumes the high byte)
	ld [wCurSpeciesHi], a
	ld a, [wEnemyMonSpecies]
	ld b, a
	call GetSpeciesAbility
	ld b, a
	ld a, [wEnemyMegaForm]
	and a
	jr z, .enemyDone
	ld a, [wEnemyMegaSlot]
	ld c, a
	ld a, [wEnemyMonPartyPos]
	inc a
	cp c
	jr nz, .enemyDone
	ld a, [wEnemyMegaForm]
	call GetMegaAbility
	and a
	jr z, .enemyDone
	ld b, a
.enemyDone
	ld a, b
.store
	ld hl, wPlayerAbility
	ld c, a
	ld a, e
	and a
	jr z, .write
	inc hl
.write
	ld [hl], c
	ret
