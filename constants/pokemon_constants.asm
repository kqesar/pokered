; pokemon ids
; indexes for:
; - MonsterNames (see data/pokemon/names.asm)
; - EvosMovesPointerTable (see data/pokemon/evos_moves.asm)
; - CryData (see data/pokemon/cries.asm)
; - PokedexOrder (see data/pokemon/dex_order.asm)
; - PokedexEntryPointers (see data/pokemon/dex_entries.asm)
	const_def
	const NO_MON             ; $00
	const RHYDON             ; $01
	const KANGASKHAN         ; $02
	const NIDORAN_M          ; $03
	const CLEFAIRY           ; $04
	const SPEAROW            ; $05
	const VOLTORB            ; $06
	const NIDOKING           ; $07
	const SLOWBRO            ; $08
	const IVYSAUR            ; $09
	const EXEGGUTOR          ; $0A
	const LICKITUNG          ; $0B
	const EXEGGCUTE          ; $0C
	const GRIMER             ; $0D
	const GENGAR             ; $0E
	const NIDORAN_F          ; $0F
	const NIDOQUEEN          ; $10
	const CUBONE             ; $11
	const RHYHORN            ; $12
	const LAPRAS             ; $13
	const ARCANINE           ; $14
	const MEW                ; $15
	const GYARADOS           ; $16
	const SHELLDER           ; $17
	const TENTACOOL          ; $18
	const GASTLY             ; $19
	const SCYTHER            ; $1A
	const STARYU             ; $1B
	const BLASTOISE          ; $1C
	const PINSIR             ; $1D
	const TANGELA            ; $1E
	const STEELIX            ; $1F
	const PICHU              ; $20
	const GROWLITHE          ; $21
	const ONIX               ; $22
	const FEAROW             ; $23
	const PIDGEY             ; $24
	const SLOWPOKE           ; $25
	const KADABRA            ; $26
	const GRAVELER           ; $27
	const CHANSEY            ; $28
	const MACHOKE            ; $29
	const MR_MIME            ; $2A
	const HITMONLEE          ; $2B
	const HITMONCHAN         ; $2C
	const ARBOK              ; $2D
	const PARASECT           ; $2E
	const PSYDUCK            ; $2F
	const DROWZEE            ; $30
	const GOLEM              ; $31
	const CLEFFA             ; $32
	const MAGMAR             ; $33
	const IGGLYBUFF          ; $34
	const ELECTABUZZ         ; $35
	const MAGNETON           ; $36
	const KOFFING            ; $37
	const CROBAT             ; $38
	const MANKEY             ; $39
	const SEEL               ; $3A
	const DIGLETT            ; $3B
	const TAUROS             ; $3C
	const BELLOSSOM          ; $3D
	const POLITOED           ; $3E
	const ESPEON             ; $3F
	const FARFETCHD          ; $40
	const VENONAT            ; $41
	const DRAGONITE          ; $42
	const UMBREON            ; $43
	const SLOWKING           ; $44
	const SCIZOR             ; $45
	const DODUO              ; $46
	const POLIWAG            ; $47
	const JYNX               ; $48
	const MOLTRES            ; $49
	const ARTICUNO           ; $4A
	const ZAPDOS             ; $4B
	const DITTO              ; $4C
	const MEOWTH             ; $4D
	const KRABBY             ; $4E
	const KINGDRA            ; $4F
	const PORYGON2           ; $50
	const TYROGUE            ; $51
	const VULPIX             ; $52
	const NINETALES          ; $53
	const PIKACHU            ; $54
	const RAICHU             ; $55
	const HITMONTOP          ; $56
	const SMOOCHUM           ; $57
	const DRATINI            ; $58
	const DRAGONAIR          ; $59
	const KABUTO             ; $5A
	const KABUTOPS           ; $5B
	const HORSEA             ; $5C
	const SEADRA             ; $5D
	const ELEKID             ; $5E
	const MAGBY              ; $5F
	const SANDSHREW          ; $60
	const SANDSLASH          ; $61
	const OMANYTE            ; $62
	const OMASTAR            ; $63
	const JIGGLYPUFF         ; $64
	const WIGGLYTUFF         ; $65
	const EEVEE              ; $66
	const FLAREON            ; $67
	const JOLTEON            ; $68
	const VAPOREON           ; $69
	const MACHOP             ; $6A
	const ZUBAT              ; $6B
	const EKANS              ; $6C
	const PARAS              ; $6D
	const POLIWHIRL          ; $6E
	const POLIWRATH          ; $6F
	const WEEDLE             ; $70
	const KAKUNA             ; $71
	const BEEDRILL           ; $72
	const BLISSEY            ; $73
	const DODRIO             ; $74
	const PRIMEAPE           ; $75
	const DUGTRIO            ; $76
	const VENOMOTH           ; $77
	const DEWGONG            ; $78
	const LARVITAR           ; $79
	const PUPITAR            ; $7A
	const CATERPIE           ; $7B
	const METAPOD            ; $7C
	const BUTTERFREE         ; $7D
	const MACHAMP            ; $7E
	const TYRANITAR          ; $7F
	const GOLDUCK            ; $80
	const HYPNO              ; $81
	const GOLBAT             ; $82
	const MEWTWO             ; $83
	const SNORLAX            ; $84
	const MAGIKARP           ; $85
	const ARON               ; $86
	const LAIRON             ; $87
	const MUK                ; $88
	const AGGRON             ; $89
	const KINGLER            ; $8A
	const CLOYSTER           ; $8B
	const BAGON              ; $8C
	const ELECTRODE          ; $8D
	const CLEFABLE           ; $8E
	const WEEZING            ; $8F
	const PERSIAN            ; $90
	const MAROWAK            ; $91
	const SHELGON            ; $92
	const HAUNTER            ; $93
	const ABRA               ; $94
	const ALAKAZAM           ; $95
	const PIDGEOTTO          ; $96
	const PIDGEOT            ; $97
	const STARMIE            ; $98
	const BULBASAUR          ; $99
	const VENUSAUR           ; $9A
	const TENTACRUEL         ; $9B
	const SALAMENCE          ; $9C
	const GOLDEEN            ; $9D
	const SEAKING            ; $9E
	const MIME_JR            ; $9F
	const HAPPINY            ; $A0
	const MUNCHLAX           ; $A1
	const MAGNEZONE          ; $A2
	const PONYTA             ; $A3
	const RAPIDASH           ; $A4
	const RATTATA            ; $A5
	const RATICATE           ; $A6
	const NIDORINO           ; $A7
	const NIDORINA           ; $A8
	const GEODUDE            ; $A9
	const PORYGON            ; $AA
	const AERODACTYL         ; $AB
	const LICKILICKY         ; $AC
	const MAGNEMITE          ; $AD
	const RHYPERIOR          ; $AE
	const TANGROWTH          ; $AF
	const CHARMANDER         ; $B0
	const SQUIRTLE           ; $B1
	const CHARMELEON         ; $B2
	const WARTORTLE          ; $B3
	const CHARIZARD          ; $B4
	const ELECTIVIRE         ; $B5
	const FOSSIL_KABUTOPS    ; $B6
	const FOSSIL_AERODACTYL  ; $B7
	const MON_GHOST          ; $B8
	const ODDISH             ; $B9
	const GLOOM              ; $BA
	const VILEPLUME          ; $BB
	const BELLSPROUT         ; $BC
	const WEEPINBELL         ; $BD
	const VICTREEBEL         ; $BE
	const MAGMORTAR          ; $BF
	const LEAFEON            ; $C0
	const GLACEON            ; $C1
	const PORYGON_Z          ; $C2
	const SYLVEON            ; $C3
	const ANNIHILAPE         ; $C4

DEF NUM_POKEMON_INDEXES EQU const_value - 1

; Egg pseudo-species (Batch 6, see docs/breeding.md): the party / box species list holds it
; in place of the real species (as in Gen 2); the mon struct keeps the real species.
; It is not a Pokédex species: the tables indexed by species have an entry for it, but
; the rest of the data (stats, Pokédex entry, cry, icon family) has none.
DEF EGG EQU NUM_POKEMON_INDEXES + 1

; 16-bit species (GX 11.4, model H: docs/species16.md, docs/save-v6-plan.md).
; A species id is a word. Kanto keeps $01-NUM_POKEMON_INDEXES and EGG; every new species is
; FIRST_NEW_SPECIES + k, in Pokédex order: its Pokédex number is FIRST_NEW_DEX + k (the id is the
; Pokédex order, so no table links them). $0100 is never a species (its low byte would be 0).
; The low byte of a new id is never $00, EGG ($C5) or $FF either: the 8-bit species lists keep only the
; low byte, where those three are an empty slot, the egg marker and the list terminator.
DEF FIRST_NEW_SPECIES EQU $0101
; The 94 Johto species (Lot 13a: tools/gx/johto_species/wire.py): FIRST_NEW_SPECIES + k in national Pokédex order, DEF CHIKORITA ... DEF DUDUNSPARCE
INCLUDE "constants/johto_species_constants.asm"
; The debug ROM carries 3 test species AFTER them (clones of existing data, ids whose low byte is a Kanto species, so an access
; that still reads 8 bits shows the wrong species); the release carries none. Their Pokédex numbers are 288-290.
DEF TEST_MON_1 EQU FIRST_NEW_SPECIES + NUM_JOHTO_SPECIES     ; $015F, data of BULBASAUR
DEF TEST_MON_2 EQU FIRST_NEW_SPECIES + NUM_JOHTO_SPECIES + 1 ; $0160, data of CHARIZARD
DEF TEST_MON_3 EQU FIRST_NEW_SPECIES + NUM_JOHTO_SPECIES + 2 ; $0161, data of MEWTWO
IF DEF(_DEBUG)
DEF NUM_NEW_SPECIES EQU NUM_JOHTO_SPECIES + 3
ELSE
DEF NUM_NEW_SPECIES EQU NUM_JOHTO_SPECIES
ENDC
; Tables indexed by species have one row per slot: slots 1..EGG are the ids, then the new species follow EGG.
; SPECIES_SLOT_SHIFT is what SpeciesToSlot subtracts from an id of FIRST_NEW_SPECIES and above.
DEF NUM_SPECIES_SLOTS EQU EGG + NUM_NEW_SPECIES
DEF SPECIES_SLOT_SHIFT EQU FIRST_NEW_SPECIES - (EGG + 1)

; bit arrays over the species slots (Move Tutor compatibility): bit slot - 1
DEF TUTOR_FLAGS_LENGTH EQU (NUM_SPECIES_SLOTS + 7) / 8
; the bits of the test species (the debug ROM's last 3 slots) in the last byte of a row: the row holds one bit per slot, the Johto species
; first, so the test species are the top 3 bits of the species. 0 in the release.
DEF TUTOR_TEST_FIRST_BIT EQU EGG + NUM_JOHTO_SPECIES ; the bit index of TEST_MON_1: slot EGG + 94 + 1, bit slot - 1
IF DEF(_DEBUG)
DEF TUTOR_TEST_BITS EQU ((1 << (NUM_NEW_SPECIES - NUM_JOHTO_SPECIES)) - 1) << (TUTOR_TEST_FIRST_BIT % 8)
	ASSERT TUTOR_TEST_FIRST_BIT / 8 == TUTOR_FLAGS_LENGTH - 1 && (TUTOR_TEST_FIRST_BIT % 8) + 3 <= 8, "the test species' tutor bits are in the last byte"
ELSE
DEF TUTOR_TEST_BITS EQU 0
ENDC

; starters
DEF STARTER1 EQU CHARMANDER
DEF STARTER2 EQU SQUIRTLE
DEF STARTER3 EQU BULBASAUR

; ghost Marowak in Pokémon Tower
DEF RESTLESS_SOUL EQU MAROWAK
