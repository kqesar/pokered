# Route 22 hub (`ROUTE_22_GATE`)

The gate between Route 22 and Route 23 becomes the crossroads of Lot 10.2: four doors, two of them closed until
Johto exists (Lots 14 and 16). Plan: [johto-engine-plan.md](johto-engine-plan.md) §5.1, step 10.2.

## Layout

10 × 9 blocks (20 × 18 cells), `GATE` tileset, a hall with the four exits of Crystal's `VICTORY_ROAD_GATE`: a carpet
runs from the north doors to the south edge, and two walled aisles, two cells high, leave the hall on each side
(`~/Images/pokemon-gx-tests/route22-hub/route22_hub_vs_crystal.png` puts both maps side by side).

```
 x:  0 1 2 3  4 5 6 7   8 9 10 11   12 .. 15 16 17 18 19
y 0  stripe wall ........ [N N N N] .... stripe wall      north doors -> Route 23 (statues at x 6-7, 12-13)
y 2  plant  lockers      carpet        lockers  plant     badge guard at (11, 2), trigger cells (8..10, 2)
y 5  ======= bar =======                       ======= bar =======   aisle walls (y 5 and 8)
y 6  M . . G             carpet              G . . M       G = side guards (3, 6) / (16, 6), M = mats
y 7  M . . ##            carpet              ## . . M      ## = low pillar closing the second row
y 17                     S S S S                           south doors -> Route 22 (map edge)
```

- The floor fills the whole room; only the map border (outside the walls) is void. Stripe wall, statues, lockers,
  counters, plants and pillars are the tileset's own blocks. The one new thing is the wide carpet and its door row:
  four blocks (`$75-$78` of `gfx/blocksets/gate.bst`, free slots) built from tiles the tileset already has.
- Each aisle is 4 cells deep (a counter above at y 5, one below at y 8) and ends in a mat at the map edge (x 0 / x 19,
  rows 6-7, two warps). The guard stands in its mouth on row 6 and a low pillar block (`$13` / `$12`) closes row 7,
  so the two of them are the whole barrier: no push-back script, nothing to walk around, no follower hazard.
- The north doors can only be reached through the badge guard's row (y 2): the statue blocks next to the doors
  close both ends of row 1. A test removes the trigger cells and checks that nothing of the doors is reachable.
- The `GATE` tileset is never tinted at night (like every gate), so the hall keeps its day colours.

## Warps and scripts

| Ids | Cells | Leads to | Notes |
|---|---|---|---|
| 1-2 | (9, 17), (10, 17) | Route 22 (`LAST_MAP`) | Route 22's door (8, 5) enters warp 1 (vanilla) |
| 3-4 | (9, 0), (10, 0) | Route 23 (`LAST_MAP`, its warps 1 and 2) | Route 23's two doors (7, 139) / (8, 139) enter warps 3 / 4 (vanilla) |
| 5-6 | (8, 17), (11, 17) | Route 22 | the rest of the carpet's width |
| 7-8 | (8, 0), (11, 0) | Route 23 | idem |
| 9-10 | (0, 6), (0, 7) | **hook**: Route 28 | placeholder `LAST_MAP` |
| 11-12 | (19, 6), (19, 7) | **hook**: Route 26 | placeholder `LAST_MAP` |

Ids 1-4 keep the meaning they had in 9.0 (south, south, north, north): a 9.0 save made on Route 22 or Route 23 holds the
warp table of its own map, and so the vanilla warp ids of these two routes still land on the right cells.

- `Route22Gate_Script` keeps `wLastMap` on the right route every frame (`LAST_MAP`, the town map and the palette
  depend on it): Route 23 for `y < 9`, else Route 22.
- The north guard is the vanilla one: same script, texts and BOULDERBADGE check (the other seven badges are checked by
  Route 23's guards, as before); only the trigger row grew to the corridor's width, `(8..10, 2)`, with the guard on
  the fourth column so no column is free.
- The side guards only talk (`text_far`, French): east "La ROUTE 26 mène à JOHTO..." (the League), west "Cette route
  mène au MONT ARGENT..." (the 16 badges and the victory in the Johto League).

## Hook point for Lots 14 and 16

1. In `data/maps/objects/Route22Gate.asm`, replace the destination of warps 9-12 with `GATEWAY` entries (the gateway
   table of §3.2 of the plan: Route 28 for the west pair, Route 26 for the east pair). Arrival from Johto uses the same
   cells (the mat, at the map edge: the player walks in from there).
2. Make the guards toggleable (`data/maps/toggleable_objects.asm`) and hide them once the player may pass (League won
   for the east; 16 badges and the Johto League for the west). The pillar blocks `$13` / `$12` at (3, 7) / (16, 7)
   stay, but with the guard gone row 6 is open: arrivals from Johto walk out of the mat along it.
3. `wLastMap` for arrivals from Johto: the script's `y < 9` rule puts the aisles (y = 6, 7) on Route 23; give them
   their own rule when the regions exist.

## Why Crystal's layout

A hub with four exits needs separate approach paths so a guard can close one without touching the others; Crystal's
gate already solved that (one corridor, one aisle per side door) and the player who later reaches Johto from it finds
the shape he knows. Crystal's black void around the cross is replaced by a floor-filled hall, which is how the
`GATE` tileset draws a room. Only the idea is taken from pokecrystal (credited in the README and in the release notes' credits): the blocks, doors, guards and text
are GX's. Crystal's Route 22 is on the east and Route 26 on the south; here Route 22 is south, to keep the existing
north/south axis of the Kanto gate.

Test: `tools/gx/tests/route22-hub/b102_route22_hub.py` (contact sheets in `~/Images/pokemon-gx-tests/route22-hub/`).

## A save made in the old gate

The 9.0 gate was 5 x 4 blocks. A 9.0 save made in it (or anywhere else) loads with the header of the current ROM; the size
changed, so the player is put on warp 1 of the new hall, the south door (9, 17), with the follower on him. A save made in
Bill's house, which the gate's growth moved in ROM, keeps its cell. `save-compat/b102_moved_maps.py` loads real 9.0 saves in
four cells of the old gate, in Bill's house and on Routes 22 / 23 ([save-v5.md](save-v5.md#rom-derived-fields-refreshed-on-load)).

## The east door in the debug ROM (Lot 14a)

The east guard is the object `ROUTE22GATE_GUARD_EAST`; `TOGGLE_ROUTE_22_GATE_GUARD_EAST` (appended, `$F4`, shown by default) hides him
once `EVENT_GIOVANNI_LEFT_GYM` is set (a bit test and `HideObject` in `Route22Gate_Script`, every frame, `IF DEF(_DEBUG)`). The pillar at
(16, 7) stays, row 6 opens to the mat and its gateway to Route 26. The release keeps the guard ([johto-story-a.md](johto-story-a.md)).
