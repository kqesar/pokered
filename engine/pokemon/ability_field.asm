; The effects of abilities outside the battle (Batch 9, step B9.10, docs/abilities.md "Field effects"): the lead's
; SYNCHRO and OEIL COMPOSE at a wild encounter, CORPS ARDENT at the egg cycle, RAMASSAGE after a battle, and the ability
; an egg inherits. They share the section "Abilities" with the tables: GetMonAbility is a plain call, and the callers in
; other banks reach them through `gxhook` (docs/hooks.md) or `callfar` (which loses a, b, c, hl and keeps de).
;
; Every effect but the egg's ability is off under GEN 1 rules and in a link battle (ModernRulesActive), like the
; abilities in battle: the rule set the player chose decides what an ability does everywhere. The lead is the first
; Pokémon of the party, whatever its HP (Gen 3-4); an egg has no ability.

DEF ABILITY_SYNCHRO_NATURE_RATE EQU 128 ; out of 256: 50 %
DEF ABILITY_PICKUP_RATE         EQU 26  ; out of 256: 10 % per Pokémon with RAMASSAGE, after a won battle
DEF ABILITY_COMPOUND_COMMON     EQU 153 ; OEIL COMPOSE: the wild item roll below this the common item (60 %)...
DEF ABILITY_COMPOUND_RARE       EQU 204 ; ... below this the rare one (20 %)
DEF ABILITY_EGG_HIDDEN_RATE     EQU 153 ; a hidden-ability parent passes it on 60 % of the time
DEF ABILITY_EGG_SAME_RATE       EQU 205 ; a parent with a normal ability passes its slot on 80 % of the time

; Returns a = the ability of the lead, 0 when abilities are off or the lead is an egg. Clobbers bc, hl.
LeadAbility:
	call ModernRulesActive
	ret z
	ld a, [wPartyCount]
	and a
	ret z
	ld a, [wPartySpecies] ; species-lo ok (EGG test)
	cp EGG
	jr z, .none
	ld hl, wPartyMon1
	jp GetMonAbility
.none
	xor a
	ret

; HOOK_ABILITY_WILD_NATURE, in PickEnemyMonDVsAndNature: a = the random nature of a wild Pokémon. SYNCHRO on the lead gives
; the wild Pokémon the lead's own nature half of the time (a wild or static encounter; not a gift). Returns a = the nature.
; Keeps bc, de, hl.
AbilityWildNature::
	push bc
	push de
	push hl
	push af ; the random nature
	ld a, [wIsInBattle]
	dec a ; WILD_BATTLE
	jr nz, .keep
	call LeadAbility
	cp ABILITY_SYNCHRONIZE
	jr nz, .keep
	call Random
	cp ABILITY_SYNCHRO_NATURE_RATE
	jr nc, .keep
	ld a, [wPartyMon1Nature]
	bit BIT_NATURE_V4, a
	jr z, .keep
	and NATURE_MASK
	cp NUM_NATURES
	jr nc, .keep
	ld b, a
	pop af
	ld a, b
	jr .out
.keep
	pop af
.out
	pop hl
	pop de
	pop bc
	ret

; callfar from HeldWildRoll: d and e = the thresholds of the wild item roll (a draw below d is the common item, below e the
; rare one). OEIL COMPOSE on the lead makes them 60 % and 60 + 20 % (153 and 204 of 256). Returns de. Clobbers a, bc, hl.
WildItemRates::
	push de
	call LeadAbility
	pop de
	cp ABILITY_COMPOUND_EYES
	ret nz
	ld d, ABILITY_COMPOUND_COMMON
	ld e, ABILITY_COMPOUND_RARE
	ret

; HOOK_ABILITY_EGG_CYCLE, in HappinessStep: one egg cycle (256 steps). CORPS ARDENT on any Pokémon of the party makes it two
; (Gen 3-4: the eggs hatch twice as fast). Returns carry if an egg is due, as EggStep does.
AbilityEggCycle::
	callfar EggStep
	push af
	call ModernRulesActive
	jr z, .one
	call PartyHasFlameBody
	jr nc, .one
	callfar EggStep ; an egg at 1 is due after the first, and an egg that is due stays due
	pop bc ; c = the flags of the first cycle
	ret c
	bit 4, c ; its carry
	ret z
	scf
	ret
.one
	pop af
	ret

; Carry = a Pokémon of the party that is not an egg has CORPS ARDENT. Clobbers a, bc, hl.
PartyHasFlameBody:
	ld a, [wPartyCount]
	and a
	ret z
	ld b, a
	ld c, 0
.loop
	ld a, c
	call IsPartyMonEgg
	jr z, .next
	push bc
	ld hl, wPartyMon1
	ld a, c
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	call GetMonAbility
	pop bc
	cp ABILITY_FLAME_BODY
	jr z, .found
.next
	inc c
	dec b
	jr nz, .loop
	and a
	ret
.found
	scf
	ret

; HOOK_ABILITY_AFTER_BATTLE, in EndOfBattle (a battle that was won): each Pokémon of the party that has RAMASSAGE and holds
; nothing picks up an item 10 % of the time, from the row of its level (AbilityPickupItems). Keeps all.
AbilityAfterBattle::
	push af
	push bc
	push de
	push hl
	call ModernRulesActive
	jr z, .done
	ld a, [wPartyCount]
	and a
	jr z, .done
	ld a, [wWhichPokemon]
	push af
	ld a, [wPartyCount]
	ld b, a
	ld c, 0
.loop
	push bc
	call .try
	pop bc
	inc c
	dec b
	jr nz, .loop
	pop af
	ld [wWhichPokemon], a
.done
	pop hl
	pop de
	pop bc
	pop af
	ret

; c = the index of a party Pokémon. Clobbers all.
.try
	ld a, c
	ld [wWhichPokemon], a
	call IsPartyMonEgg
	ret z
	ld hl, wPartyMon1
	ld a, c
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	push hl ; the struct
	call GetMonAbility
	pop hl
	cp ABILITY_PICKUP
	ret nz
	ld de, MON_ITEM
	add hl, de
	ld a, [hl]
	and a
	ret nz
	call Random
	cp ABILITY_PICKUP_RATE
	ret nc
	ld de, MON_LEVEL - MON_ITEM
	add hl, de
	ld a, [hl] ; its level: the row of the table, 20 levels each
	ld b, 0
	cp 20
	jr c, .gotRow
	inc b
	cp 40
	jr c, .gotRow
	inc b
	cp 60
	jr c, .gotRow
	inc b
.gotRow
	ld a, b
	add a
	add a
	add a ; 8 items per row
	ld b, a
	call Random
	and 7
	add b
	ld e, a
	ld d, 0
	ld hl, AbilityPickupItems
	add hl, de
	ld a, [hl]
	push af ; the item
	ld a, [wWhichPokemon]
	ld hl, wPartyMon1Item
	ld bc, PARTYMON_STRUCT_LENGTH
	call AddNTimes
	pop af
	ld [hl], a
	ld [wNamedObjectIndex], a
	call GetPartyMonName2
	ld hl, wNameBuffer
	ld de, wStringBuffer
	ld bc, NAME_LENGTH
	call CopyData
	call GetItemName
	ld hl, AbilityPickupText
	jp PrintText

; The items RAMASSAGE finds, 8 per row (the level / 20, the last row from level 60), several times the cheap ones: the
; potions and the balls of the early game first, the heals and the rarer items later. Holdable items only.
AbilityPickupItems:
	db POTION, ANTIDOTE, POKE_BALL, ESCAPE_ROPE, POTION, REPEL, ANTIDOTE, POKE_BALL
	db POTION, SUPER_POTION, GREAT_BALL, AWAKENING, PARLYZ_HEAL, BURN_HEAL, ICE_HEAL, SUPER_REPEL
	db SUPER_POTION, HYPER_POTION, GREAT_BALL, FULL_HEAL, REVIVE, ETHER, MAX_REPEL, ESCAPE_ROPE
	db HYPER_POTION, ULTRA_BALL, FULL_HEAL, REVIVE, MAX_ETHER, ELIXER, MAX_REPEL, PP_UP

AbilityPickupText: ; "NOM ramasse / OBJET!" (a nickname of 10 letters and " ramasse" fill the row)
	text_ram wStringBuffer
	text " ramasse"
	line "@"
	text_ram wNameBuffer
	text "!"
	prompt

; HOOK_EGG_ABILITY, in CreateEgg (breeding.asm): a = the ability slot (bits 5-6, in place) of the parent that gives the
; species, b = the species of the egg. Returns a = the egg's slot, in place. A parent with the hidden ability passes it on
; 60 % of the time when the species has one, else the egg gets ability 1 or 2 at random; a parent with ability 1 or 2 passes
; its slot on 80 % of the time, else the egg gets the other. A slot the species does not have is slot 1. The stored slot does
; not depend on ABILITIES_STAGE. Keeps bc, de, hl.
GetEggAbilitySlot::
	push bc
	push hl
	ld c, a
	call AbilityRow ; hl = the row of species b
	ld a, c
	cp ABILITY_SLOT_HIDDEN
	jr z, .hiddenParent
	call Random
	cp ABILITY_EGG_SAME_RATE
	ld a, c
	jr c, .check
	xor ABILITY_SLOT_1 | ABILITY_SLOT_2 ; the other normal slot
	jr .check
.hiddenParent
	call Random
	cp ABILITY_EGG_HIDDEN_RATE
	jr nc, .normal
	ld a, ABILITY_SLOT_HIDDEN
	call .has
	jr nz, .done
.normal
	call Random
	and 1
	ld a, ABILITY_SLOT_1
	jr z, .check
	ld a, ABILITY_SLOT_2
.check
	call .has
	jr nz, .done
	ld a, ABILITY_SLOT_1
.done
	pop hl
	pop bc
	ret

; a = a slot in place: nz if the row at hl has it. Returns a unchanged, clobbers b.
.has
	ld b, a
	swap a
	srl a ; 1-3
	dec a
	push hl
	add l
	ld l, a
	jr nc, .read
	inc h
.read
	ld a, [hl]
	and a
	pop hl
	ld a, b
	ret
