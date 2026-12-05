; Evos+moves data structure:
; - Evolution methods (the species is a word, see macros/data.asm: evo_species):
;    * db EVOLVE_LEVEL, level                          ; evo_species SPECIES
;    * db EVOLVE_ITEM, used item, min level (1)        ; evo_species SPECIES
;    * db EVOLVE_TRADE, min level (1)                  ; evo_species SPECIES
;    * db EVOLVE_STAT, level, ATK_GT_DEF / ATK_LT_DEF / ATK_EQ_DEF ; evo_species SPECIES
;    * db EVOLVE_HAPPINESS, TR_ANYTIME / TR_MORNDAY / TR_NITE      ; evo_species SPECIES
;   (an entry is 4 or 5 bytes, none of them 0)
; - db 0 ; no more evolutions
; - Learnset (in increasing level order):
;    * db level, move
; - db 0 ; no more level-up moves

IF DEF(_DEBUG) ; the evolution chain of the test species, across 255 (the macro of FARFETCHD's row comes from it)
INCLUDE "data/pokemon/evos_moves_test.asm"
ENDC

EvosMovesPointerTable:
	table_width 2
	dw RhydonEvosMoves
	dw KangaskhanEvosMoves
	dw NidoranMEvosMoves
	dw ClefairyEvosMoves
	dw SpearowEvosMoves
	dw VoltorbEvosMoves
	dw NidokingEvosMoves
	dw SlowbroEvosMoves
	dw IvysaurEvosMoves
	dw ExeggutorEvosMoves
	dw LickitungEvosMoves
	dw ExeggcuteEvosMoves
	dw GrimerEvosMoves
	dw GengarEvosMoves
	dw NidoranFEvosMoves
	dw NidoqueenEvosMoves
	dw CuboneEvosMoves
	dw RhyhornEvosMoves
	dw LaprasEvosMoves
	dw ArcanineEvosMoves
	dw MewEvosMoves
	dw GyaradosEvosMoves
	dw ShellderEvosMoves
	dw TentacoolEvosMoves
	dw GastlyEvosMoves
	dw ScytherEvosMoves
	dw StaryuEvosMoves
	dw BlastoiseEvosMoves
	dw PinsirEvosMoves
	dw TangelaEvosMoves
	dw SteelixEvosMoves
	dw PichuEvosMoves
	dw GrowlitheEvosMoves
	dw OnixEvosMoves
	dw FearowEvosMoves
	dw PidgeyEvosMoves
	dw SlowpokeEvosMoves
	dw KadabraEvosMoves
	dw GravelerEvosMoves
	dw ChanseyEvosMoves
	dw MachokeEvosMoves
	dw MrMimeEvosMoves
	dw HitmonleeEvosMoves
	dw HitmonchanEvosMoves
	dw ArbokEvosMoves
	dw ParasectEvosMoves
	dw PsyduckEvosMoves
	dw DrowzeeEvosMoves
	dw GolemEvosMoves
	dw CleffaEvosMoves
	dw MagmarEvosMoves
	dw IgglybuffEvosMoves
	dw ElectabuzzEvosMoves
	dw MagnetonEvosMoves
	dw KoffingEvosMoves
	dw CrobatEvosMoves
	dw MankeyEvosMoves
	dw SeelEvosMoves
	dw DiglettEvosMoves
	dw TaurosEvosMoves
	dw BellossomEvosMoves
	dw PolitoedEvosMoves
	dw EspeonEvosMoves
	dw FarfetchdEvosMoves
	dw VenonatEvosMoves
	dw DragoniteEvosMoves
	dw UmbreonEvosMoves
	dw SlowkingEvosMoves
	dw ScizorEvosMoves
	dw DoduoEvosMoves
	dw PoliwagEvosMoves
	dw JynxEvosMoves
	dw MoltresEvosMoves
	dw ArticunoEvosMoves
	dw ZapdosEvosMoves
	dw DittoEvosMoves
	dw MeowthEvosMoves
	dw KrabbyEvosMoves
	dw KingdraEvosMoves
	dw Porygon2EvosMoves
	dw TyrogueEvosMoves
	dw VulpixEvosMoves
	dw NinetalesEvosMoves
	dw PikachuEvosMoves
	dw RaichuEvosMoves
	dw HitmontopEvosMoves
	dw SmoochumEvosMoves
	dw DratiniEvosMoves
	dw DragonairEvosMoves
	dw KabutoEvosMoves
	dw KabutopsEvosMoves
	dw HorseaEvosMoves
	dw SeadraEvosMoves
	dw ElekidEvosMoves
	dw MagbyEvosMoves
	dw SandshrewEvosMoves
	dw SandslashEvosMoves
	dw OmanyteEvosMoves
	dw OmastarEvosMoves
	dw JigglypuffEvosMoves
	dw WigglytuffEvosMoves
	dw EeveeEvosMoves
	dw FlareonEvosMoves
	dw JolteonEvosMoves
	dw VaporeonEvosMoves
	dw MachopEvosMoves
	dw ZubatEvosMoves
	dw EkansEvosMoves
	dw ParasEvosMoves
	dw PoliwhirlEvosMoves
	dw PoliwrathEvosMoves
	dw WeedleEvosMoves
	dw KakunaEvosMoves
	dw BeedrillEvosMoves
	dw BlisseyEvosMoves
	dw DodrioEvosMoves
	dw PrimeapeEvosMoves
	dw DugtrioEvosMoves
	dw VenomothEvosMoves
	dw DewgongEvosMoves
	dw LarvitarEvosMoves
	dw PupitarEvosMoves
	dw CaterpieEvosMoves
	dw MetapodEvosMoves
	dw ButterfreeEvosMoves
	dw MachampEvosMoves
	dw TyranitarEvosMoves
	dw GolduckEvosMoves
	dw HypnoEvosMoves
	dw GolbatEvosMoves
	dw MewtwoEvosMoves
	dw SnorlaxEvosMoves
	dw MagikarpEvosMoves
	dw AronEvosMoves
	dw LaironEvosMoves
	dw MukEvosMoves
	dw AggronEvosMoves
	dw KinglerEvosMoves
	dw CloysterEvosMoves
	dw BagonEvosMoves
	dw ElectrodeEvosMoves
	dw ClefableEvosMoves
	dw WeezingEvosMoves
	dw PersianEvosMoves
	dw MarowakEvosMoves
	dw ShelgonEvosMoves
	dw HaunterEvosMoves
	dw AbraEvosMoves
	dw AlakazamEvosMoves
	dw PidgeottoEvosMoves
	dw PidgeotEvosMoves
	dw StarmieEvosMoves
	dw BulbasaurEvosMoves
	dw VenusaurEvosMoves
	dw TentacruelEvosMoves
	dw SalamenceEvosMoves
	dw GoldeenEvosMoves
	dw SeakingEvosMoves
	dw MimeJrEvosMoves
	dw HappinyEvosMoves
	dw MunchlaxEvosMoves
	dw MagnezoneEvosMoves
	dw PonytaEvosMoves
	dw RapidashEvosMoves
	dw RattataEvosMoves
	dw RaticateEvosMoves
	dw NidorinoEvosMoves
	dw NidorinaEvosMoves
	dw GeodudeEvosMoves
	dw PorygonEvosMoves
	dw AerodactylEvosMoves
	dw LickilickyEvosMoves
	dw MagnemiteEvosMoves
	dw RhyperiorEvosMoves
	dw TangrowthEvosMoves
	dw CharmanderEvosMoves
	dw SquirtleEvosMoves
	dw CharmeleonEvosMoves
	dw WartortleEvosMoves
	dw CharizardEvosMoves
	dw ElectivireEvosMoves
	dw FossilKabutopsEvosMoves
	dw FossilAerodactylEvosMoves
	dw MonGhostEvosMoves
	dw OddishEvosMoves
	dw GloomEvosMoves
	dw VileplumeEvosMoves
	dw BellsproutEvosMoves
	dw WeepinbellEvosMoves
	dw VictreebelEvosMoves
	dw MagmortarEvosMoves
	dw LeafeonEvosMoves
	dw GlaceonEvosMoves
	dw PorygonZEvosMoves
	dw SylveonEvosMoves
	dw AnnihilapeEvosMoves
	dw EggEvosMoves
INCLUDE "data/pokemon/johto/evos_pointers.asm"
IF DEF(_DEBUG) ; the test species of the debug ROM: the learnsets of their clones, the evolutions of data/pokemon/evos_moves_test.asm
	dw TestMon1EvosMoves ; TEST_MON_1 (learnset of BULBASAUR)
	dw TestMon2EvosMoves ; TEST_MON_2 (learnset of CHARIZARD)
	dw TestMon3EvosMoves ; TEST_MON_3 (learnset of MEWTWO)
ENDC
	assert_table_length NUM_SPECIES_SLOTS

EggEvosMoves: ; no evolution, no level-up move
	db 0
	db 0

RhydonEvosMoves:
; Evolutions
	db EVOLVE_ITEM, PROTECTOR, 1
	evo_species RHYPERIOR
	db 0
; Learnset
	db 30, STOMP
	db 35, TAIL_WHIP
	db 40, FURY_ATTACK
	db 48, HORN_DRILL
	db 55, LEER
	db 64, TAKE_DOWN
	db 0

KangaskhanEvosMoves:
; Evolutions
	db 0
; Learnset
	db 26, BITE
	db 31, TAIL_WHIP
	db 36, CRUNCH
	db 36, MEGA_PUNCH
	db 41, LEER
	db 46, DIZZY_PUNCH
	db 48, OUTRAGE
	db 0

NidoranMEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 16
	evo_species NIDORINO
	db 0
; Learnset
	db 8, HORN_ATTACK
	db 14, POISON_STING
	db 21, FOCUS_ENERGY
	db 29, FURY_ATTACK
	db 36, HORN_DRILL
	db 43, DOUBLE_KICK
	db 0

ClefairyEvosMoves:
; Evolutions
	db EVOLVE_ITEM, MOON_STONE, 1
	evo_species CLEFABLE
	db 0
; Learnset
	db 13, SING
	db 18, DOUBLESLAP
	db 24, MINIMIZE
	db 31, METRONOME
	db 32, METEOR_MASH
	db 39, DEFENSE_CURL
	db 44, MOONBLAST
	db 48, LIGHT_SCREEN
	db 0

SpearowEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 20
	evo_species FEAROW
	db 0
; Learnset
	db 9, LEER
	db 15, FURY_ATTACK
	db 22, MIRROR_MOVE
	db 29, DRILL_PECK
	db 36, AGILITY
	db 0

VoltorbEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 30
	evo_species ELECTRODE
	db 0
; Learnset
	db 17, SONICBOOM
	db 22, SELFDESTRUCT
	db 29, LIGHT_SCREEN
	db 36, SWIFT
	db 43, EXPLOSION
	db 0

NidokingEvosMoves:
; Evolutions
	db 0
; Learnset
	db 8, HORN_ATTACK
	db 14, POISON_STING
	db 23, THRASH
	db 0

SlowbroEvosMoves:
; Evolutions
	db 0
; Learnset
	db 18, DISABLE
	db 22, HEADBUTT
	db 24, ZEN_HEADBUTT
	db 27, GROWL
	db 33, WATER_GUN
	db 37, WITHDRAW
	db 44, AMNESIA
	db 46, RAIN_DANCE
	db 55, PSYCHIC_M
	db 0

IvysaurEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 32
	evo_species VENUSAUR
	db 0
; Learnset
	db 7, LEECH_SEED
	db 13, VINE_WHIP
	db 22, POISONPOWDER
	db 30, RAZOR_LEAF
	db 38, GROWTH
	db 46, SLEEP_POWDER
	db 54, SOLARBEAM
	db 0

ExeggutorEvosMoves:
; Evolutions
	db 0
; Learnset
	db 28, STOMP
	db 0

LickitungEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 33
	evo_species LICKILICKY
	db 0
; Learnset
	db 7, STOMP
	db 15, DISABLE
	db 23, DEFENSE_CURL
	db 31, SLAM
	db 39, SCREECH
	db 0

ExeggcuteEvosMoves:
; Evolutions
	db EVOLVE_ITEM, LEAF_STONE, 1
	evo_species EXEGGUTOR
	db 0
; Learnset
	db 25, REFLECT
	db 28, LEECH_SEED
	db 32, STUN_SPORE
	db 37, POISONPOWDER
	db 42, SOLARBEAM
	db 48, SLEEP_POWDER
	db 0

GrimerEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 38
	evo_species MUK
	db 0
; Learnset
	db 30, POISON_GAS
	db 33, MINIMIZE
	db 37, SLUDGE
	db 42, HARDEN
	db 48, SCREECH
	db 55, ACID_ARMOR
	db 0

GengarEvosMoves:
; Evolutions
	db 0
; Learnset
	db 29, HYPNOSIS
	db 38, DREAM_EATER
	db 42, DARK_PULSE
	db 48, SHADOW_BALL
	db 0

NidoranFEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 16
	evo_species NIDORINA
	db 0
; Learnset
	db 8, SCRATCH
	db 14, POISON_STING
	db 21, TAIL_WHIP
	db 29, BITE
	db 36, FURY_SWIPES
	db 43, DOUBLE_KICK
	db 50, CRUNCH
	db 0

NidoqueenEvosMoves:
; Evolutions
	db 0
; Learnset
	db 8, SCRATCH
	db 14, POISON_STING
	db 23, BODY_SLAM
	db 0

CuboneEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 28
	evo_species MAROWAK
	db 0
; Learnset
	db 25, LEER
	db 31, FOCUS_ENERGY
	db 38, THRASH
	db 43, BONEMERANG
	db 46, RAGE
	db 0

RhyhornEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 42
	evo_species RHYDON
	db 0
; Learnset
	db 30, STOMP
	db 35, TAIL_WHIP
	db 40, FURY_ATTACK
	db 45, HORN_DRILL
	db 50, LEER
	db 55, TAKE_DOWN
	db 0

LaprasEvosMoves:
; Evolutions
	db 0
; Learnset
	db 16, SING
	db 20, MIST
	db 25, BODY_SLAM
	db 31, CONFUSE_RAY
	db 38, ICE_BEAM
	db 46, HYDRO_PUMP
	db 50, RAIN_DANCE
	db 0

ArcanineEvosMoves:
; Evolutions
	db 0
; Learnset
	db 0

MewEvosMoves:
; Evolutions
	db 0
; Learnset
	db 10, TRANSFORM
	db 20, MEGA_PUNCH
	db 30, METRONOME
	db 40, PSYCHIC_M
	db 0

GyaradosEvosMoves:
; Evolutions
	db 0
; Learnset
	db 20, BITE
	db 24, CRUNCH
	db 25, DRAGON_RAGE
	db 28, RAIN_DANCE
	db 32, LEER
	db 41, HYDRO_PUMP
	db 52, HYPER_BEAM
	db 0

ShellderEvosMoves:
; Evolutions
	db EVOLVE_ITEM, WATER_STONE, 1
	evo_species CLOYSTER
	db 0
; Learnset
	db 18, SUPERSONIC
	db 23, CLAMP
	db 30, AURORA_BEAM
	db 39, LEER
	db 50, ICE_BEAM
	db 0

TentacoolEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 30
	evo_species TENTACRUEL
	db 0
; Learnset
	db 7, SUPERSONIC
	db 13, WRAP
	db 18, POISON_STING
	db 22, WATER_GUN
	db 27, CONSTRICT
	db 33, BARRIER
	db 40, SCREECH
	db 48, HYDRO_PUMP
	db 0

GastlyEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 25
	evo_species HAUNTER
	db 0
; Learnset
	db 27, HYPNOSIS
	db 35, DREAM_EATER
	db 36, DARK_PULSE
	db 40, SHADOW_BALL
	db 0

ScytherEvosMoves:
; Evolutions
	db EVOLVE_ITEM, METAL_COAT, 1
	evo_species SCIZOR
	db 0
; Learnset
	db 17, LEER
	db 20, FOCUS_ENERGY
	db 24, DOUBLE_TEAM
	db 29, SLASH
	db 35, SWORDS_DANCE
	db 40, X_SCISSOR
	db 42, AGILITY
	db 0

StaryuEvosMoves:
; Evolutions
	db EVOLVE_ITEM, WATER_STONE, 1
	evo_species STARMIE
	db 0
; Learnset
	db 17, WATER_GUN
	db 22, HARDEN
	db 27, RECOVER
	db 32, SWIFT
	db 37, MINIMIZE
	db 42, LIGHT_SCREEN
	db 47, HYDRO_PUMP
	db 0

BlastoiseEvosMoves:
; Evolutions
	db 0
; Learnset
	db 8, BUBBLE
	db 15, WATER_GUN
	db 24, BITE
	db 25, RAIN_DANCE
	db 31, WITHDRAW
	db 42, SKULL_BASH
	db 52, HYDRO_PUMP
	db 0

PinsirEvosMoves:
; Evolutions
	db 0
; Learnset
	db 25, SEISMIC_TOSS
	db 30, GUILLOTINE
	db 32, X_SCISSOR
	db 36, FOCUS_ENERGY
	db 43, HARDEN
	db 49, SLASH
	db 54, SWORDS_DANCE
	db 0

TangelaEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 33
	evo_species TANGROWTH
	db 0
; Learnset
	db 29, ABSORB
	db 32, POISONPOWDER
	db 36, STUN_SPORE
	db 39, SLEEP_POWDER
	db 45, SLAM
	db 49, GROWTH
	db 0

SteelixEvosMoves:
; Evolutions
	db 0
; Learnset
	db 12, DRAGONBREATH
	db 15, BIND
	db 19, ROCK_THROW
	db 25, RAGE
	db 33, SLAM
	db 40, SANDSTORM
	db 43, HARDEN
	db 48, IRON_TAIL
    db 0

PichuEvosMoves:
; Evolutions
	db EVOLVE_HAPPINESS, TR_ANYTIME
	evo_species PIKACHU
	db 0
; Learnset
	db 8, SWEET_KISS
	db 20, CHARM
	db 0

GrowlitheEvosMoves:
; Evolutions
	db EVOLVE_ITEM, FIRE_STONE, 1
	evo_species ARCANINE
	db 0
; Learnset
	db 18, EMBER
	db 23, LEER
	db 30, TAKE_DOWN
	db 32, CRUNCH
	db 39, AGILITY
	db 48, PLAY_ROUGH
	db 50, FLAMETHROWER
	db 0

OnixEvosMoves:
; Evolutions
	db EVOLVE_ITEM, METAL_COAT, 1
	evo_species STEELIX
	db 0
; Learnset
	db 12, DRAGONBREATH
	db 15, BIND
	db 19, ROCK_THROW
	db 25, RAGE
	db 33, SLAM
	db 40, SANDSTORM
	db 43, HARDEN
	db 48, IRON_TAIL
	db 0

FearowEvosMoves:
; Evolutions
	db 0
; Learnset
	db 9, LEER
	db 15, FURY_ATTACK
	db 25, MIRROR_MOVE
	db 34, DRILL_PECK
	db 43, AGILITY
	db 0

PidgeyEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 18
	evo_species PIDGEOTTO
	db 0
; Learnset
	db 5, SAND_ATTACK
	db 12, QUICK_ATTACK
	db 19, WHIRLWIND
	db 28, WING_ATTACK
	db 36, AGILITY
	db 44, MIRROR_MOVE
	db 0

SlowpokeEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 37
	evo_species SLOWBRO
	db EVOLVE_ITEM, KINGS_ROCK, 1
	evo_species SLOWKING
	db 0
; Learnset
	db 18, DISABLE
	db 22, HEADBUTT
	db 24, ZEN_HEADBUTT
	db 27, GROWL
	db 33, WATER_GUN
	db 40, AMNESIA
	db 42, RAIN_DANCE
	db 48, PSYCHIC_M
	db 0

KadabraEvosMoves:
; Evolutions
	db EVOLVE_ITEM, CABLE_LINK, 1
	evo_species ALAKAZAM
	db 0
; Learnset
	db 16, CONFUSION
	db 20, DISABLE
	db 27, PSYBEAM
	db 31, RECOVER
	db 38, PSYCHIC_M
	db 42, REFLECT
	db 0

GravelerEvosMoves:
; Evolutions
	db EVOLVE_ITEM, CABLE_LINK, 1
	evo_species GOLEM
	db 0
; Learnset
	db 11, DEFENSE_CURL
	db 16, ROCK_THROW
	db 21, SELFDESTRUCT
	db 29, HARDEN
	db 36, EARTHQUAKE
	db 43, EXPLOSION
	db 0

ChanseyEvosMoves:
; Evolutions
	db EVOLVE_HAPPINESS, TR_ANYTIME
	evo_species BLISSEY
	db 0
; Learnset
	db 24, SING
	db 30, GROWL
	db 38, MINIMIZE
	db 44, DEFENSE_CURL
	db 48, LIGHT_SCREEN
	db 54, DOUBLE_EDGE
	db 0

MachokeEvosMoves:
; Evolutions
	db EVOLVE_ITEM, CABLE_LINK, 1
	evo_species MACHAMP
	db 0
; Learnset
	db 20, LOW_KICK
	db 25, LEER
	db 36, FOCUS_ENERGY
	db 44, SEISMIC_TOSS
	db 52, SUBMISSION
	db 0

MrMimeEvosMoves:
; Evolutions
	db 0
; Learnset
	db 15, CONFUSION
	db 23, LIGHT_SCREEN
	db 31, DOUBLESLAP
	db 39, MEDITATE
	db 44, DAZZLING_GLEAM
	db 47, SUBSTITUTE
	db 0

HitmonleeEvosMoves:
; Evolutions
	db 0
; Learnset
	db 33, ROLLING_KICK
	db 38, JUMP_KICK
	db 43, FOCUS_ENERGY
	db 48, HI_JUMP_KICK
	db 53, MEGA_KICK
	db 0

HitmonchanEvosMoves:
; Evolutions
	db 0
; Learnset
	db 33, FIRE_PUNCH
	db 38, ICE_PUNCH
	db 43, THUNDERPUNCH
	db 48, MEGA_PUNCH
	db 53, COUNTER
	db 0

ArbokEvosMoves:
; Evolutions
	db 0
; Learnset
	db 10, POISON_STING
	db 17, BITE
	db 27, GLARE
	db 36, SCREECH
	db 47, ACID
	db 0

ParasectEvosMoves:
; Evolutions
	db 0
; Learnset
	db 13, STUN_SPORE
	db 20, LEECH_LIFE
	db 30, SPORE
	db 39, SLASH
	db 48, GROWTH
	db 66, X_SCISSOR
	db 0

PsyduckEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 33
	evo_species GOLDUCK
	db 0
; Learnset
	db 18, ZEN_HEADBUTT
	db 28, TAIL_WHIP
	db 31, DISABLE
	db 36, CONFUSION
	db 43, FURY_SWIPES
	db 52, HYDRO_PUMP
	db 0

DrowzeeEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 26
	evo_species HYPNO
	db 0
; Learnset
	db 12, DISABLE
	db 17, CONFUSION
	db 24, HEADBUTT
	db 29, POISON_GAS
	db 29, ZEN_HEADBUTT
	db 32, PSYCHIC_M
	db 37, MEDITATE
	db 0

GolemEvosMoves:
; Evolutions
	db 0
; Learnset
	db 11, DEFENSE_CURL
	db 16, ROCK_THROW
	db 21, SELFDESTRUCT
	db 29, HARDEN
	db 36, EARTHQUAKE
	db 43, EXPLOSION
	db 0

CleffaEvosMoves:
; Evolutions
	db EVOLVE_HAPPINESS, TR_ANYTIME
	evo_species CLEFAIRY
	db 0
; Learnset
	db 4, SING
	db 8, SWEET_KISS
	db 20, CHARM
	db 0

MagmarEvosMoves:
; Evolutions
	db EVOLVE_ITEM, MAGMARIZER, 1
	evo_species MAGMORTAR
	db 0
; Learnset
	db 36, LEER
	db 39, CONFUSE_RAY
	db 43, FIRE_PUNCH
	db 48, SMOKESCREEN
	db 52, SMOG
	db 52, SUNNY_DAY
	db 55, FLAMETHROWER
	db 0

IgglybuffEvosMoves:
; Evolutions
	db EVOLVE_HAPPINESS, TR_ANYTIME
	evo_species JIGGLYPUFF
	db 0
; Learnset
	db 4, DEFENSE_CURL
	db 8, SWEET_KISS
	db 16, DISABLE
	db 20, CHARM
	db 0

ElectabuzzEvosMoves:
; Evolutions
	db EVOLVE_ITEM, ELECTIRIZER, 1
	evo_species ELECTIVIRE
	db 0
; Learnset
	db 34, THUNDERSHOCK
	db 37, SCREECH
	db 42, THUNDERPUNCH
	db 49, LIGHT_SCREEN
	db 54, THUNDER
	db 0

MagnetonEvosMoves:
; Evolutions
	db EVOLVE_ITEM, THUNDER_STONE, 1
	evo_species MAGNEZONE
	db 0
; Learnset
	db 21, SONICBOOM
	db 25, THUNDERSHOCK
	db 29, SUPERSONIC
	db 34, FLASH_CANNON
	db 38, THUNDER_WAVE
	db 46, SWIFT
	db 54, SCREECH
	db 0

KoffingEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 35
	evo_species WEEZING
	db 0
; Learnset
	db 32, SLUDGE
	db 37, SMOKESCREEN
	db 40, SELFDESTRUCT
	db 45, HAZE
	db 48, EXPLOSION
	db 0

CrobatEvosMoves:
; Evolutions
	db 0
; Learnset
	db 34, BITE
	db 41, HAZE
	db 55, CONFUSE_RAY
	db 69, LEECH_LIFE
	db 0

MankeyEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 28
	evo_species PRIMEAPE
	db 0
; Learnset
	db 15, KARATE_CHOP
	db 21, FURY_SWIPES
	db 27, FOCUS_ENERGY
	db 33, SEISMIC_TOSS
	db 39, THRASH
	db 44, OUTRAGE
	db 0

SeelEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 34
	evo_species DEWGONG
	db 0
; Learnset
	db 7, CHARM
	db 30, GROWL
	db 35, AURORA_BEAM
	db 40, REST
	db 45, TAKE_DOWN
	db 50, ICE_BEAM
	db 53, SNOWSCAPE
	db 0

DiglettEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 26
	evo_species DUGTRIO
	db 0
; Learnset
	db 15, GROWL
	db 19, DIG
	db 24, SAND_ATTACK
	db 28, SANDSTORM
	db 31, SLASH
	db 40, EARTHQUAKE
	db 0

TaurosEvosMoves:
; Evolutions
	db 0
; Learnset
	db 21, STOMP
	db 28, TAIL_WHIP
	db 30, ZEN_HEADBUTT
	db 35, LEER
	db 44, RAGE
	db 51, TAKE_DOWN
	db 0

BellossomEvosMoves:
; Evolutions
	db 0
; Learnset
	db 0

PolitoedEvosMoves:
; Evolutions
	db 0
; Learnset
	db 1, RAIN_DANCE
	db 0

EspeonEvosMoves:
; Evolutions
	db 0
; Learnset
	db 5, SAND_ATTACK
	db 10, QUICK_ATTACK
	db 20, SWIFT
	db 25, PSYBEAM
	db 40, PSYCHIC_M
	db 0

FarfetchdEvosMoves:
; Evolutions
IF DEF(_DEBUG)
	farfetchd_test_evolutions ; the start of the chain across 255, data/pokemon/evos_moves_test.asm
ENDC
	db 0
; Learnset
	db 7, LEER
	db 15, FURY_ATTACK
	db 23, SWORDS_DANCE
	db 31, AGILITY
	db 39, SLASH
	db 0

VenonatEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 31
	evo_species VENOMOTH
	db 0
; Learnset
	db 24, POISONPOWDER
	db 27, LEECH_LIFE
	db 30, STUN_SPORE
	db 35, PSYBEAM
	db 37, ZEN_HEADBUTT
	db 38, SLEEP_POWDER
	db 43, PSYCHIC_M
	db 0

DragoniteEvosMoves:
; Evolutions
	db 0
; Learnset
	db 10, THUNDER_WAVE
	db 20, AGILITY
	db 35, SLAM
	db 41, OUTRAGE
	db 45, DRAGON_RAGE
	db 53, RAIN_DANCE
	db 60, HYPER_BEAM
	db 0

UmbreonEvosMoves:
; Evolutions
	db 0
; Learnset
	db 5, SAND_ATTACK
	db 10, QUICK_ATTACK
	db 20, CONFUSE_RAY
	db 40, DARK_PULSE
	db 45, SCREECH
	db 0

SlowkingEvosMoves:
; Evolutions
	db 0
; Learnset
	db 12, CONFUSION
	db 15, DISABLE
	db 21, HEADBUTT
	db 27, AMNESIA
	db 30, SURF
	db 36, PSYCHIC_M
	db 42, RAIN_DANCE
	db 0

ScizorEvosMoves:
; Evolutions
	db 0
; Learnset
	db 12, METAL_CLAW
	db 16, DOUBLE_TEAM
	db 24, SLASH
	db 28, FOCUS_ENERGY
	db 36, IRON_HEAD
	db 40, X_SCISSOR
	db 44, SWORDS_DANCE
	db 0

DoduoEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 31
	evo_species DODRIO
	db 0
; Learnset
	db 20, GROWL
	db 24, FURY_ATTACK
	db 30, DRILL_PECK
	db 36, RAGE
	db 40, TRI_ATTACK
	db 44, AGILITY
	db 0

PoliwagEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 25
	evo_species POLIWHIRL
	db 0
; Learnset
	db 16, HYPNOSIS
	db 19, WATER_GUN
	db 24, RAIN_DANCE
	db 25, DOUBLESLAP
	db 31, BODY_SLAM
	db 38, AMNESIA
	db 45, HYDRO_PUMP
	db 0

JynxEvosMoves:
; Evolutions
	db 0
; Learnset
	db 18, LICK
	db 23, DOUBLESLAP
	db 31, ICE_PUNCH
	db 39, BODY_SLAM
	db 47, THRASH
	db 58, BLIZZARD
	db 0

MoltresEvosMoves:
; Evolutions
	db 0
; Learnset
	db 50, SUNNY_DAY
	db 51, LEER
	db 55, AGILITY
	db 60, SKY_ATTACK
	db 0

ArticunoEvosMoves:
; Evolutions
	db 0
; Learnset
	db 50, SNOWSCAPE
	db 51, BLIZZARD
	db 55, AGILITY
	db 60, MIST
	db 0

ZapdosEvosMoves:
; Evolutions
	db 0
; Learnset
	db 50, RAIN_DANCE
	db 51, THUNDER
	db 55, AGILITY
	db 60, LIGHT_SCREEN
	db 0

DittoEvosMoves:
; Evolutions
	db 0
; Learnset
	db 0

MeowthEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 28
	evo_species PERSIAN
	db 0
; Learnset
	db 12, BITE
	db 17, PAY_DAY
	db 24, SCREECH
	db 33, FURY_SWIPES
	db 44, PLAY_ROUGH
	db 44, SLASH
	db 0

KrabbyEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 28
	evo_species KINGLER
	db 0
; Learnset
	db 8, METAL_CLAW
	db 20, VICEGRIP
	db 25, GUILLOTINE
	db 30, STOMP
	db 35, CRABHAMMER
	db 40, HARDEN
	db 0

KingdraEvosMoves:
; Evolutions
	db 0
; Learnset
	db 15, FOCUS_ENERGY
	db 20, DRAGONBREATH
	db 25, BUBBLEBEAM
	db 30, AGILITY
	db 44, DRAGON_PULSE
	db 51, HYDRO_PUMP
	db 65, RAIN_DANCE
	db 0

Porygon2EvosMoves:
; Evolutions
	db EVOLVE_ITEM, DUBIOUS_DISC, 1
	evo_species PORYGON_Z
	db 0
; Learnset
	db 15, THUNDERSHOCK
	db 20, PSYBEAM
	db 30, AGILITY
	db 35, RECOVER
	db 45, TRI_ATTACK
	db 60, HYPER_BEAM
	db 0

TyrogueEvosMoves:
; Evolutions
	db EVOLVE_STAT, 20, ATK_GT_DEF
	evo_species HITMONLEE
	db EVOLVE_STAT, 20, ATK_LT_DEF
	evo_species HITMONCHAN
	db EVOLVE_STAT, 20, ATK_EQ_DEF
	evo_species HITMONTOP
	db 0
; Learnset
	db 0

VulpixEvosMoves:
; Evolutions
	db EVOLVE_ITEM, FIRE_STONE, 1
	evo_species NINETALES
	db 0
; Learnset
	db 16, QUICK_ATTACK
	db 21, ROAR
	db 28, CONFUSE_RAY
	db 35, FLAMETHROWER
	db 42, FIRE_SPIN
	db 0

NinetalesEvosMoves:
; Evolutions
	db 0
; Learnset
	db 0

PikachuEvosMoves:
; Evolutions
	db EVOLVE_ITEM, THUNDER_STONE, 1
	evo_species RAICHU
	db 0
; Learnset
	db 9, THUNDER_WAVE
	db 16, QUICK_ATTACK
	db 26, SWIFT
	db 28, IRON_TAIL
	db 33, AGILITY
	db 43, THUNDER
	db 0

RaichuEvosMoves:
; Evolutions
	db 0
; Learnset
	db 0

HitmontopEvosMoves:
; Evolutions
	db 0
; Learnset
	db 4, QUICK_ATTACK
	db 28, AGILITY
	db 32, DIG
	db 40, COUNTER
	db 0

SmoochumEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 30
	evo_species JYNX
	db 0
; Learnset
	db 12, CONFUSION
	db 20, SING
	db 28, ICE_PUNCH
	db 32, PSYCHIC_M
	db 36, SWEET_KISS
	db 48, BLIZZARD
	db 0

DratiniEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 30
	evo_species DRAGONAIR
	db 0
; Learnset
	db 10, THUNDER_WAVE
	db 20, AGILITY
	db 30, SLAM
	db 40, DRAGON_RAGE
	db 45, RAIN_DANCE
	db 50, HYPER_BEAM
	db 55, OUTRAGE
	db 0

DragonairEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 55
	evo_species DRAGONITE
	db 0
; Learnset
	db 10, THUNDER_WAVE
	db 20, AGILITY
	db 35, SLAM
	db 45, DRAGON_RAGE
	db 53, RAIN_DANCE
	db 55, HYPER_BEAM
	db 67, OUTRAGE
	db 0

KabutoEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 40
	evo_species KABUTOPS
	db 0
; Learnset
	db 34, ABSORB
	db 39, SLASH
	db 44, LEER
	db 49, HYDRO_PUMP
	db 0

KabutopsEvosMoves:
; Evolutions
	db 0
; Learnset
	db 34, ABSORB
	db 39, SLASH
	db 46, LEER
	db 53, HYDRO_PUMP
	db 0

HorseaEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 32
	evo_species SEADRA
	db 0
; Learnset
	db 19, SMOKESCREEN
	db 20, DRAGONBREATH
	db 24, LEER
	db 30, WATER_GUN
	db 37, AGILITY
	db 40, DRAGON_PULSE
	db 45, HYDRO_PUMP
	db 55, RAIN_DANCE
	db 0

SeadraEvosMoves:
; Evolutions
	db EVOLVE_ITEM, DRAGON_SCALE, 1
	evo_species KINGDRA
	db 0
; Learnset
	db 19, SMOKESCREEN
	db 20, DRAGONBREATH
	db 24, LEER
	db 30, WATER_GUN
	db 41, AGILITY
	db 44, DRAGON_PULSE
	db 52, HYDRO_PUMP
	db 65, RAIN_DANCE
	db 0

ElekidEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 30
	evo_species ELECTABUZZ
	db 0
; Learnset
	db 4, THUNDERSHOCK
	db 12, SWIFT
	db 20, THUNDER_WAVE
	db 24, SCREECH
	db 28, THUNDERPUNCH
	db 36, LOW_KICK
	db 40, THUNDERBOLT
	db 44, LIGHT_SCREEN
	db 48, THUNDER
	db 0

MagbyEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 30
	evo_species MAGMAR
	db 0
; Learnset
	db 4, EMBER
	db 8, SMOKESCREEN
	db 20, CONFUSE_RAY
	db 28, FIRE_PUNCH
	db 36, LOW_KICK
	db 40, FLAMETHROWER
	db 44, SUNNY_DAY
	db 48, FIRE_BLAST
	db 0

SandshrewEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 22
	evo_species SANDSLASH
	db 0
; Learnset
	db 10, SAND_ATTACK
	db 17, SLASH
	db 24, POISON_STING
	db 31, SWIFT
	db 38, FURY_SWIPES
	db 42, SANDSTORM
	db 0

SandslashEvosMoves:
; Evolutions
	db 0
; Learnset
	db 10, SAND_ATTACK
	db 17, SLASH
	db 27, POISON_STING
	db 36, SWIFT
	db 47, FURY_SWIPES
	db 56, SANDSTORM
	db 0

OmanyteEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 40
	evo_species OMASTAR
	db 0
; Learnset
	db 34, HORN_ATTACK
	db 39, LEER
	db 46, SPIKE_CANNON
	db 53, HYDRO_PUMP
	db 0

OmastarEvosMoves:
; Evolutions
	db 0
; Learnset
	db 34, HORN_ATTACK
	db 39, LEER
	db 44, SPIKE_CANNON
	db 49, HYDRO_PUMP
	db 0

JigglypuffEvosMoves:
; Evolutions
	db EVOLVE_ITEM, MOON_STONE, 1
	evo_species WIGGLYTUFF
	db 0
; Learnset
	db 9, POUND
	db 14, DISABLE
	db 19, DEFENSE_CURL
	db 24, DOUBLESLAP
	db 29, REST
	db 34, BODY_SLAM
	db 39, DOUBLE_EDGE
	db 0

WigglytuffEvosMoves:
; Evolutions
	db 0
; Learnset
	db 5, PLAY_ROUGH
	db 0

EeveeEvosMoves:
; Evolutions
	db EVOLVE_ITEM, FIRE_STONE, 1
	evo_species FLAREON
	db EVOLVE_ITEM, THUNDER_STONE, 1
	evo_species JOLTEON
	db EVOLVE_ITEM, WATER_STONE, 1
	evo_species VAPOREON
	db EVOLVE_HAPPINESS, TR_MORNDAY
	evo_species ESPEON
	db EVOLVE_HAPPINESS, TR_NITE
	evo_species UMBREON
	db EVOLVE_ITEM, LEAF_STONE, 1
	evo_species LEAFEON
	db EVOLVE_ITEM, ICE_STONE, 1
	evo_species GLACEON
	db EVOLVE_ITEM, SHINY_STONE, 1
	evo_species SYLVEON
	db 0
; Learnset
	db 27, QUICK_ATTACK
	db 31, TAIL_WHIP
	db 37, BITE
	db 45, CHARM
	db 45, TAKE_DOWN
	db 0

FlareonEvosMoves:
; Evolutions
	db 0
; Learnset
	db 27, QUICK_ATTACK
	db 31, EMBER
	db 37, TAIL_WHIP
	db 40, BITE
	db 42, LEER
	db 44, FIRE_SPIN
	db 48, RAGE
	db 54, FLAMETHROWER
	db 0

JolteonEvosMoves:
; Evolutions
	db 0
; Learnset
	db 27, QUICK_ATTACK
	db 31, THUNDERSHOCK
	db 37, TAIL_WHIP
	db 40, THUNDER_WAVE
	db 42, DOUBLE_KICK
	db 44, AGILITY
	db 48, PIN_MISSILE
	db 54, THUNDER
	db 0

VaporeonEvosMoves:
; Evolutions
	db 0
; Learnset
	db 27, QUICK_ATTACK
	db 31, WATER_GUN
	db 37, TAIL_WHIP
	db 40, BITE
	db 42, ACID_ARMOR
	db 44, HAZE
	db 48, MIST
	db 54, HYDRO_PUMP
	db 0

MachopEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 28
	evo_species MACHOKE
	db 0
; Learnset
	db 20, LOW_KICK
	db 25, LEER
	db 32, FOCUS_ENERGY
	db 39, SEISMIC_TOSS
	db 46, SUBMISSION
	db 0

ZubatEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 22
	evo_species GOLBAT
	db 0
; Learnset
	db 10, SUPERSONIC
	db 15, BITE
	db 21, CONFUSE_RAY
	db 28, WING_ATTACK
	db 36, HAZE
	db 0

EkansEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 22
	evo_species ARBOK
	db 0
; Learnset
	db 10, POISON_STING
	db 17, BITE
	db 24, GLARE
	db 31, SCREECH
	db 38, ACID
	db 0

ParasEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 24
	evo_species PARASECT
	db 0
; Learnset
	db 13, STUN_SPORE
	db 20, LEECH_LIFE
	db 27, SPORE
	db 34, SLASH
	db 41, GROWTH
	db 54, X_SCISSOR
	db 0

PoliwhirlEvosMoves:
; Evolutions
	db EVOLVE_ITEM, WATER_STONE, 1
	evo_species POLIWRATH
	db EVOLVE_ITEM, KINGS_ROCK, 1
	evo_species POLITOED
	db 0
; Learnset
	db 16, HYPNOSIS
	db 19, WATER_GUN
	db 24, RAIN_DANCE
	db 26, DOUBLESLAP
	db 33, BODY_SLAM
	db 41, AMNESIA
	db 49, HYDRO_PUMP
	db 0

PoliwrathEvosMoves:
; Evolutions
	db 0
; Learnset
	db 16, HYPNOSIS
	db 19, WATER_GUN
	db 0

WeedleEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 7
	evo_species KAKUNA
	db 0
; Learnset
	db 0

KakunaEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 10
	evo_species BEEDRILL
	db 0
; Learnset
	db 0

BeedrillEvosMoves:
; Evolutions
	db 0
; Learnset
	db 12, FURY_ATTACK
	db 16, FOCUS_ENERGY
	db 20, TWINEEDLE
	db 25, RAGE
	db 30, PIN_MISSILE
	db 35, AGILITY
	db 0

BlisseyEvosMoves:
; Evolutions
	db 0
; Learnset
	db 4, TAIL_WHIP
	db 16, SING
	db 24, TAKE_DOWN
	db 36, LIGHT_SCREEN
	db 40, DOUBLE_EDGE
	db 44, SOFTBOILED
	db 0

DodrioEvosMoves:
; Evolutions
	db 0
; Learnset
	db 20, GROWL
	db 24, FURY_ATTACK
	db 30, DRILL_PECK
	db 39, RAGE
	db 45, TRI_ATTACK
	db 51, AGILITY
	db 0

PrimeapeEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 35
	evo_species ANNIHILAPE
	db 0
; Learnset
	db 15, KARATE_CHOP
	db 21, FURY_SWIPES
	db 27, FOCUS_ENERGY
	db 37, SEISMIC_TOSS
	db 46, THRASH
	db 53, OUTRAGE
	db 0

DugtrioEvosMoves:
; Evolutions
	db 0
; Learnset
	db 15, GROWL
	db 19, DIG
	db 24, SAND_ATTACK
	db 30, SANDSTORM
	db 35, SLASH
	db 47, EARTHQUAKE
	db 0

VenomothEvosMoves:
; Evolutions
	db 0
; Learnset
	db 24, POISONPOWDER
	db 27, LEECH_LIFE
	db 30, STUN_SPORE
	db 38, PSYBEAM
	db 41, ZEN_HEADBUTT
	db 43, SLEEP_POWDER
	db 50, PSYCHIC_M
	db 0

DewgongEvosMoves:
; Evolutions
	db 0
; Learnset
	db 30, GROWL
	db 35, AURORA_BEAM
	db 44, REST
	db 50, TAKE_DOWN
	db 56, ICE_BEAM
	db 65, SNOWSCAPE
	db 0

LarvitarEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 30
	evo_species PUPITAR
	db 0
; Learnset
	db 3, ROCK_THROW
	db 9, BITE
	db 15, ROCK_SLIDE
	db 21, SCREECH
	db 27, CRUNCH
	db 31, EARTHQUAKE
	db 36, THRASH
	db 39, SANDSTORM
	db 42, HYPER_BEAM
	db 0

PupitarEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 55
	evo_species TYRANITAR
	db 0
; Learnset
	db 9, BITE
	db 15, ROCK_SLIDE
	db 21, SCREECH
	db 27, CRUNCH
	db 33, EARTHQUAKE
	db 42, THRASH
	db 47, SANDSTORM
	db 52, HYPER_BEAM
	db 0

CaterpieEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 7
	evo_species METAPOD
	db 0
; Learnset
	db 0

MetapodEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 10
	evo_species BUTTERFREE
	db 0
; Learnset
	db 0

ButterfreeEvosMoves:
; Evolutions
	db 0
; Learnset
	db 12, CONFUSION
	db 15, POISONPOWDER
	db 16, STUN_SPORE
	db 17, SLEEP_POWDER
	db 21, SUPERSONIC
	db 26, WHIRLWIND
	db 32, PSYBEAM
	db 0

MachampEvosMoves:
; Evolutions
	db 0
; Learnset
	db 20, LOW_KICK
	db 25, LEER
	db 36, FOCUS_ENERGY
	db 44, SEISMIC_TOSS
	db 52, SUBMISSION
	db 0

TyranitarEvosMoves:
; Evolutions
	db 0
; Learnset
	db 9, BITE
	db 15, ROCK_SLIDE
	db 21, SCREECH
	db 27, CRUNCH
	db 33, EARTHQUAKE
	db 42, THRASH
	db 47, SANDSTORM
	db 52, HYPER_BEAM
	db 0

GolduckEvosMoves:
; Evolutions
	db 0
; Learnset
	db 18, ZEN_HEADBUTT
	db 28, TAIL_WHIP
	db 31, DISABLE
	db 39, CONFUSION
	db 48, FURY_SWIPES
	db 59, HYDRO_PUMP
	db 0

HypnoEvosMoves:
; Evolutions
	db 0
; Learnset
	db 12, DISABLE
	db 17, CONFUSION
	db 24, HEADBUTT
	db 32, ZEN_HEADBUTT
	db 33, POISON_GAS
	db 37, PSYCHIC_M
	db 43, MEDITATE
	db 0

GolbatEvosMoves:
; Evolutions
	db EVOLVE_HAPPINESS, TR_ANYTIME
	evo_species CROBAT
	db 0
; Learnset
	db 10, SUPERSONIC
	db 15, BITE
	db 21, CONFUSE_RAY
	db 32, WING_ATTACK
	db 43, HAZE
	db 0

MewtwoEvosMoves:
; Evolutions
	db 0
; Learnset
	db 63, BARRIER
	db 66, PSYCHIC_M
	db 70, RECOVER
	db 75, MIST
	db 81, AMNESIA
	db 0

SnorlaxEvosMoves:
; Evolutions
	db 0
; Learnset
	db 24, CRUNCH
	db 35, BODY_SLAM
	db 41, HARDEN
	db 48, DOUBLE_EDGE
	db 56, HYPER_BEAM
	db 0

MagikarpEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 20
	evo_species GYARADOS
	db 0
; Learnset
	db 15, TACKLE
	db 0

AronEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 32
	evo_species LAIRON
	db 0
; Learnset
	db 4, METAL_CLAW
	db 12, ROAR
	db 16, HEADBUTT
	db 24, ROCK_SLIDE
	db 28, IRON_HEAD
	db 36, TAKE_DOWN
	db 44, IRON_TAIL
	db 56, DOUBLE_EDGE
	db 0

LaironEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 42
	evo_species AGGRON
	db 0
; Learnset
	db 12, ROAR
	db 16, HEADBUTT
	db 24, ROCK_SLIDE
	db 28, IRON_HEAD
	db 40, TAKE_DOWN
	db 52, IRON_TAIL
	db 70, DOUBLE_EDGE
	db 0

MukEvosMoves:
; Evolutions
	db 0
; Learnset
	db 30, POISON_GAS
	db 33, MINIMIZE
	db 37, SLUDGE
	db 45, HARDEN
	db 53, SCREECH
	db 60, ACID_ARMOR
	db 0

AggronEvosMoves:
; Evolutions
	db 0
; Learnset
	db 12, ROAR
	db 16, HEADBUTT
	db 24, ROCK_SLIDE
	db 28, IRON_HEAD
	db 40, TAKE_DOWN
	db 56, IRON_TAIL
	db 80, DOUBLE_EDGE
	db 0

KinglerEvosMoves:
; Evolutions
	db 0
; Learnset
	db 20, VICEGRIP
	db 25, GUILLOTINE
	db 34, STOMP
	db 42, CRABHAMMER
	db 49, HARDEN
	db 0

CloysterEvosMoves:
; Evolutions
	db 0
; Learnset
	db 50, SPIKE_CANNON
	db 0

BagonEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 30
	evo_species SHELGON
	db 0
; Learnset
	db 5, BITE
	db 10, DRAGONBREATH
	db 15, HEADBUTT
	db 25, CRUNCH
	db 31, DRAGON_CLAW
	db 35, ZEN_HEADBUTT
	db 40, FOCUS_ENERGY
	db 45, FLAMETHROWER
	db 50, OUTRAGE
	db 55, DOUBLE_EDGE
	db 0

ElectrodeEvosMoves:
; Evolutions
	db 0
; Learnset
	db 17, SONICBOOM
	db 22, SELFDESTRUCT
	db 29, LIGHT_SCREEN
	db 40, SWIFT
	db 50, EXPLOSION
	db 0

ClefableEvosMoves:
; Evolutions
	db 0
; Learnset
	db 0

WeezingEvosMoves:
; Evolutions
	db 0
; Learnset
	db 32, SLUDGE
	db 39, SMOKESCREEN
	db 43, SELFDESTRUCT
	db 49, HAZE
	db 53, EXPLOSION
	db 0

PersianEvosMoves:
; Evolutions
	db 0
; Learnset
	db 12, BITE
	db 17, PAY_DAY
	db 24, SCREECH
	db 37, FURY_SWIPES
	db 51, SLASH
	db 54, PLAY_ROUGH
	db 0

MarowakEvosMoves:
; Evolutions
	db 0
; Learnset
	db 25, LEER
	db 33, FOCUS_ENERGY
	db 41, THRASH
	db 48, BONEMERANG
	db 55, RAGE
	db 0

ShelgonEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 50
	evo_species SALAMENCE
	db 0
; Learnset
	db 15, HEADBUTT
	db 25, CRUNCH
	db 33, DRAGON_CLAW
	db 39, ZEN_HEADBUTT
	db 46, FOCUS_ENERGY
	db 53, FLAMETHROWER
	db 60, OUTRAGE
	db 67, DOUBLE_EDGE
	db 0

HaunterEvosMoves:
; Evolutions
	db EVOLVE_ITEM, CABLE_LINK, 1
	evo_species GENGAR
	db 0
; Learnset
	db 29, HYPNOSIS
	db 38, DREAM_EATER
	db 42, DARK_PULSE
	db 48, SHADOW_BALL
	db 0

AbraEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 16
	evo_species KADABRA
	db 0
; Learnset
	db 0

AlakazamEvosMoves:
; Evolutions
	db 0
; Learnset
	db 16, CONFUSION
	db 20, DISABLE
	db 27, PSYBEAM
	db 31, RECOVER
	db 38, PSYCHIC_M
	db 42, REFLECT
	db 0

PidgeottoEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 36
	evo_species PIDGEOT
	db 0
; Learnset
	db 5, SAND_ATTACK
	db 12, QUICK_ATTACK
	db 21, WHIRLWIND
	db 31, WING_ATTACK
	db 40, AGILITY
	db 49, MIRROR_MOVE
	db 0

PidgeotEvosMoves:
; Evolutions
	db 0
; Learnset
	db 5, SAND_ATTACK
	db 12, QUICK_ATTACK
	db 21, WHIRLWIND
	db 31, WING_ATTACK
	db 44, AGILITY
	db 54, MIRROR_MOVE
	db 0

StarmieEvosMoves:
; Evolutions
	db 0
; Learnset
	db 0

BulbasaurEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 16
	evo_species IVYSAUR
	db 0
; Learnset
	db 7, LEECH_SEED
	db 13, VINE_WHIP
	db 20, POISONPOWDER
	db 27, RAZOR_LEAF
	db 34, GROWTH
	db 41, SLEEP_POWDER
	db 48, SOLARBEAM
	db 0

VenusaurEvosMoves:
; Evolutions
	db 0
; Learnset
	db 7, LEECH_SEED
	db 13, VINE_WHIP
	db 22, POISONPOWDER
	db 30, RAZOR_LEAF
	db 43, GROWTH
	db 55, SLEEP_POWDER
	db 65, SOLARBEAM
	db 0

TentacruelEvosMoves:
; Evolutions
	db 0
; Learnset
	db 7, SUPERSONIC
	db 13, WRAP
	db 18, POISON_STING
	db 22, WATER_GUN
	db 27, CONSTRICT
	db 35, BARRIER
	db 43, SCREECH
	db 50, HYDRO_PUMP
	db 0

SalamenceEvosMoves:
; Evolutions
	db 0
; Learnset
	db 15, HEADBUTT
	db 25, CRUNCH
	db 33, DRAGON_CLAW
	db 39, ZEN_HEADBUTT
	db 46, FOCUS_ENERGY
	db 55, FLAMETHROWER
	db 73, DOUBLE_EDGE
	db 0

GoldeenEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 33
	evo_species SEAKING
	db 0
; Learnset
	db 19, SUPERSONIC
	db 24, HORN_ATTACK
	db 30, FURY_ATTACK
	db 37, WATERFALL
	db 45, HORN_DRILL
	db 54, AGILITY
	db 0

SeakingEvosMoves:
; Evolutions
	db 0
; Learnset
	db 19, SUPERSONIC
	db 24, HORN_ATTACK
	db 30, FURY_ATTACK
	db 39, WATERFALL
	db 48, HORN_DRILL
	db 54, AGILITY
	db 0

MimeJrEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 18
	evo_species MR_MIME
	db 0
; Learnset
	db 12, CONFUSION
	db 28, PSYBEAM
	db 32, MIMIC
	db 36, LIGHT_SCREEN
	db 36, REFLECT
	db 44, DAZZLING_GLEAM
	db 48, PSYCHIC_M
	db 0

HappinyEvosMoves:
; Evolutions
	db EVOLVE_ITEM, OVAL_STONE, 1
	evo_species CHANSEY
	db 0
; Learnset
	db 4, DEFENSE_CURL
	db 8, SWEET_KISS
	db 20, CHARM
	db 0

MunchlaxEvosMoves:
; Evolutions
	db EVOLVE_HAPPINESS, TR_ANYTIME
	evo_species SNORLAX
	db 0
; Learnset
	db 4, DEFENSE_CURL
	db 16, BITE
	db 24, SCREECH
	db 28, BODY_SLAM
	db 36, AMNESIA
	db 40, METRONOME
	db 0

MagnezoneEvosMoves:
; Evolutions
	db 0
; Learnset
	db 24, SCREECH
	db 34, FLASH_CANNON
	db 52, LIGHT_SCREEN
	db 0

PonytaEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 40
	evo_species RAPIDASH
	db 0
; Learnset
	db 30, TAIL_WHIP
	db 32, STOMP
	db 35, GROWL
	db 39, FIRE_SPIN
	db 43, TAKE_DOWN
	db 48, AGILITY
	db 0

RapidashEvosMoves:
; Evolutions
	db 0
; Learnset
	db 30, TAIL_WHIP
	db 32, STOMP
	db 35, GROWL
	db 39, FIRE_SPIN
	db 47, TAKE_DOWN
	db 55, AGILITY
	db 0

RattataEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 20
	evo_species RATICATE
	db 0
; Learnset
	db 7, QUICK_ATTACK
	db 14, HYPER_FANG
	db 22, CRUNCH
	db 23, FOCUS_ENERGY
	db 34, SUPER_FANG
	db 0

RaticateEvosMoves:
; Evolutions
	db 0
; Learnset
	db 7, QUICK_ATTACK
	db 14, HYPER_FANG
	db 24, CRUNCH
	db 27, FOCUS_ENERGY
	db 41, SUPER_FANG
	db 0

NidorinoEvosMoves:
; Evolutions
	db EVOLVE_ITEM, MOON_STONE, 1
	evo_species NIDOKING
	db 0
; Learnset
	db 8, HORN_ATTACK
	db 14, POISON_STING
	db 23, FOCUS_ENERGY
	db 32, FURY_ATTACK
	db 41, HORN_DRILL
	db 50, DOUBLE_KICK
	db 0

NidorinaEvosMoves:
; Evolutions
	db EVOLVE_ITEM, MOON_STONE, 1
	evo_species NIDOQUEEN
	db 0
; Learnset
	db 8, SCRATCH
	db 14, POISON_STING
	db 23, TAIL_WHIP
	db 32, BITE
	db 41, FURY_SWIPES
	db 50, DOUBLE_KICK
	db 64, CRUNCH
	db 0

GeodudeEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 25
	evo_species GRAVELER
	db 0
; Learnset
	db 11, DEFENSE_CURL
	db 16, ROCK_THROW
	db 21, SELFDESTRUCT
	db 26, HARDEN
	db 31, EARTHQUAKE
	db 36, EXPLOSION
	db 0

PorygonEvosMoves:
; Evolutions
	db EVOLVE_ITEM, UP_GRADE, 1
	evo_species PORYGON2
	db 0
; Learnset
	db 23, PSYBEAM
	db 28, RECOVER
	db 35, AGILITY
	db 42, TRI_ATTACK
	db 0

AerodactylEvosMoves:
; Evolutions
	db 0
; Learnset
	db 30, CRUNCH
	db 33, SUPERSONIC
	db 35, IRON_HEAD
	db 38, BITE
	db 45, TAKE_DOWN
	db 54, HYPER_BEAM
	db 0

LickilickyEvosMoves:
; Evolutions
	db 0
; Learnset
	db 18, WRAP
	db 24, DISABLE
	db 30, STOMP
	db 42, SCREECH
	db 48, SLAM
	db 0

MagnemiteEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 30
	evo_species MAGNETON
	db 0
; Learnset
	db 21, SONICBOOM
	db 25, THUNDERSHOCK
	db 29, SUPERSONIC
	db 32, FLASH_CANNON
	db 35, THUNDER_WAVE
	db 41, SWIFT
	db 47, SCREECH
	db 0

RhyperiorEvosMoves:
; Evolutions
	db 0
; Learnset
	db 15, HORN_ATTACK
	db 25, STOMP
	db 40, TAKE_DOWN
	db 47, EARTHQUAKE
	db 68, HORN_DRILL
	db 0

TangrowthEvosMoves:
; Evolutions
	db 0
; Learnset
	db 12, MEGA_DRAIN
	db 16, VINE_WHIP
	db 20, POISONPOWDER
	db 36, SLEEP_POWDER
	db 40, SLAM
	db 0

CharmanderEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 16
	evo_species CHARMELEON
	db 0
; Learnset
	db 9, EMBER
	db 12, DRAGONBREATH
	db 15, LEER
	db 22, RAGE
	db 30, SLASH
	db 38, FLAMETHROWER
	db 46, FIRE_SPIN
	db 0

SquirtleEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 16
	evo_species WARTORTLE
	db 0
; Learnset
	db 8, BUBBLE
	db 15, WATER_GUN
	db 21, RAIN_DANCE
	db 22, BITE
	db 28, WITHDRAW
	db 35, SKULL_BASH
	db 42, HYDRO_PUMP
	db 0

CharmeleonEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 36
	evo_species CHARIZARD
	db 0
; Learnset
	db 9, EMBER
	db 12, DRAGONBREATH
	db 15, LEER
	db 24, RAGE
	db 33, SLASH
	db 42, FLAMETHROWER
	db 56, FIRE_SPIN
	db 0

WartortleEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 36
	evo_species BLASTOISE
	db 0
; Learnset
	db 8, BUBBLE
	db 15, WATER_GUN
	db 24, BITE
	db 25, RAIN_DANCE
	db 31, WITHDRAW
	db 39, SKULL_BASH
	db 47, HYDRO_PUMP
	db 0

CharizardEvosMoves:
; Evolutions
	db 0
; Learnset
	db 9, EMBER
	db 12, DRAGONBREATH
	db 15, LEER
	db 24, RAGE
	db 36, SLASH
	db 46, FLAMETHROWER
	db 55, FIRE_SPIN
	db 0

ElectivireEvosMoves:
; Evolutions
	db 0
; Learnset
	db 12, SWIFT
	db 20, THUNDER_WAVE
	db 24, SCREECH
	db 28, THUNDERPUNCH
	db 40, LOW_KICK
	db 46, THUNDERBOLT
	db 52, LIGHT_SCREEN
	db 58, THUNDER
	db 0

FossilKabutopsEvosMoves:
; Evolutions
	db 0
; Learnset
	db 0

FossilAerodactylEvosMoves:
; Evolutions
	db 0
; Learnset
	db 0

MonGhostEvosMoves:
; Evolutions
	db 0
; Learnset
	db 0

OddishEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 21
	evo_species GLOOM
	db 0
; Learnset
	db 15, POISONPOWDER
	db 17, STUN_SPORE
	db 19, SLEEP_POWDER
	db 24, ACID
	db 28, MOONBLAST
	db 33, PETAL_DANCE
	db 46, SOLARBEAM
	db 0

GloomEvosMoves:
; Evolutions
	db EVOLVE_ITEM, LEAF_STONE, 1
	evo_species VILEPLUME
	db EVOLVE_ITEM, SUN_STONE, 1
	evo_species BELLOSSOM
	db 0
; Learnset
	db 15, POISONPOWDER
	db 17, STUN_SPORE
	db 19, SLEEP_POWDER
	db 28, ACID
	db 32, MOONBLAST
	db 38, PETAL_DANCE
	db 52, SOLARBEAM
	db 0

VileplumeEvosMoves:
; Evolutions
	db 0
; Learnset
	db 15, POISONPOWDER
	db 17, STUN_SPORE
	db 19, SLEEP_POWDER
	db 0

BellsproutEvosMoves:
; Evolutions
	db EVOLVE_LEVEL, 21
	evo_species WEEPINBELL
	db 0
; Learnset
	db 13, WRAP
	db 15, POISONPOWDER
	db 18, SLEEP_POWDER
	db 21, STUN_SPORE
	db 26, ACID
	db 33, RAZOR_LEAF
	db 42, SLAM
	db 0

WeepinbellEvosMoves:
; Evolutions
	db EVOLVE_ITEM, LEAF_STONE, 1
	evo_species VICTREEBEL
	db 0
; Learnset
	db 13, WRAP
	db 15, POISONPOWDER
	db 18, SLEEP_POWDER
	db 23, STUN_SPORE
	db 29, ACID
	db 38, RAZOR_LEAF
	db 49, SLAM
	db 0

VictreebelEvosMoves:
; Evolutions
	db 0
; Learnset
	db 13, WRAP
	db 15, POISONPOWDER
	db 18, SLEEP_POWDER
	db 0

MagmortarEvosMoves:
; Evolutions
	db 0
; Learnset
	db 20, CONFUSE_RAY
	db 28, FIRE_PUNCH
	db 40, LOW_KICK
	db 46, FLAMETHROWER
	db 52, SUNNY_DAY
	db 58, FIRE_BLAST
	db 64, HYPER_BEAM
	db 0

LeafeonEvosMoves:
; Evolutions
	db 0
; Learnset
	db 5, SAND_ATTACK
	db 10, QUICK_ATTACK
	db 20, LEECH_SEED
	db 35, SUNNY_DAY
	db 45, SWORDS_DANCE
	db 0

GlaceonEvosMoves:
; Evolutions
	db 0
; Learnset
	db 5, SAND_ATTACK
	db 10, QUICK_ATTACK
	db 25, BITE
	db 35, SNOWSCAPE
	db 50, BLIZZARD
	db 0

PorygonZEvosMoves:
; Evolutions
	db 0
; Learnset
	db 15, THUNDERSHOCK
	db 20, PSYBEAM
	db 30, AGILITY
	db 35, RECOVER
	db 45, TRI_ATTACK
	db 50, DOUBLE_EDGE
	db 65, HYPER_BEAM
	db 0

SylveonEvosMoves:
; Evolutions
	db 0
; Learnset
	db 5, SAND_ATTACK
	db 10, QUICK_ATTACK
	db 20, SWIFT
	db 25, LIGHT_SCREEN
	db 30, DRAINING_KISS
	db 50, MOONBLAST
	db 0

AnnihilapeEvosMoves:
; Evolutions
	db 0
; Learnset
	db 5, FURY_SWIPES
	db 8, LOW_KICK
	db 12, SEISMIC_TOSS
	db 30, THRASH
	db 44, SCREECH
	db 53, OUTRAGE
	db 0

INCLUDE "data/pokemon/johto/evos_moves.asm"
