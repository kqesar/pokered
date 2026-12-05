	object_const_def
	const_export ROUTE22GATE_GUARD
	const_export ROUTE22GATE_GUARD_EAST
	const_export ROUTE22GATE_GUARD_WEST

; 10x9 blocks, a hall with four exits like Crystal's VICTORY_ROAD_GATE (docs/route22-hub.md):
; a carpet runs from the north doors to the south edge; two walled aisles, two cells high,
; leave the hall to the west and east and end in a mat at the map edge. A guard and a low
; pillar close the mouth of each aisle (x = 3 and x = 16, both rows), so the side doors are
; never reachable; the statues at the north doors leave the badge guard's row as the only way in.
; 10.5b, debug ROM only: the east door is a gateway to region 1 (New Bark Town, docs/regions.md); the release keeps
; the placeholder. (Constants, not two sets of warp_event lines: tests count the lines.)
ASSERT GATEWAY_TO_ROUTE_26 < NUM_GATEWAYS
DEF ROUTE22GATE_EAST_MAP EQU GATEWAY
DEF ROUTE22GATE_EAST_WARP EQU GATEWAY_TO_ROUTE_26 + 1
DEF ROUTE22GATE_WEST_MAP EQU GATEWAY
DEF ROUTE22GATE_WEST_WARP EQU GATEWAY_TO_ROUTE_28 + 1

Route22Gate_Object:
	db $a ; border block

	def_warp_events
	; Ids 1-4 keep the meaning they had in 9.0 (a save made on Route 22 or 23 holds them): 1-2 south, 3-4 north
	; (to Route 23's warps 1 and 2). The rest of the doors follow. The script below keeps wLastMap right for LAST_MAP.
	warp_event  9, 17, LAST_MAP, 1 ; 1: south, to Route 22 (Route 22's door enters here)
	warp_event 10, 17, LAST_MAP, 1 ; 2
	warp_event  9,  0, LAST_MAP, 1 ; 3: north, to Route 23 (its two doors enter here)
	warp_event 10,  0, LAST_MAP, 2 ; 4
	warp_event  8, 17, LAST_MAP, 1 ; 5: the rest of the carpet's width
	warp_event 11, 17, LAST_MAP, 1 ; 6
	warp_event  8,  0, LAST_MAP, 1 ; 7
	warp_event 11,  0, LAST_MAP, 2 ; 8
	; HOOK (Lots 14 and 16): the future Johto doors. West leads to Route 28, east
	; to Route 26. Until then the guards stand in front of them and the warps are
	; placeholders that would only lead back out (the north half is Route 23).
	; The region code replaces these two pairs with GATEWAY warps.
	warp_event  0,  6, ROUTE22GATE_WEST_MAP, ROUTE22GATE_WEST_WARP ; west door: ROUTE 28
	warp_event  0,  7, ROUTE22GATE_WEST_MAP, ROUTE22GATE_WEST_WARP
	warp_event 19,  6, ROUTE22GATE_EAST_MAP, ROUTE22GATE_EAST_WARP ; east door: ROUTE 26
	warp_event 19,  7, ROUTE22GATE_EAST_MAP, ROUTE22GATE_EAST_WARP

	def_bg_events

	def_object_events
	object_event 11,  2, SPRITE_GUARD, STAY, LEFT,  TEXT_ROUTE22GATE_GUARD
	object_event 16,  6, SPRITE_GUARD, STAY, LEFT,  TEXT_ROUTE22GATE_GUARD_EAST
	object_event  3,  6, SPRITE_GUARD, STAY, RIGHT, TEXT_ROUTE22GATE_GUARD_WEST

	def_warps_to ROUTE_22_GATE
