; Region 1 (Johto) map ids and gateways, Lot 10.5b (docs/regions.md).
;
; wCurRegion selects the table set a map id is looked up in: 0 = Kanto (every id of constants/map_constants.asm),
; 1 = Johto, anything else = Kanto. Ids are dense inside a region and start at 0, so a Johto id means a different map
; than the same Kanto id: only the code that is region aware may read a table with it. Constants only: no byte in any ROM.

DEF REGION_KANTO EQU 0
DEF REGION_JOHTO EQU 1

; the destination map of a warp_event that leaves the region: the destination warp is then the index of an entry of
; RegionGateways (engine/overworld/region.asm), not a warp of a map. LAST_MAP ($ff) keeps its meaning in a region.
DEF GATEWAY EQU $fe

; what ld_kanto_map (macros/code.asm) gives in region 1: not a Kanto map, not a list terminator ($ff), not LAST_MAP
DEF NO_KANTO_MAP EQU $fe

; the environment of a region-1 map (Crystal's TOWN ... DUNGEON, constants/map_data_constants.asm), byte 0 of
; Region1MapAttributes (docs/johto-map-header-v2.md 3.3)
	const_def 1
	const R1_ENV_TOWN
	const R1_ENV_ROUTE
	const R1_ENV_INDOOR
	const R1_ENV_CAVE
	const R1_ENV_5
	const R1_ENV_GATE
	const R1_ENV_DUNGEON
DEF R1_ENV_MASK EQU %111
; Crystal's PALETTE_AUTO .. PALETTE_DARK, bits 4-6 of byte 0 (12.6 reads it)
	const_def
	const R1_PAL_AUTO
	const R1_PAL_DAY
	const R1_PAL_NITE
	const R1_PAL_MORN
	const R1_PAL_DARK
DEF R1_FOLLOWER_PAL7 EQU 7 ; bit 7 of byte 0: the follower takes object palette 7 (Q5)
ASSERT NUM_MAPS <= GATEWAY, "map IDs overlap GATEWAY"

; gateways, in the order of RegionGateways: the destination warp of a gateway warp_event is the index + 1
	const_def
	const GATEWAY_TO_NEW_BARK ; 0: the Route 22 hub's east door -> New Bark Town (region 1)
	const GATEWAY_TO_HUB      ; 1: New Bark Town's west edge -> the Route 22 hub (region 0)
DEF NUM_GATEWAYS EQU const_value

; A warp to a gateway (1-based id, like every warp_event destination): the id must name an entry of RegionGateways.
MACRO gateway_warp ; x, y, gateway
	ASSERT (\3) < NUM_GATEWAYS, "gateway_warp: no such gateway"
	warp_event \1, \2, GATEWAY, (\3) + 1
ENDM

; region 1 map ids: outdoor maps first, then the indoor ones from R1_FIRST_INDOOR_MAP on, like Kanto's
; FIRST_INDOOR_MAP (code that tells towns and routes from buildings by the id needs the region's own limit)
	const_def
	map_const NEW_BARK_TOWN,                 10,  9 ; $00
	t1_consts ; Lot 12.2: the T1 debug maps (Route 32 to Route 35, Azalea, Goldenrod), outdoor like Crystal's
DEF R1_FIRST_INDOOR_MAP EQU const_value
	map_const ELMS_LAB,                       5,  6 ; $01
	map_const PLAYERS_HOUSE_1F,               5,  4 ; $02
	map_const PLAYERS_HOUSE_2F,               4,  3 ; $03
	map_const GXJ_TEST_A,                     5,  6 ; $04 (12.3 debug: the events of docs/johto-map-header-v2.md)
	map_const GXJ_TEST_B,                     5,  4 ; $05 (12.3 debug: nurse, mart, PC, shelf)
DEF NUM_R1_MAPS EQU const_value
