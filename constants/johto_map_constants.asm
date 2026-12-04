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
DEF R1_FIRST_INDOOR_MAP EQU const_value
	map_const ELMS_LAB,                       5,  6 ; $01
	map_const PLAYERS_HOUSE_1F,               5,  4 ; $02
	map_const PLAYERS_HOUSE_2F,               4,  3 ; $03
DEF NUM_R1_MAPS EQU const_value
